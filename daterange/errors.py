"""Coded errors.

Every failure the parser can produce is a ParseError carrying one of the
documented codes. The CLI prints ``ERROR <CODE>: <message>`` to stderr and
exits 2. There is no silent coercion and no traceback for bad input.
"""

CODES = (
    "EMPTY_INPUT",
    "INPUT_TOO_LONG",
    "BAD_FORMAT",
    "BAD_DATE",
    "BAD_TIME",
    "UNKNOWN_TIMEZONE",
    "BAD_OFFSET",
    "NONEXISTENT_TIME",
    "AMBIGUOUS_TIME",
    "REVERSED_RANGE",
)


class ParseError(Exception):
    """A user-input failure with a stable machine-readable code."""

    def __init__(self, code, message):
        assert code in CODES, code
        super().__init__(message)
        self.code = code
        self.message = message

    def __str__(self):
        return "ERROR %s: %s" % (self.code, self.message)
