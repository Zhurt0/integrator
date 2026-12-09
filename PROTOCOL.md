# Run protocol (each workday, ~16:00 Copenhagen)

Every run follows the same steps with the same queries, so the counts can be compared across days.

## 1. Automatic scrape (`python3 scraper/run.py`, ~10 min)
Sources, all public and allowed by their robots.txt:
| Source | What | How |
|---|---|---|
| Jobindex.dk | All Danish job ads, including ones mirrored from company sites | The fixed query list `JOBINDEX_QUERIES` in `scraper/config.py`, up to 5 pages each |
| The Hub (thehub.io) | Nordic startup jobs | Every active job via `/api/v2/jobs`, filtered by title |
| Company ATS boards | Every posting of known integrators (Workable, Greenhouse, Ashby, Lever JSON feeds) | `ATS_BOARDS` in `scraper/config.py` |

Outputs: `data/scraped_postings.csv` (status `active` / `gone`, with first_seen, last_seen and gone_date), `data/scrape_log.csv` (hits, relevant, new and gone for each source and query), and `archive/YYYY-MM-DD/*.jsonl` (raw records with description text, kept even after a posting is deleted).

## 2. Review new relevant postings
For each new row with `relevant=1`, decide whether the employer goes in `data/companies.csv` and which type it gets (`integrator` / `vendor_fde` / `inhouse_fde`). If a new integrator posts through a public ATS, add its board to `ATS_BOARDS` so all of its postings are tracked.

## 3. Fixed web searches (for what the scraper can't reach)
Run every query below each time. Record new companies in `companies.csv` and funding or news items in `funding_news.csv`.
- `"forward deployed engineer"` Denmark / Sweden / Norway / Finland
- `AI implementation consultancy` founded 2026, Nordic
- `"AI integrator" OR "AI implementation partner"` startup funding (Sifted, Tech.eu, Børsen, Finans)
- the name of each `integrator` company + funding / raises / news, past week
- Heyra-style LinkedIn announcements: `"forward deployed" site:linkedin.com/posts` Denmark

## 4. Write to the Google Sheet
[AI Integrators Tracker](https://docs.google.com/spreadsheets/d/176xBv_irffdnoyUT-I0-Pfo-s-A0uMtv30QzCrFAcyQ/edit) needs the Google Sheets connector. Append to the existing tabs: `companies`, `postings` (new relevant scraped postings plus status changes), `funding_news` and `runs`. Never create a new sheet. Without the connector, update the CSVs only and say so in the notification.

## 5. Log, commit, notify
Append one row to `data/runs.csv`. Commit and push to the default branch. Send a notification only if there are new integrator companies, funding or news, or the run failed (any `ERROR` in scrape_log). Otherwise stay silent.

## Known blind spots
- **LinkedIn:** no scraping (its terms forbid it, and it needs a login); the run only sees what web search surfaces.
- **CVR registry:** needs Virk API credentials, not set up yet.
- **Crunchbase / Dealroom:** paywalled.
- The scraper only sees postings that are live on the day it runs, so the archive starts on 2026-12-09.
