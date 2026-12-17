---
name: noaa-space-weather-flares-scraper-starter
description: Fetch the latest NOAA GOES X-ray solar flare with the NOAA Space Weather Flares Scraper Apify Actor. Returns JSON rows with begin_time, max_time, end_time, time_tag, begin_class, max_class, end_class, max_xrlong, satellite, source and scraped_at plus derived flare_class_letter, max_class_flux_wm2, noaa_r_scale, duration_minutes, rise_minutes, decay_minutes, freshness_minutes, satellite_label, event_key and run totals. Use for space weather exports, solar flare classification, HF radio blackout checks, CSV outputs and agent workflows in Python or Node.js. No NOAA account or API key needed.
---

# NOAA Space Weather Flares Scraper Starter

## What this skill does

This skill runs the public [NOAA Space Weather Flares Scraper Apify Actor](https://apify.com/benthepythondev/noaa-space-weather-flares-scraper) and returns the latest NOAA GOES X-ray solar flare as structured JSON. Each row carries `begin_time`, `begin_class`, `max_time`, `max_class`, `max_ratio`, `max_ratio_time`, `max_xrlong`, `end_time`, `end_class`, `time_tag`, `satellite`, `current_class`, `current_ratio`, `current_int_xrlong`, `source` and `scraped_at` plus starter fields `flare_class_letter`, `max_class_flux_wm2`, `noaa_r_scale`, `is_m_class_or_higher`, `is_x_class`, `duration_minutes`, `rise_minutes`, `decay_minutes`, `freshness_minutes`, `satellite_label`, `event_key` and run totals. Only a free Apify token is needed.

Use it when a task asks for the latest solar flare, GOES X-ray flare class, NOAA Radio Blackout scale, flare start and end times, or a space weather CSV export. The Actor reads `https://services.swpc.noaa.gov/json/goes/primary/xray-flares-latest.json` over HTTPS and saves up to `maxResults` rows; the endpoint returned one record on December 17, 2026, so a run saves one row. It does not sign in, require a NOAA key, execute JavaScript, paginate, filter by class or read the 7-day archive feed.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/noaa_space_weather_flares_cli.py --max-results 3 --output flare.json --csv flare.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~noaa-space-weather-flares-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00255&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"maxResults":3}'
```

4. Or use the Node.js client with the same flags:

```bash
node node/noaa_space_weather_flares_cli.mjs --max-results 3 --output flare.json --csv flare.csv
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `maxResults` | integer | Maximum records saved to the dataset, 1 to 1000. Actor default and prefill are 3. The latest-flare endpoint returned one record on December 17, 2026, so a run saves at most one row. |

The CLI also accepts `--max-charge`, `--timeout`, `--memory` (512 to 1024), `--token`, `--output`, `--csv` and `--dry-run`.

## Output fields

| Field | Meaning |
| --- | --- |
| `begin_time` | UTC flare start time. |
| `begin_class` | GOES X-ray class at start. |
| `max_time` | UTC peak flux time. |
| `max_class` | GOES X-ray class at peak. |
| `max_ratio` | Peak ratio from the feed, `null` on the live sample row. |
| `max_ratio_time` | Ratio timestamp from the feed, `Unk` on the live sample row. |
| `max_xrlong` | Peak long-channel flux in W/m2 from the feed. |
| `end_time` | UTC flare end time. |
| `end_class` | GOES X-ray class at end. |
| `time_tag` | UTC observation timestamp. |
| `satellite` | GOES satellite number. |
| `current_class` | Current GOES X-ray class at observation time. |
| `current_ratio` | Current ratio from the feed. |
| `current_int_xrlong` | Current integrated long-channel value from the feed. |
| `source` | Constant `NOAA Space Weather Prediction Center`. |
| `scraped_at` | UTC ISO timestamp when the Actor built the row. |
| `flare_class_letter` | `A`, `B`, `C`, `M` or `X` parsed from `max_class`, else `null`. |
| `max_class_flux_wm2` | Peak flux in W/m2 computed from `max_class` on the standard class scale, else `null`. |
| `noaa_r_scale` | NOAA Radio Blackout scale `R0` to `R5` mapped from peak flux, else `null`. |
| `is_m_class_or_higher` | `true` when the class letter is `M` or `X`. |
| `is_x_class` | `true` when the class letter is `X`. |
| `duration_minutes` | Minutes from `begin_time` to `end_time` when both parse, else `null`. |
| `rise_minutes` | Minutes from `begin_time` to `max_time` when both parse, else `null`. |
| `decay_minutes` | Minutes from `max_time` to `end_time` when both parse, else `null`. |
| `freshness_minutes` | Minutes from `time_tag` to `scraped_at`, else `null`. |
| `satellite_label` | `GOES-<satellite>` when `satellite` is an integer, else `null`. |
| `event_key` | Stable `<satellite_label>:<begin_time>` key, else `null`. |
| `records_returned` | Number of rows in the run. |
| `highest_class` | Highest `max_class` by parsed flux in the run, else `null`. |
| `highest_r_scale` | Highest `noaa_r_scale` in the run, else `null`. |
| `x_class_count` | Rows with `is_x_class` true. |
| `m_class_or_higher_count` | Rows with `is_m_class_or_higher` true. |
| `total_duration_minutes` | Sum of known `duration_minutes` values. |
| `average_duration_minutes` | Mean of known `duration_minutes` values rounded to 2 decimals, or `null`. |
| `max_duration_minutes` | Largest known `duration_minutes` value, or `null`. |
| `min_duration_minutes` | Smallest known `duration_minutes` value, or `null`. |
| `latest_time_tag` | Latest valid `time_tag` in the run, or `null`. |
| `latest_scraped_at` | Latest valid `scraped_at` in the run, or `null`. |
| `satellite_count` | Distinct `satellite_label` values in the run. |

## Cost rule

The Free Apify plan charges $0.0025 per result ($2.50 per 1,000 results) plus a $0.00005 Actor Start event per GB of memory, minimum one event. Gold plans pay $0.002 per result ($2.00 per 1,000 from the Store page) and $0.00004 per start event; Diamond is $0.00175 per result. The starter computes `maxTotalChargeUsd` as `ceil(memory / 1024) * $0.00005 + min(maxResults, 1) * $0.0025`, sets `memory=512` so the start event is charged once, and prints the request with `--dry-run` before spending. Default input, `maxResults=20` and `maxResults=1000` all cap at `$0.00255` because the latest-flare endpoint returns one record. Apify charges only for rows actually saved.

## Limits and data quirks

The Actor sends `GET https://services.swpc.noaa.gov/json/goes/primary/xray-flares-latest.json` with a 90 second timeout, a descriptive User-Agent, redirects enabled and up to 4 attempts with linear backoff (2, 4 and 6 seconds) for transient errors. It maps 14 upstream keys, adds `source` and `scraped_at`, slices to `maxResults`, and saves each row to the dataset. The endpoint returned one record on December 17, 2026; `xray-flares-7-day.json` returned 33 rows on the same date but the Actor does not read it. When no response or no rows parse, the Actor logs a warning and finishes with zero rows (soft-fail). The live sample row had `max_ratio: null` and `max_ratio_time: "Unk"`. The starter's derived fields are local calculations, not official NOAA values.

## Data rights

The [National Weather Service disclaimer](https://www.weather.gov/disclaimer) says NWS web information is in the public domain unless specifically noted otherwise and may be used without charge for any lawful purpose provided you do not claim it as your own, imply NOAA or NWS endorsement or affiliation, or modify it and present it as official government material. The [NOAA SWPC NOAA Scales page](https://www.swpc.noaa.gov/noaa-scales-explanation) documents the R-scale thresholds. Preserve `source`, `scraped_at` and the run time with exports, label derived fields as starter calculations, and review current NOAA terms before redistributing. This is an independent MIT-licensed starter, not an official NOAA, NWS or Apify product.

## Files

- `python/noaa_space_weather_flares_cli.py` and `node/noaa_space_weather_flares_cli.mjs`: zero-dependency CLIs with `--max-results`, `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real input and one row from live run `KmK6G1KmzYqQunT68`
- `docs/starter-research.md`: live pricing, adjacent listings, upstream behavior, customer voice and verification notes
- `schema/`: input, dataset, output and actor snapshot JSON
- `llms.txt`: compact repository map
