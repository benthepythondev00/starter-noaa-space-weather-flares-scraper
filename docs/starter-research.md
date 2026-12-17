# NOAA Space Weather Flares Scraper starter: research and verification notes

Checked on 2026-12-17 against the live Apify API, the live Actor build, the Actor source, the public NOAA SWPC endpoints and a live Actor run.

## Product facts

- Actor: `benthepythondev/noaa-space-weather-flares-scraper` (id `U9SmAxziJPKjUGXrn`), page https://apify.com/benthepythondev/noaa-space-weather-flares-scraper
- Live title: "NOAA Space Weather Flares Scraper"
- Actor stats from the live API on 2026-12-17: 140 total runs before this job's runs, 2 total users, 1 user in the last 7, 30 and 90 days, 29 of 29 public runs succeeded in the last 30 days, 0 ratings, 0 reviews, 0 bookmarks
- Created 2026-07-22T01:47:13.717Z, last modified 2026-11-17T16:18:37.109Z; latest tagged build is `1.0.2` (`Q3YHFNAuGPhD5VIxO`), finished 2026-08-06T18:45:27.167Z, SUCCEEDED
- Live default run options on the Actor: build `latest`, timeout 300 seconds, memory 512 MB
- Input schema: `maxResults` (integer 1 to 1000, default 3, prefill 3). `required` is empty.
- Output: one row per flare with `end_time`, `max_time`, `time_tag`, `end_class`, `max_class`, `max_ratio`, `satellite`, `begin_time`, `max_xrlong`, `begin_class`, `current_class`, `current_ratio`, `max_ratio_time`, `current_int_xrlong`, `source` and `scraped_at`.
- Live sample run used for example rows: run `KmK6G1KmzYqQunT68`, dataset `k8cR1W3Dk15IeT2QD`, started 2026-12-17T05:27:32.361Z, finished 2026-12-17T05:27:35.707Z, build `1.0.2` (`Q3YHFNAuGPhD5VIxO`), SUCCEEDED, 1 row for `{"maxResults":3}`. Charged events were 1 `apify-actor-start` and 1 `apify-default-dataset-item`; platform usage total was $0.00015.
- Store markdown twin on 2026-12-17 reports "from $2.00 / 1,000 results" and 100.0% runs succeeded.

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.0025 | $0.00225 | $0.002125 | $0.002 | $0.001875 | $0.00175 |

The Free plan price is $2.50 per 1,000 results. The Store page offer "from $2.00 / 1,000 results" is the Gold plan rate; the Diamond plan rate is $1.75 per 1,000 results. The start event is charged once per GB of memory, minimum one event.

## Source behavior verified from noaa-space-weather-flares-scraper/apify-actor/src/main.py

- Reads `maxResults` and clamps it to 1 to 1000 (default 3). The input schema accepts no other fields.
- Sends `GET https://services.swpc.noaa.gov/json/goes/primary/xray-flares-latest.json` with a 90 second timeout, a descriptive `User-Agent` (`benthepythondev Apify Actor/1.0 (+https://apify.com/benthepythondev)`) and redirects enabled. It retries up to 4 attempts with linear backoff (2, 4 and 6 seconds) for connection errors, timeouts and HTTP 408, 425, 429, 500, 502, 503 and 504 responses.
- Maps `end_time`, `max_time`, `time_tag`, `end_class`, `max_class`, `max_ratio`, `satellite`, `begin_time`, `max_xrlong`, `begin_class`, `current_class`, `current_ratio`, `max_ratio_time` and `current_int_xrlong`; adds `source` (`NOAA Space Weather Prediction Center`) and `scraped_at` (UTC ISO timestamp).
- Slices rows to `maxResults` and pushes each row to the default dataset. A missing response or zero parsed rows logs a warning and finishes with zero rows (soft-fail), not a raised error. The Actor README says a zero-row response fails clearly, while the deployed source soft-fails.
- Uses no NOAA account, API key, JavaScript execution, pagination, date filter, class filter or cross-run state.
- The upstream `xray-flares-latest.json` endpoint returned one JSON record on 2026-12-17 and every inspected live run (2026-11-20 through 2026-12-17) saved one row. `xray-flares-7-day.json` returned 33 rows on 2026-12-17 but the Actor does not read it.
- The deployed `src/main.py` matches this branch's package (`scripts/ops/live_source.py --check` exited 0). The package's `.actor/actor.json` pointed `dockerfile` and `readme` at `./Dockerfile` and `./README.md`; apify-cli resolves those relative to `.actor/`, so this job fixes them to `../Dockerfile` and `../README.md`. Actor source behavior, Store title, description, README and pricing are unchanged.

## Observed fields on the live sample run

- Row 1: `begin_time` `2026-12-16T12:18:00Z`, `begin_class` `B2.5`, `max_time` `2026-12-16T12:24:00Z`, `max_class` `B3.6`, `end_time` `2026-12-16T12:29:00Z`, `end_class` `B2.9`, `time_tag` `2026-12-17T05:24:00Z`, `satellite` 18, `max_ratio` null, `max_ratio_time` `Unk`, `max_xrlong` 3.680715963128023e-7, `current_class` `B2.8`, `current_ratio` 0.03165618954635631, `current_int_xrlong` 0.00023979932302609086.
- Derived values on the sample run: `flare_class_letter` B, `max_class_flux_wm2` 3.6e-7, `noaa_r_scale` R0, `is_m_class_or_higher` false, `is_x_class` false, `duration_minutes` 11, `rise_minutes` 6, `decay_minutes` 5, `freshness_minutes` 3.59, `satellite_label` GOES-18, `event_key` `GOES-18:2026-12-16T12:18:00Z`.
- Run totals on the sample: 1 record, highest class `B3.6`, highest R scale `R0`, 0 X-class or M-or-higher rows, total and average duration 11 minutes, satellite count 1.
- The latest flare changes over time. Preserve the run ID and observation time with every export, and do not treat the sample as a fixed catalog.

## Live upstream probes (2026-12-17)

- `https://services.swpc.noaa.gov/json/goes/primary/xray-flares-latest.json` answered HTTP 200 with 1 JSON object.
- `https://services.swpc.noaa.gov/json/goes/primary/xray-flares-7-day.json` answered HTTP 200 with 33 JSON objects on 2026-12-17.
- `https://services.swpc.noaa.gov/json/goes/primary/` answered HTTP 200 with a directory listing that includes `xray-flares-latest.json` and `xray-flares-7-day.json`.
- `https://services.swpc.noaa.gov/robots.txt` answered HTTP 404 (no robots file on the JSON service host). `https://www.swpc.noaa.gov/robots.txt` answered HTTP 200 with Joomla rules that do not disallow `/json` or the products pages.
- `https://www.swpc.noaa.gov/noaa-scales-explanation` answered HTTP 200 and states the Radio Blackout R-scale thresholds: R1 M1 (10^-5 W/m2), R2 M5 (5 x 10^-5), R3 X1 (10^-4), R4 X10 (10^-3), R5 X20 (2 x 10^-3).
- `https://www.weather.gov/disclaimer` answered HTTP 200 and states: "The information on National Weather Service (NWS) Web pages are in the public domain, unless specifically noted otherwise, and may be used without charge for any lawful purpose so long as you do not: 1) claim it is your own ..., 2) use it in a manner that implies an endorsement or affiliation with NOAA/NWS, or 3) modify its content and then present it as official government material."
- `https://apify.com/benthepythondev/noaa-space-weather-flares-scraper`, its `.md` twin and `/api/openapi` endpoint answered HTTP 200; `https://apify.com/benthepythondev` answered HTTP 200.

## Adjacent and competing Store listings (Apify Store API and markdown twins, 2026-12-17)

The Store searches for `solar flare`, `xray flares`, `space weather`, `geomagnetic`, `noaa space weather` and `kp` returned the following space-weather listings. None had ratings or written text reviews on 2026-12-17.

| Actor | Users (30d) | Rating | Price | Notes |
| --- | --- | --- | --- | --- |
| https://apify.com/fortuitous_pirate/noaa-space-weather-scraper | 2 | No ratings | from $1.25 / 1,000 results | 3 total users, 142 total runs, 29 of 29 runs succeeded in 30 days; $0.00125 per result plus $0.001 start |
| https://apify.com/plainkitbin/noaa-space-weather-data | 1 | No ratings | from $0.87 / 1,000 records | 2 total users, 46 total runs, 11 of 11 succeeded in 30 days; Kp observations, tiered record event $0.00125 Free to $0.000871 Gold, no start fee |
| https://apify.com/naimurhasanrwd/noaa-spaceweather-scraper | 2 | No ratings | from $0.20 / 1,000 results returned | 3 total users, 58 total runs, 29 of 29 succeeded in 30 days; Kp index with derived G-scale levels, $0.0002 per result plus $0.00005 start |
| https://apify.com/m_ctim/space-weather-alert | 2 | No ratings | from $5.50 / 1,000 snapshots | 3 total users, 108 total runs, 29 of 29 succeeded in 30 days; one snapshot per run with Kp, flare class, R-scale and alerts, $0.007 Free per run |
| https://apify.com/hydramill/space-weather | 1 | No ratings | Pay per usage (FREE Actor) | 2 total users, 14 total runs, 13 of 13 succeeded in 30 days; Kp index, alerts, flares and storms |
| https://apify.com/grit-77/space-weather-kp | 1 | No ratings | $0.10 / 1,000 Kp observations | 2 total users, 36 total runs, 29 of 29 succeeded in 30 days; Kp observations for monitoring agents, $0.0001 per observation |
| https://apify.com/benthepythondev/noaa-space-weather-flares-scraper (this Actor) | 1 | No ratings | from $2.00 / 1,000 results | 2 total users, 140 total runs before this job, 29 of 29 public runs succeeded in 30 days |

The adjacent category shows small but real usage. Our Actor is the only listing in the checked set focused on GOES X-ray flare records with class, peak and end fields, and its Free plan price is higher per row than the Kp-only listings. The starter's difference is a runnable Python and Node.js CLI with a `--dry-run` preview, a computed worst-case charge cap that matches the real one-row latest-flare behavior, derived X-ray flux and NOAA R-scale fields, flare timing, freshness, a stable event key and run totals.

## Voice of the customer and market context

- No written reviews or ratings exist on our NOAA Space Weather Flares Scraper Actor at check time. `https://apify.com/api/actor-text-reviews?actorId=U9SmAxziJPKjUGXrn` returned `{"json":{"textReviews":[]}}` on 2026-12-17. The six compared space-weather listings also returned empty text review arrays.
- Adjacent weather-data listing review verified through the public Apify actor-text-reviews response on 2026-12-17: "The forecast for the exact station the contract settles on, next to the market price. Comparing the two is the trade, and having both in one row saved me a whole pipeline" by `squirell`, 5 stars, 2026-09-24, on the Kalshi Weather Markets reviews page https://apify.com/lergassy/kalshi-weather-scraper/reviews. A second review on the same listing says: "Highs and lows as separate metrics, city filters, days ahead. $0.001 a bracket row. Settled markets are opt-in so a live run stays small" by `predictionmarketmanag`, 5 stars, 2026-09-23.
- A weather-actor review on https://apify.com/ryanclinton/weather-forecast-search/reviews says "Loads of useful actors." (5 stars, 2026-02-10).
- Apify buyer preferences recorded in the engine playbook: buyers value clean data, per-run spending caps and easy API or n8n use, and dislike costs that climb at scale and runs without a cost estimate. Exact space-weather category revenue and conversion rates are not public, so this research makes no revenue claim.
- The Actor's own cost is clear before the first run through `--dry-run`, and the starter caps the worst case at the real one-row latest-flare behavior instead of the schema's 1000-row maximum.

## Data rights and attribution

- The Actor requests the documented public NOAA SWPC JSON feed without signing in, bypassing access controls or using a NOAA key. It does not copy competitor code, branding or listing text.
- The NWS disclaimer says NWS web information is in the public domain unless specifically noted otherwise and may be used without charge for any lawful purpose provided the user does not claim it as their own, imply NOAA or NWS endorsement or affiliation, or modify it and present it as official government material. The starter labels its derived fields as starter calculations and tells users to preserve attribution and observation provenance.
- Every row preserves `source`, `scraped_at` and the 14 upstream fields. The starter links only to Apify pages, Apify API documentation and official NOAA/NWS pages.
- The Actor package metadata paths in `.actor/actor.json` were changed from `./Dockerfile` and `./README.md` to `../Dockerfile` and `../README.md` so apify-cli accepts the package layout. No Actor source behavior, Store title, description, README or pricing was changed by this starter job.

## Why a starter for this Actor

- No public starter repository existed for this Actor: `gh api repos/benthepythondev00/starter-noaa-space-weather-flares-scraper` returned 404 on 2026-12-17, and no starter directory existed under `_marketing/ecosystem/`.
- The Actor had 1 monthly user and 2 total users while 29 of 29 public runs succeeded in the last 30 days. The gap is discovery and a clear first run rather than reliability.
- The default input returns the single latest flare record. The starter makes the one-row source ceiling explicit, shows a dry-run cost cap before spending, adds X-ray class and NOAA R-scale fields, computes flare duration and rise and decay times, measures observation freshness, builds a stable event key, and records run provenance.
- The Actor README documents 16 dataset fields and describes a zero-row response as a clear failure, while the deployed source finishes empty with a warning. The starter documents both the schema view and the actual live behavior so a scheduled job can handle zero rows.

## What the starter adds beyond the raw Actor

| Field | Rule |
| --- | --- |
| `flare_class_letter` | `A`, `B`, `C`, `M` or `X` parsed from `max_class`, else null |
| `max_class_flux_wm2` | Peak flux in W/m2 from `max_class` on the standard class scale, else null |
| `noaa_r_scale` | `R0` to `R5` mapped from peak flux using the NOAA Radio Blackout thresholds, else null |
| `is_m_class_or_higher` | True when the class letter is `M` or `X` |
| `is_x_class` | True when the class letter is `X` |
| `duration_minutes` | Minutes between `begin_time` and `end_time` when both parse and the range is non-negative, else null |
| `rise_minutes` | Minutes between `begin_time` and `max_time` when both parse and the range is non-negative, else null |
| `decay_minutes` | Minutes between `max_time` and `end_time` when both parse and the range is non-negative, else null |
| `freshness_minutes` | Minutes between `time_tag` and `scraped_at` rounded to 2 decimals, else null |
| `satellite_label` | `GOES-<satellite>` when `satellite` is an integer, else null |
| `event_key` | `<satellite_label>:<begin_time>` with fallback to `max_time` then `time_tag`, else null |
| `records_returned` | Number of flare rows in the run |
| `highest_class` | Highest `max_class` by parsed flux in the run, else null |
| `highest_r_scale` | Highest `noaa_r_scale` in the run, else null |
| `x_class_count` | Rows whose `is_x_class` is true |
| `m_class_or_higher_count` | Rows whose `is_m_class_or_higher` is true |
| `total_duration_minutes` | Sum of known `duration_minutes` values in the run |
| `average_duration_minutes` | Mean of known `duration_minutes` values rounded to 2 decimals, or null for zero rows |
| `max_duration_minutes` | Largest known `duration_minutes` value in the run, or null |
| `min_duration_minutes` | Smallest known `duration_minutes` value in the run, or null |
| `latest_time_tag` | Latest valid `time_tag` timestamp in the run, or null |
| `latest_scraped_at` | Latest valid `scraped_at` timestamp in the run, or null |
| `satellite_count` | Number of distinct `satellite_label` values in the run |

The CLIs also clamp `--max-results` to 1 to 1000, compute the Free-plan worst-case `maxTotalChargeUsd` from `min(maxResults, 1)` and memory, validate memory between 512 and 1024 MB, support JSON and CSV output and print the exact request with `--dry-run` without reading `APIFY_TOKEN`.

## Verified commands

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 python/noaa_space_weather_flares_cli.py --max-results 3 --dry-run
node node/noaa_space_weather_flares_cli.mjs --max-results 20 --dry-run
```

## Sources

- https://apify.com/benthepythondev/noaa-space-weather-flares-scraper
- https://apify.com/benthepythondev/noaa-space-weather-flares-scraper.md
- https://apify.com/benthepythondev/noaa-space-weather-flares-scraper/api/openapi
- https://api.apify.com/v2/acts/U9SmAxziJPKjUGXrn
- https://services.swpc.noaa.gov/json/goes/primary/xray-flares-latest.json
- https://services.swpc.noaa.gov/json/goes/primary/xray-flares-7-day.json
- https://services.swpc.noaa.gov/json/goes/primary/
- https://www.swpc.noaa.gov/noaa-scales-explanation
- https://www.weather.gov/disclaimer
- https://www.swpc.noaa.gov/robots.txt
- https://apify.com/fortuitous_pirate/noaa-space-weather-scraper
- https://apify.com/plainkitbin/noaa-space-weather-data
- https://apify.com/naimurhasanrwd/noaa-spaceweather-scraper
- https://apify.com/m_ctim/space-weather-alert
- https://apify.com/hydramill/space-weather
- https://apify.com/grit-77/space-weather-kp
- https://apify.com/lergassy/kalshi-weather-scraper/reviews
- https://apify.com/ryanclinton/weather-forecast-search/reviews
- https://apify.com/api/actor-text-reviews?actorId=U9SmAxziJPKjUGXrn
