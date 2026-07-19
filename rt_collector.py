"""
rt_collector.py — Collect Guelph Transit GTFS-Realtime vehicle positions (AVL-type data).

WHAT IS GTFS-REALTIME?
    The schedule feed (google_transit.zip) says where buses are *supposed* to be.
    GTFS-Realtime says where they *actually* are, right now. It comes in three
    live feeds, each a binary "protocol buffer" (.pb) file the server regenerates
    every few seconds:
        Vehicle Positions  — live GPS location of each active bus  <-- this script
        Trip Updates       — real-time arrival/departure predictions
        Service Alerts     — detours, stop closures, etc.

WHAT THIS SCRIPT DOES:
    A single .pb download is just one instant in time. To "replay" the network on
    a map you need many snapshots over a period. So this script polls the Vehicle
    Positions feed every POLL_SECONDS and appends each bus's position to
    vehicle_positions.csv. Run it for a few hours over a busy period (a weekday PM
    peak is ideal) to build the dataset for the dashboard's "Live Network" page.

    It is built to run unattended: transient feed errors (e.g. a 504 from the
    City's server) are caught and logged, and collection simply continues. A
    running tally and an end-of-run summary let you confirm at a glance that the
    session actually captured data.

Get the current Vehicle Positions URL from:
    https://explore.guelph.ca/pages/transit-gtfs-data

Usage:
    pip install gtfs-realtime-bindings requests
    python rt_collector.py <VEHICLE_POSITIONS_URL> [minutes_to_run]

Example:
    python rt_collector.py https://.../vehiclepositions.pb 180
"""

import csv
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from google.transit import gtfs_realtime_pb2

POLL_SECONDS = 30                                   # how often to sample the feed
OUTFILE = Path("powerbi_data/vehicle_positions.csv")  # snapshots are appended here
FAIL_ALARM = 5                                      # after this many failures in a row, shout loudly

# Column order for the output CSV. One row = one bus at one snapshot moment.
FIELDS = ["snapshot_utc", "vehicle_id", "trip_id", "route_id",
          "latitude", "longitude", "bearing", "speed_mps",
          "current_status", "stop_id", "feed_timestamp_utc"]


def snapshot(url: str, writer: csv.DictWriter, seen_vehicles: set) -> int:
    """Fetch the feed once and write a row per active vehicle. Returns rows written.

    Any HTTP or parse error is raised to the caller (which counts it as a failed
    poll and keeps going). Crucially, we call raise_for_status() *before* writing
    any rows, so a failed fetch never leaves a half-written snapshot in the CSV.
    `seen_vehicles` accumulates unique vehicle IDs across the whole run so the
    caller can report coverage.
    """
    feed = gtfs_realtime_pb2.FeedMessage()
    r = requests.get(url, timeout=30)
    r.raise_for_status()                 # 4xx/5xx -> exception here, before any writerow
    feed.ParseFromString(r.content)      # decode the binary protobuf into feed.entity[]

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")  # our sample time
    n = 0
    for entity in feed.entity:
        # A feed entity can carry different payloads; we only want vehicle positions.
        if not entity.HasField("vehicle"):
            continue
        v = entity.vehicle
        vehicle_id = v.vehicle.id or entity.id
        seen_vehicles.add(vehicle_id)
        writer.writerow({
            "snapshot_utc": now,                     # when WE sampled (drives the replay slider)
            "vehicle_id": vehicle_id,                # which bus
            "trip_id": v.trip.trip_id,               # the scheduled trip it's running
            "route_id": v.trip.route_id,             # joins to dim_routes in Power BI
            "latitude": round(v.position.latitude, 6),
            "longitude": round(v.position.longitude, 6),
            # bearing/speed are optional in the feed; store blank when absent.
            "bearing": round(v.position.bearing, 1) if v.position.bearing else "",
            "speed_mps": round(v.position.speed, 2) if v.position.speed else "",
            # current_status is an enum: 0=INCOMING_AT, 1=STOPPED_AT, 2=IN_TRANSIT_TO.
            "current_status": v.current_status,
            "stop_id": v.stop_id,                    # the stop the status refers to
            # feed_timestamp = when the FEED says this position was measured (vs. our sample time).
            "feed_timestamp_utc": datetime.fromtimestamp(
                v.timestamp, tz=timezone.utc).isoformat(timespec="seconds")
            if v.timestamp else "",
        })
        n += 1
    return n


def main() -> None:
    # --- Parse arguments: the feed URL (required) and how many minutes to run ---
    if len(sys.argv) < 2:
        sys.exit("Usage: python rt_collector.py <vehicle_positions_url> [minutes]")
    url = sys.argv[1]
    minutes = int(sys.argv[2]) if len(sys.argv) > 2 else 120   # default 2 hours
    deadline = time.time() + minutes * 60                       # stop time, in epoch seconds

    OUTFILE.parent.mkdir(exist_ok=True)
    new_file = not OUTFILE.exists()      # write the header only if we're starting a fresh file

    # --- Run-wide counters, so we can report health as we go and at the end ---
    polls_ok = 0            # successful snapshots
    total_rows = 0          # total vehicle-rows written
    seen_vehicles = set()   # distinct buses seen across the whole run
    consec_fail = 0         # consecutive failed polls (resets on any success)
    start = time.time()

    # Open in append mode so re-running the script extends the same dataset.
    with OUTFILE.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()

        while time.time() < deadline:
            stamp = f"{datetime.now():%H:%M:%S}"
            try:
                n = snapshot(url, writer, seen_vehicles)
                f.flush()                            # write to disk each poll, so nothing is lost
                polls_ok += 1
                total_rows += n
                consec_fail = 0                      # a good poll clears the failure streak
                print(f"{stamp}  captured {n} vehicles  |  "
                      f"running: {polls_ok} snapshots, {total_rows} rows, "
                      f"{len(seen_vehicles)} unique vehicles")
            except Exception as e:                   # keep collecting through transient errors
                consec_fail += 1
                print(f"{stamp}  WARN ({consec_fail} in a row): {e}")
                # If the feed stays down, make it impossible to miss while there's
                # still time to react (fires at 5, 10, 15, ... failures in a row).
                if consec_fail >= FAIL_ALARM and consec_fail % FAIL_ALARM == 0:
                    mins_down = consec_fail * POLL_SECONDS / 60
                    print(f"  ⚠️  ALARM: {consec_fail} failed polls in a row "
                          f"(~{mins_down:.0f} min) — check the feed URL / connection!")
            time.sleep(POLL_SECONDS)

    # --- End-of-run summary: one glance tells you whether the session worked ---
    elapsed_min = (time.time() - start) / 60
    print(f"\nFinished. Collected {polls_ok} snapshots, {total_rows} rows, "
          f"{len(seen_vehicles)} unique vehicles over {elapsed_min:.0f} min "
          f"-> {OUTFILE}")
    if polls_ok == 0:
        print("  ⚠️  No data was collected — the feed may have been down the whole "
              "time. Check the URL and try again during a service period.")


if __name__ == "__main__":
    main()
