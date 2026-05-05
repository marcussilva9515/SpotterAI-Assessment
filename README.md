# ELD Trip Planner

A full-stack web app that takes a property-carrying truck driver's trip details and returns:

1. A **routed map** (current → pickup → dropoff) with stops marked.
2. **FMCSA-compliant daily log sheets** (drawn as SVG, one per calendar day spanned).
3. A **timeline of trip events** (drives, breaks, sleeper resets, fuel stops, pickup/dropoff).

The HOS planning engine enforces the full FMCSA Part 395 ruleset for property carriers on the
70-hr / 8-day cycle: 11-hour driving limit, 14-hour driving window, 30-minute break after
8 cumulative driving hours, 10-hour off-duty reset, 70-hour cycle limit (with 34-hour restart
when exhausted), 1-hour pickup/dropoff on-duty time, and a fuel stop every 1,000 miles.

Stack: **Django 5 + Django REST Framework** (backend), **React 18 + TypeScript + Vite + Tailwind v3 + Leaflet** (frontend),
**OpenRouteService** for geocoding and HGV routing (with a deterministic mock fallback for local dev).

```
e:\test_assessment\
├── backend\               Django + DRF
│   ├── trips\hos.py       ★ HOS time-walker engine — the heart of the project
│   ├── trips\routing.py   OpenRouteService wrapper + mock fallback
│   ├── trips\views.py     POST /api/trips/
│   ├── trips\tests.py     12 unit tests covering every HOS rule
│   └── ...
└── frontend\              Vite + React + TS
    └── src\
        ├── api\           axios client + types matching backend
        └── components\
            ├── InputForm.tsx
            ├── MapPanel.tsx
            ├── DayLogSheet.tsx   ★ SVG render matching the FMCSA paper log
            ├── SummaryHeader.tsx
            └── StopsList.tsx
```

## Local development

### Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env       # then optionally add ORS_API_KEY
python manage.py migrate
python manage.py test        # 12 tests, all should pass
python manage.py runserver   # http://127.0.0.1:8000
```

The backend runs **with or without** an OpenRouteService API key. Without a key, a deterministic
mock router returns straight-line distances scaled by 1.2 at 55 mph average speed — useful for
quick demos. Get a free key (2,000 req/day) at https://openrouteservice.org/dev/#/signup and put
it in `.env` as `ORS_API_KEY=...` to enable real geocoding and HGV routing.

### Frontend

```powershell
cd frontend
npm install
copy .env.example .env       # set VITE_API_URL=http://127.0.0.1:8000 (default)
npm run dev                  # http://localhost:5173
```

## API contract

### `POST /api/trips/`

Request body:
```json
{
  "current_location": "Chicago, IL",
  "pickup_location": "Indianapolis, IN",
  "dropoff_location": "Atlanta, GA",
  "cycle_hours_used": 10.0,
  "start_time": "2026-05-05T06:00:00Z"   // optional; defaults to "now" UTC
}
```

Response (truncated for brevity):
```json
{
  "summary": {
    "total_distance_mi": 700.0,
    "total_drive_h": 12.7,
    "total_segments": 9,
    "total_days": 2,
    "cycle_hours_used_at_start": 10.0
  },
  "stops": [
    { "role": "current", "label": "Chicago, IL", "lon": -87.65, "lat": 41.85 },
    { "role": "pickup",  "label": "Indianapolis, IN", "lon": -86.16, "lat": 39.77 },
    { "role": "dropoff", "label": "Atlanta, GA", "lon": -84.39, "lat": 33.75 }
  ],
  "route": {
    "leg_to_pickup":  { "distance_mi": 184.0, "duration_h": 3.3, "geometry": [[lon,lat], ...] },
    "leg_to_dropoff": { "distance_mi": 516.0, "duration_h": 9.4, "geometry": [[lon,lat], ...] }
  },
  "segments": [
    {
      "start": "2026-05-05T06:00:00Z",
      "end":   "2026-05-05T09:20:00Z",
      "status": "DRIVING",
      "location": "Chicago, IL",
      "note": "",
      "duration_h": 3.33,
      "miles": 184.0
    },
    ...
  ],
  "days": [
    {
      "date": "2026-05-05",
      "segments": [...],
      "totals_h": { "OFF": 0.5, "SLEEPER": 0, "DRIVING": 11.0, "ON_DUTY": 2.0 },
      "miles": 605.0
    },
    ...
  ]
}
```

`segments[].status` is one of `OFF | SLEEPER | DRIVING | ON_DUTY` (FMCSA's four duty rows).
`days[].totals_h` sums the durations within that calendar day per status.
`days[].miles` is total driving miles within that calendar day (pro-rated across midnight).

### `GET /api/health/`

Returns `{"status": "ok"}` — useful for hosting platform health checks.

## Hours-of-Service rules implemented

| Rule | Where in code | Test |
|---|---|---|
| 11-hour driving limit per shift | `hos.py:DRIVING_LIMIT_H` | `HOS11HourLimitTests` |
| 14-hour driving window per shift | `hos.py:WINDOW_LIMIT_H` | `HOS14HourWindowTests` |
| 30-min break after 8 cumulative driving hours | `hos.py:DRIVING_BEFORE_BREAK_H` | `HOS30MinBreakTests` |
| 10 consecutive hours off resets the shift | `hos.py:_take_10h_reset` | `HOS11HourLimitTests.test_after_reset` |
| 70-hour rolling 8-day cycle | `hos.py:CYCLE_LIMIT_H` | `HOSCycleHoursUsedTests` |
| 34-hour restart when cycle exhausted | `hos.py:_drive_leg` | `HOSCycleHoursUsedTests` |
| 1-hour ON_DUTY at pickup and dropoff | `hos.py:plan_trip` | `HOSPickupDropoffTests` |
| Fuel stop every 1,000 miles (15 min ON_DUTY) | `hos.py:FUEL_INTERVAL_MILES` | `HOSFuelStopTests` |
| Per-day midnight split for log rendering | `hos.py:split_by_day` | `HOSDaySplitTests` |

## Deployment

### 1. Push to GitHub

```powershell
cd e:\test_assessment
git init -b main
git add .
git commit -m "Initial commit: full-stack ELD trip planner"
gh repo create eld-trip-planner --public --source=. --push
# or, if you don't have gh: create the repo on github.com manually, then:
# git remote add origin https://github.com/<you>/eld-trip-planner.git
# git push -u origin main
```

### 2. Deploy backend to Render (free tier)

1. Sign in to https://render.com/ with your GitHub account.
2. Click **New → Blueprint**, point it at your repo. Render auto-detects `backend/render.yaml`.
3. The blueprint will create a web service. After it spins up, set two env vars in the
   service's Environment tab:
   - `CORS_ALLOWED_ORIGINS` → your Vercel URL (you'll have this in step 3, e.g. `https://eld-trip-planner.vercel.app`)
   - `ORS_API_KEY` → your free key from https://openrouteservice.org/dev/#/signup
4. Note your service URL (e.g. `https://eld-backend.onrender.com`) for the next step.

> **Heads-up:** Render's free tier sleeps after 15 min of inactivity; first request after a
> sleep takes ~40 seconds while it spins back up. Mention this in the Loom or hit the URL
> once before you start recording.

### 3. Deploy frontend to Vercel

```powershell
cd frontend
npm install -g vercel
vercel --prod
```

When prompted, accept defaults (Vercel reads `vercel.json` and detects the Vite build).
After deploy, in the Vercel dashboard set the env var:
- `VITE_API_URL` → your Render URL from step 2 (e.g. `https://eld-backend.onrender.com`)

Then redeploy: `vercel --prod` again, or just push another commit and Vercel auto-deploys.

### 4. Loop back

Update `CORS_ALLOWED_ORIGINS` on Render with the now-known Vercel URL. The backend will
restart automatically.

## What this app intentionally does NOT do

- No user accounts / auth (out of scope; spec says no users).
- No persistence of multi-trip cycle state across requests (each request is stateless;
  `cycle_hours_used` is the input).
- No exotic exceptions (16-hour, adverse-conditions, oilfield, etc.) — spec assumes
  property carrier on 70/8 with no adverse driving conditions.
- No interpolated rest/fuel marker placement on the map polyline. Stops appear in the
  side timeline; map shows the three primary points.
