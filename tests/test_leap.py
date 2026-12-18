"""Leap years: the /4, /100, /400 rule at its boundaries."""

from helpers import Case


class LeapYears(Case):
    def test_41_2024_is_leap(self):
        self.ok("2024-02-29", leap_days=1)

    def test_42_2000_divisible_by_400_is_leap(self):
        self.ok("2000-02-29", leap_days=1)

    def test_43_1900_century_not_leap(self):
        self.err("1900-02-29", "BAD_DATE")

    def test_44_2100_century_not_leap(self):
        self.err("2100-02-29", "BAD_DATE")

    def test_45_2400_divisible_by_400_is_leap(self):
        self.ok("2400-02-29", leap_days=1)

    def test_46_2023_not_leap(self):
        self.err("2023-02-29", "BAD_DATE")

    def test_47_2026_not_leap(self):
        e = self.err("2026-02-29", "BAD_DATE")
        self.assertIn("not a leap year", e.message)

    def test_48_1900_feb28_to_mar1_one_day(self):
        self.ok("1900-02-28..1900-03-01", calendar_days=1, leap_days=0)

    def test_49_2000_feb28_to_mar1_two_days(self):
        self.ok("2000-02-28..2000-03-01", calendar_days=2, leap_days=1)

    def test_50_2024_feb28_to_mar1_two_days(self):
        self.ok("2024-02-28..2024-03-01", calendar_days=2, leap_days=1)

    def test_51_2023_feb28_to_mar1_one_day(self):
        self.ok("2023-02-28..2023-03-01", calendar_days=1, leap_days=0)

    def test_52_year_4_is_leap(self):
        self.ok("0004-02-29", leap_days=1)

    def test_53_year_100_century_not_leap(self):
        self.err("0100-02-29", "BAD_DATE")

    def test_54_year_400_is_leap(self):
        self.ok("0400-02-29", leap_days=1)

    def test_55_hour_inside_leap_day(self):
        self.ok("2024-02-29 12:00..2024-02-29 13:00",
                duration_seconds=3600)
