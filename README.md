# Guelph Transit Open Data Dashboard — Build Kit

Goal: a polished, published Power BI dashboard built on Guelph Transit's own open
data, linked in your City of Guelph application. Target build time: one focused
weekend day. Everything below is sequenced — just work top to bottom.

---

## Step 1 — Get the data (~15 min)

1. Go to the City's open data page for transit:
   **https://explore.guelph.ca/pages/transit-gtfs-data**
   Download the **GTFS schedule feed** (a zip, historically at
   `guelph.ca/uploads/google/google_transit.zip` — use whatever link the page
   shows today). Note the **GTFS-Realtime Vehicle Positions** URL on the same
   page for Step 3.
2. Skim the City's open data Terms of Use on that page (standard open-licence;
   attribution is polite — the dashboard's footer text in Step 5 handles it).

## Step 2 — Prepare the schedule data (~10 min)

```
pip install pandas requests
python gtfs_prep.py google_transit.zip
```

This writes Power BI-ready CSVs to `powerbi_data/`:

| File | What it is | Role in model |
|---|---|---|
| dim_routes.csv | one row per route | dimension |
| dim_stops.csv | one row per stop, lat/lon + wheelchair flag | dimension |
| dim_calendar.csv | service patterns (Weekday/Sat/Sun) | dimension |
| fact_departures.csv | departures per stop × route × hour × day-type | **main fact** |
| fact_headways.csv | scheduled headway per route/direction/time band | fact |
| route_summary.csv | trips/day + service span per route | fact |
| vehicle_positions.csv | live AVL-type snapshots (from Step 3) | fact |

## Step 3 — Collect real-time vehicle positions (runs in background)

```
pip install gtfs-realtime-bindings requests
python rt_collector.py <VEHICLE_POSITIONS_URL> 180
```

Start it early in the day and let it run ~3 hours (ideally covering a peak
period, e.g. 15:00–18:00 on a weekday). It appends a snapshot of every active
bus every 30 seconds. You only need one good session.

## Step 4 — Power BI model (~30 min)

Import all CSVs from `powerbi_data/` (Get Data → Text/CSV). Then in Model view:

- `dim_routes[route_id]` 1→* `fact_departures[route_id]`, `fact_headways[route_id]`,
  `route_summary[route_id]`, `vehicle_positions[route_id]`
- `dim_stops[stop_id]` 1→* `fact_departures[stop_id]`
- Set `stop_lat`/`stop_lon` Data category → Latitude/Longitude.
- Create a small `dim_time_band` table (Enter Data) with the five band names in
  service order and Sort By a sort-key column, so visuals don't sort alphabetically.

Starter DAX measures:

```dax
Total Departures = SUM ( fact_departures[departures] )

Avg Scheduled Headway (min) =
AVERAGE ( fact_headways[avg_headway_min] )

Stops Served = DISTINCTCOUNT ( fact_departures[stop_id] )

Accessible Stops % =
DIVIDE (
    CALCULATE ( COUNTROWS ( dim_stops ), dim_stops[wheelchair_boarding] = "1" ),
    COUNTROWS ( dim_stops )
)

Active Vehicles (latest snapshot) =
VAR latest = MAX ( vehicle_positions[snapshot_utc] )
RETURN CALCULATE (
    DISTINCTCOUNT ( vehicle_positions[vehicle_id] ),
    vehicle_positions[snapshot_utc] = latest
)

Peak vs Midday Headway Δ =
VAR peak = CALCULATE ( [Avg Scheduled Headway (min)],
    fact_headways[time_band] = "AM Peak (6-9)" )
VAR mid  = CALCULATE ( [Avg Scheduled Headway (min)],
    fact_headways[time_band] = "Midday (9-15)" )
RETURN mid - peak
```

## Step 5 — Three pages (~2–3 hrs, this is the polish)

**Page 1 — Network Overview.** Map of all stops (bubble size = Total
Departures, colour = wheelchair accessibility), KPI cards (routes, stops,
weekday trips, Accessible Stops %), bar chart of trips/day by route, route
slicer. This is the page that screams "I understand your network."

**Page 2 — Service Frequency & Headways.** Matrix of routes × time bands with
Avg Scheduled Headway (conditional formatting: green ≤15 min, amber 16–30,
red >30). Column chart of departures by hour of day (day-type slicer:
Weekday/Saturday/Sunday). Callout: busiest hour, busiest stop.

**Page 3 — Live Network (AVL).** Map of vehicle positions from your collection
session with a snapshot-time slicer (drag it to "replay" the network), Active
Vehicles card, and vehicles-by-route bar. Label the page "Vehicle positions
sampled from the City's GTFS-Realtime feed, <date>".

Footer on every page:
*"Built by Unimke Adie using City of Guelph open data (GTFS schedule +
GTFS-Realtime feeds). Data © City of Guelph."*

Design: keep it municipal-clean — white background, one accent colour
(Guelph's blue #00549E works), no gradient chart junk, consistent fonts.

## Step 6 — Publish and link (~20 min)

1. Publish to your Power BI Service workspace (personal is fine).
2. File → Embed report → **Publish to web (public)** → copy the public link.
   (This is open municipal data — public is appropriate. Don't use "publish to
   web" for anything private, obviously.)
3. Optional but worthwhile: a 3–4 sentence LinkedIn post with a screenshot and
   the link, tagged #PowerBI #OpenData — recruiters do look.
4. Paste the link over **[DASHBOARD LINK]** in both the resume PROJECT line and
   cover-letter paragraph 3. Re-export both to PDF. Only then submit.

## Sanity checklist before you link it

- [ ] Numbers pass the smell test (roughly 30-ish routes, ~600 stops, service
      span ~05:00–00:30 — cross-check two routes against guelphtransit.ca)
- [ ] Map centred on Guelph, no stray points at (0,0)
- [ ] Every page readable at laptop width without scrolling
- [ ] Footer attribution present
- [ ] Link opens in an incognito window (i.e. genuinely public)

## Talking points this project buys you (interview)

- "Experience writing scripts to automate data retrieval" → gtfs_prep.py /
  rt_collector.py, literally against the City's own endpoints.
- AVL/APC/GIS gap → "I've already worked with your AVL-type feed and mapped
  your stop network; the production systems are the same data shapes with
  richer fields."
- Requirements → you scoped the dashboard from the job posting's own duty
  list, which is itself a nice story about translating requirements into
  reporting.
