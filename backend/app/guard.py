"""Number guard: a generated reply may only contain numbers that code computed or the founder said.

Limitation: it checks digits (Latin and Telugu), not numbers spelled out in words, so the phrasing
prompt also instructs the model to always write amounts as digits.
"""
import re

_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
_TELUGU_DIGITS = str.maketrans("౦౧౨౩౪౫౬౭౮౯", "0123456789")
SMALL = 3  # list numbering and counts like "2 things" are always allowed


def numbers_in(text: str) -> set[float]:
    out = set()
    for m in _NUM.findall(str(text).translate(_TELUGU_DIGITS)):
        try:
            out.add(round(float(m.replace(",", "")), 2))
        except ValueError:
            pass
    return out


def allowed_numbers(*sources) -> set[float]:
    """Every number found anywhere inside the given facts (dicts, lists, strings, numbers)."""
    out: set[float] = set()
    for src in sources:
        if isinstance(src, bool) or src is None:
            continue
        if isinstance(src, (int, float)):
            out.add(round(abs(float(src)), 2))
        elif isinstance(src, str):
            out |= numbers_in(src)
        elif isinstance(src, dict):
            out |= allowed_numbers(*src.keys(), *src.values())
        elif isinstance(src, (list, tuple, set)):
            out |= allowed_numbers(*src)
    return out


def unsupported(text: str, *sources) -> list[float]:
    """Numbers in `text` that are not backed by `sources`. An empty list means the reply passes."""
    allowed = allowed_numbers(*sources)
    return sorted(n for n in numbers_in(text) if n > SMALL and n not in allowed)
