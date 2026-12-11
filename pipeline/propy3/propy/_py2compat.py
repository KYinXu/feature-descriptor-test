# -*- coding: utf-8 -*-
"""Python 2 rounding semantics, for bit-for-bit agreement with the original pipeline.

propy rounds nearly every descriptor it returns (`round(value, 2)` or
`round(value, 3)`). Python 2.7 and Python 3 both round the *exact* binary value
of the double, but they break ties differently:

    Python 2.7  ROUND_HALF_UP    round(15.625, 2) -> 15.63
    Python 3    ROUND_HALF_EVEN  round(15.625, 2) -> 15.62

Ties are not rare here: amino-acid and dipeptide compositions are ratios of
small integers scaled by 100, so values such as 15.625 (5/32 * 100) land exactly
on a midpoint. Left unaddressed, this shifts ~0.09% of descriptor values by one
unit in the last decimal relative to the published descriptor tables.

Each propy module that calls round() shadows the builtin with py2round, so the
Python 3 port reproduces the Python 2 descriptor values exactly.
"""

from decimal import Decimal, ROUND_HALF_UP

__all__ = ["py2round"]


def py2round(number, ndigits=None):
    """round() with Python 2.7 semantics (ties away from zero).

    Returns a float, as Python 2's round() always did -- note that Python 3's
    builtin returns an int when ndigits is omitted.
    """
    value = float(number)
    n = 0 if ndigits is None else int(ndigits)
    try:
        quantum = Decimal(1).scaleb(-n)
        return float(Decimal(value).quantize(quantum, rounding=ROUND_HALF_UP))
    except (ArithmeticError, ValueError, OverflowError):
        # inf, nan, or an exponent too large to quantize: nothing to round.
        return value
