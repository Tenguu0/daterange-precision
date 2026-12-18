"""Happy path: ordinary ranges a user would actually type."""

from helpers import Case


class HappyPath(Case):
    def test_01_month_range_30_days_utc_default(self):
        self.ok("2026-01-01..2026-01-31", calendar_days=30,
                duration_seconds=30 * 86400, start_tz="UTC", end_tz="UTC",
                start_utc="2026-01-01T00:00:00Z",
                end_utc="2026-01-31T00:00:00Z")

    def test_02_february_non_leap_28_days(self):
        self.ok("2026-02-01..2026-03-01", calendar_days=28, leap_days=0)

    def test_03_single_date_is_whole_day(self):
        self.ok("2026-06-15", calendar_days=1, duration_seconds=86400,
                start_utc="2026-06-15T00:00:00Z",
                end_utc="2026-06-16T00:00:00Z")

    def test_04_crossing_new_year(self):
        self.ok("2026-12-31..2027-01-01", calendar_days=1)

    def test_05_year_2000_has_366_days(self):
        self.ok("2000-01-01..2001-01-01", calendar_days=366, leap_days=1)

    def test_06_leap_day_single(self):
        self.ok("2024-02-29", calendar_days=1, leap_days=1)

    def test_07_datetime_range_seconds(self):
        self.ok("2026-01-01 10:00..2026-01-01 12:30",
                duration_seconds=9000, calendar_days=0)

    def test_08_to_separator(self):
        self.ok("2026-03-08 09:00 to 2026-03-08 17:00",
                duration_seconds=8 * 3600)

    def test_09_dash_separator_with_spaces(self):
        self.ok("2026-01-01 - 2026-01-02", calendar_days=1)

    def test_10_zero_range_is_valid(self):
        self.ok("2026-06-01..2026-06-01", duration_seconds=0,
                calendar_days=0)

    def test_11_earliest_year(self):
        self.ok("0001-01-01..0001-01-02", calendar_days=1,
                start_utc="0001-01-01T00:00:00Z")

    def test_12_latest_year(self):
        self.ok("9999-12-30..9999-12-31", calendar_days=1)

    def test_13_single_date_named_zone(self):
        r = self.ok("2026-07-04[America/New_York]", calendar_days=1,
                    start_tz="America/New_York")
        self.assertEqual(r["start_utc"], "2026-07-04T04:00:00Z")

    def test_14_t_separator_and_z(self):
        self.ok("2026-01-01T00:00:00Z..2026-01-02T00:00:00Z",
                calendar_days=1, start_tz="UTC")

    def test_15_numeric_offset(self):
        self.ok("2026-01-01 00:00:00+07:00..2026-01-02 00:00:00+07:00",
                calendar_days=1, start_utc="2025-12-31T17:00:00Z",
                start_tz="+07:00")

    def test_16_lowercase_t_and_z(self):
        self.ok("2026-01-01t00:00:00z..2026-01-02t00:00:00z",
                calendar_days=1)

    def test_17_outer_whitespace_trimmed(self):
        self.ok("  2026-01-01..2026-01-02  ", calendar_days=1)

    def test_18_feb28_to_mar1_non_leap(self):
        self.ok("2026-02-28..2026-03-01", calendar_days=1, leap_days=0)

    def test_19_feb28_to_mar1_leap(self):
        self.ok("2024-02-28..2024-03-01", calendar_days=2, leap_days=1)

    def test_20_explicit_utc_both_ends(self):
        self.ok("2026-01-01[UTC]..2026-01-02[UTC]", calendar_days=1,
                start_tz="UTC", end_tz="UTC")
