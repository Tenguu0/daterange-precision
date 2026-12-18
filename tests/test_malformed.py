"""Malformed input: rejected loudly with the documented code,
never silently repaired or guessed."""

from helpers import Case


class Malformed(Case):
    def test_56_empty_string(self):
        self.err("", "EMPTY_INPUT")

    def test_57_only_spaces(self):
        self.err("   ", "EMPTY_INPUT")

    def test_58_month_13(self):
        self.err("2026-13-01", "BAD_DATE")

    def test_59_month_00(self):
        self.err("2026-00-10", "BAD_DATE")

    def test_60_february_30(self):
        self.err("2026-02-30", "BAD_DATE")

    def test_61_april_31(self):
        self.err("2026-04-31", "BAD_DATE")

    def test_62_june_31(self):
        self.err("2026-06-31", "BAD_DATE")

    def test_63_not_zero_padded(self):
        self.err("2026-2-3", "BAD_FORMAT")

    def test_64_two_digit_year(self):
        self.err("26-01-01", "BAD_FORMAT")

    def test_65_slashes(self):
        self.err("2026/01/01..2026/01/02", "BAD_FORMAT")

    def test_66_day_first(self):
        self.err("01-01-2026", "BAD_FORMAT")

    def test_67_single_dot_separator(self):
        self.err("2026-01-01.2026-01-02", "BAD_FORMAT")

    def test_68_three_dot_separator(self):
        self.err("2026-01-01...2026-01-02", "BAD_FORMAT")

    def test_69_reversed_range(self):
        self.err("2026-01-02..2026-01-01", "REVERSED_RANGE")

    def test_70_hour_25(self):
        self.err("2026-01-01 25:00", "BAD_TIME")

    def test_71_minute_60(self):
        self.err("2026-01-01 12:60", "BAD_TIME")

    def test_72_leap_second_rejected(self):
        self.err("2026-01-01 12:00:60", "BAD_TIME")

    def test_73_zone_typo_suggests_correction(self):
        e = self.err("2026-01-01[Asia/Jakart]", "UNKNOWN_TIMEZONE")
        self.assertIn("Asia/Jakarta", e.message)

    def test_74_city_without_region_is_not_iana(self):
        self.err("2026-01-01[Jakarta]", "UNKNOWN_TIMEZONE")

    def test_75_offset_plus25_out_of_range(self):
        self.err("2026-01-01 12:00+25:00", "BAD_OFFSET")

    def test_76_offset_minutes_60(self):
        self.err("2026-01-01 12:00+07:60", "BAD_OFFSET")

    def test_77_plain_word(self):
        self.err("hello", "BAD_FORMAT")

    def test_78_missing_end(self):
        self.err("2026-01-01..", "BAD_FORMAT")

    def test_79_missing_start(self):
        self.err("..2026-01-01", "BAD_FORMAT")

    def test_80_three_parts(self):
        self.err("2026-01-01..2026-01-02..2026-01-03", "BAD_FORMAT")
