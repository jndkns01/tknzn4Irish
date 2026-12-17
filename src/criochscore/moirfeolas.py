"""Stage 1 (optional): build a MoirfEolas table from a corpus.

A MoirfEolas is a CSV with columns ``word, urú, prefix, suffix`` describing
the ideal morpheme boundaries for each word. It's the reference data that
Stage 2 (CríochScore calculation) scores a tokenizer against.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .affixes import (
    SPECIAL_PREFIXES, add_bare_uru, build_combined_affix, load_prefixes, load_suffixes,
    set_known_prothesis,
)
from .noise import filter_noise, load_word_list
from .surface_prefix import apply_surface_prefixes
from .refine import LEXICAL_COUNT, MIN_STEM, load_protected, lower_counts, refine_table


def load_corpus(path: str | Path) -> list[str]:
    """Load a one-word-per-line corpus file."""
    tokens = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            word = line.strip()
            if word:
                tokens.append(word)
    return tokens


REQUIRED_COLUMNS = ("word", "urú", "prefix", "suffix")


def load_moirfeolas(path: str | Path) -> dict[str, tuple[str, str, str]]:
    """Read a MoirfEolas CSV into ``{word: (uru, prefix, suffix)}``.

    Every cell is read as text (so numeric-looking words stay strings and
    words like 'NA' aren't turned into NaN), empty affix cells become '',
    and rows with a blank word are dropped. Extra columns (e.g. a saved
    index column) are ignored.
    """
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    for col in REQUIRED_COLUMNS:
        if col not in df.columns:
            raise ValueError(f"MoirfEolas file is missing required column '{col}'.")
    df = df[df["word"].str.strip() != ""]
    return {
        word: (uru, prefix, suffix)
        for word, uru, prefix, suffix in zip(df["word"], df["urú"], df["prefix"], df["suffix"])
    }


def build_moirfeolas(
    corpus_path: str | Path,
    prefixes_path: str | Path,
    suffixes_path: str | Path,
    output_path: str | Path,
    filter_english: bool = False,
    include_bare_uru: bool = True,
    refine: bool = True,
    drop_noise: bool = True,
    protected_suffixes_path: str | Path | None = None,
    exclude_words_path: str | Path | None = None,
    lexical_words_path: str | Path | None = None,
    prothesis_words_path: str | Path | list | tuple | None = None,
    min_stem: int = MIN_STEM,
    lexical_count: int = LEXICAL_COUNT,
) -> pd.DataFrame:
    """Run the full Stage 1 pipeline and write the resulting MoirfEolas CSV.

    Parameters
    ----------
    corpus_path: one-word-per-line text file.
    prefixes_path / suffixes_path: one-affix-per-line text files.
    output_path: where to write the resulting MoirfEolas CSV.
    filter_english: if True, run words through fastText language ID and
        drop anything identified as English (not Irish). Requires the
        ``fasttext`` and ``huggingface_hub`` packages.
    include_bare_uru: also record words whose only morphology is an urú
        (nGaeilge, bhfuil, d'fhág). False reproduces the original build, which
        never recorded them (used for the published MoirfEolas).
    refine: re-check every suffix against the corpus (stem must be >= min_stem
        letters and preferably occur in the corpus; a frequent word whose stem never
        occurs is left whole; a prefix that swallows the root is dropped), drop
        listed-but-wrong prefixes (a, ro, do, dia, réa), invalid urús and words
        with digits. False reproduces the original longest-match behaviour.
    drop_noise: drop tokens that cannot be Irish words before building: digits and
        dates (1950idí, 109ú), usernames and file names (AS_Jipinilla), Twitter-style
        glued words (ABCCuntas, ThePunisher), runs like Aaaa. See ``criochscore.noise``.
        False keeps every token (original behaviour).
    lexical_words_path: list of word roots (one per line, e.g. foghlaim; write =comhair to match that
        exact word only) that are single words even
        though they look like prefix + lenited root (fo + ghlaim). Any word containing a root keeps
        its urú and suffix but gets no prefix.
    prothesis_words_path: words (CSV with a 'word' column, or one per line) whose h-prothesis is known
        from the analyser (+hPref, written by parse_analyser.py as prothesis_gold.csv). Their urú is
        kept even when the bare word is absent from the corpus.
    exclude_words_path: CSV (column "English Words" or "word") or plain list of words to
        remove before building, e.g. your hand-confirmed English list. Matching is exact
        and case-insensitive.
    protected_suffixes_path: file of suffixes (one per line) that annotation showed to be
        reliable. They keep the longest-match behaviour and are never dropped as "part of
        a whole word" (aigh, aithe, eacht, ...). Optional.
    """
    tokens = load_corpus(corpus_path)
    print(f"Loaded {len(tokens)} words from corpus.")

    if drop_noise:
        tokens, n_noise = filter_noise(tokens)
        print(f"Dropped {n_noise} noise tokens (digits, underscores, glued/camelCase, repeats).")

    if filter_english:
        from .english_filter import find_english_words

        english_words = set(find_english_words(tokens))
        print(f"Removing {len(english_words)} distinct words identified as English.")
        tokens = [t for t in tokens if t not in english_words]

    if exclude_words_path:
        ex = load_word_list(exclude_words_path)
        before = len(tokens)
        tokens = [t for t in tokens if t.lower() not in ex]
        print(f"Removed {before - len(tokens)} tokens on the exclude list ({len(ex)} words listed).")

    known_h: set[str] = set()
    if prothesis_words_path:
        paths = [prothesis_words_path] if isinstance(prothesis_words_path, (str, Path)) else prothesis_words_path
        for pth in paths:
            known_h |= set(load_word_list(pth))
        print(f"{len(known_h)} words with analyser-confirmed h-prothesis.")
    set_known_prothesis(known_h)

    print(f"Building MoirfEolas from {len(tokens)} words.")

    all_prefixes = load_prefixes(prefixes_path)
    all_suffixes = load_suffixes(suffixes_path)

    combined_affix = build_combined_affix(tokens, all_prefixes, all_suffixes, SPECIAL_PREFIXES)
    if include_bare_uru:
        from collections import Counter

        before = len(combined_affix)
        add_bare_uru(combined_affix, tokens, Counter(tokens), SPECIAL_PREFIXES)
        print(f"Added {len(combined_affix) - before} words with a bare urú.")

    counts = lower_counts(tokens)
    if refine:
        before = len(combined_affix)
        combined_affix = refine_table(
            combined_affix, all_suffixes, counts, min_stem, lexical_count, SPECIAL_PREFIXES,
            load_protected(protected_suffixes_path),
        )
        print(f"Refined suffixes/prefixes/urús: {before - len(combined_affix)} rows had nothing left.")

    # a prefix that is itself lenited is recorded as it is spelt (chomh-, phríomh-)
    combined_affix, n_surface = apply_surface_prefixes(combined_affix, tokens, all_prefixes, counts)
    print(f"Prefixes recorded in lenited (surface) form: {n_surface}")

    if lexical_words_path:
        entries = load_word_list(lexical_words_path)
        # Two kinds of line:
        #   root      matched anywhere in the word; the prefix is removed (urú and suffix are kept)
        #   =word     that exact word only (case-insensitive): a single morpheme, so prefix and
        #             suffix are removed (an urú is kept)
        whole = {e[1:] for e in entries if e.startswith("=")}
        roots = [e for e in entries if not e.startswith("=")]
        hit = [w for w in combined_affix if w.lower() in whole or any(r in w.lower() for r in roots)]
        for w in hit:
            uru, _prefix, suffix = combined_affix[w]
            if w.lower() in whole:
                suffix = ""                      # a whole word has no suffix either
            if uru or suffix:
                combined_affix[w] = (uru, "", suffix)
            else:
                del combined_affix[w]
        print(f"Lexical words: {len(hit)} rows lost their prefix.")

    rows = []
    for word, v in combined_affix.items():
        rows.append({"word": word, "urú": v[0], "prefix": v[1], "suffix": v[2]})
    boundaries = pd.DataFrame(rows, columns=["word", "urú", "prefix", "suffix"])

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    boundaries.to_csv(output_path, index=False)

    set_known_prothesis(())
    print(f"MoirfEolas created with {len(boundaries)} entries -> {output_path}")
    return boundaries
