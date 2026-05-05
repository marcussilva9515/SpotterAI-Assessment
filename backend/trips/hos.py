"""HOS (Hours of Service) trip planner.

Forward-time simulator that takes a trip (current location -> pickup -> dropoff)
plus the driver's current 70-hour cycle usage, and produces an ordered list of
duty-status segments compliant with FMCSA Part 395 for a property-carrying
driver on the 70hr/8day schedule.

Constraints enforced:
  - 11-hour driving limit per shift (resets after 10 consecutive hrs off)
  - 14-hour driving window per shift (does NOT pause for breaks)
  - 30-minute consecutive break required after 8 cumulative driving hours
  - 10 consecutive hours off-duty required to start a new shift
  - 70-hour rolling on-duty limit across 8 days
  - 1 hour ON_DUTY at pickup; 1 hour ON_DUTY at dropoff
  - Fuel stop (15 min ON_DUTY) every 1000 miles driven
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from typing import Literal


Status = Literal["OFF", "SLEEPER", "DRIVING", "ON_DUTY"]


# ---- Regulatory constants (hours) ----
DRIVING_LIMIT_H = 11.0
WINDOW_LIMIT_H = 14.0
DRIVING_BEFORE_BREAK_H = 8.0
BREAK_DURATION_H = 0.5
OFF_DUTY_RESET_H = 10.0
CYCLE_LIMIT_H = 70.0

# ---- Operational assumptions ----
PICKUP_DURATION_H = 1.0
DROPOFF_DURATION_H = 1.0
FUEL_INTERVAL_MILES = 1000.0
FUEL_DURATION_H = 0.25
DEFAULT_AVG_SPEED_MPH = 55.0


@dataclass
class Segment:
    start: datetime
    end: datetime
    status: Status
    location: str
    note: str = ""
    miles: float = 0.0  # nonzero only for DRIVING segments

    @property
    def duration_h(self) -> float:
        return (self.end - self.start).total_seconds() / 3600.0

    def to_dict(self) -> dict:
        d = asdict(self)
        d["start"] = self.start.isoformat()
        d["end"] = self.end.isoformat()
        d["duration_h"] = round(self.duration_h, 4)
        d["miles"] = round(self.miles, 2)
        return d


@dataclass
class Leg:
    """A continuous driving leg between two stops."""
    origin: str
    destination: str
    distance_mi: float
    duration_h: float
    end_action: Literal["PICKUP", "DROPOFF", "NONE"] = "NONE"


@dataclass
class _State:
    now: datetime
    location: str
    shift_drive_h: float = 0.0
    shift_window_start: datetime | None = None
    drive_since_break_h: float = 0.0
    cycle_used_h: float = 0.0
    miles_since_fuel: float = 0.0
    segments: list[Segment] = field(default_factory=list)


def _append(state: _State, status: Status, hours: float, *, note: str = "", miles: float = 0.0) -> None:
    """Append a segment, merging with the previous one if it has the same status/location."""
    if hours <= 1e-9:
        return
    end = state.now + timedelta(hours=hours)
    last = state.segments[-1] if state.segments else None
    if (
        last is not None
        and last.status == status
        and last.location == state.location
        and last.note == note
        and last.end == state.now
    ):
        last.end = end
        last.miles += miles
    else:
        state.segments.append(
            Segment(start=state.now, end=end, status=status,
                    location=state.location, note=note, miles=miles)
        )
    state.now = end


def _start_shift_if_needed(state: _State) -> None:
    if state.shift_window_start is None:
        state.shift_window_start = state.now


def _window_remaining_h(state: _State) -> float:
    if state.shift_window_start is None:
        return WINDOW_LIMIT_H
    elapsed = (state.now - state.shift_window_start).total_seconds() / 3600.0
    return max(0.0, WINDOW_LIMIT_H - elapsed)


def _take_10h_reset(state: _State, *, location: str | None = None) -> None:
    if location is not None:
        state.location = location
    _append(state, "SLEEPER", OFF_DUTY_RESET_H, note="10-hour reset")
    state.shift_drive_h = 0.0
    state.shift_window_start = None
    state.drive_since_break_h = 0.0


def _take_30min_break(state: _State) -> None:
    _append(state, "OFF", BREAK_DURATION_H, note="30-min break")
    state.drive_since_break_h = 0.0


def _do_on_duty(state: _State, hours: float, *, note: str) -> None:
    """Spend `hours` ON_DUTY (not driving). Counts against window and cycle but not 11h drive limit."""
    if hours <= 0:
        return
    # Window/cycle may force us to reset before doing on-duty work.
    while hours > 1e-9:
        _start_shift_if_needed(state)
        window_left = _window_remaining_h(state)
        cycle_left = CYCLE_LIMIT_H - state.cycle_used_h
        # On-duty work doesn't need a 30-min break; only DRIVING does. But it still must fit in the window.
        if window_left <= 1e-9:
            _take_10h_reset(state)
            continue
        if cycle_left <= 1e-9:
            # 70-hour cycle exhausted — only a 34-hr restart helps. For MVP we take that.
            _append(state, "OFF", 34.0, note="34-hour cycle restart")
            state.cycle_used_h = 0.0
            state.shift_drive_h = 0.0
            state.shift_window_start = None
            state.drive_since_break_h = 0.0
            continue
        chunk = min(hours, window_left, cycle_left)
        _append(state, "ON_DUTY", chunk, note=note)
        state.cycle_used_h += chunk
        hours -= chunk


def _drive_leg(state: _State, leg: Leg) -> None:
    """Drive the given leg, inserting breaks/resets/fuel as needed."""
    miles_per_hour = leg.distance_mi / leg.duration_h if leg.duration_h > 0 else DEFAULT_AVG_SPEED_MPH
    if miles_per_hour <= 0:
        miles_per_hour = DEFAULT_AVG_SPEED_MPH
    drive_h_left = leg.duration_h
    miles_left = leg.distance_mi

    while drive_h_left > 1e-9:
        _start_shift_if_needed(state)

        window_left = _window_remaining_h(state)
        drive_left = DRIVING_LIMIT_H - state.shift_drive_h
        break_left = DRIVING_BEFORE_BREAK_H - state.drive_since_break_h
        cycle_left = CYCLE_LIMIT_H - state.cycle_used_h
        miles_to_fuel = FUEL_INTERVAL_MILES - state.miles_since_fuel
        time_to_fuel = miles_to_fuel / miles_per_hour if miles_per_hour > 0 else float("inf")

        # Hit a wall? Trigger the right rest action and continue.
        if window_left <= 1e-9 or drive_left <= 1e-9:
            _take_10h_reset(state)
            continue
        if break_left <= 1e-9:
            _take_30min_break(state)
            continue
        if cycle_left <= 1e-9:
            _append(state, "OFF", 34.0, note="34-hour cycle restart")
            state.cycle_used_h = 0.0
            state.shift_drive_h = 0.0
            state.shift_window_start = None
            state.drive_since_break_h = 0.0
            continue
        if time_to_fuel <= 1e-9:
            _append(state, "ON_DUTY", FUEL_DURATION_H, note="Fuel stop")
            state.cycle_used_h += FUEL_DURATION_H
            state.miles_since_fuel = 0.0
            continue

        chunk = min(drive_h_left, drive_left, window_left, break_left, cycle_left, time_to_fuel)
        # Drive `chunk` hours.
        miles_this_chunk = chunk * miles_per_hour
        # On the final chunk, snap to exact remaining miles to avoid float drift.
        if abs(chunk - drive_h_left) < 1e-9:
            miles_this_chunk = miles_left
        _append(state, "DRIVING", chunk, note="", miles=miles_this_chunk)
        state.shift_drive_h += chunk
        state.drive_since_break_h += chunk
        state.cycle_used_h += chunk
        state.miles_since_fuel += miles_this_chunk
        drive_h_left -= chunk
        miles_left -= miles_this_chunk

    # Arrived at destination — record location change for the next event.
    state.location = leg.destination


def plan_trip(
    *,
    start_time: datetime,
    current_location: str,
    pickup_location: str,
    dropoff_location: str,
    cycle_hours_used: float,
    leg_to_pickup: Leg,
    leg_to_dropoff: Leg,
) -> list[Segment]:
    """Plan a trip and return an ordered list of duty-status segments.

    The two legs are precomputed by the routing layer and passed in.
    """
    state = _State(now=start_time, location=current_location, cycle_used_h=cycle_hours_used)

    # Drive to pickup.
    leg_to_pickup.origin = current_location
    leg_to_pickup.destination = pickup_location
    leg_to_pickup.end_action = "PICKUP"
    _drive_leg(state, leg_to_pickup)

    # 1 hr on-duty for pickup at pickup location.
    state.location = pickup_location
    _do_on_duty(state, PICKUP_DURATION_H, note=f"Pickup at {pickup_location}")

    # Drive to dropoff.
    leg_to_dropoff.origin = pickup_location
    leg_to_dropoff.destination = dropoff_location
    leg_to_dropoff.end_action = "DROPOFF"
    _drive_leg(state, leg_to_dropoff)

    # 1 hr on-duty for dropoff at dropoff location.
    state.location = dropoff_location
    _do_on_duty(state, DROPOFF_DURATION_H, note=f"Dropoff at {dropoff_location}")

    return state.segments


# ---- Per-day breakdown for log rendering ----

@dataclass
class DayLog:
    """One 24-hour log sheet (midnight-to-midnight, home terminal time)."""
    date: str  # ISO date, e.g. "2026-05-05"
    segments: list[Segment]
    totals_h: dict[str, float]  # OFF / SLEEPER / DRIVING / ON_DUTY
    miles: float = 0.0  # placeholder — driving miles for the day

    def to_dict(self) -> dict:
        return {
            "date": self.date,
            "segments": [s.to_dict() for s in self.segments],
            "totals_h": {k: round(v, 4) for k, v in self.totals_h.items()},
            "miles": round(self.miles, 1),
        }


def split_by_day(segments: list[Segment]) -> list[DayLog]:
    """Split segments at midnight boundaries so each DayLog covers exactly one calendar day.

    Per-day miles are pro-rated proportionally to the duration of each driving segment that
    spans the midnight boundary.
    """
    days: dict[str, list[Segment]] = {}
    for seg in segments:
        full_h = seg.duration_h
        cursor = seg.start
        while cursor < seg.end:
            day_end = (cursor + timedelta(days=1)).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            chunk_end = min(seg.end, day_end)
            chunk_h = (chunk_end - cursor).total_seconds() / 3600.0
            chunk_miles = seg.miles * (chunk_h / full_h) if full_h > 0 else 0.0
            day_key = cursor.date().isoformat()
            days.setdefault(day_key, []).append(
                Segment(start=cursor, end=chunk_end, status=seg.status,
                        location=seg.location, note=seg.note, miles=chunk_miles)
            )
            cursor = chunk_end

    out: list[DayLog] = []
    for date in sorted(days.keys()):
        segs = days[date]
        totals = {"OFF": 0.0, "SLEEPER": 0.0, "DRIVING": 0.0, "ON_DUTY": 0.0}
        miles = 0.0
        for s in segs:
            totals[s.status] += s.duration_h
            miles += s.miles
        out.append(DayLog(date=date, segments=segs, totals_h=totals, miles=miles))
    return out
