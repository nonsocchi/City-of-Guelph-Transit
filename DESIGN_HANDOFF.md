# Design Handoff — Guelph Transit Dashboard Mockups (3 pages)

**For:** a design session mocking up three Power BI report pages.
**Deliverable:** one mockup per page, faithful enough that the pages can be
rebuilt visual-by-visual in Power BI Desktop.
**Context:** this is a job-application work sample for a City of Guelph data
role. It must read as *municipal analysis*, not a flashy demo. Every number in
this document is real (computed from Guelph Transit's actual GTFS feed) — use
these exact values in the mockups so they look authentic.

---

## Global design system (all pages)

- **Canvas:** 16:9, 1280×720 (Power BI default). Everything must fit without
  scrolling at laptop width.
- **Background:** white. No gradients, no shadows, no chart junk.
- **Accent / brand:** Guelph blue `#00549E` — page title bar, KPI numbers,
  primary bars/columns, insight-callout border.
- **Semantic colours (headway matrix only):** green `#2E7D32` (frequent, ≤15
  min), amber `#F9A825` (moderate, 16–30), red `#C62828` (infrequent, >30).
  Use as cell fills at ~15% tint with full-strength text, so it prints legibly.
- **Typography:** one family (Segoe UI — it's Power BI's native font).
  Page title ~20pt semibold; section/visual titles ~11pt semibold;
  body/axis ~9pt; KPI numbers ~28pt semibold blue; footer 8pt grey.
- **Every page carries, bottom edge:**
  footer — *"Built by Unimke Adie using City of Guelph open data (GTFS schedule
  + GTFS-Realtime feeds). Data © City of Guelph."*
- **Insight callout pattern (the signature element, one per page):** a text box,
  white fill, 2px left border in Guelph blue, italic serif or medium-weight
  text, ~11pt. It states a finding, not a description.
- **Layout grid:** title band across the top (~60px), content zone below,
  footer strip (~24px). Consistent 12–16px gutters between visuals.

---

## Page 1 — Network Overview

**Story:** "I understand how your network is shaped."
**Title:** `Guelph Transit — Network Overview`

Layout (left→right, top→bottom):

1. **KPI card row** (4 cards across the top under the title):
   - `26` Routes
   - `610` Stops
   - `38,648` Weekday departures
   - `05:37 – 1:09 AM` Weekday service span
2. **Map (dominant visual, ~55% of canvas, left):** dot/bubble map of all 610
   stops over a light grey Guelph basemap. Bubble size = weekday departures.
   Visual shape to convey: a dense downtown cluster (Guelph Central Station),
   a strong north–south corridor (Gordon St), thinner coverage at the edges.
   Single colour (Guelph blue, ~70% opacity). No legend needed.
3. **Bar chart (right column, top):** "Weekday trips by route" — horizontal
   bars, sorted desc. Real values:
   `99 Mainline 224 · 11 Silvercreek 112 · 20 Northwest Industrial 102 ·
   10 Paisley 102 · 13 Eastview 99 · 12 Delhi 98 · 3 Westmount 98 ·
   5 Goodwin 98 · 8 Stone Road Mall 98 · 6 Ironwood 91` (top 10 is enough).
   The 99's bar should visibly dwarf the rest — that asymmetry is the message.
4. **Insight callout (right column, below bar):**
   *"Guelph runs a hub-and-spoke pulse network centred on Guelph Central
   Station (Macdonell at Wilson — busiest stop, 351 weekday departures), with
   the 99 Mainline as its frequent spine."*
5. **Data-quality note (small, above footer, grey italic 8.5pt):**
   *"Note: the feed's wheelchair_boarding field is unpopulated for 99.7% of
   stops — accessibility reporting would require enriching the GTFS feed."*

---

## Page 2 — Service Frequency & Headways

**Story:** "I can evaluate your service against standards."
**Title:** `Service Frequency & Scheduled Headways`

Layout:

1. **Controls row (top):** day-type slicer as 4 pill buttons:
   `Weekday (selected) · Saturday · Sunday · Holiday/Special`.
   Beside it, one KPI card: `7%` — "route/time-band cells meeting a 15-min
   frequent-service standard (weekday)".
2. **Headway matrix (dominant, ~60% of canvas, left):** rows = routes,
   columns = 5 time bands in service order, values = avg scheduled headway
   (minutes), cell fill per semantic colours. Use these real rows (subset is
   fine for the mockup — keep 99 and 20 so green rows exist):

   | Route | AM Peak (6-9) | Midday (9-15) | PM Peak (15-18) | Evening (18-23) | Overnight |
   |---|---|---|---|---|---|
   | 1 Edinburgh College | 30 | 30 | 30 | 30 | 30 |
   | 10 Paisley | 21 | 20 | 18 | 28 | 30 |
   | 11 Silvercreek | 30 | 19 | 16 | 19 | 30 |
   | 12 Delhi | 24 | 20 | 20 | 28 | 30 |
   | 15 College | 30 | 30 | 30 | 30 | 30 |
   | 20 Northwest Industrial | 11 | 14 | 8 | 10 | 15 |
   | 99 Mainline | 10 | 10 | 10 | 11 | 15 |
   | 98 Speedvale | 25 | 25 | 25 | — | — |

   Overall impression: a sea of amber with two green rows (99, 20) and blank
   cells where service doesn't run. That's the true picture.
3. **Column chart (right, top):** "Departures by hour — Weekday". X axis hours
   5→25, Y = departures. Real series:
   `5:512, 6:1976, 7:2019, 8:2142, 9:2136, 10:2066, 11:2087, 12:2122,
   13:2117, 14:2231, 15:2260, 16:2211, 17:2252, 18:2094, 19:1980, 20:2002,
   21:1868, 22:1688, 23:1648, 24:1227, 25:10`.
   Shape: sharp 6 AM ramp-up, high plateau all day, twin PM-peak crest at
   15:00/17:00, evening taper, small after-midnight tail. Highlight bars 15 and
   17 in full-strength blue; rest at 60%. Subtitle: *"hours 24+ are
   after-midnight trips on the prior service day."*
4. **Insight callout (right, below chart):**
   *"Outside the 99 Mainline and the 20 Northwest Industrial shuttle (~10-min
   headways), Guelph is a 30-minute network in every time band; Sunday service
   runs at 46% of weekday levels while retaining 21 of 22 routes."*

---

## Page 3 — Live Network (AVL replay)

**Story:** "I've already worked with your AVL data shape."
**Title:** `Live Network — GTFS-Realtime Vehicle Positions`
**Subtitle under title:** `Vehicle positions sampled from the City's
GTFS-Realtime feed, Monday <date>, 3:00–6:00 PM`

Layout:

1. **Map (dominant, ~65%, left):** same Guelph basemap as Page 1, showing ~30
   bus icons/dots positioned along visible route paths (cluster a few near the
   downtown hub, string others along corridors). Colour dots by route —
   just 4–5 distinguishable hues from a categorical ramp anchored on Guelph
   blue; mock ~30 vehicles.
2. **Time slider (under the map, full width of map):** a horizontal slicer
   labelled `Snapshot: 4:32 PM` with a draggable handle — this is the "replay"
   control. Make it look interactive.
3. **Right column, top — KPI cards (stacked):**
   - `31` Active vehicles (this snapshot)
   - `~360` Snapshots collected (3 hrs @ 30 s)
4. **Bar chart (right, middle):** "Vehicles by route (snapshot)" — small
   horizontal bar, 99 Mainline on top with 4–5 vehicles, others 1–2.
5. **Insight callout (right, bottom):**
   *"Observed fleet deployment vs. the schedule: a first step toward pull-out
   and on-time-performance analysis from the City's own AVL stream."*

---

## What to avoid (all pages)

- No pie/donut charts, no 3-D, no gradient fills, no decorative icons.
- No more than one accent colour outside the semantic matrix colours.
- Don't invent numbers — everything quotable is in this document.
- Density over decoration: this must look like it belongs in a city hall
  briefing, not a marketing deck.
