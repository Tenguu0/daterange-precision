"""CLI contract: JSON on stdout/exit 0, coded error on stderr/exit 2,
usage on stderr/exit 2, argv only (never stdin), one range per call."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout

from daterange.cli import main
from daterange import parse


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class Cli(unittest.TestCase):
    def test_success_json_exit_0(self):
        code, out, err = run(["2024-02-28..2024-03-01"])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(json.loads(out)["leap_days"], 1)

    def test_bad_input_coded_error_exit_2(self):
        code, out, err = run(["2026-02-29"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertTrue(err.startswith("ERROR BAD_DATE:"))

    def test_help_flag(self):
        code, out, _ = run(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("usage:", out)

    def test_no_argument_usage_exit_2(self):
        code, _, err = run([])
        self.assertEqual(code, 2)
        self.assertIn("ERROR USAGE:", err)

    def test_two_ranges_usage_exit_2(self):
        code, _, err = run(["2026-01-01..2026-01-02",
                            "2026-03-01..2026-03-02"])
        self.assertEqual(code, 2)
        self.assertIn("exactly one RANGE", err)

    def test_dangling_tz_flag_usage_exit_2(self):
        code, _, err = run(["2026-01-01..2026-01-02", "--tz"])
        self.assertEqual(code, 2)
        self.assertIn("--tz needs a value", err)

    def test_unknown_flag_usage_exit_2(self):
        code, _, err = run(["2026-01-01", "--bogus"])
        self.assertEqual(code, 2)
        self.assertIn("unknown option", err)

    def test_tz_flag_applies_to_bare_ends(self):
        code, out, _ = run(["2026-01-15", "--tz", "Asia/Jakarta"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["start_utc"], "2026-01-14T17:00:00Z")
        self.assertEqual(data["start_tz"], "Asia/Jakarta")

    def test_tz_flag_offset_and_equals_form(self):
        code, out, _ = run(["2026-01-15", "--tz=+07:00"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["start_tz"], "+07:00")

    def test_tz_flag_unknown_zone_coded_error(self):
        code, _, err = run(["2026-01-15", "--tz", "Asia/Jakart"])
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("ERROR UNKNOWN_TIMEZONE:"))

    def test_explicit_zone_beats_tz_flag(self):
        r = parse("2026-01-15[UTC]", default_tz="Asia/Jakarta")
        self.assertEqual(r["start_utc"], "2026-01-15T00:00:00Z")

    def test_plan_case_35_mixed_default_and_named_zone(self):
        r = parse("2026-03-07..2026-03-09[America/New_York]")
        self.assertEqual([t["type"] for t in r["dst_transitions"]],
                         ["spring-forward"])

    def test_plan_case_36_mixed_default_and_named_zone_fall(self):
        r = parse("2026-10-31..2026-11-02[America/New_York]")
        self.assertEqual([t["type"] for t in r["dst_transitions"]],
                         ["fall-back"])
