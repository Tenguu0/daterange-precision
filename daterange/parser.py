"""Strict date-range parser: one string in, one result dict or one
coded ParseError out. Pure function, no I/O.

Grammar (see README for the full specification):

    RANGE    := SINGLE | START SEP END
    SINGLE   := DATE [TIME] [TZ]          (a lone date means the whole day)
    START/END:= DATE [TIME] [TZ]          (each end may carry its own zone)
    DATE     := YYYY-MM-DD                (zero-padded, years 0001-9999)
    TIME     := HH:MM[:SS[.ffffff]]       (24-hour; 24:00 and :60 rejected)
    TZ       := Z | +HH:MM | -HH:MM | [IANA-Name]
    SEP      := ".." | " to " | " - "     ("to" is case-insensitive)

Semantics: ranges are half-open [start, end). A date-only end is midnight
at the start of that date; a lone date is [00:00, next-day 00:00) in its
zone, so a DST day correctly lasts 23 or 25 hours. The calendar is the
proleptic Gregorian calendar for every year 0001-9999 (no Julian cutover).

Instants are handled as integer microseconds since 0001-01-01T00:00Z.
That keeps arithmetic exact (no floats, no timestamps) and lets results
such as the end of 9999-12-31 or the UTC instant of 0001-01-01 in a
+14:00 zone be represented instead of overflowing datetime.
"""

import difflib
import re
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError, available_timezones

from .errors import ParseError

MAX_INPUT = 200
MICROS = 1_000_000
DAY_MICROS = 86_400 * MICROS

_ENDPOINT = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})"
    r"(?:[Tt ](\d{2}):(\d{2})(?::(\d{2})(?:\.(\d{1,6}))?)?)?"
    r"(?: ?(\[[^\[\]]+\]|[Zz]|[+-]\d{2}:\d{2}))?$"
)
_TO_SEP = re.compile(r" +to +", re.IGNORECASE)
_OFFSET = re.compile(r"^([+-])(\d{2}):(\d{2})$")
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday")


def is_leap_year(year):
    """Gregorian rule: /4, except centuries unless /400."""
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _offset_seconds(text, whole):
    """Validate a numeric UTC offset: -12:00 .. +14:00, minutes 00-59."""
    sign, hh, mm = _OFFSET.match(text).groups()
    hh, mm = int(hh), int(mm)
    total = hh * 3600 + mm * 60
    if sign == "-":
        total = -total
    if mm > 59 or total > 14 * 3600 or total < -12 * 3600:
        raise ParseError(
            "BAD_OFFSET",
            "offset %r in %r is outside the real-world range -12:00..+14:00"
            % (text, whole))
    return total


_KNOWN_ZONES = None


def _known_zones():
    """All IANA names, cached: listing them walks the tz database."""
    global _KNOWN_ZONES
    if _KNOWN_ZONES is None:
        _KNOWN_ZONES = sorted(available_timezones())
    return _KNOWN_ZONES


def _zone(name, whole):
    """Resolve an IANA name, rejecting anything zoneinfo cannot name.

    The name is only ever a lookup key: no path is opened by us, and
    names containing path tricks simply fail the lookup.
    """
    if name == "UTC":
        return timezone.utc, "UTC"
    try:
        return ZoneInfo(name), name
    except (ZoneInfoNotFoundError, ValueError, KeyError):
        hint = difflib.get_close_matches(
            name, _known_zones(), n=1, cutoff=0.6)
        msg = "unknown time zone %r in %r (IANA names are case-sensitive)" \
            % (name, whole)
        if hint:
            msg += "; did you mean [%s]?" % hint[0]
        raise ParseError("UNKNOWN_TIMEZONE", msg)


def resolve_default_tz(text):
    """Resolve a --tz value: an IANA name, 'UTC', 'Z', or a +-HH:MM offset.

    Returns (tzinfo_or_None, label, fixed_offset_seconds_or_None).
    """
    if text in ("UTC", "Z", "z"):
        return timezone.utc, "UTC", 0
    if _OFFSET.match(text):
        secs = _offset_seconds(text, text)
        return None, text, secs
    tz, label = _zone(text, text)
    return tz, label, None


class _End(object):
    """One parsed endpoint: its local wall time, zone and UTC instant."""

    __slots__ = ("day", "has_time", "tz", "label", "fixed_offset",
                 "instant", "offset_seconds")

    def __init__(self, day, has_time, tz, label, fixed_offset):
        self.day = day                # datetime.date as written
        self.has_time = has_time
        self.tz = tz                  # tzinfo for IANA/UTC, else None
        self.label = label            # "Asia/Jakarta" / "UTC" / "+07:00"
        self.fixed_offset = fixed_offset  # seconds, for numeric offsets


def _local_instant(naive, tz, label, whole):
    """Attach an IANA zone to a naive wall time, failing loudly on the
    two cases a wall clock cannot decide by itself:

    * nonexistent (spring-forward gap): the wall time never happens;
    * ambiguous (fall-back fold): the wall time happens twice.

    Detection is by round-trip: attach each fold, convert to UTC and
    back; a fold that does not return the same wall time is fictitious.
    Returns (instant_micros, offset_seconds).
    """
    candidates = []
    for fold in (0, 1):
        aware = naive.replace(tzinfo=tz, fold=fold)
        back = aware.astimezone(timezone.utc).astimezone(tz)
        if back.replace(tzinfo=None) == naive:
            off = int(aware.utcoffset().total_seconds())
            if off not in [c[1] for c in candidates]:
                candidates.append((aware, off))
    if not candidates:
        before = naive.replace(tzinfo=tz, fold=0).utcoffset()
        after = naive.replace(tzinfo=tz, fold=1).utcoffset()
        gap = abs(int((after - before).total_seconds())) // 60
        raise ParseError(
            "NONEXISTENT_TIME",
            "%s does not exist in %s: clocks jump forward %d minutes "
            "over it (in %r); pick a time outside the gap"
            % (naive.strftime("%Y-%m-%d %H:%M:%S"), label, gap, whole))
    if len(candidates) > 1:
        offs = " and ".join(_fmt_offset(c[1]) for c in candidates)
        raise ParseError(
            "AMBIGUOUS_TIME",
            "%s happens twice in %s (offsets %s) in %r; "
            "write it with an explicit offset to choose one"
            % (naive.strftime("%Y-%m-%d %H:%M:%S"), label, offs, whole))
    aware, off = candidates[0]
    return _to_micros(naive, off), off


def _to_micros(naive, offset_seconds):
    """Microseconds since 0001-01-01T00:00Z for a wall time + offset."""
    days = naive.toordinal() - 1
    secs = (naive.hour * 3600 + naive.minute * 60 + naive.second
            - offset_seconds)
    return (days * 86_400 + secs) * MICROS + naive.microsecond


def _fmt_offset(seconds):
    sign = "+" if seconds >= 0 else "-"
    seconds = abs(seconds)
    return "%s%02d:%02d" % (sign, seconds // 3600, seconds % 3600 // 60)


def _day_boundary(day, tz, label, fixed, whole, allow_skipped=False):
    """First instant of a local calendar date in a zone.

    Usually midnight, but some zones spring forward at midnight
    (America/Santiago) so the date starts at 01:00, and one date in
    history was skipped entirely (2011-12-30 in Pacific/Apia, which
    jumped the date line). A skipped date is an error as a start, but
    as a half-open range end it means the first instant after it.
    An ambiguous midnight (fall-back at 00:00) starts at its first
    occurrence. Returns (instant_micros, offset_seconds).
    """
    naive = datetime(day.year, day.month, day.day)
    if fixed is not None:
        return _to_micros(naive, fixed), fixed
    candidates = []
    for fold in (0, 1):
        aware = naive.replace(tzinfo=tz, fold=fold)
        back = aware.astimezone(timezone.utc).astimezone(tz)
        if back.replace(tzinfo=None) == naive:
            off = int(aware.utcoffset().total_seconds())
            candidates.append((_to_micros(naive, off), off))
    if candidates:
        return min(candidates)
    # Midnight is inside a forward jump: binary-search the transition
    # instant, the first moment whose local date is >= the target date.
    centre = _to_micros(naive, 0)
    lo, hi = centre - 2 * DAY_MICROS, centre + 2 * DAY_MICROS

    def local_date(micros):
        dt = datetime(1, 1, 1, tzinfo=timezone.utc) + timedelta(
            microseconds=micros)
        return dt.astimezone(tz).date()

    while hi - lo > MICROS:
        mid = (lo + hi) // 2
        if local_date(mid) >= day:
            hi = mid
        else:
            lo = mid
    at = (hi // MICROS) * MICROS
    if local_date(at) > day and not allow_skipped:
        raise ParseError(
            "NONEXISTENT_TIME",
            "the whole date %s was skipped in %s (in %r); "
            "it never happened there" % (day.isoformat(), label, whole))
    dt = datetime(1, 1, 1, tzinfo=timezone.utc) + timedelta(
        microseconds=at)
    off = int(dt.astimezone(tz).utcoffset().total_seconds())
    return at, off


def _parse_end(text, whole, default, role="start"):
    """Parse one endpoint. `default` is resolve_default_tz()'s tuple."""
    m = _ENDPOINT.match(text)
    if not m:
        raise ParseError(
            "BAD_FORMAT",
            "cannot parse %r in %r; expected YYYY-MM-DD with optional "
            "HH:MM[:SS] and Z, +-HH:MM or [IANA-Name]" % (text, whole))
    year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if year == 0:
        raise ParseError("BAD_DATE",
                         "year 0000 does not exist in %r" % whole)
    try:
        the_date = date(year, month, day)
    except ValueError:
        extra = ""
        if month == 2 and day == 29 and not is_leap_year(year):
            extra = " (%d is not a leap year)" % year
        raise ParseError("BAD_DATE",
                         "%04d-%02d-%02d is not a real calendar date%s in %r"
                         % (year, month, day, extra, whole))
    has_time = m.group(4) is not None
    hour = int(m.group(4) or 0)
    minute = int(m.group(5) or 0)
    second = int(m.group(6) or 0)
    micro = int((m.group(7) or "0").ljust(6, "0"))
    if hour > 23 or minute > 59 or second > 59:
        raise ParseError(
            "BAD_TIME",
            "%02d:%02d:%02d is not a valid 24-hour time in %r "
            "(24:00 and leap second :60 are not accepted)"
            % (hour, minute, second, whole))
    naive = datetime(year, month, day, hour, minute, second, micro)

    tz_text = m.group(8)
    if tz_text is None:
        tz, label, fixed = default
    elif tz_text in ("Z", "z"):
        tz, label, fixed = timezone.utc, "UTC", 0
    elif tz_text.startswith("["):
        tz, label = _zone(tz_text[1:-1], whole)
        fixed = 0 if label == "UTC" else None
    else:
        tz, label, fixed = None, tz_text, _offset_seconds(tz_text, whole)

    end = _End(the_date, has_time, tz, label, fixed)
    if not has_time:
        # A date-only end means the first instant of that local date.
        end.instant, end.offset_seconds = _day_boundary(
            the_date, tz, label, fixed, whole,
            allow_skipped=(role == "end"))
    elif fixed is not None:
        end.instant = _to_micros(naive, fixed)
        end.offset_seconds = fixed
    else:
        end.instant, end.offset_seconds = _local_instant(
            naive, tz, label, whole)
    return end


def _next_midnight(end, whole):
    """Instant of 00:00 on the day after a date-only endpoint, same zone.

    This is what makes a lone date a whole local day: 23h on a
    spring-forward day, 25h on a fall-back day.
    """
    if end.day == date.max:
        # 10000-01-01 is outside datetime; the day still lasts 24h at
        # the offset in force (documented in the README).
        return end.instant + DAY_MICROS
    nxt = end.day + timedelta(days=1)
    instant, _ = _day_boundary(nxt, end.tz, end.label, end.fixed_offset,
                               whole, allow_skipped=True)
    return instant


def _spans(masked, sep):
    """(start, end) spans of the pieces when splitting masked on sep."""
    spans, pos = [], 0
    while True:
        idx = masked.find(sep, pos)
        if idx < 0:
            spans.append((pos, len(masked)))
            return spans
        spans.append((pos, idx))
        pos = idx + len(sep)


def _split_on_matches(text, masked, pattern):
    """Split text where pattern matches in the masked copy."""
    parts, pos = [], 0
    for m in pattern.finditer(masked):
        parts.append(text[pos:m.start()])
        pos = m.end()
    parts.append(text[pos:])
    return parts


def _split(text, whole):
    """Split a range into endpoint strings, or return [text] if single.

    Separators inside [zone brackets] do not count: the ".." in a
    hostile zone name like [../../etc/passwd] is part of that name
    (and then rejected as an unknown zone), not a range separator.
    """
    masked = re.sub(r"\[[^\]]*\]", lambda m: " " * len(m.group()), text)
    if ".." in masked:
        parts = [text[i:j] for i, j in _spans(masked, "..")]
    elif _TO_SEP.search(masked):
        parts = _split_on_matches(text, masked, _TO_SEP)
    elif " - " in masked:
        parts = [text[i:j] for i, j in _spans(masked, " - ")]
    else:
        return [text]
    if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
        raise ParseError(
            "BAD_FORMAT",
            "%r is not one range; expected START..END, START to END or "
            "START - END with exactly two ends" % whole)
    return [p.strip() for p in parts]


def _fmt_instant(micros):
    """ISO 8601 UTC with Z, for any instant this parser can produce,
    including year 0000 and year 10000 at the calendar edges."""
    days, rem = divmod(micros, DAY_MICROS)
    secs, micro = divmod(rem, MICROS)
    hh, rem_s = divmod(secs, 3600)
    mm, ss = divmod(rem_s, 60)
    if 0 <= days < date.max.toordinal():
        d = date.fromordinal(days + 1)
        ymd = "%04d-%02d-%02d" % (d.year, d.month, d.day)
    elif days < 0:  # only reachable as 0000-12-31 via a positive offset
        ymd = "0000-12-%02d" % (32 + days)
    else:           # only reachable as 10000-01-01, end of the last day
        ymd = "10000-01-%02d" % (days - date.max.toordinal() + 1)
    out = "%sT%02d:%02d:%02d" % (ymd, hh, mm, ss)
    if micro:
        out += (".%06d" % micro).rstrip("0")
    return out + "Z"


def _dst_transitions(tz, label, start_micros, end_micros):
    """Offset changes of an IANA zone inside [start, end).

    The interval is walked in 30-day chunks (real transitions are never
    closer than that in a way that returns to the same offset unseen:
    the tightest real case, Morocco's Ramadan shifts, is weeks apart),
    and each change is pinpointed by binary search to the second.
    """
    if tz is None or label == "UTC" or end_micros <= start_micros:
        return []
    lo = max(start_micros, 0)
    hi = min(end_micros, date.max.toordinal() * DAY_MICROS)
    if hi <= lo:
        return []

    def offset_at(micros):
        dt = datetime(1, 1, 1, tzinfo=timezone.utc) + timedelta(
            microseconds=micros)
        return int(dt.astimezone(tz).utcoffset().total_seconds())

    found = []
    chunk = 30 * DAY_MICROS
    cursor = lo
    prev_off = offset_at(cursor)
    while cursor < hi:
        nxt = min(cursor + chunk, hi)
        off = offset_at(nxt - MICROS) if nxt > cursor else prev_off
        if off != prev_off:
            # Binary search the first second carrying the new offset.
            a, b = cursor // MICROS, (nxt - 1) // MICROS + 1
            while b - a > 1:
                mid = (a + b) // 2
                if offset_at(mid * MICROS) == prev_off:
                    a = mid
                else:
                    b = mid
            at = b * MICROS
            new_off = offset_at(at)
            if start_micros <= at < end_micros:
                found.append({
                    "at_utc": _fmt_instant(at),
                    "tz": label,
                    "type": "spring-forward" if new_off > prev_off
                            else "fall-back",
                    "offset_before": _fmt_offset(prev_off),
                    "offset_after": _fmt_offset(new_off),
                })
            prev_off = new_off
            cursor = at
        else:
            cursor = nxt
    return found


def _leap_days(start_day, end_day):
    """29 Februaries among calendar dates in [start_day, end_day)."""
    count = 0
    for year in range(start_day.year, end_day.year + 1):
        if is_leap_year(year):
            feb29 = date(year, 2, 29)
            if start_day <= feb29 < end_day:
                count += 1
    return count


def parse(text, default_tz="UTC"):
    """Parse one date range. Returns a dict; raises ParseError.

    `default_tz` names the zone for ends that carry none: an IANA name,
    "UTC", "Z" or a "+-HH:MM" offset.
    """
    if not isinstance(text, str):
        raise ParseError("BAD_FORMAT", "input must be text, got %s"
                         % type(text).__name__)
    if len(text) > MAX_INPUT:
        raise ParseError(
            "INPUT_TOO_LONG",
            "input is %d characters; the limit is %d (counted before "
            "trimming)" % (len(text), MAX_INPUT))
    stripped = text.strip()
    if not stripped:
        raise ParseError("EMPTY_INPUT", "input %r is empty" % text)
    if not stripped.isascii() or any(ord(c) < 32 or ord(c) == 127
                                     for c in stripped):
        raise ParseError(
            "BAD_FORMAT",
            "input %r contains non-ASCII or control characters; "
            "only plain ASCII is accepted" % text)
    default = resolve_default_tz(default_tz)

    parts = _split(stripped, text)
    start = _parse_end(parts[0], text, default)
    if len(parts) == 1:
        if start.has_time:
            end_instant, end_day = start.instant, start.day
        else:
            end_instant = _next_midnight(start, text)
            end_day = start.day + timedelta(days=1) \
                if start.day < date.max else start.day
        end = start
    else:
        end = _parse_end(parts[1], text, default, role="end")
        end_instant, end_day = end.instant, end.day

    if end_instant < start.instant:
        raise ParseError(
            "REVERSED_RANGE",
            "range %r ends (%s) before it starts (%s)"
            % (text, _fmt_instant(end_instant), _fmt_instant(start.instant)))

    duration_micros = end_instant - start.instant
    if duration_micros % MICROS == 0:
        duration_seconds = duration_micros // MICROS
    else:
        duration_seconds = duration_micros / MICROS

    transitions = []
    seen = set()
    for end_obj in (start, end):
        if end_obj.label in seen:
            continue
        seen.add(end_obj.label)
        transitions += _dst_transitions(
            end_obj.tz, end_obj.label, start.instant, end_instant)
    transitions.sort(key=lambda t: t["at_utc"])

    return {
        "input": stripped,
        "start_utc": _fmt_instant(start.instant),
        "end_utc": _fmt_instant(end_instant),
        "start_tz": start.label,
        "end_tz": end.label,
        "duration_seconds": duration_seconds,
        "duration_microseconds": duration_micros,
        "calendar_days": (end_day - start.day).days
                         if not (len(parts) == 1 and not start.has_time
                                 and start.day == date.max) else 1,
        "leap_days": _leap_days(start.day, end_day)
                     if end_day > start.day else 0,
        "start_weekday": WEEKDAYS[start.day.weekday()],
        "dst_transitions": transitions,
    }
