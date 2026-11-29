#!/usr/bin/env python3
"""Most downloaded Cyberpunk 2077 Nexus mods over the last N days, all mods, any upload date.

Data sources (public, no API key):
  - All-time totals for every mod:
      https://staticstats.nexusmods.com/live_download_counts/mods/<game_id>.csv
  - Per-mod DAILY download history (what the mod page "Stats" tab uses):
      https://staticstats.nexusmods.com/mod_monthly_stats/<game_id>/<mod_id>.json

A mod's downloads in the window can never exceed its all-time total, so mods are
checked in order of all-time downloads and the scan stops as soon as the next
mod's all-time total is below the current Nth-best window count. The result is
exact without fetching all ~34k mods.

Usage:
  python3 nexus_top.py                  # last 7 full days, top 100
  python3 nexus_top.py --days 30 --top 250
Output: printed table + reports/top_<days>d_<start>_<end>.csv
"""
import argparse
import csv
import datetime as dt
import io
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

GAME_ID = 3333
GAME_DOMAIN = "cyberpunk2077"
HERE = Path(__file__).resolve().parent
UA = {"User-Agent": "nexus-top-mods/1.0"}
BATCH = 200
WORKERS = 8


def fetch(url, data=None):
    req = urllib.request.Request(url, data=data, headers={**UA, "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode()


def all_totals():
    raw = fetch(f"https://staticstats.nexusmods.com/live_download_counts/mods/{GAME_ID}.csv")
    rows = [l.split(",") for l in raw.splitlines() if l.strip()]
    return sorted(((int(r[1]), int(r[0])) for r in rows if r[0].isdigit()), reverse=True)


def daily(mod_id, cache_dir):
    f = cache_dir / f"{mod_id}.json"
    if f.exists():
        return mod_id, json.loads(f.read_text())
    try:
        d = json.loads(fetch(f"https://staticstats.nexusmods.com/mod_monthly_stats/{GAME_ID}/{mod_id}.json"))
        counts = d.get("mod_daily_counts") or {}
    except Exception:
        counts = {}
    f.write_text(json.dumps(counts))
    return mod_id, counts


def names(mod_ids):
    out = {}
    for i in range(0, len(mod_ids), 50):
        q = {"query": "query($ids:[CompositeDomainWithIdInput!]!){legacyModsByDomain(ids:$ids, count:50){nodes{modId name createdAt}}}",
             "variables": {"ids": [{"gameDomain": GAME_DOMAIN, "modId": m} for m in mod_ids[i:i + 50]]}}
        try:
            nodes = json.loads(fetch("https://api.nexusmods.com/v2/graphql", json.dumps(q).encode()))["data"]["legacyModsByDomain"]["nodes"]
            out.update({n["modId"]: (n["name"], n["createdAt"][:10]) for n in nodes})
        except Exception as e:
            print(f"name lookup failed: {e}", file=sys.stderr)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--top", type=int, default=100)
    a = ap.parse_args()

    cache_dir = HERE / "cache" / dt.date.today().isoformat()
    cache_dir.mkdir(parents=True, exist_ok=True)
    totals = all_totals()

    # Window = last N FULL days. Nexus's newest day is partial, so end the day before it.
    _, top_counts = daily(totals[0][1], cache_dir)
    end = dt.date.fromisoformat(max(top_counts)) - dt.timedelta(days=1)
    start = end - dt.timedelta(days=a.days - 1)
    days = {(start + dt.timedelta(days=i)).isoformat() for i in range(a.days)}

    results, checked = [], 0
    with ThreadPoolExecutor(WORKERS) as pool:
        for i in range(0, len(totals), BATCH):
            batch = totals[i:i + BATCH]
            cutoff = sorted(r[0] for r in results)[-a.top] if len(results) >= a.top else 0
            if batch[0][0] < cutoff:
                break
            total_of = dict((m, t) for t, m in batch)
            for mod_id, counts in pool.map(lambda tm: daily(tm[1], cache_dir), batch):
                results.append((sum(v for k, v in counts.items() if k in days), mod_id, total_of[mod_id]))
            checked += len(batch)
            print(f"\rchecked {checked} mods", end="", file=sys.stderr, flush=True)
    print(file=sys.stderr)

    top = sorted(results, reverse=True)[:a.top]
    info = names([m for _, m, _ in top])

    reports = HERE / "reports"
    reports.mkdir(exist_ok=True)
    out = reports / f"top_{a.days}d_{start}_{end}.csv"
    with out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["rank", f"downloads_{a.days}d", "total_downloads", "uploaded", "name", "mod_id", "url"])
        print(f"Top {a.top} Cyberpunk 2077 mods, downloads {start} .. {end} ({a.days} days)\n")
        print(f"{'#':>4}  {'Downloads':>10}  {'Uploaded':10}  Mod")
        for rank, (d, m, t) in enumerate(top, 1):
            name, created = info.get(m, (f"mod {m}", ""))
            url = f"https://www.nexusmods.com/{GAME_DOMAIN}/mods/{m}"
            w.writerow([rank, d, t, created, name, m, url])
            print(f"{rank:>4}  {d:>10,}  {created:10}  {name}")
    print(f"\nSaved: {out}  (checked {checked} of {len(totals)} mods)")


if __name__ == "__main__":
    main()
