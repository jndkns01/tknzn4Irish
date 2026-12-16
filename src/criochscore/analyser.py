"""Read the output of a morphological analyser / guesser and classify corpus words.

Input format (tab separated, one analysis per line, groups separated by blank lines):

    steamier   steamier+Foreign+English+Adj
    nGaeilge   Gaeilge+Prop+Noun+Fem+Com+Sg+Ecl
    chun       chun+Prep+Simp
    geallsealbhóir  geallsealbhóir+Guess+Noun+Masc+Com+Sg

A word's analyses decide what it is:

    foreign      every analysis carries +Foreign (steamier). Removable.
    guess_only   every analysis carries +Guess: the analyser does not know the word and
                 is guessing. Often a name or a misspelling, but also real Irish
                 compounds (geallsealbhóir), so it is NOT removed automatically.
    native       at least one analysis is neither +Foreign nor +Guess.

Tags give more than a filter: +Ecl is an eclipsis label, +hPref marks h-prothesis, the lemma is
the dictionary form, and the first tag is the part of speech.
"""
from __future__ import annotations

import re
import csv
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

# Letters that Irish spelling does not use. A word with one of these that the analyser
# only recognises as foreign or as a guess is almost certainly not Irish.
NON_IRISH_LETTERS = frozenset("jkqvwxyz")
# Spellings Irish does not use, checked only for words the analyser merely guessed at
# (ghee, shoppier, Charlie's, parachutists, SHGM). Tested on 60 hand-labelled rows: no real words hit.
NON_IRISH_SPELLING = re.compile(
    r"(ee|oo|pp|uu)|'s$|(ists|iers)$|^[^aeiouáéíóú0-9]+$"     # digit tokens belong to the noise filter
)
_FADA = re.compile(r"[áéíóú]")                                    # Irish text: never judged by this rule
ECLIPSED_ONSETS = ("bhf", "mb", "gc", "nd", "ng", "bp", "dt")
CLOSED_CLASS = frozenset({"Prep", "Art", "Cop", "Det", "Conj", "Pron", "Part", "Interj", "Pro"})


@dataclass
class WordInfo:
    word: str
    analyses: list[tuple[str, tuple[str, ...]]] = field(default_factory=list)  # (lemma, tags)

    @property
    def n(self) -> int:
        return len(self.analyses)

    def _all(self, tag: str) -> bool:
        return bool(self.analyses) and all(tag in tags for _, tags in self.analyses)

    def _any(self, tag: str) -> bool:
        return any(tag in tags for _, tags in self.analyses)

    @property
    def foreign(self) -> bool:
        return self._all("Foreign")

    @property
    def guess_only(self) -> bool:
        return bool(self.analyses) and all("Guess" in t and "Foreign" not in t for _, t in self.analyses)

    @property
    def native(self) -> bool:
        return any("Foreign" not in t and "Guess" not in t and "Punct" not in t for _, t in self.analyses)

    @property
    def punct_only(self) -> bool:
        return self._all("Punct")

    @property
    def has_ecl(self) -> bool:
        return self._any("Ecl")

    @property
    def ecl_only(self) -> bool:
        real = [t for _, t in self.analyses if "Guess" not in t and "Foreign" not in t]
        return bool(real) and all("Ecl" in t for t in real)

    @property
    def foreign_language(self) -> str:
        for _, tags in self.analyses:
            if "Foreign" in tags:
                i = tags.index("Foreign")
                if i + 1 < len(tags) and tags[i + 1][:1].isupper() and tags[i + 1] not in (
                        "Noun", "Adj", "Verb", "Adv", "Prop"):
                    return tags[i + 1]
        return ""

    # --- is the eclipsis visible on the surface, and does the lemma agree? ---
    @property
    def ecl_onset(self) -> str:
        w = self.word.lower()
        return next((e for e in ECLIPSED_ONSETS if w.startswith(e) and len(w) > len(e)), "")

    @property
    def ecl_confirmed(self) -> bool:
        """The word spells an eclipsed onset (mb gc nd ng bp dt bhf, which no Irish word starts
        with unmutated) AND the analyser has a non-foreign +Ecl reading for it. The lemma is
        not required to agree: for compounds it is only the last element (bhfeidhmchlár ->
        clár) and the analyser sometimes lemmatises wrongly (gcostaisí -> taise).
        +Ecl on words with no visible eclipsis is not confirmed."""
        return bool(self.ecl_onset) and any(
            "Ecl" in t and "Foreign" not in t for _, t in self.analyses)

    @property
    def ecl_lemma_agrees(self) -> bool:
        """Stricter: an +Ecl lemma starts with the plain letter (gcomhar / comhar)."""
        on = self.ecl_onset
        return bool(on) and any("Ecl" in t and "Foreign" not in t and l[:1].lower() == on[-1]
                                for l, t in self.analyses)

    @property
    def lemmas(self) -> list[str]:
        seen: dict[str, None] = {}
        for lemma, tags in self.analyses:
            if "Guess" not in tags and "Foreign" not in tags:
                seen.setdefault(lemma, None)
        return list(seen)

    @property
    def pos(self) -> list[str]:
        seen: dict[str, None] = {}
        for _, tags in self.analyses:
            if tags:
                seen.setdefault(tags[0], None)
        return list(seen)

    @property
    def closed_class(self) -> bool:
        return any(t in CLOSED_CLASS for _, tags in self.analyses for t in tags[:2])


def parse_analyser(path: str | Path) -> dict[str, WordInfo]:
    """Parse the analyser output. Returns {exact word: WordInfo}."""
    words: dict[str, WordInfo] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if "\t" not in line:
                continue
            word, analysis = line.split("\t", 1)
            word, analysis = word.strip(), analysis.strip()
            if not word or not analysis:
                continue
            parts = analysis.split("+")
            lemma = parts[0] if parts[0] else "+"
            tags = tuple(p for p in parts[1:] if p)
            words.setdefault(word, WordInfo(word)).analyses.append((lemma, tags))
    return words


def exclusion_list(words: dict[str, WordInfo], use_orthography: bool = True):
    """Words (lower-cased) to remove, with reason and language.

    A lower-cased form is removed only if EVERY cased variant is foreign (or, with
    ``use_orthography``, unknown/guessed and spelt with a letter Irish does not use), so
    that an Irish word is never removed because a capitalised namesake is English.
    """
    groups: dict[str, list[WordInfo]] = defaultdict(list)
    for w in words.values():
        groups[w.word.lower()].append(w)
    out = []
    for low, infos in groups.items():
        if any(i.native or i.punct_only for i in infos):
            continue
        if all(i.foreign for i in infos):
            lang = next((i.foreign_language for i in infos if i.foreign_language), "")
            out.append((low, "foreign_tag", lang))
        elif use_orthography and all(i.foreign or i.guess_only for i in infos) \
                and any(ch in NON_IRISH_LETTERS for ch in low):
            out.append((low, "non_irish_letters", ""))
        elif use_orthography and all(i.foreign or i.guess_only for i in infos) \
                and NON_IRISH_SPELLING.search(low) and not _FADA.search(low):
            out.append((low, "non_irish_spelling", ""))
    return sorted(out)


def write_csv(path, rows, fields):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
