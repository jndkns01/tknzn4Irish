"""Follow words through each stage of the build, using your real corpus and affix lists.

    python scripts/debug_word.py \
        --corpus data/ga_words_per_line.txt \
        --words Dhearbhú Dhúiche fhoinsí Bhunachar mhonatóireacht

For each word it prints: the row after the first match (build_combined_affix), the row after the
corpus-aware refine, the surface prefix step, and the corpus counts it relied on.
"""
from __future__ import annotations

import argparse
import unicodedata

from criochscore.affixes import SPECIAL_PREFIXES, build_combined_affix, load_prefixes, load_suffixes
from criochscore.surface_prefix import surface_prefix
from criochscore.moirfeolas import load_corpus
from criochscore.noise import filter_noise
from criochscore.refine import delenite, lower_counts, refine_row, with_paradigms


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--prefixes", default="data/MoirfEolas/Affixes/final_prefixes.txt")
    ap.add_argument("--suffixes", default="data/MoirfEolas/Affixes/final_suffixes.txt")
    ap.add_argument("--words", nargs="+", required=True)
    args = ap.parse_args()

    tokens, _ = filter_noise(load_corpus(args.corpus))
    counts = lower_counts(tokens)
    prefixes, suffixes = load_prefixes(args.prefixes), load_suffixes(args.suffixes)
    cc = with_paradigms(counts, suffixes)
    first = build_combined_affix(tokens, prefixes, suffixes, SPECIAL_PREFIXES)

    for w in args.words:
        w = unicodedata.normalize("NFC", w)
        print(f"\n=== {w}   (corpus count {counts.get(w.lower(), 0)}, unlenited {delenite(w).lower()}: "
              f"{counts.get(delenite(w).lower(), 0)})")
        row = first.get(w, ("", "", ""))
        print(f"  1. first match      urú={row[0]!r} prefix={row[1]!r} suffix={row[2]!r}")
        ref = refine_row(w, row, suffixes, cc, protected=frozenset())
        ref = ref if ref is not None else ("", "", "")
        print(f"  2. after refine     urú={ref[0]!r} prefix={ref[1]!r} suffix={ref[2]!r}")
        prefix = surface_prefix(w, ref, prefixes, counts)
        print(f"  3. surface prefix   {prefix!r}" + ("" if prefix else "  (none)"))
        if prefix:
            base = delenite(w)
            root = base[len(prefix) - 1:]      # surface prefix has one extra letter
            print(f"     lenited prefix {prefix!r} was accepted; root left = {root!r}: "
                  f"count {counts.get(root.lower(), 0)}, unlenited {counts.get(delenite(root.lower()), 0)}")
        cands = [p for p in prefixes if delenite(w).lower().startswith(p.lower())]
        print(f"     prefixes in your list that match the start: {cands}")


if __name__ == "__main__":
    main()
