# Nexus Popular Mods

Most downloaded Nexus Mods mods over any date range, for any game. Inspired by [steadb.com](https://steadb.com) (Nexus Mods stats).

Runs fully in the browser (`index.html`), no API key, no backend. `nexus_top.py` is the same algorithm as a CLI.

## Data sources (all public)

| What | URL |
|---|---|
| All-time downloads of every mod | `staticstats.nexusmods.com/live_download_counts/mods/<game_id>.csv` |
| Daily downloads of one mod | `staticstats.nexusmods.com/mod_monthly_stats/<game_id>/<mod_id>.json` |
| Names, images, authors, games | `api.nexusmods.com/v2/graphql` |

## How ranking works

1. Download the all-time totals CSV and sort all mods by all-time downloads, highest first.
2. Walk that list in batches of 200. For each mod, fetch its daily counts and sum the days inside the chosen window.
3. Rank by the window sum. Show the top N (100, 250, ...).

The window ends the day **before** the newest day Nexus reports, because the newest day is still partial.

## When the search stops, and why

A mod's downloads in any window can never exceed its all-time total.

So before each batch:

- `cutoff` = the Nth best window count found so far.
- If the next batch's biggest all-time total is **below** `cutoff`, no remaining mod can enter the top N. Stop.

The result is **exact**, but only a few thousand of e.g. ~34k Cyberpunk mods get fetched. Wider windows and bigger N raise the cutoff later, so they scan more.

Other stops:

- **Stop button**: ranking is partial (only the most-downloaded mods were checked); the status line says so.
- **End of list**: every mod was checked.

## Caching

Per-mod window sums are cached in `localStorage` per game + range + day. Same range on the same day re-runs instantly. Older days are pruned on load.

## Use

- Hosted: open the GitHub Pages URL. Switch games with the picker or the hash, e.g. `#fallout4`.
- CLI: `python3 nexus_top.py --days 30 --top 250` writes `reports/top_30d_<start>_<end>.csv`, which the page can load (drag & drop).
- `nexus_weekly.py`: alternative that diffs daily totals snapshots instead (needs N days of snapshots).
