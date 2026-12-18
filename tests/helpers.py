"""Shared assertions: a case either parses to checked values or fails
with exactly the documented error code."""

import unittest

from daterange import ParseError, parse


class Case(unittest.TestCase):
    def ok(self, text, **expected):
        result = parse(text)
        for key, value in expected.items():
            self.assertEqual(result[key], value,
                             "%s: %s" % (text, key))
        return result

    def err(self, text, code):
        with self.assertRaises(ParseError) as caught:
            parse(text)
        self.assertEqual(caught.exception.code, code, text)
        return caught.exception
