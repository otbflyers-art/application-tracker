# IB Full-Time Application Tracker

Finds live investment-banking full-time analyst openings across ~30 banks'
public career-site APIs and keeps an Excel tracker (`IB_FT_Analyst_Recruiting_Tracker.xlsx`)
up to date, so the spreadsheet stays your single source of truth for what's
open, what you've applied to, and what's still worth checking by hand.

**US roles only** — anything whose location or title points outside the US
(e.g. Toronto, Mumbai, London, Frankfurt, Dubai...) is filtered out before it
ever reaches the tracker. See `src/ib_tracker/location.py` if you want to
loosen or tighten that.

**Entry-level only** — titles that read like a promoted/lateral hire
("Senior Analyst", "Analyst II", "AVP", "Principal", ...) are dropped. A
handful of banks (Bank of America, Moelis, Perella Weinberg, Rothschild &
Co, Houlihan Lokey) don't have a separately scrapeable campus/new-grad
feed — their only public API is their lateral/experienced-hire board — so
for those five, a bare "Investment Banking Analyst" title isn't enough on
its own; it also needs an explicit campus/class-year signal (a year,
"analyst program", "campus", "graduate", ...) before it counts. See
`src/ib_tracker/seniority.py`. This is title-based judgment, same as the
rest of the filtering — most ATS search APIs only return a title, not a
full job description, to judge against.

No API keys needed — every endpoint queried is public.

## The button (GitHub Actions)

The tracker updates itself with a click, no local install required:

1. Go to this repo on github.com → **Actions** tab → **Update IB Tracker**
   (left sidebar) → **Run workflow** button.
2. Optionally type a class year (defaults to `2027`), then **Run workflow**.
3. It fetches every bank, commits any newly found openings straight into
   `IB_FT_Analyst_Recruiting_Tracker.xlsx` on this branch, and posts a
   summary of what's new on the run's page — so you don't even have to
   open the spreadsheet to see if anything changed.

It also runs by itself every weekday morning (about 8:17am Eastern). When a
run finds anything new, it opens a GitHub issue listing each new role with
its apply link, and GitHub emails you about it. No passwords or API keys
needed. To make sure the email arrives, check that **Email** is ticked
under **Watching** at github.com → Settings → Notifications. Each role in the
issue is a checkbox you can tick as you apply. Close the issue when you're done.

GitHub only runs scheduled workflows from the repo's **default branch**, so
this workflow file has to be on that branch for the automatic runs to fire.

Everything below covers running it yourself locally, which the workflow
above also does under the hood.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Usage

**Create the tracker workbook (once):**

```bash
ib-tracker init --class-year 2027
```

This creates `IB_FT_Analyst_Recruiting_Tracker.xlsx` in the current
directory with three sheets — `Master Job Tracker`, `Bank Coverage
Universe`, and `Search Log` — with the bank universe pre-populated.

`Master Job Tracker` is a real Excel Table, not just a plain grid: every
column header has a filter/sort dropdown arrow built in (click one to filter
by bank, division, location, whatever), and the header row stays frozen
while you scroll. Every `update` run also re-sorts the rows by division —
Investment Banking first, then Markets / Sales & Trading, then Research —
so postings of the same "job type" sit together by default, and highlights
in green whichever rows were newly found *in that run* (older rows lose the
highlight on the next run, so green always means "new since last time").

**Update the tracker (run regularly, e.g. daily via cron/launchd):**

```bash
ib-tracker update                # writes new openings into the tracker
ib-tracker update --dry-run      # preview what would be added, no writes
```

Every run appends any newly found openings to `Master Job Tracker`, updates
each bank's row in `Bank Coverage Universe` with when it was last checked,
and logs the run to `Search Log` (and to `ib_tracker_update_log.json`, the
last 90 runs).

**Or just check the console, no spreadsheet involved:**

```bash
ib-tracker check                 # print what's live right now
ib-tracker check --show-laterals # also print non-class-year matches
```

Repeat runs of `check` flag postings that are new since the last run
(tracked in `ib_checker_seen.json`, which is safe to delete to reset).

All three commands accept `--class-year YYYY` (default `2027`).

## How it works

- `src/ib_tracker/classify.py` — keyword-based classifier that decides
  whether a job title/description is a target full-time analyst role, and
  which division it belongs to (Investment Banking, Markets / Sales &
  Trading, Research, or an unclear "verify division" bucket).
- `src/ib_tracker/location.py` — keyword-based US/non-US location filter
  applied to every fetched posting (same heuristic style as the classifier).
- `src/ib_tracker/seniority.py` — keyword-based entry-level filter (drops
  "Senior Analyst"/"Analyst II"/AVP/etc., and requires an explicit
  campus/class-year signal for banks whose only feed is a lateral board).
- `src/ib_tracker/fetchers.py` — one function per ATS platform (Workday,
  Oracle Cloud HCM, Greenhouse, Lever, Eightfold AI, JibeApply, RSS,
  SmartRecruiters, iCIMS), each returning a plain list of job dicts.
- `src/ib_tracker/banks.py` — the registry of ~30 banks with a scrapeable
  public API, plus a list of banks with none (no accessible feed — these
  are surfaced with a careers-page link to check by hand).
- `src/ib_tracker/excel_io.py` — the tracker workbook's layout, styling,
  and read/write helpers.
- `src/ib_tracker/pipeline.py` — ties it together: `run_init`, `run_check`,
  `run_update`.
- `src/ib_tracker/cli.py` — the `ib-tracker` command-line entry point.

A bank's endpoint can change slugs when it migrates ATS platforms — if a
bank in `Bank Coverage Universe` stops finding anything for a long stretch,
check `src/ib_tracker/banks.py` for that bank's `kwargs` against its current
careers site.

## Tests

```bash
pytest
```

`test_fetchers.py` mocks HTTP with `responses`, so it runs offline against
each ATS platform's known response shape.

## Notes

- `IB_FT_Analyst_Recruiting_Tracker.xlsx` and `ib_tracker_update_log.json`
  are tracked in git — the GitHub Actions workflow commits updates to them
  after every run, so the button in the previous section has something to
  push to. If you'd rather keep this data out of the repo entirely, add
  both paths back to `.gitignore` and instead download the workbook as a
  workflow artifact (or run everything locally — see below).
- `ib_checker_seen.json` (used only by the local-only `check` command) stays
  gitignored — it's just a small cache, not meaningful history.
- Some banks (Goldman Sachs, UBS, Evercore, Centerview, etc.) don't expose a
  public job-search API; they're listed in `NO_PUBLIC_API` with a note on
  why and a link to check by hand.
