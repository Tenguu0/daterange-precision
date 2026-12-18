"""Boundaries: calendar edges, DST gap/fold, fractional seconds."""

from helpers import Case


class Edges(Case):
    def test_81_earliest_date(self):
        self.ok("0001-01-01", start_utc="0001-01-01T00:00:00Z",
                duration_seconds=86400)

    def test_82_latest_date_end_is_year_10000(self):
        self.ok("9999-12-31", end_utc="10000-01-01T00:00:00Z",
                duration_seconds=86400, calendar_days=1)

    def test_83_five_digit_year(self):
        self.err("10000-01-01", "BAD_FORMAT")

    def test_84_year_zero(self):
        self.err("0000-01-01", "BAD_DATE")

    def test_85_proleptic_gregorian_no_julian_gap(self):
        self.ok("1582-10-04..1582-10-15", calendar_days=11)

    def test_86_nonexistent_spring_forward_time(self):
        e = self.err("2026-03-08 02:30[America/New_York]",
                     "NONEXISTENT_TIME")
        self.assertIn("does not exist", e.message)

    def test_87_ambiguous_fall_back_time_names_both_offsets(self):
        e = self.err("2026-11-01 01:30[America/New_York]",
                     "AMBIGUOUS_TIME")
        self.assertIn("-04:00", e.message)
        self.assertIn("-05:00", e.message)

    def test_88_fractional_seconds_kept(self):
        r = self.ok("2026-01-01 00:00:00.500",
                    start_utc="2026-01-01T00:00:00.5Z")
        self.assertEqual(r["duration_microseconds"], 0)

    def test_89_hour_24_rejected(self):
        self.err("2026-01-01 24:00", "BAD_TIME")

    def test_90_negative_year(self):
        self.err("-2026-01-01", "BAD_FORMAT")

    def test_91_trailing_newline_trimmed(self):
        self.ok("2026-01-01..2026-01-02\n", calendar_days=1)

    def test_92_exactly_one_second(self):
        self.ok("2026-01-01 00:00:00..2026-01-01 00:00:01",
                duration_seconds=1)

    def test_93_one_second_across_new_year(self):
        self.ok("2026-12-31 23:59:59..2027-01-01 00:00:00",
                duration_seconds=1)

    def test_94_whole_calendar_span(self):
        self.ok("0001-01-01..9999-12-31", calendar_days=3652058)

    def test_95_leap_day_with_time_in_non_leap_year(self):
        self.err("2026-02-29 10:00", "BAD_DATE")
