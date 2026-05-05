# Loom walkthrough — 3 to 5 minutes

The recruiter explicitly asked for **3–5 minutes**. Don't go longer. Practice once, then record.

Open these tabs before you hit record:
- The deployed Vercel URL (with form pre-cleared)
- A second browser tab with the GitHub repo, scrolled to `backend/trips/hos.py`
- A third tab with `backend/trips/tests.py` ready to scroll
- Optional: `frontend/src/components/DayLogSheet.tsx` open in a 4th tab

Use Loom's "screen + camera" mode so they see your face. Speak to the camera at the open and close.

---

## 0:00 — 0:25 · Hook + what you built (25s)

> "Hi, I'm Marcus. I built the Spotter AI assessment as a Django and React app deployed live on
> Render and Vercel. The driver enters four inputs — current location, pickup, dropoff, and
> hours already used in their 70-hour cycle — and the app returns a routed map plus
> FMCSA-compliant daily log sheets. Let me show you."

Show: tab 1, the live app. Don't dwell on the home screen — get straight to the demo.

## 0:25 — 1:50 · Demo — long cross-country trip (85s)

Click **Sample 2** (LA → Phoenix → Denver, cycle used = 32). Click **Plan trip**.

> "I'm running a multi-day trip — LA to Phoenix for pickup, then Denver for dropoff. The driver
> already has 32 hours on their 70-hour clock."

Once it loads:
- Point at the map: *"Here's the routed path — green leg to pickup, red leg to dropoff."*
- Point at the summary: *"Two thousand miles, thirty-eight drive hours, four days on the road."*
- Scroll to the daily logs.

> "These are the FMCSA daily log sheets, drawn as SVG. Each one is a 24-hour grid with the four
> duty rows: off-duty, sleeper berth, driving, and on-duty not driving — exactly how a paper log
> looks. The status lines change rows when the driver's status changes, with the location noted
> in the remarks band at the bottom."

Scroll across all 4 daily logs.

> "Notice on day one — driving for eight hours, then a 30-minute off-duty break exactly when the
> rule kicks in, then more driving, then a ten-hour sleeper reset before day two starts. Day two
> picks up the load, day three covers the bulk of the highway, and day four delivers."

Click into a couple of timeline rows on the right.

> "The right panel is the full event timeline — every break, fuel stop, pickup, and dropoff is
> logged with the FMCSA-correct duty status."

## 1:50 — 2:35 · Quick second scenario — edge case (45s)

Type a custom trip — or reuse Sample 3, but edit cycle to **65** hours used.

> "Watch what happens when the driver only has five hours left in their cycle."

Click **Plan trip**.

> "The engine inserts a 34-hour cycle restart — that's the FMCSA rule for when you exhaust the
> 70-hour window. It picks driving back up afterward."

(If your trip is short enough, the restart may not actually trigger — pick a long trip if you want this beat.)

## 2:35 — 3:30 · The HOS engine code (55s)

Switch to tab 2, `backend/trips/hos.py`.

> "All this routing logic lives in a single Python module — the HOS time-walker. It simulates
> the trip forward minute by minute. At every step it checks five rule clocks: 11-hour drive
> limit, 14-hour window, 30-minute break trigger, the 10-hour off-duty reset, and the 70-hour
> cycle. Whichever clock hits first dictates the next event the driver has to take."

Scroll to the `_drive_leg` function and point at the `if window_left <= 1e-9 ...` cascade.

> "It's about 250 lines of pure Python, no Django dependencies — which means it's trivial to
> unit test."

Switch to tab 3, `backend/trips/tests.py`.

> "Twelve unit tests, one per rule the engine has to enforce. Run `manage.py test` and they all
> pass. This is what gives me confidence the daily logs are actually correct."

(Optional: drop into a terminal and run `python manage.py test` live for 5 seconds. Skip if it eats time.)

## 3:30 — 4:15 · Frontend SVG renderer (45s)

Switch to tab 4, `frontend/src/components/DayLogSheet.tsx`.

> "On the React side, the daily log isn't a stacked chart or a third-party widget — it's a
> hand-drawn SVG that matches the FMCSA paper form pixel by pixel. Hour columns, quarter-hour
> tick marks, four duty rows, totals on the right, remarks band underneath. The status lines
> are simple `<line>` elements positioned proportionally to the time of day."

> "The map is Leaflet with OpenStreetMap tiles — no API keys needed. The route polyline and
> stop coordinates come from the Django backend, which calls OpenRouteService for real
> geocoding and HGV routing."

## 4:15 — 5:00 · Stack + close (45s)

> "Stack: Django 5 + DRF on the backend, React 18 + TypeScript + Vite + Tailwind on the
> frontend, OpenRouteService for routing, Leaflet for the map. Backend deployed to Render,
> frontend to Vercel. Source is on GitHub at the link in the description.
>
> The full HOS rule set is implemented and unit-tested, the UI matches the FMCSA paper log
> format, and the whole thing scales from a one-day local trip to a multi-day cross-country
> haul. Thanks for watching — happy to walk through anything in more depth."

End on your face if possible. Smile, wave, hit stop.

---

## After recording

- Watch it back at 1.5x. If anything is unclear, re-record that segment.
- Loom lets you trim — cut any dead air at the start or end.
- Title the Loom: **"Spotter AI Full-Stack Assessment — Marcus"**
- Description: paste the GitHub repo URL, the live demo URL, and a one-line summary.

## Things to NOT do on camera

- Don't apologize for anything ("sorry the loading is slow", "sorry the map is small").
- Don't read code line-by-line. Point at the shape of it and explain the *why*.
- Don't open VS Code with 12 unrelated tabs visible — clean up your workspace first.
- Don't spend time on the Django admin, the SQLite file, or anything that wasn't asked for.
- Don't leave the recorder running while you fumble for the next thing — pause Loom, breathe, resume.
