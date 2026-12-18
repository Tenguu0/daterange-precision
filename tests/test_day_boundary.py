"""Dates whose midnight is jumped over, and the one skipped date."""

from helpers import Case


class DayBoundary(Case):
    def test_midnight_spring_forward_day_still_exists(self):
        # America/Santiago springs forward at 24:00: 2026-09-06 starts
        # at 01:00 local and lasts 23 hours.
        self.ok("2026-09-06[America/Santiago]", duration_seconds=82800,
                calendar_days=1)

    def test_day_before_apia_date_line_jump(self):
        # Pacific/Apia skipped 2011-12-30 entirely; the 29th is a
        # normal 24-hour day ending at the jump.
        self.ok("2011-12-29[Pacific/Apia]", duration_seconds=86400)

    def test_skipped_date_itself_is_nonexistent(self):
        e = self.err("2011-12-30[Pacific/Apia]", "NONEXISTENT_TIME")
        self.assertIn("skipped", e.message)

    def test_explicit_midnight_in_gap_still_errors(self):
        # Naming the wall time 00:00 is different from naming the date.
        self.err("2026-09-06 00:30[America/Santiago]",
                 "NONEXISTENT_TIME")
