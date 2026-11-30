#!/usr/bin/env python3
"""
biscuit_json_to_csv.py - turn Biscuit JSON exports ("format": "biscuit-observations") into biscuit_adsb.csv,
the same file biscuit_adsb_export.py / .sh makes from a Biscuit backup. Then biscuit_to_wardrift.py
does the rest (one aircraft per UTC day, split by area, gzip, optional upload).

Usage:
    python3 biscuit_json_to_csv.py                       # every .json in ~/explored/inbox_json
    python3 biscuit_json_to_csv.py a.json b.json         # chosen files
    python3 biscuit_json_to_csv.py --in-dir DIR --out FILE.csv

Default output: ~/explored/biscuit_adsb.csv (a Desktop would not exist on a headless Pi).
Only the "adsb" array is read. Wi-Fi, Bluetooth and mesh data in the file are ignored.
Nothing is filtered: every sighting with a position is written, like the backup export.
Rows repeated across files (a combined drive that includes an earlier one) are written once.
Input files are never changed. Python 3 standard library only.
"""
import argparse, csv, glob, json, os, sys

COLS = ["session_id", "sequence", "icao", "timestamp", "lat", "lon", "alt_ft", "rssi_dbm",
        "callsign", "speed_kt", "bearing_deg", "seen_age_ms", "pos_age_ms", "node_mac"]
HOME = os.path.expanduser("~")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--in-dir", default=os.path.join(HOME, "explored", "inbox_json"))
    ap.add_argument("--out", default=os.path.join(HOME, "explored", "biscuit_adsb.csv"))
    a = ap.parse_args()
    files = a.files or sorted(glob.glob(os.path.join(a.in_dir, "*.json")))
    if not files:
        sys.exit("no JSON files found in %s" % a.in_dir)

    rows, seen = [], set()
    nfiles = skipped = 0
    for p in files:
        try:
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
        except Exception as e:
            print("%s: cannot read (%s), skipped" % (os.path.basename(p), e))
            continue
        recs = d.get("adsb") or []
        sid = (d.get("drive") or {}).get("id") or os.path.basename(p)
        nfiles += 1
        for i, r in enumerate(recs):
            icao = str(r.get("icao") or "").strip().lower()
            if not icao or r.get("latitude") is None or r.get("longitude") is None or r.get("timestamp") is None:
                skipped += 1
                continue
            key = (icao, r["timestamp"], r["latitude"], r["longitude"])
            if key in seen:
                continue
            seen.add(key)
            rows.append([sid, i, icao, r["timestamp"], r["latitude"], r["longitude"],
                         r.get("altitudeFeet"), r.get("rssiDBm"), r.get("callsign"),
                         r.get("speedKnots"), r.get("bearingDegrees"),
                         r.get("seenAgeMilliseconds"), r.get("positionAgeMilliseconds"), r.get("nodeMAC")])
    rows.sort(key=lambda r: (r[3], r[2]))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        w.writerows(["" if v is None else v for v in r] for r in rows)
    print("files read: %d   sightings written: %d   skipped (no position/time): %d" % (nfiles, len(rows), skipped))
    print("aircraft: %d   wrote %s" % (len({r[2] for r in rows}), a.out))


if __name__ == "__main__":
    main()
