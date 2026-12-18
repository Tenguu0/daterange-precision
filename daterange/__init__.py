"""Strict date-range parser (Code Olympics Winter 2026, Precision)."""

from .errors import ParseError
from .parser import parse

__all__ = ["parse", "ParseError"]
__version__ = "1.0.0"
