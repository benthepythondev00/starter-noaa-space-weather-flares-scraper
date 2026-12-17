# NOAA Space Weather Flares Scraper Starter: Python and Node.js CLI for GOES X-ray Flares

Fetch the latest NOAA GOES X-ray solar flare with the [NOAA Space Weather Flares Scraper Apify Actor](https://apify.com/benthepythondev/noaa-space-weather-flares-scraper) in one terminal command. Each row returns `begin_time`, `max_time`, `end_time`, `time_tag`, `begin_class`, `max_class`, `end_class`, `max_ratio`, `max_ratio_time`, `max_xrlong`, `current_class`, `current_ratio`, `current_int_xrlong`, `satellite`, `source` and `scraped_at`, plus starter fields `flare_class_letter`, `max_class_flux_wm2`, `noaa_r_scale`, `duration_minutes`, `rise_minutes`, `decay_minutes`, `freshness_minutes`, `satellite_label`, `event_key` and run totals. Python 3.9+ and Node.js 18+ clients share the same flags and have no third-party dependencies. You need only a free Apify API token; the NOAA Space Weather Prediction Center endpoint is public and keyless.

The Actor reads `https://services.swpc.noaa.gov/json/goes/primary/xray-flares-latest.json` with no login or API key. That endpoint returned one JSON record on December 17, 2026 (the most recent flare event), so a run saves one row even when `maxResults` is 3 or higher. The live sample run returned peak class `B3.6`, NOAA Radio Blackout scale `R0`, begin time `2026-12-16T12:18:00Z`, peak time `2026-12-16T12:24:00Z`, end time `2026-12-16T12:29:00Z` and satellite `18` (`GOES-18`).

Last verified: December 17, 2026 against live Actor `U9SmAxziJPKjUGXrn`, build `1.0.2`, run `KmK6G1KmzYqQunT68` (1 row, dataset `k8cR1W3Dk15IeT2QD`).

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch the latest flare with Python or Node.js:

```bash
python3 python/noaa_space_weather_flares_cli.py
node node/noaa_space_weather_flares_cli.mjs
```

4. Write JSON plus CSV:

```bash
python3 python/noaa_space_weather_flares_cli.py --max-results 3 --output flare.json --csv flare.csv
```

5. Preview the request and worst-case charge without calling Apify or reading a token:

```bash
node node/noaa_space_weather_flares_cli.mjs --max-results 20 --dry-run
```

Both commands print a JSON array of flare rows. Add `--output flare.json` to save the full rows or `--csv flare.csv` to write a flat table for a spreadsheet, database or join.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~noaa-space-weather-flares-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00255&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"maxResults":3}'
```

The computed cap is `$0.00255` on the Free plan for any valid `maxResults`, because the upstream endpoint returns one record. Use `--dry-run` to inspect the exact request before spending.

## What is included

| File | Purpose |
| --- | --- |
| `python/noaa_space_weather_flares_cli.py` | Zero-dependency Python 3.9+ CLI for `run-sync-get-dataset-items`, with `--max-results`, dry-run preview, computed charge cap, JSON and CSV output |
| `node/noaa_space_weather_flares_cli.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags, validation, charge cap and dry-run output |
| `examples/sample-input.json` | Ready input for the default latest flare run |
| `examples/sample-output.json` | One real row from live Actor run `KmK6G1KmzYqQunT68` on December 17, 2026 (dataset `k8cR1W3Dk15IeT2QD`), plus starter derived fields |
| `tests/test_starter.py` | Offline unit tests for input clamping, cost caps, class and R-scale parsing, time helpers, derived fields, CSV output, sample contracts and both CLIs in dry-run mode |
| `docs/starter-research.md` | Live pricing, adjacent space weather listings, upstream behavior, data rights and verification notes |
| `schema/input-schema.json` | Input schema copied from the Actor package |
| `schema/dataset-schema.json` | Dataset view schema copied from the Actor package |
| `schema/output-schema.json` | Output schema copied from the Actor package |
| `schema/actor-snapshot.json` | Live Actor identity, per-plan pricing, latest build and sample run snapshot |
| `skills/noaa-space-weather-flares-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| Max results | `--max-results 3` | `--max-results 3` | Maximum records saved to the dataset, 1 to 1000 (default 3). The latest-flare endpoint returns one record per run. |
| Spending cap | `--max-charge 0.01` | `--max-charge 0.01` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from row count and memory. |
| Timeout | `--timeout 300` | `--timeout 300` | Apify run timeout in seconds. |
| Memory | `--memory 512` | `--memory 512` | Apify run memory in MB, 512 to 1024 (default 512, keeps `apify-actor-start` at one event). |
| Token | `--token ...` | `--token ...` | Apify token. Default: `APIFY_TOKEN` environment variable. |
| JSON file | `--output flare.json` | `--output flare.json` | Write full rows to a file. |
| CSV file | `--csv flare.csv` | `--csv flare.csv` | Write the flat flare table. |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify. |

Examples:

```bash
# Preview the request and spending cap before running
python3 python/noaa_space_weather_flares_cli.py --dry-run

# Fetch the latest flare and write JSON plus CSV
node node/noaa_space_weather_flares_cli.mjs --max-results 3 --output flare.json --csv flare.csv

# Set a lower spending ceiling than the computed worst case
python3 python/noaa_space_weather_flares_cli.py --max-results 20 --max-charge 0.002
```

`--max-results` is clamped to 1 to 1000 before calling the Actor. The Actor reads only the single latest flare endpoint, so `maxResults` above 1 does not add history rows. For a multi-day flare history, see the FAQ below.

## Output and derived fields

Every row keeps the Actor fields observed on live runs:

| Field | Meaning |
| --- | --- |
| `begin_time` | UTC start of the flare event (`YYYY-MM-DDTHH:MM:SSZ`). |
| `begin_class` | GOES X-ray class at the flare start, such as `B2.5`. |
| `max_time` | UTC time of peak X-ray flux. |
| `max_class` | GOES X-ray class at peak flux, such as `B3.6`. |
| `max_ratio` | Peak ratio supplied by the feed, `null` on the live sample row. |
| `max_ratio_time` | Ratio timestamp supplied by the feed, `Unk` on the live sample row. |
| `max_xrlong` | Peak long-channel X-ray flux in W/m2 as supplied by the feed. |
| `end_time` | UTC end of the flare event. |
| `end_class` | GOES X-ray class at the flare end, such as `B2.9`. |
| `time_tag` | UTC timestamp of the observation row. |
| `satellite` | GOES satellite number, `18` on the live sample row. |
| `current_class` | Current GOES X-ray class at observation time. |
| `current_ratio` | Current ratio supplied by the feed. |
| `current_int_xrlong` | Current integrated long-channel value supplied by the feed. |
| `source` | Constant `NOAA Space Weather Prediction Center`. |
| `scraped_at` | UTC ISO timestamp when the Actor built the row. |

The Actor's dataset overview schema lists those 16 fields. The starter adds fields that make a flare record easier to classify, validate and load into a spreadsheet or database:

| Field | Meaning |
| --- | --- |
| `flare_class_letter` | Flare class letter `A`, `B`, `C`, `M` or `X` parsed from `max_class`, else `null`. |
| `max_class_flux_wm2` | Peak flux in W/m2 computed from `max_class` on the standard X-ray class scale (`A=1e-8`, `B=1e-7`, `C=1e-6`, `M=1e-5`, `X=1e-4`), else `null`. For `B3.6` this is `3.6e-7`. |
| `noaa_r_scale` | NOAA Radio Blackout scale `R0` to `R5` mapped from peak flux (thresholds `M1`, `M5`, `X1`, `X10`, `X20`), else `null`. |
| `is_m_class_or_higher` | `true` when `flare_class_letter` is `M` or `X`. |
| `is_x_class` | `true` when `flare_class_letter` is `X`. |
| `duration_minutes` | Whole or decimal minutes between `begin_time` and `end_time` when both parse and the range is non-negative, else `null`. |
| `rise_minutes` | Minutes between `begin_time` and `max_time` when both parse and the range is non-negative, else `null`. |
| `decay_minutes` | Minutes between `max_time` and `end_time` when both parse and the range is non-negative, else `null`. |
| `freshness_minutes` | Minutes between `time_tag` and `scraped_at`, rounded to 2 decimals, else `null`. |
| `satellite_label` | `GOES-<satellite>` when `satellite` is an integer, else `null`. |
| `event_key` | Stable key `<satellite_label>:<begin_time>`, falling back to `max_time` then `time_tag`, else `null`. |
| `records_returned` | Number of flare rows in the run. |
| `highest_class` | Highest `max_class` by parsed flux in the run, else `null`. |
| `highest_r_scale` | Highest `noaa_r_scale` in the run, else `null`. |
| `x_class_count` | Rows whose `is_x_class` is `true`. |
| `m_class_or_higher_count` | Rows whose `is_m_class_or_higher` is `true`. |
| `total_duration_minutes` | Sum of known `duration_minutes` values in the run. |
| `average_duration_minutes` | Mean of known `duration_minutes` values rounded to 2 decimals, or `null` when none. |
| `max_duration_minutes` | Largest known `duration_minutes` value in the run, or `null`. |
| `min_duration_minutes` | Smallest known `duration_minutes` value in the run, or `null`. |
| `latest_time_tag` | Latest valid `time_tag` timestamp in the run, or `null`. |
| `latest_scraped_at` | Latest valid `scraped_at` timestamp in the run, or `null`. |
| `satellite_count` | Number of distinct `satellite_label` values in the run. |

The Actor stores the upstream values as it receives them. The starter preserves every Actor field and adds the derived fields rather than rewriting Actor output. Derived fields are starter calculations, not official NOAA values.

## Cost formula

The Actor uses pay-per-event pricing with no monthly fee:

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.0025 | $0.00225 | $0.002125 | $0.002 | $0.001875 | $0.00175 |

The Free plan price is $2.50 per 1,000 results. The Store page lists "from $2.00 / 1,000 results", which is the Gold plan rate; the Diamond plan rate is $1.75 per 1,000 results. The start event is charged once per GB of memory, minimum one event.

The starter requests `memory=512` so the start event is charged once and sends `maxTotalChargeUsd` equal to `ceil(memory / 1024) * $0.00005 + min(maxResults, 1) * $0.0025` on the Free plan. The upstream `xray-flares-latest.json` endpoint returned one record on December 17, 2026, so the cap is `$0.00255` for the default `maxResults=3`, for `maxResults=20`, and for the schema maximum `maxResults=1000`. The cap is a ceiling, not a fixed charge: Apify charges only for the result rows the Actor actually saves. The live sample run `KmK6G1KmzYqQunT68` recorded one `apify-actor-start` event, one `apify-default-dataset-item` event and `$0.00015` of platform usage. Use `--dry-run` to inspect the exact request and cap before running, and `--max-charge` to set your own lower ceiling.

## What the Actor does, and what it does not do

The Actor validates `maxResults` as an integer clamped to 1 to 1000 (default 3), then sends `GET https://services.swpc.noaa.gov/json/goes/primary/xray-flares-latest.json` with a 90 second timeout, a descriptive User-Agent (`benthepythondev Apify Actor/1.0 (+https://apify.com/benthepythondev)`) and redirects enabled. It retries transient timeouts and HTTP 408, 425, 429, 500, 502, 503 and 504 responses up to 4 attempts with linear backoff (2, 4 and 6 seconds). It maps 14 upstream keys into `end_time`, `max_time`, `time_tag`, `end_class`, `max_class`, `max_ratio`, `satellite`, `begin_time`, `max_xrlong`, `begin_class`, `current_class`, `current_ratio`, `max_ratio_time` and `current_int_xrlong`, adds `source` and `scraped_at`, slices to `maxResults` and saves each row separately to the default dataset. A missing response or zero parsed rows logs a warning and finishes with zero rows (soft-fail).

The Actor does not sign in, require a NOAA account, run JavaScript, paginate, filter by date or class, or read the 7-day or 1-day X-ray flare feeds. It returns the latest flare records from one endpoint per run.

## Data rights and attribution

The [National Weather Service disclaimer](https://www.weather.gov/disclaimer) says information on NWS web pages is in the public domain unless specifically noted otherwise and may be used without charge for any lawful purpose, provided you do not claim it as your own, do not imply NOAA or NWS endorsement or affiliation, and do not modify the content and present it as official government material. NOAA SWPC data is best-effort operational data and can be delayed, revised or unavailable. The starter's derived fields are local calculations and should be labelled as starter output, not official NOAA products.

Review the current [NOAA SWPC NOAA Scales page](https://www.swpc.noaa.gov/noaa-scales-explanation) and [NWS disclaimer](https://www.weather.gov/disclaimer) before using or redistributing exports. Every row keeps `source` and `scraped_at`. Keep the run ID and observation time with any export, preserve attribution, and do not present the rows as official NOAA statements. This is an independent MIT-licensed starter, not an official NOAA, NWS or Apify product.

## FAQ

### Do I need a NOAA account or API key?

No. The Actor reads the public keyless NOAA SWPC JSON endpoint and needs only an Apify API token. NOAA can change or throttle the endpoint at any time; the Actor fails or returns zero rows clearly rather than scraping another source.

### Why did maxResults return only one row?

The Actor reads `https://services.swpc.noaa.gov/json/goes/primary/xray-flares-latest.json`, which returned one record on December 17, 2026. It is the latest flare snapshot, not a history feed. `maxResults` still accepts 1 to 1000 for schema compatibility and the cap keeps spend at one row.

### How is the NOAA R-scale derived?

The starter parses `max_class` on the standard GOES X-ray class scale and maps peak flux to the NOAA Radio Blackout scale shown on the [NOAA Scales page](https://www.swpc.noaa.gov/noaa-scales-explanation): `R1` at M1 (`1e-5` W/m2), `R2` at M5 (`5e-5`), `R3` at X1 (`1e-4`), `R4` at X10 (`1e-3`) and `R5` at X20 (`2e-3`). Below M1 the starter reports `R0`. These are starter derivations from the class label, not an official NOAA field.

### Can I get several days of flares?

Not from this Actor, which reads only the latest endpoint. The public SWPC service also publishes `https://services.swpc.noaa.gov/json/goes/primary/xray-flares-7-day.json` (33 rows on December 17, 2026), but the Actor does not read it. Request a 7-day mode as a new Actor feature or query the SWPC feed directly for history.

### What happens when NOAA returns no rows?

The Actor logs a warning and the run finishes SUCCEEDED with zero dataset rows. The CLIs print an empty JSON array or report zero records. A non-200 response from the Apify API exits non-zero with the error detail.

### Are duplicates removed?

The Actor returns the rows the upstream endpoint supplies for one request. The starter's `event_key` field gives a stable key per GOES satellite and begin time so a scheduled job can upsert instead of append.

### Is this an official NOAA or Apify product?

No. The Actor and this starter are independent products. NOAA, NWS, Space Weather Prediction Center and GOES are named only to identify the data source.

## Attribution

Product: https://apify.com/benthepythondev/noaa-space-weather-flares-scraper

Data source: https://services.swpc.noaa.gov/json/goes/primary/xray-flares-latest.json and https://www.swpc.noaa.gov/noaa-scales-explanation

Independent MIT-licensed starter. Not an official NOAA, NWS or Apify product.

## You might also like

- [noaa-tides-water-level-scraper](https://apify.com/benthepythondev/noaa-tides-water-level-scraper)
- [nasa-donki-flr-scraper](https://apify.com/benthepythondev/nasa-donki-flr-scraper)
- [nasa-donki-cme-scraper](https://apify.com/benthepythondev/nasa-donki-cme-scraper)
- [aviation-weather-metar-scraper](https://apify.com/benthepythondev/aviation-weather-metar-scraper)
