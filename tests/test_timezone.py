"""Time zones: IANA names, DST days, odd offsets, mixed ends."""

from daterange import parse
from helpers import Case


class TimeZones(Case):
    def test_21_jakarta_plus7(self):
        self.ok("2026-01-15[Asia/Jakarta]",
                start_utc="2026-01-14T17:00:00Z", duration_seconds=86400)

    def test_22_pontianak_wib_plus7(self):
        self.ok("2026-01-15[Asia/Pontianak]",
                start_utc="2026-01-14T17:00:00Z")

    def test_23_new_york_summer_edt_minus4(self):
        self.ok("2026-06-15[America/New_York]",
                start_utc="2026-06-15T04:00:00Z")

    def test_24_new_york_winter_est_minus5(self):
        self.ok("2026-01-15[America/New_York]",
                start_utc="2026-01-15T05:00:00Z")

    def test_25_spring_forward_day_23_hours(self):
        r = self.ok("2026-03-08[America/New_York]", duration_seconds=82800)
        self.assertEqual(len(r["dst_transitions"]), 1)
        self.assertEqual(r["dst_transitions"][0]["type"], "spring-forward")
        self.assertEqual(r["dst_transitions"][0]["at_utc"],
                         "2026-03-08T07:00:00Z")

    def test_26_fall_back_day_25_hours(self):
        r = self.ok("2026-11-01[America/New_York]", duration_seconds=90000)
        self.assertEqual(r["dst_transitions"][0]["type"], "fall-back")
        self.assertEqual(r["dst_transitions"][0]["at_utc"],
                         "2026-11-01T06:00:00Z")

    def test_27_london_bst_starts_23_hours(self):
        self.ok("2026-03-29[Europe/London]", duration_seconds=82800)

    def test_28_london_bst_ends_25_hours(self):
        self.ok("2026-10-25[Europe/London]", duration_seconds=90000)

    def test_29_auckland_summer_plus13(self):
        self.ok("2026-01-01[Pacific/Auckland]",
                start_utc="2025-12-31T11:00:00Z")

    def test_30_auckland_winter_plus12(self):
        self.ok("2026-07-01[Pacific/Auckland]",
                start_utc="2026-06-30T12:00:00Z")

    def test_31_chatham_plus13_45(self):
        self.ok("2026-01-01[Pacific/Chatham]",
                start_utc="2025-12-31T10:15:00Z")

    def test_32_kathmandu_plus5_45(self):
        self.ok("2026-06-01[Asia/Kathmandu]",
                start_utc="2026-05-31T18:15:00Z")

    def test_33_adelaide_winter_plus9_30(self):
        self.ok("2026-07-01[Australia/Adelaide]",
                start_utc="2026-06-30T14:30:00Z")

    def test_34_adelaide_summer_plus10_30(self):
        self.ok("2026-01-01[Australia/Adelaide]",
                start_utc="2025-12-31T13:30:00Z")

    def test_35_range_crossing_spring_forward_lists_transition(self):
        r = parse("2026-03-07[America/New_York]..2026-03-09[America/New_York]")
        self.assertEqual([t["type"] for t in r["dst_transitions"]],
                         ["spring-forward"])
        self.assertEqual(r["duration_seconds"], 47 * 3600)

    def test_36_range_crossing_fall_back_lists_transition(self):
        r = parse("2026-10-31[America/New_York]..2026-11-02[America/New_York]")
        self.assertEqual([t["type"] for t in r["dst_transitions"]],
                         ["fall-back"])
        self.assertEqual(r["duration_seconds"], 49 * 3600)

    def test_37_same_instant_two_notations(self):
        a = parse("2026-01-01 00:00[Asia/Jakarta]")
        b = parse("2025-12-31 17:00Z")
        self.assertEqual(a["start_utc"], b["start_utc"])

    def test_38_max_offset_plus14(self):
        self.ok("2026-01-01 00:00+14:00",
                start_utc="2025-12-31T10:00:00Z")

    def test_39_min_offset_minus12(self):
        self.ok("2026-01-01 00:00-12:00",
                start_utc="2026-01-01T12:00:00Z")

    def test_40_each_end_own_zone_normalised_to_utc(self):
        r = self.ok("2026-01-01[Asia/Jakarta]..2026-01-01 12:00Z",
                    start_utc="2025-12-31T17:00:00Z",
                    end_utc="2026-01-01T12:00:00Z",
                    duration_seconds=19 * 3600)
        self.assertEqual((r["start_tz"], r["end_tz"]),
                         ("Asia/Jakarta", "UTC"))
