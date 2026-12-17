# Nexus Popular Mods

**▶ Open the app: https://dcindori.github.io/nexus-popular-mods/**

Most downloaded Nexus Mods mods over any date range, for any game. Inspired by the Nexus Mods tab on [SteamDB](https://steamdb.info) game pages (e.g. [Starfield](https://steamdb.info/app/1716740/mods/)).

**Find the most popular mods that need a certain library:** click the blue puzzle icon on a library mod's card (the number next to it is how many mods require it). You get every mod that requires that library, ranked by downloads in your date range. Example: [mods that require BG3 mod 944](https://dcindori.github.io/nexus-popular-mods/#baldursgate3/mods/944). [More below](#mods-using-a-library).

## Why this exists

Nexus can't answer "what are people downloading this week?"

| | Nexus: [sort by downloads, past 7 days](https://www.nexusmods.com/games/starfield/mods?sort=downloads&timeRange=7) | This tool: `index.html#starfield`, last 7 days |
|---|---|---|
| Which mods | Only mods **uploaded** in the past 7 days | Every mod, uploaded any time |
| Ranked by | Their downloads so far | Downloads **received** in those 7 days |
| Answers | "What's new and doing well?" | "What is everyone downloading right now?" |

On Nexus, `timeRange=7` filters by upload date. A mod uploaded last year that got 18,000 downloads last week never shows up there, because it wasn't uploaded last week. Here it ranks by that week's 18,000, next to this week's new releases.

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

- **Stop button**: ranking is partial (only the most-downloaded mods were checked); the status line says "Ranking is partial".
- **End of list**: every mod was checked.

## Libraries

Frameworks and resources (ArchiveXL, Cyber Engine Tweaks, SKSE...) top most charts because other mods need them, not because people pick them.

### What counts as a library

- "Required by" = `modRequirements.modsRequiringThisMod.totalCount` from the GraphQL API: how many other mods declare it as a requirement.
- Library = required by **100+** mods, or by **10+** mods and in a resource/utility/framework category. (A vehicle overhaul with 28 add-ons is not a library.)

The card's puzzle icon shows the "required by" count.

### Include (default)

Libraries are ranked like any mod and marked with a cyan border and a LIBRARY badge. The results toolbar can **show**, **dim** or **hide** them without fetching again. Hiding keeps the original ranks and does not refill the list.

### Exclude

Libraries are left out of the ranking itself, and you still get N mods. The cutoff becomes the Nth best **non-library**, so the scan runs until N of them are found. Only mods that could make the list get classified (50 per request), and flags are cached for the day.

### Mods using a library

`index.html#<game>/mods/<id>` (e.g. `#baldursgate3/mods/944`) lists every mod that requires mod `<id>`, ranked by downloads in the chosen range. Open it by:

- clicking the puzzle "required by" count on any card
- pasting a Nexus mod URL into the game box and pressing Enter

The header shows how many mods require it and its own downloads in the range. Dependents come from `modsRequiringThisMod` (80 per request). Dependents on other games are counted but not ranked. "Show top" limits the cards; every dependent is still counted.

## Caching

Per-mod window sums are cached in `localStorage` per game + range + day. Same range on the same day re-runs instantly. Older days are pruned on load.

## Use

- Hosted: open the GitHub Pages URL. Switch games with the picker or the hash, e.g. `#fallout4`.
- CLI: `python3 nexus_top.py --days 30 --top 250` writes `reports/top_30d_<start>_<end>.csv`, which the page can load (drag & drop).
- `nexus_weekly.py`: alternative that diffs daily totals snapshots instead (needs N days of snapshots).
