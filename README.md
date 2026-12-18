# Precision — Date-range parser

**Code Olympics Winter Championship 2026, Precision lane.**

A strict date-range parser that copes with time zones, leap years and
malformed input — the example the Precision brief itself gives. One
string in; one JSON result, or one coded error, out. Nothing is guessed,
coerced or silently repaired: input the grammar does not describe fails
loudly and says why.

## Run the tests (one command)

```sh
python3 -m unittest discover -s tests -v
```

131 tests: a named 110-case catalogue (happy path, time zones, leap
years, malformed, boundaries, hostile) plus CLI contract, day-boundary
and property/fuzz checks. Python 3.9+ standard library only — no
dependencies, no install step, no network. You do need the system time
zone database that `zoneinfo` reads (present on normal Linux/macOS;
on Windows, `pip install tzdata` provides it).

## Use it

```sh
python3 -m daterange "2026-03-08[America/New_York]"
python3 -m daterange "2024-02-28..2024-03-01"
python3 -m daterange "2026-01-15" --tz Asia/Jakarta
python3 -m daterange "2026-11-01 01:30[America/New_York]"   # error
```

```json
$ python3 -m daterange "2026-03-08[America/New_York]"
{
  "input": "2026-03-08[America/New_York]",
  "start_utc": "2026-03-08T05:00:00Z",
  "end_utc": "2026-03-09T04:00:00Z",
  "start_tz": "America/New_York",
  "end_tz": "America/New_York",
  "duration_seconds": 82800,
  "duration_microseconds": 82800000000,
  "calendar_days": 1,
  "leap_days": 0,
  "start_weekday": "Sunday",
  "dst_transitions": [
    {
      "at_utc": "2026-03-08T07:00:00Z",
      "tz": "America/New_York",
      "type": "spring-forward",
      "offset_before": "-05:00",
      "offset_after": "-04:00"
    }
  ]
}
```

That day is 23 hours long, and the output says so. Bad input is just as
explicit:

```console
$ python3 -m daterange "2026-02-29"
ERROR BAD_DATE: 2026-02-29 is not a real calendar date (2026 is not a leap year) in '2026-02-29'
$ echo $?
2
```

A short demo video is in [`demo/demo.mp4`](demo/demo.mp4)
(script: [`demo/VIDEO-SCRIPT.md`](demo/VIDEO-SCRIPT.md)).

## Grammar

```
RANGE     := SINGLE | START SEP END
SINGLE    := DATE [TIME] [TZ]     a lone date means the whole local day;
                                  a lone date-time is a zero-length instant
START/END := DATE [TIME] [TZ]     each end may carry its own zone
DATE      := YYYY-MM-DD           zero-padded, years 0001-9999
TIME      := HH:MM[:SS[.ffffff]]  24-hour; 24:00 and leap second :60 rejected
                                  (separator: space, T or t)
TZ        := Z | z | +HH:MM | -HH:MM | [IANA-Name]
SEP       := ".." | " to " | " - "   ("to" is case-insensitive)
```

Outer whitespace is trimmed. Input is at most 200 characters (counted
before trimming) and plain ASCII. `--tz ZONE` (IANA name, `UTC`, or a
`±HH:MM` offset) sets the zone for ends that carry none; the default
is UTC. Exactly one range per call, read from argv only, never stdin.

## Decisions, and why

- **Strict, no guessing.** Two-digit years, `DD-MM-YYYY`, slashes,
  non-zero-padded numbers, extra tokens, full-width digits: all
  rejected with a code. A parser that guesses eventually guesses wrong
  silently; this one would rather stop. Every rejection above has a
  named test.
- **Half-open ranges `[start, end)`.** A date-only end is the first
  instant of that date, so `2026-01-01..2026-01-31` is 30 days and
  adjacent ranges tile without overlap or gaps. A zero-length range
  (`start == end`) is valid; `end < start` is `REVERSED_RANGE`.
- **A lone date is a whole local day**, so DST days last 23 or 25
  hours (tested for New York and London), a date whose midnight is
  jumped over starts at 01:00 (America/Santiago), and the one date
  that was skipped entirely, 2011-12-30 in Pacific/Apia, is
  `NONEXISTENT_TIME` — while naming that wall time explicitly
  (`2026-09-06 00:30[America/Santiago]`) also errors. Naming a date
  and naming a wall time are different claims, and are treated so.
- **DST gap and fold fail loudly.** A local time that never happens
  is `NONEXISTENT_TIME`; one that happens twice is `AMBIGUOUS_TIME`
  naming both offsets, with the fix suggested (write an explicit
  offset). Detection is by round-trip through UTC for both folds.
  Transitions a range crosses are listed in the output.
- **Proleptic Gregorian calendar** for all years 0001–9999: no Julian
  cutover, so `1582-10-04..1582-10-15` is 11 days. Leap rule is
  /4, except centuries unless /400 (1900 no, 2000 yes, 2100 no).
- **Exact integer arithmetic.** Instants are integer microseconds
  since 0001-01-01T00:00Z — no floats, no platform timestamps — so
  the end of 9999-12-31 (`10000-01-01T00:00:00Z`) and
  `0001-01-01 00:00+14:00` (`0000-12-31T10:00:00Z`) are represented
  instead of overflowing. `duration_seconds` is an integer unless
  fractional seconds make it fractional; `duration_microseconds`
  is always exact.
- **`calendar_days`** is the difference of the end dates as written
  (a lone date counts 1). **`leap_days`** counts 29 Februaries among
  the calendar dates in `[start_date, end_date)`.
- **Offsets are real-world bounded**: −12:00 to +14:00, minutes
  00–59. Zone names are case-sensitive IANA names; a typo gets a
  "did you mean" suggestion, and path-like names
  (`[../../etc/passwd]`) are just unknown zones — the name is only
  ever a `zoneinfo` lookup key.
- **Zero dependencies.** `datetime` + `zoneinfo` are the right tools
  and are in the standard library, so the test command works from a
  clean checkout on any judge's machine with nothing to install.
- **Never crashes on input.** A 1,000-case fuzz corpus and 500
  mutations of a valid input assert that every outcome is a result
  or a coded error. Exit codes: 0 success, 2 bad input/usage,
  1 internal error (a bug, by definition).

## Error catalogue

| Code | Meaning | Example |
|---|---|---|
| `EMPTY_INPUT` | empty or whitespace only | `""` |
| `INPUT_TOO_LONG` | over 200 characters | 10,000 digits |
| `BAD_FORMAT` | does not match the grammar | `2026/01/01`, `26-01-01`, `hello` |
| `BAD_DATE` | well-formed but not a real date | `2026-02-29`, `1900-02-29`, `0000-01-01` |
| `BAD_TIME` | not a valid 24-hour time | `25:00`, `12:60`, `24:00`, `12:00:60` |
| `UNKNOWN_TIMEZONE` | not an IANA name (suggestion included) | `[Asia/Jakart]`, `[america/new_york]` |
| `BAD_OFFSET` | offset outside −12:00..+14:00 | `+25:00`, `+07:60`, `+14:01` |
| `NONEXISTENT_TIME` | wall time in a spring-forward gap, or a skipped date | `2026-03-08 02:30[America/New_York]` |
| `AMBIGUOUS_TIME` | wall time happens twice (both offsets named) | `2026-11-01 01:30[America/New_York]` |
| `REVERSED_RANGE` | end before start | `2026-01-02..2026-01-01` |

## Known limitations (stated, not hidden)

- No leap seconds (`:60` is `BAD_TIME`), no week dates, no
  natural-language dates ("next Friday"), no stdin, one range per call.
- Fractional seconds beyond 6 digits are rejected, not truncated.
- Needs a system time zone database for `zoneinfo` (see above).
  Historical offsets before standard time (LMT, e.g. New York
  −04:56:02 in year 0001) come from that database as-is.
- `dst_transitions` is computed by walking the range in 30-day
  chunks and binary-searching each offset change to the second;
  for a multi-millennium range in a DST zone the list is long,
  because the truth is long.

## AI tools

This project was built with an AI coding assistant (Muse, by Meta),
used openly as the rules allow: the specification and the 110-case
test catalogue were planned before kickoff (planning was allowed;
no code existed before the window), and during the window the
assistant wrote the parser, tests and this README under the author's
direction, with the author reviewing behaviour and edge cases.
Commit history shows the build as it happened. The author can
explain every part of the code: the grammar and strictness rules,
the round-trip DST gap/fold detection, the day-boundary handling,
the integer-microsecond instant arithmetic, and the test design.

## Layout

```
daterange/
  parser.py   pure core: string -> result dict or coded ParseError
  errors.py   the error codes
  cli.py      argv handling, JSON output, exit codes
tests/        one file per catalogue category, plus CLI/property checks
demo/         short demo video and its script
```
