#!/usr/bin/env python3
"""Most downloaded Nexus mods over the last N days (all mods, any upload date).

Nexus publishes cumulative download totals for every mod once a day:
  https://staticstats.nexusmods.com/live_download_counts/mods/<game_id>.csv
  columns: mod_id, total_downloads, unique_downloads, views

This script saves one snapshot per day and diffs today's against the one from
N days ago. Run it daily (cron/launchd). First full 7-day result after 7 days.

Usage:
  python3 nexus_weekly.py                 # snapshot + report (7 days, top 50)
  python3 nexus_weekly.py --days 1 --top 100
"""
import argparse
import csv
import datetime as dt
import io
import json
import sys
import urllib.request
from pathlib import Path

GAME_ID = 3333            # Cyberpunk 2077
GAME_DOMAIN = "cyberpunk2077"
DATA_DIR = Path(__file__).resolve().parent / "snapshots"
UA = {"User-Agent": "nexus-weekly-stats/1.0"}


def fetch(url, data=None):
    req = urllib.request.Request(url, data=data, headers={**UA, "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode()


def take_snapshot(today):
    path = DATA_DIR / f"{today}.csv"
    if not path.exists():
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        raw = fetch(f"https://staticstats.nexusmods.com/live_download_counts/mods/{GAME_ID}.csv")
        lines = ["mod_id,total_downloads,unique_downloads,views,url"]
        lines += [f"{l},https://www.nexusmods.com/{GAME_DOMAIN}/mods/{l.split(',')[0]}"
                  for l in raw.splitlines() if l.strip()]
        path.write_text("\n".join(lines) + "\n")
    return path


def load(path):
    out = {}
    for row in csv.reader(io.StringIO(path.read_text())):
        if len(row) >= 2 and row[0].isdigit():
            out[int(row[0])] = int(row[1])
    return out


def names(mod_ids):
    result = {}
    for i in range(0, len(mod_ids), 50):
        ids = [{"gameDomain": GAME_DOMAIN, "modId": m} for m in mod_ids[i:i + 50]]
        q = {"query": "query($ids:[CompositeDomainWithIdInput!]!){legacyModsByDomain(ids:$ids){nodes{modId name createdAt}}}",
             "variables": {"ids": ids}}
        try:
            nodes = json.loads(fetch("https://api.nexusmods.com/v2/graphql", json.dumps(q).encode()))["data"]["legacyModsByDomain"]["nodes"]
            result.update({n["modId"]: (n["name"], n["createdAt"][:10]) for n in nodes})
        except Exception as e:  # names are cosmetic; keep going
            print(f"name lookup failed: {e}", file=sys.stderr)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--top", type=int, default=50)
    a = ap.parse_args()

    today = dt.date.today()
    cur_path = take_snapshot(today)
    target = today - dt.timedelta(days=a.days)
    older = sorted(p for p in DATA_DIR.glob("*.csv") if dt.date.fromisoformat(p.stem) <= target)
    if not older:
        have = sorted(p.stem for p in DATA_DIR.glob("*.csv"))
        print(f"Snapshot saved: {cur_path}\nNeed a snapshot from {target} or earlier. Have: {', '.join(have)}")
        return
    base_path = older[-1]
    span = (today - dt.date.fromisoformat(base_path.stem)).days

    cur, base = load(cur_path), load(base_path)
    deltas = sorted(((cur[m] - base.get(m, 0), m) for m in cur), reverse=True)[:a.top]
    info = names([m for _, m in deltas])

    print(f"Top {a.top} Cyberpunk 2077 mods by downloads, {base_path.stem} -> {today} ({span} days)\n")
    print(f"{'#':>3}  {'Downloads':>10}  {'Uploaded':10}  Mod")
    for i, (d, m) in enumerate(deltas, 1):
        name, created = info.get(m, (f"mod {m}", "?"))
        print(f"{i:>3}  {d:>10,}  {created:10}  {name}  https://www.nexusmods.com/{GAME_DOMAIN}/mods/{m}")


if __name__ == "__main__":
    main()
