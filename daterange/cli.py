"""Command line interface.

    python3 -m daterange "2026-03-08[America/New_York]"
    python3 -m daterange "2026-01-01..2026-01-31" --tz Asia/Jakarta

Success prints one JSON object to stdout and exits 0. Bad input prints
"ERROR <CODE>: ..." to stderr and exits 2. Usage mistakes print the
usage text to stderr and exit 2. Input is read from argv only, never
from stdin, and exactly one range is accepted per call.
"""

import json
import sys

from .errors import ParseError
from .parser import parse

USAGE = """usage: python3 -m daterange RANGE [--tz ZONE] [--json]

Parse one strict date range and print it as JSON.

  RANGE       YYYY-MM-DD, optionally with HH:MM[:SS[.ffffff]] and a zone
              (Z, +HH:MM, -HH:MM or [IANA-Name]); two ends joined by
              "..", " to " or " - ". A lone date means the whole day.
  --tz ZONE   zone for ends that carry none: an IANA name, UTC, or
              a +-HH:MM offset (default: UTC)
  --json      accepted for clarity; output is always JSON
  -h, --help  show this help

Examples:
  python3 -m daterange "2026-03-08[America/New_York]"
  python3 -m daterange "2024-02-28..2024-03-01"
  python3 -m daterange "2026-11-01 01:30[America/New_York]"   # error

Exit codes: 0 success, 2 bad input or usage, 1 internal error (a bug).
"""


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    positional = []
    default_tz = "UTC"
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in ("-h", "--help"):
            sys.stdout.write(USAGE)
            return 0
        elif arg == "--json":
            i += 1
        elif arg == "--tz":
            if i + 1 >= len(argv):
                return _usage_error("--tz needs a value, e.g. --tz Asia/Jakarta")
            default_tz = argv[i + 1]
            i += 2
        elif arg.startswith("--tz="):
            default_tz = arg[len("--tz="):]
            if not default_tz:
                return _usage_error("--tz needs a value, e.g. --tz=Asia/Jakarta")
            i += 1
        elif arg == "--":
            positional.extend(argv[i + 1:])
            break
        elif arg.startswith("--"):
            return _usage_error("unknown option %r" % arg)
        else:
            positional.append(arg)
            i += 1

    if len(positional) != 1:
        return _usage_error(
            "expected exactly one RANGE argument, got %d "
            "(input is read from argv only, not stdin)" % len(positional))

    try:
        result = parse(positional[0], default_tz=default_tz)
    except ParseError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    except Exception as exc:  # a bug, never bad input: say so honestly
        sys.stderr.write("ERROR INTERNAL: %s: %s\n"
                         % (type(exc).__name__, exc))
        return 1
    sys.stdout.write(json.dumps(result, indent=2) + "\n")
    return 0


def _usage_error(message):
    sys.stderr.write("ERROR USAGE: %s\n\n%s" % (message, USAGE))
    return 2
