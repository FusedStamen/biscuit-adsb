# Biscuit ADS-B export

Biscuit's wardrive CSVs are Wi-Fi/BLE only, but it records the aircraft it hears too. These scripts turn those aircraft into upload files for WDGoWars and Wardrift. There are two ways to get the aircraft out of Biscuit, and both end in the same converter.

| Route | Gets you | Needs |
|---|---|---|
| 1. Biscuit backup file | Every drive stored in the app, including old ones | A backup saved to a computer, Python 3 (or sqlite3) |
| 2. Biscuit Custom Endpoint (live) | Each new drive, sent automatically when it ends | A small always-on server you control (a Raspberry Pi works) |

Both write a file called `biscuit_adsb.csv` with the same columns. `biscuit_to_wardrift.py` then builds the upload files (one aircraft per UTC day, split by area, gzipped, optional direct upload).

Files:
- `biscuit_adsb_export.sh` / `biscuit_adsb_export.py`: read a Biscuit backup, write the aircraft CSV (read-only). The `.py` works on Windows, Mac and Linux; the `.sh` needs bash and sqlite3.
- `biscuit_json_to_csv.py`: the same CSV from Biscuit JSON files (route 2).
- `biscuit_to_wardrift.py`: CSV to upload JSON.

## Route 1 - from a Biscuit backup (also gets old drives)


1. Make a backup in the Biscuit app and save it to your Mac (Downloads). It is named like
   Biscuit-Backup-YYYY-MM-DD-HHMM.biscuitbackup  (about 260 MB for a few weeks of drives).

2. Export the aircraft. On a Mac or Linux machine, in a terminal:

       bash ~/Downloads/biscuit_adsb_export.sh ~/Downloads/Biscuit-Backup-YYYY-MM-DD-HHMM.biscuitbackup

   On Windows (or anywhere with Python 3), use the Python version instead:

       python biscuit_adsb_export.py "C:\Users\you\Downloads\Biscuit-Backup-YYYY-MM-DD-HHMM.biscuitbackup"

   Tip: type everything up to the last space, then drag the backup file from Finder onto the Terminal window.
   Output (on your Desktop):
       biscuit_adsb.csv            one row per aircraft observation (ICAO, position, altitude, speed, heading, signal)
       biscuit_adsb_sessions.txt   one line per Biscuit drive: when it ran, aircraft count, weakest/strongest signal
   Only the aircraft table is read. Wi-Fi and Bluetooth data are not exported.

3. Convert to upload files:

       python3 ~/Downloads/biscuit_to_wardrift.py ~/Desktop/biscuit_adsb.csv

   Output: a folder named wardrift_json on your Desktop:
       adsb_YYYY-MM-DD.json            one per UTC day (adsb_..._part1.json, _part2.json ... when you traveled)
       adsb_YYYY-MM-DD.json.gz         the same, gzipped (the exact body Wardrift's API takes)
       history_style/                  the same files in the older uConsole layout (only if the site wants it)
   Nothing is sent anywhere unless you add --upload.

4. Upload the files (see Uploading below).

## Route 2 - live from Biscuit's Custom Endpoint

Biscuit can post each finished drive to a server of your own. If the payload includes JSON (`"format": "biscuit-observations"`), the file has an `adsb` array with the same fields as the backup (ICAO, callsign, position, altitude, speed, heading, signal, timestamp).

1. Run a receiver that stores each uploaded JSON file. `explored_receiver.py` in the companion project [explored-map](https://github.com/FusedStamen/explored-map) does this (standard library only, token header, duplicate check) and saves JSON in `~/explored/inbox_json`. Any endpoint that keeps the file untouched works.
2. In Biscuit, add a Custom Endpoint: your receiver's URL, method POST, multipart body with the file field named `file`, the JSON payload turned on, and whatever auth header your receiver expects (`explored_receiver.py` wants `Authorization: Bearer <token>`). Use "Send test upload" to check it, then turn on Auto-upload.
3. After drives, on the machine that holds the JSON:

       python3 biscuit_json_to_csv.py
       python3 biscuit_to_wardrift.py ~/explored/biscuit_adsb.csv --out-dir ~/explored/wardrift_json

The first command reads every JSON in `~/explored/inbox_json` and writes `~/explored/biscuit_adsb.csv` (change with `--in-dir` and `--out`). Nothing is filtered, and rows repeated across files are written once. Biscuit sometimes re-reports an old position with a large position age; the converter keeps those rows like the backup export does, and the day rule below keeps only the first sighting per aircraft anyway.

## Uploading

(Applies to both routes.)

- WDGoWars: upload the `.json` files (not `history_style`) on the uplink page. Files whose aircraft span too large an area are split automatically (default 600 km; add `--max-span-km 400` if one is still rejected).
- Wardrift: its website accepts the same files. It credits one aircraft per UTC day and only observations under 72 hours old, so upload soon after a trip. Sending several snapshots of the same drive adds no credit, so the converter writes one entry per aircraft per day. Direct upload with your API key saved as plain text in `~/wardrift.key`:

      python3 biscuit_to_wardrift.py ~/explored/biscuit_adsb.csv --out-dir ~/explored/wardrift_json --upload

Nothing is sent unless you add `--upload`.

## Privacy

`biscuit_adsb.csv` holds aircraft positions and times, plus your Biscuit's MAC address. The sessions file holds your drive times. Aircraft positions and times are public data, but together they show roughly where and when you were driving. Keep the backup, the CSV and the JSON files private, and do not post them. The `.gitignore` in this repo blocks them.

## What the files contain, and why
- Every aircraft heard is included, nothing filtered. One entry per aircraft per UTC day (its first sighting).
- Each aircraft carries altitude, ground speed and heading. WDGoWars holds a batch where every aircraft
  reports zero for all three, so do not strip those fields.
- Aircraft the Biscuit heard without a position are not in the backup (every row needs a position).

## If something goes wrong
- "Database not found": check the backup path and file name (use quotes if the name has spaces).
- "sqlite3 not found": it is built into macOS; if missing, install Xcode command line tools.
- python3 asks to install developer tools: accept, or run it from a Mac that already has them.
- WDGoWars "REJECTED ... geographic span": lower --max-span-km and rerun.
- WDGoWars "held": the card's details show the reason; ask the WDGoWars admins if it is not obvious.
- The export script overwrites the previous biscuit_adsb.csv and biscuit_adsb_sessions.txt on the Desktop.
  Rename them first if you want to keep them. The converter clears old files for the same day in wardrift_json.
