"""Property checks over generated inputs: invariants that must hold
for every date, not just the named catalogue cases."""

import random
import unittest
from datetime import date, timedelta

from daterange import ParseError, parse
from daterange.parser import is_leap_year


class Properties(unittest.TestCase):
    def test_every_feb29_matches_leap_rule_sampled_years(self):
        for year in list(range(1, 10000, 37)) + [1900, 2000, 2100, 2400]:
            text = "%04d-02-29" % year
            if is_leap_year(year):
                self.assertEqual(parse(text)["leap_days"], 1, text)
            else:
                with self.assertRaises(ParseError) as caught:
                    parse(text)
                self.assertEqual(caught.exception.code, "BAD_DATE", text)

    def test_random_date_ranges_duration_equals_calendar_days(self):
        rng = random.Random(42)
        for _ in range(300):
            start = date(1, 1, 1) + timedelta(days=rng.randrange(0, 3600000))
            span = rng.randrange(0, 4000)
            end = start + timedelta(days=span)
            if end > date.max:
                continue
            r = parse("%s..%s" % (start.isoformat(), end.isoformat()))
            self.assertEqual(r["calendar_days"], span)
            self.assertEqual(r["duration_seconds"], span * 86400)

    def test_mutations_of_valid_input_never_crash(self):
        rng = random.Random(7)
        base = "2026-03-08 09:30:15[America/New_York]..2026-03-09"
        for _ in range(500):
            chars = list(base)
            for _ in range(rng.randrange(1, 4)):
                pos = rng.randrange(len(chars))
                chars[pos] = rng.choice("0123456789-:.[]/TZ+ abx\x00é")
            try:
                parse("".join(chars))
            except ParseError:
                pass  # coded rejection is fine; a crash is not

    def test_single_day_in_any_zone_lasts_23_to_25_hours(self):
        for zone in ("America/New_York", "Europe/London", "Asia/Jakarta",
                     "Pacific/Auckland", "Australia/Lord_Howe"):
            for month in range(1, 13):
                r = parse("2026-%02d-15[%s]" % (month, zone))
                hours = r["duration_seconds"] / 3600
                self.assertTrue(22.5 <= hours <= 25.5, (zone, month, hours))
