#!/usr/bin/env node
// Zero-dependency CLI starter for the NOAA Space Weather Flares Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/noaa_space_weather_flares_cli.mjs
//   node node/noaa_space_weather_flares_cli.mjs --max-results 1
//   node node/noaa_space_weather_flares_cli.mjs --output flare.json --csv flare.csv
//   node node/noaa_space_weather_flares_cli.mjs --dry-run

import { writeFileSync } from "node:fs";

const ACTOR_ID = "benthepythondev~noaa-space-weather-flares-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/noaa-space-weather-flares-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const DEFAULT_MAX_RESULTS = 3;
const MAX_RESULTS_LIMIT = 1000;
const SOURCE_ROW_LIMIT = 1;
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.0025;
const DEFAULT_MEMORY_MB = 512;
const MIN_MEMORY_MB = 512;
const MAX_MEMORY_MB = 1024;

const ACTOR_FIELDS = [
  "end_time",
  "max_time",
  "time_tag",
  "end_class",
  "max_class",
  "max_ratio",
  "satellite",
  "begin_time",
  "max_xrlong",
  "begin_class",
  "current_class",
  "current_ratio",
  "max_ratio_time",
  "current_int_xrlong",
  "source",
  "scraped_at",
];

const DERIVED_FIELDS = [
  "flare_class_letter",
  "max_class_flux_wm2",
  "noaa_r_scale",
  "is_m_class_or_higher",
  "is_x_class",
  "duration_minutes",
  "rise_minutes",
  "decay_minutes",
  "freshness_minutes",
  "satellite_label",
  "event_key",
  "records_returned",
  "highest_class",
  "highest_r_scale",
  "x_class_count",
  "m_class_or_higher_count",
  "total_duration_minutes",
  "average_duration_minutes",
  "max_duration_minutes",
  "min_duration_minutes",
  "latest_time_tag",
  "latest_scraped_at",
  "satellite_count",
];

const CSV_COLUMNS = [...ACTOR_FIELDS, ...DERIVED_FIELDS];

const INT_RE = /^[+-]?\d+$/;
const CLASS_RE = /^([ABCMX])\s*(\d+(?:\.\d+)?)$/i;
const TS_RE = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/;
const CLASS_EXPONENTS = { A: -8, B: -7, C: -6, M: -5, X: -4 };

function parseIntStrict(value) {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  if (typeof value === "number" && Number.isFinite(value)) return Math.trunc(value);
  if (typeof value === "string" && INT_RE.test(value.trim())) {
    return Number.parseInt(value.trim(), 10);
  }
  return null;
}

function buildInput(maxResults = DEFAULT_MAX_RESULTS) {
  const parsed = parseIntStrict(maxResults);
  const maxInt = parsed === null ? DEFAULT_MAX_RESULTS : parsed;
  return { maxResults: Math.max(1, Math.min(MAX_RESULTS_LIMIT, maxInt)) };
}

function maxRows(actorInput) {
  const limit = parseIntStrict(actorInput.maxResults);
  if (limit === null) return 0;
  return Math.min(Math.max(0, limit), SOURCE_ROW_LIMIT);
}

function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const rows = maxRows(actorInput);
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Number((startEvents * START_EVENT_USD + rows * RESULT_EVENT_USD).toFixed(6));
}

function buildRunUrl(maxChargeUsd = null, timeoutSecs = null, memoryMb = null, apiBase = API_BASE) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null) params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  if (timeoutSecs !== null) params.set("timeout", String(Number.parseInt(timeoutSecs, 10)));
  if (memoryMb !== null) params.set("memory", String(Number.parseInt(memoryMb, 10)));
  const query = params.toString();
  return `${apiBase}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

function round2(value) {
  const result = Math.floor(value * 100 + 0.5) / 100;
  return Number.isInteger(result) ? result : result;
}

function parseClass(value) {
  if (typeof value !== "string") return { letter: null, flux: null };
  const match = CLASS_RE.exec(value.trim());
  if (!match) return { letter: null, flux: null };
  const letter = match[1].toUpperCase();
  const magnitudeText = match[2];
  const flux = Number(`${magnitudeText}e${CLASS_EXPONENTS[letter]}`);
  if (!Number.isFinite(flux)) return { letter: null, flux: null };
  return { letter, flux };
}

function rScaleFromFlux(flux) {
  if (flux === null || flux === undefined) return null;
  for (const [threshold, name] of [
    [2e-3, "R5"],
    [1e-3, "R4"],
    [1e-4, "R3"],
    [5e-5, "R2"],
    [1e-5, "R1"],
  ]) {
    if (flux >= threshold) return name;
  }
  return "R0";
}

function parseTimestamp(value) {
  if (typeof value !== "string") return null;
  const text = value.trim();
  if (!text) return null;
  const match = TS_RE.exec(text);
  if (!match) return null;
  const [year, month, day, hour, minute, second] = match.slice(1, 7).map(Number);
  const check = new Date(Date.UTC(year, month - 1, day, hour, minute, second));
  if (
    check.getUTCFullYear() !== year ||
    check.getUTCMonth() !== month - 1 ||
    check.getUTCDate() !== day ||
    check.getUTCHours() !== hour ||
    check.getUTCMinutes() !== minute ||
    check.getUTCSeconds() !== second
  ) {
    return null;
  }
  const parsed = new Date(text);
  return Number.isNaN(parsed.getTime()) ? null : parsed;
}

function minutesBetween(start, end) {
  const startTs = parseTimestamp(start);
  const endTs = parseTimestamp(end);
  if (startTs === null || endTs === null) return null;
  const diff = (endTs.getTime() - startTs.getTime()) / 60000;
  if (diff < 0) return null;
  return round2(diff);
}

function satelliteLabel(value) {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  if (typeof value === "number") {
    if (!Number.isFinite(value) || !Number.isInteger(value)) return null;
    return `GOES-${value}`;
  }
  const text = String(value).trim();
  if (!text) return null;
  if (text.toUpperCase().startsWith("GOES-")) {
    const suffix = text.slice(5).trim();
    return INT_RE.test(suffix) ? `GOES-${Number.parseInt(suffix, 10)}` : null;
  }
  if (INT_RE.test(text)) return `GOES-${Number.parseInt(text, 10)}`;
  return null;
}

function eventKey(row) {
  const sat = satelliteLabel(row.satellite);
  const anchor = row.begin_time || row.max_time || row.time_tag;
  if (!sat || typeof anchor !== "string" || !anchor.trim()) return null;
  return `${sat}:${anchor.trim()}`;
}

function rowFields(row) {
  const parsed = parseClass(row.max_class);
  return {
    flare_class_letter: parsed.letter,
    max_class_flux_wm2: parsed.flux,
    noaa_r_scale: rScaleFromFlux(parsed.flux),
    is_m_class_or_higher: parsed.letter === "M" || parsed.letter === "X",
    is_x_class: parsed.letter === "X",
    duration_minutes: minutesBetween(row.begin_time, row.end_time),
    rise_minutes: minutesBetween(row.begin_time, row.max_time),
    decay_minutes: minutesBetween(row.max_time, row.end_time),
    freshness_minutes: (() => {
      const value = minutesBetween(row.time_tag, row.scraped_at);
      return value === null ? null : Math.max(0, value);
    })(),
    satellite_label: satelliteLabel(row.satellite),
    event_key: eventKey(row),
  };
}

function rScaleNumber(scale) {
  if (typeof scale !== "string" || !scale.startsWith("R")) return null;
  const suffix = scale.slice(1);
  return INT_RE.test(suffix) ? Number.parseInt(suffix, 10) : null;
}

function latestValue(rows, field) {
  let best = null;
  let bestText = null;
  for (const row of rows) {
    const ts = parseTimestamp(row[field]);
    if (ts === null) continue;
    const text = String(row[field]).trim();
    if (
      best === null ||
      ts.getTime() > best.getTime() ||
      (ts.getTime() === best.getTime() && text > bestText)
    ) {
      best = ts;
      bestText = text;
    }
  }
  return bestText;
}

function runStats(rows) {
  let highestClass = null;
  let highestFlux = null;
  for (const row of rows) {
    const parsed = parseClass(row.max_class);
    if (parsed.letter === null || parsed.flux === null) continue;
    if (highestFlux === null || parsed.flux > highestFlux) {
      highestFlux = parsed.flux;
      highestClass = row.max_class;
    }
  }
  const scales = rows
    .map((row) => rScaleNumber(row.noaa_r_scale))
    .filter((value) => value !== null);
  const durations = rows
    .map((row) => row.duration_minutes)
    .filter((value) => typeof value === "number" && Number.isFinite(value));
  const satellites = new Set(
    rows
      .map((row) => row.satellite_label)
      .filter((value) => value !== null && value !== undefined),
  );
  return {
    records_returned: rows.length,
    highest_class: highestClass,
    highest_r_scale: scales.length ? `R${Math.max(...scales)}` : null,
    x_class_count: rows.filter((row) => row.is_x_class === true).length,
    m_class_or_higher_count: rows.filter((row) => row.is_m_class_or_higher === true).length,
    total_duration_minutes: durations.length
      ? round2(durations.reduce((sum, value) => sum + value, 0))
      : 0,
    average_duration_minutes: durations.length
      ? round2(durations.reduce((sum, value) => sum + value, 0) / durations.length)
      : null,
    max_duration_minutes: durations.length ? round2(Math.max(...durations)) : null,
    min_duration_minutes: durations.length ? round2(Math.min(...durations)) : null,
    latest_time_tag: latestValue(rows, "time_tag"),
    latest_scraped_at: latestValue(rows, "scraped_at"),
    satellite_count: satellites.size,
  };
}

function normalizeRows(rows) {
  const raw = rows.filter((row) => row !== null && typeof row === "object" && !Array.isArray(row));
  const normalized = raw.map((row) => ({ ...row, ...rowFields(row) }));
  const stats = runStats(normalized);
  return normalized.map((row) => ({ ...row, ...stats }));
}

function csvCell(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (Array.isArray(value)) {
    return value
      .filter((item) => item !== null && item !== undefined)
      .map(csvCell)
      .join("; ");
  }
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function csvValue(text) {
  if (/[",\r\n]/.test(text)) return `"${text.replaceAll('"', '""')}"`;
  return text;
}

function writeCsv(rows, path) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    lines.push(CSV_COLUMNS.map((column) => csvValue(csvCell(row[column]))).join(","));
  }
  writeFileSync(path, `${lines.join("\n")}\n`, "utf8");
}

function summarize(rows) {
  if (!rows.length) return "0 flare records returned";
  const stats = runStats(rows);
  return (
    `${stats.records_returned} flare record(s), ` +
    `highest class ${stats.highest_class}, ` +
    `NOAA scale ${stats.highest_r_scale}`
  );
}

function parseArgs(argv) {
  const args = {
    maxResults: DEFAULT_MAX_RESULTS,
    maxCharge: null,
    timeout: null,
    memory: DEFAULT_MEMORY_MB,
    token: null,
    output: null,
    csvPath: null,
    dryRun: false,
  };
  const valueFlags = new Map([
    ["--max-results", "maxResults"],
    ["--max-charge", "maxCharge"],
    ["--timeout", "timeout"],
    ["--memory", "memory"],
    ["--token", "token"],
    ["--output", "output"],
    ["--csv", "csvPath"],
  ]);
  for (let i = 0; i < argv.length; i += 1) {
    const item = argv[i];
    if (item === "--dry-run") {
      args.dryRun = true;
      continue;
    }
    if (item === "--help" || item === "-h") {
      printHelp();
      process.exit(0);
    }
    if (!valueFlags.has(item)) {
      fail(`unknown option ${item}`);
    }
    const key = valueFlags.get(item);
    i += 1;
    if (i >= argv.length) fail(`${item} requires a value`);
    const raw = argv[i];
    if (["maxResults", "timeout", "memory"].includes(key)) {
      if (!/^-?\d+$/.test(raw)) fail(`${item} requires an integer`);
      args[key] = Number.parseInt(raw, 10);
    } else if (key === "maxCharge") {
      const num = Number(raw);
      if (!Number.isFinite(num)) fail(`${item} requires a number`);
      args[key] = num;
    } else {
      args[key] = raw;
    }
  }
  return args;
}

function printHelp() {
  console.log(
    [
      "Fetch NOAA GOES X-ray flares with the NOAA Space Weather Flares Scraper Apify Actor.",
      "",
      "Options:",
      "  --max-results N      Maximum records saved to the dataset, 1-1000 (default 3; the latest-flare endpoint returns one record)",
      "  --max-charge USD     Apify maxTotalChargeUsd cap; defaults to the computed worst case",
      "  --timeout SECS       Apify run timeout in seconds",
      "  --memory MB          Apify run memory in MB, 512-1024 (default 512)",
      "  --token TOKEN        Apify token (default: APIFY_TOKEN environment variable)",
      "  --output FILE        Write the full JSON rows to this file",
      "  --csv FILE           Write a flat CSV to this file",
      "  --dry-run            Print the request without calling Apify",
      "",
      `Actor page: ${PRODUCT_URL}`,
    ].join("\n"),
  );
}

function fail(message) {
  console.error(`Input error: ${message}`);
  process.exit(2);
}

async function fetchRows(actorInput, token, maxChargeUsd, timeoutSecs, memoryMb) {
  const url = buildRunUrl(maxChargeUsd, timeoutSecs, memoryMb);
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        "User-Agent": "starter-noaa-space-weather-flares-scraper/1.0",
      },
      body: JSON.stringify(actorInput),
    });
  } catch (error) {
    throw new Error(`Could not reach the Apify API: ${error.message}`);
  }
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`Apify API returned HTTP ${response.status}: ${text.slice(0, 500)}`);
  }
  let payload;
  try {
    payload = JSON.parse(text);
  } catch {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  if (!Array.isArray(payload)) {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  return payload;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.memory < MIN_MEMORY_MB || args.memory > MAX_MEMORY_MB) {
    fail(`--memory must be between ${MIN_MEMORY_MB} and ${MAX_MEMORY_MB}`);
  }
  const payload = buildInput(args.maxResults);
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!(cap > 0)) fail("--max-charge must be greater than 0");
  const url = buildRunUrl(cap, args.timeout, args.memory);
  if (args.dryRun) {
    console.log(
      JSON.stringify(
        {
          url,
          input: payload,
          max_total_charge_usd: cap,
          estimated_max_charge_usd: computedCap,
          estimated_max_rows: maxRows(payload),
          source_row_limit: SOURCE_ROW_LIMIT,
        },
        null,
        2,
      ),
    );
    return;
  }
  const token = args.token || process.env.APIFY_TOKEN || "";
  if (!token) {
    console.error(
      `Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`,
    );
    process.exit(2);
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, cap, args.timeout, args.memory);
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
  const normalized = normalizeRows(rows);
  if (args.output) {
    writeFileSync(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  }
  if (args.csvPath) {
    writeCsv(normalized, args.csvPath);
  }
  if (args.output || args.csvPath) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csvPath) console.error(`CSV: ${args.csvPath}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
}

await main();
