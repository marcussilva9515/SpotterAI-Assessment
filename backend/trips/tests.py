"""Unit tests for the HOS engine.

These tests are the most important code in the backend. If a test breaks, the
generated logs are wrong and the assessment fails.
"""
from datetime import datetime, timezone

from django.test import SimpleTestCase

from trips.hos import (
    BREAK_DURATION_H,
    CYCLE_LIMIT_H,
    DRIVING_LIMIT_H,
    OFF_DUTY_RESET_H,
    WINDOW_LIMIT_H,
    Leg,
    plan_trip,
    split_by_day,
)


def _start():
    return datetime(2026, 5, 5, 6, 0, tzinfo=timezone.utc)


def _short_leg():
    return Leg(origin="", destination="", distance_mi=110.0, duration_h=2.0)


def _long_leg(hours: float, mph: float = 55.0):
    return Leg(origin="", destination="", distance_mi=hours * mph, duration_h=hours)


def _totals_h(segments):
    out = {"OFF": 0.0, "SLEEPER": 0.0, "DRIVING": 0.0, "ON_DUTY": 0.0}
    for s in segments:
        out[s.status] += s.duration_h
    return out


class HOSShortTripTests(SimpleTestCase):
    def test_short_trip_no_rest_needed(self):
        segs = plan_trip(
            start_time=_start(),
            current_location="A",
            pickup_location="B",
            dropoff_location="C",
            cycle_hours_used=0.0,
            leg_to_pickup=_short_leg(),
            leg_to_dropoff=_short_leg(),
        )
        totals = _totals_h(segs)
        self.assertAlmostEqual(totals["DRIVING"], 4.0, places=4)
        self.assertAlmostEqual(totals["ON_DUTY"], 2.0, places=4)  # 1h pickup + 1h dropoff
        self.assertEqual(totals["SLEEPER"], 0.0)
        self.assertEqual(totals["OFF"], 0.0)

    def test_first_segment_is_driving_to_pickup(self):
        segs = plan_trip(
            start_time=_start(),
            current_location="A",
            pickup_location="B",
            dropoff_location="C",
            cycle_hours_used=0.0,
            leg_to_pickup=_short_leg(),
            leg_to_dropoff=_short_leg(),
        )
        self.assertEqual(segs[0].status, "DRIVING")
        self.assertEqual(segs[0].location, "A")  # location at start of segment


class HOS30MinBreakTests(SimpleTestCase):
    def test_30min_break_inserted_after_8h_cumulative_driving(self):
        # 8h leg to pickup, 2h leg to dropoff. After 8h driving, must take a 30-min break.
        segs = plan_trip(
            start_time=_start(),
            current_location="A",
            pickup_location="B",
            dropoff_location="C",
            cycle_hours_used=0.0,
            leg_to_pickup=_long_leg(8.0),
            leg_to_dropoff=_long_leg(2.0),
        )
        # There should be at least one OFF segment of >=0.5h with the 30-min note before any
        # subsequent driving resumes.
        break_segs = [s for s in segs if s.note == "30-min break"]
        self.assertTrue(break_segs, "expected a 30-minute break to be inserted")
        self.assertAlmostEqual(break_segs[0].duration_h, BREAK_DURATION_H, places=4)

    def test_no_break_if_under_8h_driving(self):
        segs = plan_trip(
            start_time=_start(),
            current_location="A",
            pickup_location="B",
            dropoff_location="C",
            cycle_hours_used=0.0,
            leg_to_pickup=_long_leg(3.0),
            leg_to_dropoff=_long_leg(3.0),
        )
        self.assertFalse([s for s in segs if s.note == "30-min break"])


class HOS11HourLimitTests(SimpleTestCase):
    def test_11h_drive_limit_triggers_10h_reset(self):
        # 12 total drive hours forces an 11-hour cap and a 10-hour reset.
        segs = plan_trip(
            start_time=_start(),
            current_location="A",
            pickup_location="B",
            dropoff_location="C",
            cycle_hours_used=0.0,
            leg_to_pickup=_long_leg(11.0),
            leg_to_dropoff=_long_leg(1.0),
        )
        # No single shift may have driving > 11h. Walk segments, resetting on each 10h SLEEPER.
        shift_drive = 0.0
        max_shift_drive = 0.0
        for s in segs:
            if s.status == "DRIVING":
                shift_drive += s.duration_h
                max_shift_drive = max(max_shift_drive, shift_drive)
            elif s.status == "SLEEPER" and s.duration_h >= OFF_DUTY_RESET_H - 1e-6:
                shift_drive = 0.0
        self.assertLessEqual(max_shift_drive, DRIVING_LIMIT_H + 1e-6)

    def test_after_reset_new_shift_can_drive_again(self):
        segs = plan_trip(
            start_time=_start(),
            current_location="A",
            pickup_location="B",
            dropoff_location="C",
            cycle_hours_used=0.0,
            leg_to_pickup=_long_leg(11.0),
            leg_to_dropoff=_long_leg(1.0),
        )
        reset_segs = [s for s in segs if s.status == "SLEEPER" and s.duration_h >= OFF_DUTY_RESET_H - 1e-6]
        self.assertTrue(reset_segs, "expected at least one 10-hour reset")
        # After the reset, there must be more DRIVING.
        first_reset_idx = segs.index(reset_segs[0])
        self.assertTrue(any(s.status == "DRIVING" for s in segs[first_reset_idx + 1 :]))


class HOS14HourWindowTests(SimpleTestCase):
    def test_window_does_not_pause_for_breaks(self):
        # Drive 8h, take 30-min break, then on-duty 6h doing nothing — at hour 14.5 we should be
        # forced to reset. Construct a trip that loads heavy on-duty time at pickup.
        segs = plan_trip(
            start_time=_start(),
            current_location="A",
            pickup_location="B",
            dropoff_location="C",
            cycle_hours_used=0.0,
            leg_to_pickup=_long_leg(8.0),
            leg_to_dropoff=_long_leg(8.0),
        )
        # Walk segments and verify window never exceeds 14h before a 10h reset.
        window_start = None
        for s in segs:
            if s.status == "SLEEPER" and s.duration_h >= OFF_DUTY_RESET_H - 1e-6:
                window_start = None
                continue
            if window_start is None:
                window_start = s.start
            # No DRIVING segment should start beyond the 14-hr window.
            if s.status == "DRIVING":
                elapsed = (s.start - window_start).total_seconds() / 3600.0
                self.assertLessEqual(elapsed, WINDOW_LIMIT_H + 1e-6)


class HOSCycleHoursUsedTests(SimpleTestCase):
    def test_starting_with_cycle_partly_used_reduces_available(self):
        # Driver already used 65 of 70. Available = 5. A 10h drive must hit the cycle wall.
        segs = plan_trip(
            start_time=_start(),
            current_location="A",
            pickup_location="B",
            dropoff_location="C",
            cycle_hours_used=65.0,
            leg_to_pickup=_long_leg(5.0),
            leg_to_dropoff=_long_leg(5.0),
        )
        self.assertTrue(
            any(s.note == "34-hour cycle restart" for s in segs),
            "expected a 34-hour restart when cycle exceeded",
        )

    def test_under_cycle_limit_no_restart(self):
        segs = plan_trip(
            start_time=_start(),
            current_location="A",
            pickup_location="B",
            dropoff_location="C",
            cycle_hours_used=0.0,
            leg_to_pickup=_long_leg(3.0),
            leg_to_dropoff=_long_leg(3.0),
        )
        self.assertFalse(any(s.note == "34-hour cycle restart" for s in segs))


class HOSFuelStopTests(SimpleTestCase):
    def test_fuel_stop_inserted_every_1000_miles(self):
        # 2200 miles total -> at least 2 fuel stops.
        segs = plan_trip(
            start_time=_start(),
            current_location="A",
            pickup_location="B",
            dropoff_location="C",
            cycle_hours_used=0.0,
            leg_to_pickup=Leg(origin="", destination="", distance_mi=1100.0, duration_h=20.0),
            leg_to_dropoff=Leg(origin="", destination="", distance_mi=1100.0, duration_h=20.0),
        )
        fuel_segs = [s for s in segs if s.note == "Fuel stop"]
        self.assertGreaterEqual(len(fuel_segs), 2)


class HOSPickupDropoffTests(SimpleTestCase):
    def test_pickup_and_dropoff_are_on_duty(self):
        segs = plan_trip(
            start_time=_start(),
            current_location="A",
            pickup_location="Pickup City",
            dropoff_location="Dropoff City",
            cycle_hours_used=0.0,
            leg_to_pickup=_short_leg(),
            leg_to_dropoff=_short_leg(),
        )
        pickup_segs = [s for s in segs if "Pickup at" in s.note]
        dropoff_segs = [s for s in segs if "Dropoff at" in s.note]
        self.assertTrue(pickup_segs)
        self.assertTrue(dropoff_segs)
        self.assertEqual(pickup_segs[0].status, "ON_DUTY")
        self.assertEqual(dropoff_segs[0].status, "ON_DUTY")
        self.assertAlmostEqual(pickup_segs[0].duration_h, 1.0, places=4)
        self.assertAlmostEqual(dropoff_segs[0].duration_h, 1.0, places=4)


class HOSDaySplitTests(SimpleTestCase):
    def test_split_by_day_covers_24h_per_day(self):
        # Long trip spanning multiple days.
        segs = plan_trip(
            start_time=_start(),
            current_location="A",
            pickup_location="B",
            dropoff_location="C",
            cycle_hours_used=0.0,
            leg_to_pickup=_long_leg(10.0),
            leg_to_dropoff=_long_leg(10.0),
        )
        days = split_by_day(segs)
        self.assertGreaterEqual(len(days), 2)
        # Per-day invariant: each day's total is <= 24h and the cross-day sum equals the
        # span from the first segment start to the last segment end.
        for d in days:
            total = sum(d.totals_h.values())
            self.assertLessEqual(total, 24.0 + 1e-6,
                                 msg=f"day {d.date} totals={d.totals_h}")
        spanned = sum(sum(d.totals_h.values()) for d in days)
        actual = (segs[-1].end - segs[0].start).total_seconds() / 3600.0
        self.assertAlmostEqual(spanned, actual, places=2)
