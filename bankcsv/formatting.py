"""Labels, money and a small table for the command line."""

from decimal import Decimal

MAX_WIDTH = 80

LABELS = {
    "en": {
        "encoding": "Encoding", "delimiter": "Delimiter", "rows": "Rows",
        "kept": "Kept", "problems": "Kept out", "blank": "Blank lines",
        "preamble": "Preamble lines", "count": "Count", "reason": "Reason",
        "line": "Line", "cells": "Cells as they came", "wrote": "Wrote", "warning": "Kept, with a warning",
        "net": "Net of the kept rows",
    },
    "ar": {
        "encoding": "الترميز", "delimiter": "الفاصل", "rows": "السطور",
        "kept": "اتقرأ", "problems": "اتستبعد", "blank": "سطور فاضية",
        "preamble": "سطور مقدمة", "count": "العدد", "reason": "السبب",
        "line": "السطر", "cells": "الخلايا زي ما جت", "wrote": "اتكتب في", "warning": "اتقرأ مع تنبيه",
        "net": "صافي السطور المقروءة",
    },
}


def label(lang: str, key: str) -> str:
    """One label in the chosen language."""
    return LABELS[lang][key]


def money(amount: Decimal, lang: str) -> str:
    """An amount with its currency."""
    text = f"{amount:.2f}"
    return f"{text} ج.م" if lang == "ar" else f"EGP {text}"


def _cut(text: str, width: int) -> str:
    return text if len(text) <= width else text[: max(width - 1, 0)] + "\u2026"


def table(headers: list[str], rows: list[list[str]], max_width: int = MAX_WIDTH) -> str:
    """Fixed-width table that never runs past max_width characters."""
    cols = len(headers)
    widths = [len(str(h)) for h in headers]
    for row in rows:
        for index in range(cols):
            widths[index] = max(widths[index], len(str(row[index])))
    while sum(widths) + 2 * (cols - 1) > max_width:
        widest = widths.index(max(widths))
        if widths[widest] <= 4:
            break
        widths[widest] -= 1

    def fmt(row: list[str]) -> str:
        return "  ".join(_cut(str(row[i]), widths[i]).ljust(widths[i]) for i in range(cols)).rstrip()

    lines = [fmt(headers), "  ".join("-" * w for w in widths)]
    lines.extend(fmt(row) for row in rows)
    return "\n".join(lines)
