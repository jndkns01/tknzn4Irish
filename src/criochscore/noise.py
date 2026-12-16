"""Token hygiene: drop corpus tokens that cannot be Irish words.

Web text brings in Twitter handles (AFPanna, ABCCuntas), numbers and dates (1950idí,
109ú, 0Cuntas), file names and usernames (AS_Jipinilla, 2424nissyaaa) and glued
camelCase (ThePunisher). None of these have morphology worth recording, and they
produce rows such as ``0Cuntas -> tas`` or ``ABCCuntas -> tas``.

``is_noise_token`` is True when a token

* is not made of letters with at most inner hyphens or apostrophes
  (digits, underscores, other punctuation, leading/trailing hyphen);
* has a lower-case letter directly before a capital (ThePunisher, DhonorB) -
  except after a lower-case urú (bhFuil, nGaeilge, tAthair, hÉirinn, gCeann) or Mc/Mac;
* has three or more capitals directly before a lower-case letter (ABCCuntas, ACIanna);
* repeats one letter three times or more (Aaaa).

Dates are the exception and are kept (``is_date_token``): ordinals such as ``109ú``,
``10ú`` and ranges ``11ú-12ú``, ``18-22ú``; decades ``1950idí``, ``1960í``, ``70í``;
and a year plus an Irish month, ``2017-Lúnasa``.

It does not try to recognise English or foreign words (Aachen, Abakan); that is the job
of the English filter or a confirmed word list.
"""
from __future__ import annotations

import re
from typing import Iterable

_LETTER = r"[^\W\d_]"
_WORD = re.compile(rf"^{_LETTER}+(?:[-'’]{_LETTER}+)*$")
_LOWER_UPPER = re.compile(r"[a-záéíóúàèìòùâêîôû][A-ZÁÉÍÓÚÀÈÌÒÙÂÊÎÔÛ]")
_CAPS_RUN_LOWER = re.compile(r"[A-ZÁÉÍÓÚ]{3,}[a-záéíóú]")
_TRIPLE = re.compile(r"(.)\1\1", re.IGNORECASE)
# lower-case urú letters that may legitimately precede a capital: bhFuil, nGaeilge, tAthair
_URU_LOWER = ("bhf", "bh", "mb", "gc", "nd", "ng", "bp", "dt", "ts", "n", "g", "m", "b", "d", "h", "t")
_NAME_PREFIX = ("Mac", "Mc")


_MONTHS = frozenset("""eanáir feabhra márta aibreán bealtaine meitheamh iúil lúnasa
meán-fómhair deireadh-fómhair samhain nollaig mhárta mheitheamh mhí""".split())
_DATE_PATTERNS = (
    re.compile(r"^\d{1,4}(?:ú|adh)$"),                                   # 109ú  10adh
    re.compile(r"^\d{1,4}(?:ú|adh)?-\d{1,4}(?:ú|adh)$"),                # 11ú-12ú  18-22ú  2ú-4ú
    re.compile(r"^\d{1,4}-ú$"),                                          # 19-ú (typo for 19ú)
    re.compile(r"^\d{2,4}(?:idí|aidí|dí|í)$"),                           # 1950idí  1960í  70í
)
_YEAR_MONTH = re.compile(r"^\d{4}-(?P<m>[^\W\d_]+(?:-[^\W\d_]+)?)$")


def is_date_token(word: str) -> bool:
    """Years, decades, ordinals and year-month forms that are written with digits."""
    w = word.strip()
    if any(p.match(w) for p in _DATE_PATTERNS):
        return True
    m = _YEAR_MONTH.match(w)
    return bool(m) and m.group("m").lower() in _MONTHS


def _after_allowed_prefix(w: str) -> str:
    """Strip a leading lower-case urú (when a capital follows) or Mac/Mc."""
    for p in _NAME_PREFIX:
        if w.startswith(p):
            return w[len(p):]
    for p in _URU_LOWER:  # longest first
        if w.startswith(p) and len(w) > len(p) and w[len(p)].isupper():
            return w[len(p):]
    return w


def is_noise_token(word: str) -> bool:
    w = word.strip()
    if is_date_token(w):
        return False
    if not w or not _WORD.match(w):
        return True
    rest = _after_allowed_prefix(w)
    if _LOWER_UPPER.search(rest) or _CAPS_RUN_LOWER.search(w) or _TRIPLE.search(w):
        return True
    return False


def filter_noise(tokens: Iterable[str]) -> tuple[list[str], int]:
    """Return ``(clean_tokens, n_dropped_tokens)`` keeping the token order."""
    kept, dropped = [], 0
    for t in tokens:
        if is_noise_token(t):
            dropped += 1
        else:
            kept.append(t)
    return kept, dropped


def load_word_list(path) -> frozenset[str]:
    """Words (lower-cased) from a CSV with an 'English Words' / 'word' column, or one per line."""
    import csv
    if not path:
        return frozenset()
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        return frozenset()
    head = [h.strip().lower() for h in rows[0]]
    col = next((head.index(h) for h in ("english words", "word", "words") if h in head), None)
    body = rows[1:] if col is not None else rows
    return frozenset(r[col if col is not None else 0].strip().lower() for r in body if r and r[col or 0].strip())
