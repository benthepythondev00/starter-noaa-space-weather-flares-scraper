#!/usr/bin/env python3
"""Zero-dependency CLI starter for the NOAA Space Weather Flares Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/noaa_space_weather_flares_cli.py
    python3 python/noaa_space_weather_flares_cli.py --max-results 1
    python3 python/noaa_space_weather_flares_cli.py --output flare.json --csv flare.csv
    python3 python/noaa_space_weather_flares_cli.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~noaa-space-weather-flares-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/noaa-space-weather-flares-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
DEFAULT_MAX_RESULTS = 3
MAX_RESULTS_LIMIT = 1000
SOURCE_ROW_LIMIT = 1
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.0025
DEFAULT_MEMORY_MB = 512
MIN_MEMORY_MB = 512
MAX_MEMORY_MB = 1024
SOURCE_URL = "https://services.swpc.noaa.gov/json/goes/primary/xray-flares-latest.json"

ACTOR_FIELDS = [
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
]

DERIVED_FIELDS = [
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
]

CSV_COLUMNS = ACTOR_FIELDS + DERIVED_FIELDS

INT_RE = re.compile(r"^[+-]?\d+$")
CLASS_RE = re.compile(r"^([ABCMX])\s*(\d+(?:\.\d+)?)$", re.IGNORECASE)
TS_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$"
)
CLASS_EXPONENTS = {"A": -8, "B": -7, "C": -6, "M": -5, "X": -4}
R_SCALE_NAMES = {
    "R0": "none",
    "R1": "minor",
    "R2": "moderate",
    "R3": "strong",
    "R4": "severe",
    "R5": "extreme",
}


def parse_int(value: Any) -> Optional[int]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        if INT_RE.match(text):
            return int(text)
    return None


def build_input(max_results: Any = DEFAULT_MAX_RESULTS) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    parsed = parse_int(max_results)
    max_int = DEFAULT_MAX_RESULTS if parsed is None else parsed
    return {"maxResults": max(1, min(MAX_RESULTS_LIMIT, max_int))}


def max_rows(actor_input: Dict[str, Any]) -> int:
    """The latest-flare endpoint returns one record, so a run saves at most one row."""
    limit = parse_int(actor_input.get("maxResults"))
    if limit is None:
        limit = 0
    return min(max(0, limit), SOURCE_ROW_LIMIT)


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start events plus at most one result row."""
    rows = max_rows(actor_input)
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + rows * RESULT_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def _round2(value: float) -> Any:
    result = math.floor(value * 100 + 0.5) / 100
    return int(result) if float(result).is_integer() else result


def parse_class(value: Any) -> Tuple[Optional[str], Optional[float], Optional[float]]:
    """Split a GOES flare class such as B3.6 into letter, magnitude and W/m2 flux."""
    if not isinstance(value, str):
        return None, None, None
    match = CLASS_RE.match(value.strip())
    if not match:
        return None, None, None
    letter = match.group(1).upper()
    magnitude_text = match.group(2)
    magnitude = float(magnitude_text)
    if math.isnan(magnitude) or math.isinf(magnitude):
        return None, None, None
    flux = float(f"{magnitude_text}e{CLASS_EXPONENTS[letter]}")
    return letter, magnitude, flux


def r_scale_from_flux(flux: Optional[float]) -> Optional[str]:
    """Map peak X-ray flux to the NOAA Radio Blackout R-scale (R0 to R5)."""
    if flux is None:
        return None
    for threshold, name in (
        (2e-3, "R5"),
        (1e-3, "R4"),
        (1e-4, "R3"),
        (5e-5, "R2"),
        (1e-5, "R1"),
    ):
        if flux >= threshold:
            return name
    return "R0"


def parse_timestamp(value: Any) -> Optional[datetime]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or not TS_RE.match(text):
        return None
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def minutes_between(start: Any, end: Any) -> Optional[Any]:
    start_ts = parse_timestamp(start)
    end_ts = parse_timestamp(end)
    if start_ts is None or end_ts is None:
        return None
    diff = (end_ts - start_ts).total_seconds() / 60.0
    if diff < 0:
        return None
    return _round2(diff)


def satellite_label(value: Any) -> Optional[str]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value) or not value.is_integer()):
            return None
        number = int(value)
        return f"GOES-{number}"
    text = str(value).strip()
    if not text:
        return None
    if text.upper().startswith("GOES-"):
        suffix = text[5:].strip()
        return f"GOES-{int(suffix)}" if INT_RE.match(suffix) else None
    if INT_RE.match(text):
        return f"GOES-{int(text)}"
    return None


def event_key(row: Dict[str, Any]) -> Optional[str]:
    sat = satellite_label(row.get("satellite"))
    anchor = row.get("begin_time") or row.get("max_time") or row.get("time_tag")
    if not sat or not isinstance(anchor, str) or not anchor.strip():
        return None
    return f"{sat}:{anchor.strip()}"


def _row_fields(row: Dict[str, Any]) -> Dict[str, Any]:
    letter, _magnitude, flux = parse_class(row.get("max_class"))
    return {
        "flare_class_letter": letter,
        "max_class_flux_wm2": flux,
        "noaa_r_scale": r_scale_from_flux(flux),
        "is_m_class_or_higher": letter in ("M", "X"),
        "is_x_class": letter == "X",
        "duration_minutes": minutes_between(row.get("begin_time"), row.get("end_time")),
        "rise_minutes": minutes_between(row.get("begin_time"), row.get("max_time")),
        "decay_minutes": minutes_between(row.get("max_time"), row.get("end_time")),
        "freshness_minutes": _freshness(row.get("time_tag"), row.get("scraped_at")),
        "satellite_label": satellite_label(row.get("satellite")),
        "event_key": event_key(row),
    }


def _freshness(time_tag: Any, scraped_at: Any) -> Optional[Any]:
    value = minutes_between(time_tag, scraped_at)
    if value is None:
        return None
    return max(0, value)


def _r_scale_number(scale: Any) -> Optional[int]:
    if not isinstance(scale, str) or not scale.startswith("R"):
        return None
    suffix = scale[1:]
    if not INT_RE.match(suffix):
        return None
    return int(suffix)


def run_stats(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    parsed = [(row, parse_class(row.get("max_class"))) for row in rows]
    highest_class = None
    highest_flux: Optional[float] = None
    for row, (letter, _magnitude, flux) in parsed:
        if letter is None or flux is None:
            continue
        if highest_flux is None or flux > highest_flux:
            highest_flux = flux
            highest_class = row.get("max_class")
    scales = [
        value
        for value in (_r_scale_number(row.get("noaa_r_scale")) for row in rows)
        if value is not None
    ]
    durations = [
        value
        for value in (row.get("duration_minutes") for row in rows)
        if isinstance(value, (int, float)) and not isinstance(value, bool)
    ]
    time_tags = [
        (parse_timestamp(row.get("time_tag")), str(row.get("time_tag")).strip())
        for row in rows
        if parse_timestamp(row.get("time_tag")) is not None
    ]
    scraped = [
        (parse_timestamp(row.get("scraped_at")), str(row.get("scraped_at")).strip())
        for row in rows
        if parse_timestamp(row.get("scraped_at")) is not None
    ]
    latest_time_tag = max(time_tags, key=lambda pair: (pair[0], pair[1]))[1] if time_tags else None
    latest_scraped_at = max(scraped, key=lambda pair: (pair[0], pair[1]))[1] if scraped else None
    satellites = {
        label
        for label in (satellite_label(row.get("satellite")) for row in rows)
        if label is not None
    }
    average = _round2(sum(durations) / len(durations)) if durations else None
    return {
        "records_returned": len(rows),
        "highest_class": highest_class,
        "highest_r_scale": f"R{max(scales)}" if scales else None,
        "x_class_count": sum(1 for row in rows if row.get("is_x_class") is True),
        "m_class_or_higher_count": sum(
            1 for row in rows if row.get("is_m_class_or_higher") is True
        ),
        "total_duration_minutes": _round2(sum(durations)) if durations else 0,
        "average_duration_minutes": average,
        "max_duration_minutes": _round2(max(durations)) if durations else None,
        "min_duration_minutes": _round2(min(durations)) if durations else None,
        "latest_time_tag": latest_time_tag,
        "latest_scraped_at": latest_scraped_at,
        "satellite_count": len(satellites),
    }


def normalize_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep every Actor field and add derived flare fields plus run totals."""
    raw = [row for row in rows if isinstance(row, dict)]
    normalized = [{**row, **_row_fields(row)} for row in raw]
    stats = run_stats(normalized)
    return [{**row, **stats} for row in normalized]


def normalize_row(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    rows = normalize_rows([row])
    return rows[0] if rows else None


def _csv_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return "; ".join(_csv_cell(item) for item in value if item is not None)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CSV_COLUMNS)
        for row in rows:
            writer.writerow([_csv_cell(row.get(column)) for column in CSV_COLUMNS])


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(
        max_charge_usd=max_charge_usd,
        timeout_secs=timeout_secs,
        memory_mb=memory_mb,
    )
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-noaa-space-weather-flares-scraper/1.0",
        },
    )
    try:
        with urlopen(request, timeout=900) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 flare records returned"
    stats = run_stats(rows)
    parts = [
        f"{stats['records_returned']} flare record(s)",
        f"highest class {stats['highest_class']}",
        f"NOAA scale {stats['highest_r_scale']}",
    ]
    return ", ".join(parts)


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch NOAA GOES X-ray flares with the NOAA Space Weather Flares Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=DEFAULT_MAX_RESULTS,
        help="Maximum records saved to the dataset, 1-1000 (default 3; the latest-flare endpoint returns one record)",
    )
    parser.add_argument(
        "--max-charge",
        type=float,
        default=None,
        help="Apify maxTotalChargeUsd cap; defaults to the computed worst case",
    )
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument(
        "--memory",
        type=int,
        default=DEFAULT_MEMORY_MB,
        help="Apify run memory in MB, 512-1024 (default 512)",
    )
    parser.add_argument(
        "--token",
        default=None,
        help="Apify token (default: APIFY_TOKEN environment variable)",
    )
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the request without calling Apify",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < MIN_MEMORY_MB or args.memory > MAX_MEMORY_MB:
        print(
            f"Input error: --memory must be between {MIN_MEMORY_MB} and {MAX_MEMORY_MB}",
            file=sys.stderr,
        )
        return 2
    payload = build_input(max_results=args.max_results)
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if cap <= 0:
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "url": url,
                    "input": payload,
                    "max_total_charge_usd": cap,
                    "estimated_max_charge_usd": computed_cap,
                    "estimated_max_rows": max_rows(payload),
                    "source_row_limit": SOURCE_ROW_LIMIT,
                },
                indent=2,
            )
        )
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(
            f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.",
            file=sys.stderr,
        )
        return 2
    try:
        rows = fetch(
            payload,
            token,
            max_charge_usd=cap,
            timeout_secs=args.timeout,
            memory_mb=args.memory,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = normalize_rows(rows)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
