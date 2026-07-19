# Power BI Build Plan — insight-driven (follow this on the desktop)

Supersedes the page descriptions in README Step 5. The difference: every visual
answers a planner's question, and **each page carries a written insight**. All
numbers below were computed from the actual CSVs and are safe to quote.

## The findings the dashboard is built around

- **Accessibility data is unpublished**: wheelchair_boarding is blank for 492/610
  stops, "0" (= "no info" in GTFS) for 116, and only 2 stops are marked
  accessible. → Don't chart it; flag it (see Page 1 callout).
- **Guelph is a pulse network with one frequent spine**: 89% of weekday
  route/time-band headways sit at 16–30 min; the 99 Mainline runs ~10 min;
  busiest stop = Macdonell at Wilson (Guelph Central Station, 351 weekday deps).
- **PM peak is the real peak**: busiest hours 15:00 and 17:00.
- **Sunday service = 46% of weekday** (Saturday = 81%), but 21 of 22 routes
  still run — coverage is retained, frequency is cut.
- **Weekday span**: 05:37 (15 College) → 1:09 AM (99 Mainline, "25:09" in GTFS).

---

## Phase 0 — Save as PBIP so Claude can read/write the model (do this FIRST)

Save the project in **Power BI Project (.pbip) format**, not .pbix. PBIP stores
the semantic model as **TMDL text files** that Claude Code on this desktop can
read and edit directly — measures, relationships, sort-by columns, data
categories — instead of everything being hand-clicked.

1. In Power BI Desktop: **File → Options and settings → Options → Preview
   features** → enable **"Power BI Project (.pbip) save option"** (and, if
   listed, **"Store semantic model using TMDL format"** — on current versions
   TMDL is already the default). Restart Power BI Desktop if prompted.
2. **File → Save As → browse into this kit folder → type: Power BI Project
   files (*.pbip)** → name it `guelph_transit_dashboard`.
3. This creates, next to this file:
   ```
   guelph_transit_dashboard.pbip
   guelph_transit_dashboard.SemanticModel/
       definition/
           model.tmdl            model-level settings
           relationships.tmdl    all relationships, as text
           tables/*.tmdl         one file per table: columns, types, DAX measures
   guelph_transit_dashboard.Report/   report layout (visuals)
   ```
4. **Save the .pbip after each phase below** so the TMDL on disk stays current.

### Instructions for Claude on the desktop

- The semantic model lives in `guelph_transit_dashboard.SemanticModel/definition/`
  — read the `.tmdl` files there to inspect or verify the model; edit them to add
  measures, relationships, sort-by columns, and data categories. TMDL is
  whitespace-sensitive (tab-indented); match the existing files' style exactly.
- **If the Power BI / Fabric skills are installed** (Microsoft's Claude skills
  for Power BI development, from the `microsoft/fabric-toolbox` repo — check the
  available-skills list for names like `powerbi-modeling` / TMDL-related skills),
  **invoke them before editing TMDL** — they carry the authoring rules and
  validation workflow. If no such skill is listed, edit TMDL directly per the
  layout above.
- After any TMDL edit: have the user close and reopen the .pbip (or use the
  "definitions changed on disk" refresh prompt) in Power BI Desktop to load and
  validate changes. If Power BI reports a TMDL parse error, fix before continuing.
- Report-layout JSON under `*.Report/` is editable but fragile — prefer letting
  the user place visuals by hand; Claude owns the semantic model.

## Phase A — Import (~10 min) — no Power Query transforms needed

Get Data → Text/CSV for 6 files (skip fact_stop_times_sample.csv):
dim_routes, dim_stops, dim_calendar, fact_departures, fact_headways, route_summary.
**Load as-is** — the join keys were verified clean (no leading zeros anywhere),
so auto-detected types can't break any relationship.

Two post-load touch-ups (Claude can do both in TMDL after Phase 0):
- Set `*_id` columns to Text (or at least Summarization → Don't summarize) so
  visuals never try to SUM an ID.
- `dim_routes[route_text_color]` holds hex codes like "000000" — only matters if
  route colours are ever used; set to Text then.

If a CSV won't load: iCloud placeholder — right-click folder → "Always keep on
this device."

## Phase B — Model (~15 min)

> With the .pbip saved (Phase 0), Claude can implement this whole phase and
> Phase C by editing `relationships.tmdl` and `tables/*.tmdl` — then you just
> reopen the project to validate. Hand-clicking in Model view works too.

Star schema, single-direction, 1→many:
- dim_routes[route_id] → fact_departures, fact_headways, route_summary
- dim_stops[stop_id] → fact_departures
- dim_calendar: no relationship needed (day_type is already on the facts) — hide it
- Enter Data → `dim_time_band`: (AM Peak (6-9),1) (Midday (9-15),2)
  (PM Peak (15-18),3) (Evening (18-23),4) (Overnight,5); Sort time_band By
  sort_key; relate to both facts' time_band
- stop_lat/stop_lon → Data Category Latitude/Longitude
- Enter Data → `_Measures` (one dummy column, hide it) to hold all DAX

## Phase C — DAX (~20 min)

From README Step 4: Total Departures, Avg Scheduled Headway (min), Stops Served,
Peak vs Midday Headway Δ. **Skip Accessible Stops %** (data unusable) and skip
Active Vehicles until Monday. Add:

```dax
% Meeting 15-min Standard =
DIVIDE (
    CALCULATE ( COUNTROWS ( fact_headways ), fact_headways[avg_headway_min] <= 15 ),
    COUNTROWS ( fact_headways )
)

Weekend Service Retention =
VAR wd = CALCULATE ( [Total Departures], fact_departures[day_type] = "Weekday",
                     REMOVEFILTERS ( fact_departures[day_type] ) )
RETURN DIVIDE ( [Total Departures], wd )
```

## Phase D — Page 1 · Network Overview ("I understand your network's shape")

- **Map**: all stops, bubble size = Total Departures. The Gordon corridor and
  downtown hub pop on their own — that's the point. No accessibility colouring.
- **KPI cards**: 26 routes · 610 stops · weekday departures · "Span 05:37 – 1:09 AM"
- **Bar**: trips_per_day by route_label (Weekday filter), sorted desc — 99
  Mainline visibly dominant
- **Insight callout** (text box, accent-coloured border):
  "Guelph runs a hub-and-spoke pulse network centred on Guelph Central Station
  (Macdonell at Wilson — busiest stop, 351 weekday departures), with the 99
  Mainline as its frequent spine."
- **Data-quality note** (small, near footer):
  "The feed's wheelchair_boarding field is unpopulated for 99.7% of stops —
  accessibility reporting would require enriching the GTFS feed."
- Footer: "Built by Unimke Adie using City of Guelph open data (GTFS schedule +
  GTFS-Realtime feeds). Data © City of Guelph."
- Style: white bg, Guelph blue #00549E, one font family.

## Phase E — Page 2 · Frequency & Headways ("I can evaluate service against standards")

- **Matrix**: rows route_label, columns time_band (dim_time_band sort), values
  Avg Scheduled Headway. Conditional format: green ≤15, amber 16–30, red >30.
- **KPI**: % Meeting 15-min Standard (honest single-digit number — the measure
  itself is the signal)
- **Column chart**: Total Departures by hour (5–27). Subtitle: "hours 24+ =
  after-midnight trips on the prior service day."
- **Slicer**: day_type (4 values — Holiday/Special is real holiday service)
- **Insight callout**:
  "Outside the 99 Mainline and the 20 Northwest Industrial shuttle (~10-minute
  headways), Guelph is a 30-minute network in every time band; Sunday service
  runs at 46% of weekday levels while retaining 21 of 22 routes."
- Same footer.

## Phase F — Page 3 · Live Network (Monday, after collection)

- Vehicle map + snapshot_utc slicer (replay), Active Vehicles card (DAX in
  README), vehicles-by-route bar.
- **Value-add callout**: observed active buses vs scheduled trips in the 3–6 PM
  window — label it "first step toward pull-out/on-time analysis."
- Page label: "Vehicle positions sampled from the City's GTFS-Realtime feed,
  <date>."

## Phase G — Sanity before publishing

- Map centred on Guelph, no (0,0) points
- Matrix mostly amber (median ≈ 30 min) with 99 Mainline green — matches the data
- Cross-check 2 routes' spans vs guelphtransit.ca
- Pages readable at laptop width; footers on all pages
- Publish-to-web link opens in incognito

## Why these choices (cover letter / interview)

- Data-quality callout → found and flagged a gap in the City's own published data
- 15-min-standard measure → speaks service-standards language
- Pulse-network insight → the network was understood, not just plotted
- Page 3 scheduled-vs-observed → bridges directly to AVL/APC duties
