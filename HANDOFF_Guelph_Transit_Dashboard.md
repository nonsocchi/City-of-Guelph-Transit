# Handoff — Guelph Transit Dashboard Build (for Claude Desktop on Windows)

Paste this whole file into a new chat with Claude Desktop on the Windows side. It
contains everything needed to continue without re-explaining.

---

## Who I am / what this is for

I'm Unimke Adie, a Power BI / BI developer relocating to Guelph, Ontario. I'm
applying for a **Data Analyst (Transit) role at the City of Guelph** (Job ID
2026-4255, closes Aug 4, 2026). To stand out, I'm building a Power BI dashboard on
Guelph Transit's **own open GTFS data** and linking it in my resume and cover
letter. My materials already reference this dashboard with a `[DASHBOARD LINK]`
placeholder that I'll replace once it's published.

This must be **polished** — it doubles as a work sample the hiring team will judge
on presentation discipline. Three clean pages, not six busy ones.

## My environment

- Mac running **Parallels Desktop**; I'm working on the **Windows** side.
- **Power BI Desktop is available on Windows** — use it (better than the browser
  for modeling/DAX).
- The build kit (`gtfs_kit` folder) is now on the **Windows local drive** (`C:\`),
  NOT a Mac-shared path — Claude Code rejects Parallels UNC paths (`\\Mac\...`), so
  keep the `.pbix`, the scripts, and all CSVs together under `C:\`.
- Keep everything (scripts, `powerbi_data`, `.pbix`) on one local `C:\` folder.

## The kit contents (already on my Windows drive)

- `gtfs_prep.py` — turns the GTFS schedule zip into Power BI-ready CSVs.
- `rt_collector.py` — polls Guelph's GTFS-Realtime vehicle-positions feed (AVL-type
  data) every 30s into `vehicle_positions.csv`.
- `README.md` — full build guide (model, DAX, page layouts, publish steps).

## Where I am right now (progress)

**Account setup (done):**
- I have an Azure "Default Directory" tenant (`unimkeadiegmail.onmicrosoft.com`)
  with an active **Azure subscription 1** (I'm Owner + Global Admin).
- Decision reached: I do NOT need to create a second Entra tenant — the paid-license
  wall on the "Create tenant" screen is avoidable. My existing Default Directory is
  a valid org tenant, which is all Power BI + Azure Maps need.

**Still to confirm (ASK ME THIS FIRST):**
- Did **app.powerbi.com** sign-in succeed with my account, and did it offer the free
  Fabric/Power BI trial? If it rejected the raw Gmail, the fallback is: create a user
  `unimke@unimkeadiegmail.onmicrosoft.com` (Global Admin) inside the existing Default
  Directory and sign into Power BI as that `.onmicrosoft.com` user. I need a working
  Power BI login before publishing.

**Build (just starting):**
- I moved `gtfs_kit` to the Windows local drive.
- NEXT ACTION: verify Windows Python, install deps, download the GTFS zip, run
  `gtfs_prep.py`. Details below.

## Immediate next steps to walk me through

1. **Verify Python on Windows:** `python --version` (3.x). If missing, install from
   python.org and tick "Add Python to PATH".
2. **Install deps:** `pip install pandas requests gtfs-realtime-bindings`
3. **Get the schedule feed:** from https://explore.guelph.ca/pages/transit-gtfs-data
   download the GTFS schedule zip (`google_transit.zip`) into the `gtfs_kit` folder.
   Also copy the **Vehicle Positions** real-time URL for Monday.
4. **Run:** `python gtfs_prep.py google_transit.zip` → creates `powerbi_data\` CSVs.
   Sanity check: ~30-ish routes, a few hundred stops = real feed parsed OK. If it
   errors, look at the traceback and the offending `.txt` file's first lines and fix
   the script.
5. **Then Power BI Desktop:** import all CSVs from `powerbi_data\`, build the model
   and DAX per `README.md`, build the 3 pages, publish to the Power BI Service, then
   **Publish to web (public)** and give me the link to paste over `[DASHBOARD LINK]`.

## The data pipeline `gtfs_prep.py` produces (for modeling)

CSVs in `powerbi_data\`:
- `dim_routes.csv` (dimension), `dim_stops.csv` (dimension, has lat/lon +
  wheelchair_boarding), `dim_calendar.csv` (service day-types)
- `fact_departures.csv` — main fact: departures per stop x route x hour x day-type
- `fact_headways.csv` — scheduled headway per route/direction/time band
- `route_summary.csv` — trips/day + service span per route
- `vehicle_positions.csv` — live AVL snapshots (after running `rt_collector.py`)

Model relationships: `dim_routes[route_id]` -> the fact tables; `dim_stops[stop_id]`
-> `fact_departures`. Set stop_lat/stop_lon to Lat/Long data categories. Starter DAX
measures and the 3-page layout are all spelled out in `README.md` — follow it.

## Dashboard scope (keep tight)

- **Page 1 – Network Overview:** stop map (bubble size = departures, colour =
  accessibility), KPI cards, trips-per-route bar, route slicer.
- **Page 2 – Frequency & Headways:** routes x time-band headway matrix (green ≤15 /
  amber 16–30 / red >30 conditional formatting), departures-by-hour chart, day-type
  slicer.
- **Page 3 – Live Network (AVL):** vehicle-position map with snapshot-time slicer to
  "replay" the network, Active Vehicles card. (Needs Monday's `rt_collector.py` run —
  ideally 3–6 PM weekday peak.)
- Footer on every page: "Built by Unimke Adie using City of Guelph open data (GTFS
  schedule + GTFS-Realtime feeds). Data © City of Guelph."
- Municipal-clean styling, one accent colour (Guelph blue #00549E).

## Standing preferences for any resume/cover-letter edits

- Fabric framing rule: certified (DP-700) + solid foundation, actively building
  hands-on depth — NEVER "multi-year Fabric production experience."
- Company name only (e.g., "Shell" not "Shell Nigeria").
- Guelph, Ontario, Canada — city/province only, no street address.
- Drillpet = Gyrodata; my role there was gyro-dept workshop coordinator (equipment
  logistics to/from site, in-transit, overseas servicing, in-house maintenance) —
  frames honestly as asset-management/asset-lifecycle data work.

## Target timeline

- This weekend: run prep script, build model + Pages 1–2 in Power BI Desktop.
- Monday ~3–6 PM: run `rt_collector.py` through the transit peak, build Page 3.
- Tue/Wed: publish, paste the public link over `[DASHBOARD LINK]` in resume + cover
  letter, re-export both to PDF, run the README sanity checklist, submit (well before
  the Aug 4 close).

## First thing to do in the new chat

Ask me whether the app.powerbi.com sign-in worked, then start me at step 1 above
(verify Python). If I hit a script error against the real feed, help me fix
`gtfs_prep.py` directly.
