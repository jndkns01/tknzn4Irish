"""Prefixes in their surface form.

A prefix that is itself lenited is recorded as it is spelt in the word: ``chomhaontaigh`` has
the prefix ``chomh`` (not ``comh``), ``phríomhchumhacht`` has ``phríomh``. This is only done
when the rest of the word, with the prefix removed and unlenited, is a word that occurs in
the corpus (``aontaigh``, ``choiste`` -> ``coiste``). A stem left after stripping a suffix is
not enough: ``tóir``, ``ins`` and ``ich`` occur in any web corpus, which would wrongly split
``mhonatóireacht``, ``fhoinsí`` and ``Dhúiche``.
"""

from __future__ import annotations

import re

from .refine import DENY_PREFIXES, delenite

_ONSETS = ("bh", "ch", "dh", "fh", "gh", "mh", "ph", "sh", "th")
_CLITIC_OR_NONE = ("", "d'", "D'", "m'", "M'", "b'", "B'")
_CAMEL = re.compile(r"[a-záéíóú][A-ZÁÉÍÓÚ]")


def _lenited_start(text: str) -> str:
    """The consonant+h at the start of ``text`` ('' if there is none or it is not an onset)."""
    t = text.lstrip("-'")
    if len(t) < 3:
        return ""
    on = t[:2].lower()
    if on not in _ONSETS:
        return ""
    if on == "bh" and t[2].lower() == "f":       # bhf is eclipsis
        return ""
    if on == "ch" and t[2].lower() == "t":       # no Irish word begins cht-
        return ""
    if t[2].lower() == "h":                      # doubled h is a typo
        return ""
    return on


def surface_prefix(word: str, row: tuple[str, str, str], prefixes: list[str], counts, min_root: int = 3) -> str:
    """The surface form of a lenited prefix at the start of ``word``, or '' if there is none.

    Only words with no prefix yet are considered. ``counts`` is a lower-cased Counter of the corpus.
    """
    uru, prefix, suffix = row
    if prefix or counts is None or uru not in _CLITIC_OR_NONE:
        return ""
    if any(ch.isdigit() for ch in word) or _CAMEL.search(word):
        return ""
    if not _lenited_start(word):
        return ""
    base = delenite(word)
    best = ""
    for p in prefixes:
        if (len(p) > len(best) and p.lower() not in DENY_PREFIXES
                and base.lower().startswith(p.lower())
                and len(base) - len(p) - len(suffix) >= min_root):      # a root is left after prefix AND suffix
            best = p
    if not best:
        return ""
    root = base[len(best):].lstrip("-'").lower()
    if not (counts.get(root, 0) > 0 or counts.get(delenite(root), 0) > 0):
        return ""
    return word[: len(best) + 1]


def apply_surface_prefixes(combined, tokens, prefixes, counts):
    """Record lenited prefixes in surface form, in place. Returns how many rows changed."""
    n = 0
    for word in dict.fromkeys(tokens):
        row = combined.get(word, ("", "", ""))
        p = surface_prefix(word, row, prefixes, counts)
        if p:
            combined[word] = (row[0], p, row[2])
            n += 1
    return combined, n
