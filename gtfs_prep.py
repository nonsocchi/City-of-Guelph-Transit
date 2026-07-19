"""
gtfs_prep.py — Turn Guelph Transit's GTFS schedule feed into Power BI-ready CSVs.

WHAT IS GTFS?
    GTFS (General Transit Feed Specification) is the standard format transit
    agencies use to publish their schedules. A feed is just a .zip of .txt files
    (which are really CSVs). The ones this script uses:

        routes.txt      the bus lines        (e.g. "Route 1 - Edinburgh College")
        trips.txt       one scheduled run of a route, in one direction
        stops.txt       every bus stop, with latitude/longitude
        stop_times.txt  the timetable: which trip stops where, and at what time
        calendar.txt    which days of the week each "service" runs

    These tables link together by shared ID columns:
        routes --(route_id)--> trips --(trip_id)--> stop_times --(stop_id)--> stops
        trips --(service_id)--> calendar

WHAT THIS SCRIPT DOES:
    It reshapes those raw tables into a small set of clean CSVs designed for a
    Power BI star schema — "dimension" tables (the descriptive lookups) and
    "fact" tables (the numbers you count and aggregate).

Usage:
    python gtfs_prep.py google_transit.zip
    python gtfs_prep.py https://guelph.ca/uploads/google/google_transit.zip

Outputs (in ./powerbi_data/):
    dim_routes.csv        one row per route
    dim_stops.csv         one row per stop (lat/lon + wheelchair boarding)
    dim_calendar.csv      service_id -> day-of-week pattern
    fact_departures.csv   departures per stop x route x hour x day-type  (main fact table)
    fact_headways.csv     scheduled headway per route/direction/time band at each route's busiest stop
    route_summary.csv     trips per day-type + service span per route
    fact_stop_times_sample.csv  raw stop_times for one service day (optional drill-through)

Requires: pandas  (pip install pandas requests)
"""

import io
import sys
import zipfile
from pathlib import Path

import pandas as pd

# All output CSVs are written into this folder (created automatically below).
OUT = Path("powerbi_data")


def load_zip(src: str) -> zipfile.ZipFile:
    """Open the GTFS feed, whether it's a local file path or a web URL.

    If `src` looks like a URL we download it into memory and open it from there;
    otherwise we just open the local .zip directly.
    """
    if src.lower().startswith(("http://", "https://")):
        import requests  # imported only when needed, so offline runs don't require it
        print(f"Downloading {src} ...")
        r = requests.get(src, timeout=60)
        r.raise_for_status()               # turn any HTTP error (404, 500...) into an exception
        return zipfile.ZipFile(io.BytesIO(r.content))  # wrap the downloaded bytes as a file
    return zipfile.ZipFile(src)


def read(z: zipfile.ZipFile, name: str, **kw) -> pd.DataFrame:
    """Read one .txt file out of the GTFS zip into a pandas DataFrame.

    dtype=str forces every column to be read as text. GTFS IDs like "007" or
    "01" would otherwise be silently converted to numbers (losing leading zeros
    and breaking joins), so we keep everything as strings and convert only the
    specific columns we need to do math on.
    """
    with z.open(name) as f:
        return pd.read_csv(f, dtype=str, **kw)


def hhmmss_to_hour(s: pd.Series) -> pd.Series:
    """Pull just the hour number out of a GTFS "HH:MM:SS" time string.

    GTFS times can legally exceed 24:00:00: a trip departing at "25:30:00" is a
    1:30 AM departure that belongs to the *previous* service day. We keep that
    raw hour (25) rather than wrapping it, so after-midnight service stays
    attached to the right day.

    We split on ':' instead of taking the first two characters so that
    non-zero-padded times like "6:00:00" (allowed by the spec) still parse.
    """
    return s.str.split(":", expand=True)[0].astype(int)


def hhmmss_to_minutes(s: pd.Series) -> pd.Series:
    """Convert an "HH:MM:SS" time string into total minutes after midnight.

    Example: "06:30:00" -> 6*60 + 30 + 0/60 = 390.0 minutes. Having a single
    number per departure lets us sort trips and subtract consecutive ones to
    measure the gap between buses (the headway).
    """
    parts = s.str.split(":", expand=True).astype(int)   # -> 3 columns: [hours, minutes, seconds]
    return parts[0] * 60 + parts[1] + parts[2] / 60.0


def day_type(row) -> str:
    """Classify one calendar.txt row as Weekday / Saturday / Sunday / Holiday-Special.

    Each calendar row has a 0/1 flag per day of the week. We collapse those seven
    flags into a single, human-friendly label that people can filter by in Power BI.
    `row.get(day, "0")` defaults missing columns to "0" so an unusual feed won't crash.
    """
    wk = [row.get(d, "0") == "1" for d in
          ["monday", "tuesday", "wednesday", "thursday", "friday"]]  # list of True/False, Mon–Fri
    sat = row.get("saturday", "0") == "1"
    sun = row.get("sunday", "0") == "1"
    if any(wk) and not (sat or sun):        # runs on weekdays only
        return "Weekday"
    if sat and not sun and not any(wk):     # runs on Saturday only
        return "Saturday"
    if sun and not sat and not any(wk):     # runs on Sunday only
        return "Sunday"
    # All-zero calendar rows (day-flags empty) are holiday/special services whose
    # run-days come from calendar_dates.txt; give them one clear label.
    return "Holiday/Special"


def time_band(hour: int) -> str:
    """Group an hour-of-day (0–27) into a named part of the day.

    These bands are what the frequency/headway analysis is summarized by, so the
    dashboard can compare, say, PM Peak service against Midday service.
    Hours 24–27 (after-midnight trips) fall through to "Overnight".
    """
    if 6 <= hour < 9:
        return "AM Peak (6-9)"
    if 9 <= hour < 15:
        return "Midday (9-15)"
    if 15 <= hour < 18:
        return "PM Peak (15-18)"
    if 18 <= hour < 23:
        return "Evening (18-23)"
    return "Overnight"


def main(src: str) -> None:
    OUT.mkdir(exist_ok=True)               # create ./powerbi_data/ (no error if it already exists)
    z = load_zip(src)
    names = set(z.namelist())              # the set of filenames inside the zip, for existence checks

    # --- Load the raw GTFS tables we need ---
    routes = read(z, "routes.txt")
    trips = read(z, "trips.txt")
    stops = read(z, "stops.txt")
    stop_times = read(z, "stop_times.txt")
    # calendar.txt is optional; if it's absent we substitute an empty frame and handle it below.
    calendar = read(z, "calendar.txt") if "calendar.txt" in names else pd.DataFrame()

    # direction_id is optional in GTFS; default to "0" so downstream facts are safe.
    if "direction_id" not in trips.columns:
        trips["direction_id"] = "0"
    trips["direction_id"] = trips["direction_id"].fillna("0")

    # ---------- dimensions ----------
    # dim_routes: build a friendly display label like "1 - Edinburgh College".
    def route_col(name: str) -> pd.Series:
        # Return the column if present, else an empty string Series aligned to routes.
        if name in routes.columns:
            return routes[name].fillna("")
        return pd.Series("", index=routes.index)

    routes["route_label"] = (
        route_col("route_short_name") + " - " + route_col("route_long_name")
    ).str.strip(" -")                       # trim a stray " - " if one of the names was blank
    routes.to_csv(OUT / "dim_routes.csv", index=False)

    # dim_stops: keep only the stop columns we actually use (and only if they exist).
    keep = [c for c in ["stop_id", "stop_code", "stop_name", "stop_lat",
                        "stop_lon", "wheelchair_boarding"] if c in stops.columns]
    stops[keep].to_csv(OUT / "dim_stops.csv", index=False)

    # dim_calendar: attach the day_type label to each service, and build a small
    # service_id -> day_type lookup we'll join onto the trips below.
    if not calendar.empty:
        calendar["day_type"] = calendar.apply(day_type, axis=1)   # classify each row
        calendar.to_csv(OUT / "dim_calendar.csv", index=False)
        svc_daytype = calendar[["service_id", "day_type"]]
    else:
        # Some feeds use calendar_dates.txt only; fall back to a single bucket.
        svc_daytype = pd.DataFrame(
            {"service_id": trips["service_id"].unique(), "day_type": "All"})

    # Tag every trip with its day_type by joining the lookup on service_id.
    trips = trips.merge(svc_daytype, on="service_id", how="left")
    # Trips whose service_id isn't in calendar.txt are calendar_dates-only
    # (holiday/special) services too — same clear label.
    trips["day_type"] = trips["day_type"].fillna("Holiday/Special")

    # --- Build the working table `st`: every scheduled departure with full context ---
    # Join the timetable (stop_times) to trip info so each row knows its route,
    # direction, service, and day_type. how="inner" drops orphan rows that don't match.
    st = stop_times.merge(
        trips[["trip_id", "route_id", "direction_id", "service_id", "day_type"]],
        on="trip_id", how="inner")
    st = st.dropna(subset=["departure_time"])      # ignore rows with no scheduled departure time
    st["hour"] = hhmmss_to_hour(st["departure_time"])       # 0–27, for grouping and time bands
    st["dep_min"] = hhmmss_to_minutes(st["departure_time"]) # minutes-after-midnight, for headways
    st["time_band"] = st["hour"].map(time_band)             # AM Peak / Midday / ...

    # ---------- fact: departures per stop/route/hour/day-type ----------
    # The main fact table: count how many buses depart in each combination of
    # stop, route, direction, day-type, hour and time-band. .size() = row count
    # per group; dropna=False keeps groups even where a key (e.g. direction) is blank.
    fact = (st.groupby(["stop_id", "route_id", "direction_id", "day_type",
                        "hour", "time_band"], dropna=False)
              .size().reset_index(name="departures"))
    fact.to_csv(OUT / "fact_departures.csv", index=False)

    # ---------- fact: scheduled headways ----------
    # "Headway" = minutes between consecutive buses. It varies stop-to-stop, so we
    # measure it at each route/direction's busiest stop (most departures), which
    # approximates the trunk of the route.
    busiest = (st.groupby(["route_id", "direction_id", "stop_id"])
                 .size().reset_index(name="n")             # departures per stop on each route/dir
                 .sort_values("n", ascending=False)         # most-used stops first
                 .drop_duplicates(["route_id", "direction_id"]))  # keep the single busiest per route/dir
    key = busiest[["route_id", "direction_id", "stop_id"]]
    # Keep only departures at those trunk stops, then order them chronologically
    # within each route/direction/day so consecutive rows are consecutive buses.
    trunk = st.merge(key, on=["route_id", "direction_id", "stop_id"])
    trunk = trunk.sort_values(["route_id", "direction_id", "day_type", "dep_min"])
    # .diff() subtracts each departure's minute from the previous one = the gap.
    trunk["headway_min"] = (trunk.groupby(["route_id", "direction_id", "day_type"])
                            ["dep_min"].diff())
    hw = (trunk.dropna(subset=["headway_min"])     # first bus of each group has no "previous" gap
               .query("0 < headway_min <= 180")     # drop 0s and >3h gaps (service-break artifacts)
               .groupby(["route_id", "direction_id", "day_type", "time_band"])
               ["headway_min"]
               .agg(avg_headway_min="mean", min_headway_min="min",
                    max_headway_min="max", observations="count")   # summary stats per band
               .round(1).reset_index())
    hw.to_csv(OUT / "fact_headways.csv", index=False)

    # ---------- route summary ----------
    # Per route and day-type: how many distinct trips run, and the span of service
    # (first to last departure). nunique counts unique trip_ids so nothing double-counts.
    summary = (trips.groupby(["route_id", "day_type"])
                    .agg(trips_per_day=("trip_id", "nunique"))
                    .reset_index())
    span = (st.groupby(["route_id", "day_type"])["dep_min"]
              .agg(first_departure="min", last_departure="max").reset_index())
    # Convert those minute values back into readable "HH:MM" clock strings.
    for col in ["first_departure", "last_departure"]:
        span[col] = (span[col] // 60).astype(int).astype(str).str.zfill(2) + ":" + \
                    (span[col] % 60).astype(int).astype(str).str.zfill(2)
    summary = summary.merge(span, on=["route_id", "day_type"], how="left")
    summary.to_csv(OUT / "route_summary.csv", index=False)

    # ---------- optional raw sample for drill-through ----------
    # A slice of the raw timetable for the single most common service, capped at
    # 50k rows — handy in Power BI for drilling from a summary down to actual trips.
    first_svc = st["service_id"].mode().iat[0]     # .mode() = most frequent value; .iat[0] takes it
    st[st["service_id"] == first_svc].head(50000).to_csv(
        OUT / "fact_stop_times_sample.csv", index=False)

    # Final console summary so you can sanity-check the run at a glance.
    print(f"Done. {len(routes)} routes, {len(stops)} stops, "
          f"{trips['trip_id'].nunique()} trips -> CSVs in {OUT}/")


# Standard Python entry point: this block runs only when the file is executed
# directly (python gtfs_prep.py ...), not when it's imported as a module.
if __name__ == "__main__":
    if len(sys.argv) != 2:                 # expect exactly one argument: the zip path or URL
        sys.exit("Usage: python gtfs_prep.py <google_transit.zip | URL>")
    main(sys.argv[1])
