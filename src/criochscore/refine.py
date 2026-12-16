"""Corpus-aware clean-up of a freshly built MoirfEolas table.

The original build takes the *longest* matching suffix and any listed prefix.
Annotating about 290 suffix rows showed the typical failures:

* the word is its own stem (bean, mian, seomra, slán, réidh, cinnte)
* a prefix swallows the root (ceannasaithe -> ceann + as + aithe)
* the longest suffix takes a vowel that belongs to the stem (radacaí, aidh/eoidh)
* a prefix that is really part of the word (a-, ro-, do-, dia-, réa-)
* an urú on a word that is already complete (n-seomra)
* digits other than dates (20-bliain, 24h; dates such as 62ú or 1950idí are kept)

``refine_row`` fixes these for one row; ``refine_table`` applies it to a table.
``counts`` must be a *lower-cased* Counter of corpus tokens. With ``counts=None``
only the corpus-free rules run (minimum stem, prefix deny-list, prefix-eats-root).
"""

from __future__ import annotations

from collections import Counter
from typing import Iterable

from .affixes import SPECIAL_PREFIXES, confirm_uru
from .noise import is_date_token

MIN_STEM = 3
LEXICAL_COUNT = 5
MIN_WHOLE_ROOT = 5   # a remainder shorter than this is not trusted to be a word (an+sa, comh+acht)

# Listed as prefixes, but in the annotated samples they were wrong 13 times out
# of 13 (aghaidh, roghnaigh, domhain, diathesis, réachtúil). Kept only when a
# hyphen follows (do-ghlactha). 'ró' (with a fada) is a real prefix and is not here.
DENY_PREFIXES = frozenset({"a", "ro", "do", "dia", "réa"})

_LENITABLE = "bcdfgmpst"


def delenite(s: str) -> str:
    """'chomhar' -> 'comhar' (drop the h after a lenitable first letter)."""
    if len(s) >= 3 and s[0].lower() in _LENITABLE and s[1] in "hH":
        return s[0] + s[2:]
    return s


def load_protected(path) -> frozenset[str]:
    """Read a one-suffix-per-line file (suffixes your annotations show to be reliable)."""
    if not path:
        return frozenset()
    with open(path, encoding="utf-8") as f:
        return frozenset(line.strip().lower() for line in f if line.strip())


def lower_counts(tokens: Iterable[str]) -> Counter:
    return Counter(t.lower() for t in tokens)


def _stem(after: str, suffix: str) -> str:
    return after[: len(after) - len(suffix)].rstrip("-'")


class CorpusCounts(Counter):
    """Lower-cased token counts plus ``paradigm``: stem -> the suffix forms it occurs with."""
    paradigm: dict = {}


MIN_OTHER_FORMS = 1


def build_paradigms(words: Iterable[str], suffixes: Iterable[str]) -> dict[str, set[str]]:
    """For every corpus word and every listed suffix it ends with, record stem -> {suffix}."""
    by_len: dict[int, set[str]] = {}
    for s in suffixes:
        if s:
            by_len.setdefault(len(s), set()).add(s.lower())
    paradigm: dict[str, set[str]] = {}
    for w in words:
        for n, group in by_len.items():
            if len(w) > n and w[-n:] in group:
                paradigm.setdefault(w[:-n].rstrip("-'"), set()).add(w[-n:])
    return paradigm


def with_paradigms(counts, suffixes: Iterable[str]) -> CorpusCounts:
    """Return counts that also know which suffix forms each stem occurs with."""
    cc = CorpusCounts(counts)
    cc.paradigm = build_paradigms(list(cc), suffixes)
    return cc


def _attested(stem: str, counts, suffix: str = "") -> bool:
    """A stem is real if it occurs on its own, or with at least ``MIN_OTHER_FORMS`` other
    suffix forms in the corpus (bound stems such as abhcóid- or aont- never stand alone
    but occur as abhcóide/abhcóidí, aontaigh/aontaithe/aontaím)."""
    s = stem.lower()
    if counts.get(s, 0) > 0 or counts.get(delenite(s), 0) > 0:
        return True
    paradigm = getattr(counts, "paradigm", None)
    if not paradigm:
        return False
    forms = paradigm.get(s, set()) | paradigm.get(delenite(s), set())
    return len(forms - {suffix.lower()}) >= MIN_OTHER_FORMS


def pick_suffix(
    after: str,
    candidates: Iterable[str],
    counts=None,
    min_stem: int = MIN_STEM,
    lexical_count: int = LEXICAL_COUNT,
    protected: frozenset[str] = frozenset(),
) -> str:
    """Choose the suffix for ``after`` (word minus urú and prefix), or ''.

    ``protected`` holds suffixes your annotations showed to be reliable (aigh, aithe,
    eacht, ...). If the longest valid candidate is protected it simply wins, and a
    protected candidate is never removed by the whole-word rule below, so verbs such as
    aontaigh (aont+aigh, although the noun 'aonta' exists) keep their suffix.

    Length alone no longer decides. Candidates whose stem is shorter than
    ``min_stem`` are discarded; of the rest the longest one whose stem occurs in
    the corpus wins (so 'aí' loses to 'í' when only the shorter stem exists).
    If no stem occurs, a word seen at least ``lexical_count`` times is treated
    as a whole lexical item (seomra, not seom+ra) and gets no suffix; rarer
    words keep the longest candidate (productive forms such as chlóbhuala).
    """
    ok = sorted(
        {s for s in candidates if s and after.lower().endswith(s.lower())
         and len(_stem(after, s)) >= min_stem},
        key=len, reverse=True,
    )
    if not ok:
        return ""
    prot = [s for s in ok if s.lower() in protected]
    if prot and ok[0] == prot[0]:
        return ok[0]
    if counts is None:
        return ok[0]
    for s in ok:
        if _attested(_stem(after, s), counts, s):
            return s
    if counts.get(after.lower(), 0) >= lexical_count:
        return prot[0] if prot else ""
    return ok[0]


def refine_row(
    word: str,
    row: tuple[str, str, str],
    suffixes: list[str],
    counts=None,
    min_stem: int = MIN_STEM,
    lexical_count: int = LEXICAL_COUNT,
    special_prefixes: dict[str, list[str]] | None = None,
    protected: frozenset[str] = frozenset(),
) -> tuple[str, str, str] | None:
    """Return the corrected ``(uru, prefix, suffix)``; None if nothing is left
    (or the word contains digits and is not a date). Dates (109ú, 1950idí) are
    returned exactly as built: their stems are numbers, not words."""
    if is_date_token(word):
        return row if any(row) else None
    if any(ch.isdigit() for ch in word):
        return None
    uru, prefix, suffix = row

    # urú only where it is genuinely there (not n-+seomra). The text after the
    # claimed urú is still what the suffix is judged on, so a bogus urú cannot
    # make a whole word look like a stem.
    if uru and not word.startswith(uru):
        uru = ""
    rest = word[len(uru):]
    if uru and counts is not None and not confirm_uru(word, uru, counts, special_prefixes or SPECIAL_PREFIXES):
        uru = ""
        # the prefix was found on the text after the claimed urú (t + éastair -> éa-); with the
        # urú gone it no longer starts the word, so it cannot stay
        if prefix and not word.lower().startswith(prefix.lower()):
            prefix = ""

    # a prefix must really start the word, and not be on the deny-list
    if prefix and not rest.lower().startswith(prefix.lower()):
        prefix = ""
    if prefix.lower() in DENY_PREFIXES and not rest[len(prefix):].startswith("-"):
        prefix = ""
    # no Irish root begins cht-: nua+chtán is really nuacht+án, so the prefix ate the root
    if prefix and rest[len(prefix):].lstrip("-'").lower().startswith("cht"):
        prefix = ""

    def remainder_is_a_word() -> bool:
        """What follows the prefix is itself a frequent standalone word (féin+mheas,
        páirt+diúscartha), so the prefix is real and the suffix guess is spurious."""
        if counts is None or not prefix:
            return False
        rem = rest[len(prefix):].lstrip("-'").lower()
        if len(rem) < MIN_WHOLE_ROOT:
            return False
        return max(counts.get(rem, 0), counts.get(delenite(rem), 0)) >= lexical_count

    if suffix:  # only words that already had a suffix are reconsidered
        if prefix and len(_stem(rest[len(prefix):], suffix)) < min_stem \
                and len(_stem(rest, suffix)) >= min_stem:
            # prefix + suffix leave no root (ceann+as+aithe, sop+anna): the prefix
            # is really the start of the root, so keep the suffix and drop the prefix --
            # unless the remainder is a word of its own (féin+mheas): then keep the prefix
            if remainder_is_a_word():
                suffix = ""
            else:
                prefix = ""
        if suffix:
            cands = {s for s in suffixes if rest.lower().endswith(s.lower())}
            cands.add(suffix)
            chosen = pick_suffix(rest[len(prefix):], cands, counts, min_stem, lexical_count, protected)
            if not chosen and prefix:
                if remainder_is_a_word():
                    pass                         # páirt+diúscartha: keep the prefix, no suffix
                else:
                    chosen2 = pick_suffix(rest, cands, counts, min_stem, lexical_count, protected)
                    if chosen2:
                        prefix, chosen = "", chosen2
            suffix = chosen

    # a prefix and a suffix may never overlap (bhara + ainn in bharainn)
    if prefix and suffix and len(rest) - len(prefix) - len(suffix) < 0:
        prefix = ""

    if not (uru or prefix or suffix):
        return None
    return uru, prefix, suffix


def refine_table(
    combined: dict[str, tuple[str, str, str]],
    suffixes: list[str],
    counts=None,
    min_stem: int = MIN_STEM,
    lexical_count: int = LEXICAL_COUNT,
    special_prefixes: dict[str, list[str]] | None = None,
    protected: frozenset[str] = frozenset(),
) -> dict[str, tuple[str, str, str]]:
    if counts is not None and not getattr(counts, "paradigm", None):
        counts = with_paradigms(counts, suffixes)
    out: dict[str, tuple[str, str, str]] = {}
    for word, row in combined.items():
        new = refine_row(word, row, suffixes, counts, min_stem, lexical_count, special_prefixes, protected)
        if new is not None:
            out[word] = new
    return out
