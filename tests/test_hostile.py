"""Hostile input: huge, binary, Unicode tricks, shell bait, fuzz.
Nothing here may crash, hang, execute, or be silently accepted."""

import random
import string
import time

from daterange import ParseError, parse
from daterange.errors import CODES
from helpers import Case


class Hostile(Case):
    def test_96_ten_thousand_chars_rejected_fast(self):
        start = time.monotonic()
        self.err("9" * 10000, "INPUT_TOO_LONG")
        self.assertLess(time.monotonic() - start, 0.1)

    def test_97_length_counted_before_trimming(self):
        self.err("2026-01-01..2026-01-02" + " " * 5000, "INPUT_TOO_LONG")

    def test_98_null_and_control_characters(self):
        self.err("2026-01-01\x00..2026-01-02", "BAD_FORMAT")
        self.err("2026-01-\x0701", "BAD_FORMAT")

    def test_99_full_width_unicode_digits(self):
        self.err("２０２６-01-01", "BAD_FORMAT")

    def test_100_rtl_override_and_zero_width(self):
        self.err("2026-01-01\u202e..2026-01-02", "BAD_FORMAT")
        self.err("2026-01-01\u200b", "BAD_FORMAT")

    def test_101_shell_bait_is_just_text(self):
        self.err("2026-01-01..2026-01-02; rm -rf /", "BAD_FORMAT")

    def test_102_command_substitution_is_just_text(self):
        self.err("$(whoami)", "BAD_FORMAT")

    def test_103_help_flag_is_not_a_date(self):
        # CLI behaviour, asserted in test_cli; the parser itself refuses.
        self.err("--help", "BAD_FORMAT")

    def test_104_dangling_tz_flag_is_usage_error(self):
        # CLI behaviour, asserted in test_cli; parser refuses the text.
        self.err("2026-01-01..2026-01-02 --tz", "BAD_FORMAT")

    def test_105_fuzz_corpus_all_coded_no_crash_fast(self):
        rng = random.Random(20261219)
        alphabet = string.printable
        start = time.monotonic()
        for _ in range(1000):
            # Leading 'x' guarantees malformed; the rest is random bait
            # including separators, brackets and zone-like fragments.
            bait = "".join(rng.choice(alphabet) for _ in range(60))
            text = "x" + bait.replace("\n", " ").replace("\r", " ")
            try:
                parse(text)
                self.fail("fuzz input accepted: %r" % text)
            except ParseError as exc:
                self.assertIn(exc.code, CODES)
        self.assertLess(time.monotonic() - start, 10)

    def test_106_path_traversal_zone_name(self):
        self.err("2026-01-01[../../etc/passwd]", "UNKNOWN_TIMEZONE")

    def test_107_double_zone(self):
        self.err("2026-01-01[America/New_York][Asia/Jakarta]",
                 "BAD_FORMAT")

    def test_108_zone_names_case_sensitive(self):
        self.err("2026-01-01[america/new_york]", "UNKNOWN_TIMEZONE")

    def test_109_no_argument_is_usage_error(self):
        # CLI behaviour (stdin is never read), asserted in test_cli.
        self.err("", "EMPTY_INPUT")

    def test_110_two_ranges_one_call_rejected(self):
        self.err("2026-01-01..2026-01-02 2026-03-01..2026-03-02",
                 "BAD_FORMAT")
