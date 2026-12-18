# Demo video script (60–90 s, no voiceover, text on screen)

1. Title: "Precision — a date-range parser that fails loudly".
2. The one test command runs: 131 tests, OK.
3. A DST day: `2026-03-08[America/New_York]` lasts 82800 seconds (23 h),
   with the spring-forward transition listed.
4. Hostile input fails with codes: `2026-02-29` → BAD_DATE,
   ambiguous fall-back time → AMBIGUOUS_TIME naming both offsets,
   zone typo → UNKNOWN_TIMEZONE with a suggestion.
5. Closing line: grammar, decisions and limitations are in the README;
   every claim has a named test.
