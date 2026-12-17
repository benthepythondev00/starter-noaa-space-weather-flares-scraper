import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import noaa_space_weather_flares_cli as cli  # noqa: E402

RAW_ROWS = [
    {
        "end_time": "2026-12-16T12:29:00Z",
        "max_time": "2026-12-16T12:24:00Z",
        "time_tag": "2026-12-17T05:24:00Z",
        "end_class": "B2.9",
        "max_class": "B3.6",
        "max_ratio": None,
        "satellite": 18,
        "begin_time": "2026-12-16T12:18:00Z",
        "max_xrlong": 3.680715963128023e-7,
        "begin_class": "B2.5",
        "current_class": "B2.8",
        "current_ratio": 0.03165618954635631,
        "max_ratio_time": "Unk",
        "current_int_xrlong": 0.00023979932302609086,
        "source": "NOAA Space Weather Prediction Center",
        "scraped_at": "2026-12-17T05:27:35.450237+00:00",
    },
    {
        "end_time": "2026-12-15T01:40:00Z",
        "max_time": "2026-12-15T01:10:00Z",
        "time_tag": "2026-12-15T02:00:00Z",
        "end_class": "M2.0",
        "max_class": "M5.2",
        "max_ratio": 0.5,
        "satellite": 18,
        "begin_time": "2026-12-15T01:00:00Z",
        "max_xrlong": 5.2e-5,
        "begin_class": "M1.0",
        "current_class": "M2.0",
        "current_ratio": 0.2,
        "max_ratio_time": "2026-12-15T01:09:00Z",
        "current_int_xrlong": 1.0e-5,
        "source": "NOAA Space Weather Prediction Center",
        "scraped_at": "2026-12-15T02:05:00Z",
    },
    {
        "end_time": "2026-12-14T10:20:00Z",
        "max_time": "2026-12-14T10:02:00Z",
        "time_tag": "2026-12-14T11:00:00Z",
        "end_class": "X1.0",
        "max_class": "X12.5",
        "max_ratio": 0.8,
        "satellite": 17,
        "begin_time": "2026-12-14T10:00:00Z",
        "max_xrlong": 1.25e-3,
        "begin_class": "X1.0",
        "current_class": "X1.0",
        "current_ratio": 0.4,
        "max_ratio_time": "2026-12-14T10:01:00Z",
        "current_int_xrlong": 1.0e-4,
        "source": "NOAA Space Weather Prediction Center",
        "scraped_at": "2026-12-14T11:02:00Z",
    },
]

INCOMPLETE_ROW = {
    "end_time": "Unk",
    "max_time": "",
    "time_tag": "not-time",
    "end_class": None,
    "max_class": "Z9.9",
    "max_ratio": None,
    "satellite": "nan",
    "begin_time": "2026-02-30T00:00:00Z",
    "max_xrlong": None,
    "begin_class": None,
    "current_class": None,
    "current_ratio": None,
    "max_ratio_time": "Unk",
    "current_int_xrlong": None,
    "source": "NOAA Space Weather Prediction Center",
    "scraped_at": "not-a-timestamp",
}


class NoaaFlaresStarterTests(unittest.TestCase):
    def test_build_input_defaults_and_clamping(self) -> None:
        self.assertEqual(cli.build_input(), {"maxResults": 3})
        self.assertEqual(cli.build_input(5000), {"maxResults": 1000})
        self.assertEqual(cli.build_input(0), {"maxResults": 1})
        self.assertEqual(cli.build_input(" 20 "), {"maxResults": 20})
        self.assertEqual(cli.build_input("not-a-number"), {"maxResults": 3})
        self.assertEqual(cli.build_input("-4"), {"maxResults": 1})
        self.assertEqual(cli.build_input(None), {"maxResults": 3})
        self.assertEqual(cli.build_input(True), {"maxResults": 3})

    def test_estimate_cap_and_run_url(self) -> None:
        default = cli.build_input()
        self.assertEqual(cli.max_rows(default), 1)
        self.assertAlmostEqual(cli.estimate_cap(default), 0.00255, places=6)
        twenty = cli.build_input(20)
        self.assertEqual(cli.max_rows(twenty), 1)
        self.assertAlmostEqual(cli.estimate_cap(twenty), 0.00255, places=6)
        maximum = cli.build_input(1000)
        self.assertEqual(cli.max_rows(maximum), 1)
        self.assertAlmostEqual(cli.estimate_cap(maximum), 0.00255, places=6)
        self.assertAlmostEqual(
            cli.estimate_cap(default, memory_mb=2048),
            0.0026,
            places=6,
        )
        url = cli.build_run_url(max_charge_usd=0.00255, memory_mb=512, timeout_secs=120)
        self.assertIn(
            "/acts/benthepythondev~noaa-space-weather-flares-scraper/run-sync-get-dataset-items?",
            url,
        )
        self.assertIn("maxTotalChargeUsd=0.00255", url)
        self.assertIn("timeout=120", url)
        self.assertIn("memory=512", url)

    def test_parse_class_and_r_scale(self) -> None:
        letter, magnitude, flux = cli.parse_class("B3.6")
        self.assertEqual(letter, "B")
        self.assertAlmostEqual(magnitude, 3.6, places=6)
        self.assertAlmostEqual(flux, 3.6e-7, places=12)
        self.assertEqual(cli.r_scale_from_flux(flux), "R0")
        self.assertEqual(cli.parse_class("m1.0")[0], "M")
        self.assertAlmostEqual(cli.parse_class("M1.0")[2], 1e-5, places=12)
        self.assertEqual(cli.r_scale_from_flux(1e-5), "R1")
        self.assertEqual(cli.r_scale_from_flux(4.9e-5), "R1")
        self.assertEqual(cli.r_scale_from_flux(5e-5), "R2")
        self.assertEqual(cli.r_scale_from_flux(1e-4), "R3")
        self.assertEqual(cli.r_scale_from_flux(1e-3), "R4")
        self.assertEqual(cli.r_scale_from_flux(2e-3), "R5")
        self.assertIsNone(cli.r_scale_from_flux(None))
        for bad in (None, "", "  ", "Z9.9", "B", "3.6", "M", 18, {"class": "X1.0"}):
            self.assertEqual(cli.parse_class(bad), (None, None, None), bad)

    def test_time_and_presence_helpers(self) -> None:
        self.assertEqual(cli.parse_timestamp("2026-12-17T05:24:00Z").isoformat(), "2026-12-17T05:24:00+00:00")
        self.assertEqual(
            cli.parse_timestamp("2026-12-17T07:24:00+02:00").isoformat(),
            "2026-12-17T05:24:00+00:00",
        )
        for bad in (None, "", "Unk", "not-time", "2026-02-30T00:00:00Z", "2026-12-17", 123):
            self.assertIsNone(cli.parse_timestamp(bad), bad)
        self.assertEqual(
            cli.minutes_between("2026-12-16T12:18:00Z", "2026-12-16T12:29:00Z"),
            11,
        )
        self.assertIsNone(cli.minutes_between("2026-12-16T12:29:00Z", "2026-12-16T12:18:00Z"))
        self.assertIsNone(cli.minutes_between("Unk", "2026-12-16T12:18:00Z"))
        self.assertEqual(
            cli.minutes_between("2026-12-17T05:24:00Z", "2026-12-17T05:27:35.450237+00:00"),
            3.59,
        )
        self.assertEqual(cli.satellite_label(18), "GOES-18")
        self.assertEqual(cli.satellite_label("18"), "GOES-18")
        self.assertEqual(cli.satellite_label("goes-17"), "GOES-17")
        for bad in (None, "", "  ", "nan", 18.5, True):
            self.assertIsNone(cli.satellite_label(bad), bad)
        self.assertEqual(
            cli.event_key({"satellite": 18, "begin_time": "2026-12-16T12:18:00Z"}),
            "GOES-18:2026-12-16T12:18:00Z",
        )
        self.assertIsNone(cli.event_key({"satellite": "nan", "begin_time": "2026-12-16T12:18:00Z"}))

    def test_normalize_rows_adds_derived_fields_and_run_stats(self) -> None:
        rows = cli.normalize_rows(RAW_ROWS)
        self.assertEqual(len(rows), 3)
        first = rows[0]
        self.assertEqual(first["flare_class_letter"], "B")
        self.assertAlmostEqual(first["max_class_flux_wm2"], 3.6e-7, places=12)
        self.assertEqual(first["noaa_r_scale"], "R0")
        self.assertFalse(first["is_m_class_or_higher"])
        self.assertFalse(first["is_x_class"])
        self.assertEqual(first["duration_minutes"], 11)
        self.assertEqual(first["rise_minutes"], 6)
        self.assertEqual(first["decay_minutes"], 5)
        self.assertEqual(first["freshness_minutes"], 3.59)
        self.assertEqual(first["satellite_label"], "GOES-18")
        self.assertEqual(first["event_key"], "GOES-18:2026-12-16T12:18:00Z")
        second = rows[1]
        self.assertEqual(second["noaa_r_scale"], "R2")
        self.assertTrue(second["is_m_class_or_higher"])
        self.assertFalse(second["is_x_class"])
        self.assertEqual(second["duration_minutes"], 40)
        self.assertEqual(second["freshness_minutes"], 5)
        third = rows[2]
        self.assertEqual(third["noaa_r_scale"], "R4")
        self.assertTrue(third["is_x_class"])
        self.assertEqual(third["duration_minutes"], 20)
        self.assertEqual(third["freshness_minutes"], 2)
        self.assertEqual(first["records_returned"], 3)
        self.assertEqual(first["highest_class"], "X12.5")
        self.assertEqual(first["highest_r_scale"], "R4")
        self.assertEqual(first["x_class_count"], 1)
        self.assertEqual(first["m_class_or_higher_count"], 2)
        self.assertEqual(first["total_duration_minutes"], 71)
        self.assertAlmostEqual(first["average_duration_minutes"], 23.67, places=2)
        self.assertEqual(first["max_duration_minutes"], 40)
        self.assertEqual(first["min_duration_minutes"], 11)
        self.assertEqual(first["latest_time_tag"], "2026-12-17T05:24:00Z")
        self.assertEqual(first["latest_scraped_at"], "2026-12-17T05:27:35.450237+00:00")
        self.assertEqual(first["satellite_count"], 2)
        self.assertEqual(cli.normalize_rows([]), [])

    def test_incomplete_row_degrades_to_nulls(self) -> None:
        edge = cli.normalize_rows([INCOMPLETE_ROW])[0]
        self.assertIsNone(edge["flare_class_letter"])
        self.assertIsNone(edge["max_class_flux_wm2"])
        self.assertIsNone(edge["noaa_r_scale"])
        self.assertFalse(edge["is_m_class_or_higher"])
        self.assertFalse(edge["is_x_class"])
        self.assertIsNone(edge["duration_minutes"])
        self.assertIsNone(edge["rise_minutes"])
        self.assertIsNone(edge["decay_minutes"])
        self.assertIsNone(edge["freshness_minutes"])
        self.assertIsNone(edge["satellite_label"])
        self.assertIsNone(edge["event_key"])
        self.assertEqual(edge["records_returned"], 1)
        self.assertIsNone(edge["highest_class"])
        self.assertIsNone(edge["highest_r_scale"])
        self.assertEqual(edge["total_duration_minutes"], 0)
        self.assertIsNone(edge["average_duration_minutes"])
        self.assertIsNone(edge["max_duration_minutes"])
        self.assertIsNone(edge["min_duration_minutes"])
        self.assertIsNone(edge["latest_time_tag"])
        self.assertIsNone(edge["latest_scraped_at"])
        self.assertEqual(edge["satellite_count"], 0)

    def test_csv_output(self) -> None:
        rows = cli.normalize_rows(RAW_ROWS)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "flares.csv"
            cli.write_csv(rows, str(path))
            with path.open(encoding="utf-8", newline="") as handle:
                parsed = list(csv.DictReader(handle))
        self.assertEqual(len(parsed), 3)
        self.assertEqual(
            list(parsed[0].keys()),
            cli.ACTOR_FIELDS + cli.DERIVED_FIELDS,
        )
        self.assertEqual(parsed[0]["max_class"], "B3.6")
        self.assertEqual(parsed[0]["noaa_r_scale"], "R0")
        self.assertEqual(parsed[0]["is_x_class"], "false")
        self.assertEqual(parsed[0]["duration_minutes"], "11")
        self.assertEqual(parsed[0]["freshness_minutes"], "3.59")
        self.assertEqual(parsed[0]["satellite_label"], "GOES-18")
        self.assertEqual(parsed[0]["source"], "NOAA Space Weather Prediction Center")
        edge = cli.normalize_rows([INCOMPLETE_ROW])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "edge.csv"
            cli.write_csv(edge, str(path))
            with path.open(encoding="utf-8", newline="") as handle:
                parsed_edge = list(csv.DictReader(handle))
        self.assertEqual(parsed_edge[0]["max_class_flux_wm2"], "")
        self.assertEqual(parsed_edge[0]["is_x_class"], "false")

    def test_cli_dry_run_matches_python_and_node(self) -> None:
        args = [
            "--max-results",
            "20",
            "--max-charge",
            "0.02",
            "--timeout",
            "120",
            "--dry-run",
        ]
        py = subprocess.run(
            [sys.executable, "python/noaa_space_weather_flares_cli.py", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        node = subprocess.run(
            ["node", "node/noaa_space_weather_flares_cli.mjs", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        py_payload = json.loads(py.stdout)
        node_payload = json.loads(node.stdout)
        self.assertEqual(py_payload, node_payload)
        self.assertEqual(py_payload["input"], {"maxResults": 20})
        self.assertAlmostEqual(py_payload["max_total_charge_usd"], 0.02, places=6)
        self.assertAlmostEqual(py_payload["estimated_max_charge_usd"], 0.00255, places=6)
        self.assertEqual(py_payload["estimated_max_rows"], 1)
        self.assertEqual(py_payload["source_row_limit"], 1)
        self.assertIn("memory=512", py_payload["url"])
        self.assertIn("maxTotalChargeUsd=0.02000", py_payload["url"])
        self.assertIn("timeout=120", py_payload["url"])

    def test_cli_default_dry_run_cap_and_invalid_input(self) -> None:
        for cmd in (
            [sys.executable, "python/noaa_space_weather_flares_cli.py", "--dry-run"],
            ["node", "node/noaa_space_weather_flares_cli.mjs", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=True)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["input"], {"maxResults": 3})
            self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00255, places=6)
            self.assertEqual(payload["estimated_max_rows"], 1)
        for cmd in (
            [
                sys.executable,
                "python/noaa_space_weather_flares_cli.py",
                "--max-results",
                "1000",
                "--dry-run",
            ],
            [
                "node",
                "node/noaa_space_weather_flares_cli.mjs",
                "--max-results",
                "1000",
                "--dry-run",
            ],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=True)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["input"], {"maxResults": 1000})
            self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00255, places=6)
            self.assertEqual(payload["estimated_max_rows"], 1)
        for cmd in (
            [
                sys.executable,
                "python/noaa_space_weather_flares_cli.py",
                "--memory",
                "256",
                "--dry-run",
            ],
            ["node", "node/noaa_space_weather_flares_cli.mjs", "--memory", "256", "--dry-run"],
            [
                sys.executable,
                "python/noaa_space_weather_flares_cli.py",
                "--max-charge",
                "0",
                "--dry-run",
            ],
            ["node", "node/noaa_space_weather_flares_cli.mjs", "--max-charge", "0", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("Input error", result.stderr)

    def test_sample_output_and_snapshot_contract(self) -> None:
        sample = json.loads((ROOT / "examples/sample-output.json").read_text(encoding="utf-8"))
        self.assertEqual(sample, cli.normalize_rows(RAW_ROWS[:1]))
        sample_input = json.loads((ROOT / "examples/sample-input.json").read_text(encoding="utf-8"))
        self.assertEqual(sample_input, {"maxResults": 3})
        snapshot = json.loads((ROOT / "schema/actor-snapshot.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["actor"]["id"], "U9SmAxziJPKjUGXrn")
        self.assertEqual(snapshot["actor"]["fullName"], "benthepythondev/noaa-space-weather-flares-scraper")
        self.assertEqual(snapshot["actor"]["title"], "NOAA Space Weather Flares Scraper")
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["FREE"], 0.0025, places=7)
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["GOLD"], 0.002, places=7)
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["DIAMOND"], 0.00175, places=7)
        self.assertAlmostEqual(snapshot["pricing"]["apify-actor-start"]["FREE"], 0.00005, places=7)
        self.assertEqual(snapshot["storeOffer"], "from $2.00 / 1,000 results")
        self.assertEqual(snapshot["sampleRun"]["runId"], "KmK6G1KmzYqQunT68")
        self.assertEqual(snapshot["sampleRun"]["datasetId"], "k8cR1W3Dk15IeT2QD")
        self.assertEqual(snapshot["sampleRun"]["rows"], 1)
        self.assertEqual(snapshot["sampleRun"]["buildNumber"], "1.0.2")
        self.assertEqual(snapshot["latestBuild"]["buildId"], "Q3YHFNAuGPhD5VIxO")
        self.assertEqual(snapshot["defaultRunOptions"]["memoryMbytes"], 512)
        self.assertEqual(snapshot["verifiedAt"], "2026-12-17")

    def test_schema_copies_are_valid(self) -> None:
        input_schema = json.loads((ROOT / "schema/input-schema.json").read_text(encoding="utf-8"))
        self.assertEqual(input_schema["properties"]["maxResults"]["default"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["prefill"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["minimum"], 1)
        self.assertEqual(input_schema["properties"]["maxResults"]["maximum"], 1000)
        self.assertEqual(input_schema["required"], [])
        dataset_schema = json.loads((ROOT / "schema/dataset-schema.json").read_text(encoding="utf-8"))
        fields = dataset_schema["views"]["overview"]["transformation"]["fields"]
        self.assertEqual(
            fields,
            [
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
            ],
        )
        output_schema = json.loads((ROOT / "schema/output-schema.json").read_text(encoding="utf-8"))
        self.assertIn("results", output_schema["properties"])

    def test_readme_and_skill_contract(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "https://apify.com/benthepythondev/noaa-space-weather-flares-scraper",
            "python/noaa_space_weather_flares_cli.py",
            "node/noaa_space_weather_flares_cli.mjs",
            "maxTotalChargeUsd",
            "maxResults",
            "services.swpc.noaa.gov/json/goes/primary/xray-flares-latest.json",
            "B3.6",
            "R0",
            "noaa_r_scale",
            "duration_minutes",
            "0.00255",
            "GOES-18",
            "KmK6G1KmzYqQunT68",
        ):
            self.assertIn(needle, readme)
        self.assertNotIn("\u2014", readme)
        self.assertNotIn("\u2013", readme)
        skill = (ROOT / "skills/noaa-space-weather-flares-scraper-starter/SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertTrue(skill.startswith("---\nname: noaa-space-weather-flares-scraper-starter\n"))
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("NOAA Space Weather Flares", llms)
        self.assertIn("maxResults", llms)
        self.assertIn("noaa_r_scale", llms)
        self.assertIn("services.swpc.noaa.gov", llms)


if __name__ == "__main__":
    unittest.main()
