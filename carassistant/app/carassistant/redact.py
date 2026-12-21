"""What never belongs into a log or a history: the vehicle identification number (VIN). Pages that SHOW the car keep it; lines, traffic bodies, data points and the
history of a plugin get ``MARK`` instead (also a number written as the hex bytes of a control unit, when the car's own number is known)."""

from __future__ import annotations

import re

MARK = "***VIN***"
# 17 letters and digits without I, O, Q, at least one letter, the last four digits (the serial number): so a time stamp, a long number or an ordinary word stays
_VIN = re.compile(r"(?<![A-Za-z0-9])(?=[0-9]{0,12}[A-HJ-NPR-Za-hj-npr-z])[A-HJ-NPR-Za-hj-npr-z0-9]{13}[0-9]{4}(?![A-Za-z0-9])")


def vin(value: object, known: str | None = None) -> object:
    """``value`` without a VIN; anything that is no text comes back as it is. ``known``: the number of this car, found in any form (also a shorter chassis number
    and its hex bytes, with or without blanks)."""
    if not isinstance(value, str) or len(value) < 8:
        return value
    out = _VIN.sub(MARK, value)
    number = (known or "").strip()
    if len(number) >= 8:
        out = re.sub(re.escape(number), MARK, out, flags=re.I)
        for form in {number, number.upper()}:  # (a control unit sends the upper-case letters)
            out = re.sub(r" ?".join(f"{byte:02X}" for byte in form.encode()), MARK, out, flags=re.I)
    return out
