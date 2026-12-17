"""Does the new suffix logic agree with your annotations?

    python scripts/suffix_regression.py \
        --labels data/MoirfEolas/annotations/suffix_labels.csv \
        --moirfeolas data/MoirfEolas/MoirfEolas_v1.csv \
        --suffixes data/MoirfEolas/Affixes/final_suffixes.txt \
        --corpus ga_words_per_line.txt \
        --output-dir suffix_regression/

Labels file: the suffix_examples tab exported as CSV (columns suffix, kind, word, stem,
"correct?", notes). Rows marked y mean "this suffix was right"; n means it was wrong.

For every labelled word the OLD row comes from --moirfeolas and the NEW row from
criochscore.refine.refine_row. A y row passes if the suffix is unchanged; an n row passes
if the row changed (suffix, prefix or urú). Rows that fail are written to
regression_rows.csv so you can read the notes next to them.

--corpus is optional (one token per line; repeats are counts). Without it only the
corpus-free rules run (minimum stem, prefix deny-list, prefix-eats-root).
"""
from __future__ import annotations

import argparse
import csv
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from criochscore.affixes import load_suffixes
from criochscore.moirfeolas import load_moirfeolas
from criochscore.refine import LEXICAL_COUNT, MIN_STEM, load_protected, refine_row, with_paradigms


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--moirfeolas", required=True)
    ap.add_argument("--suffixes", required=True)
    ap.add_argument("--corpus")
    ap.add_argument("--min-stem", type=int, default=MIN_STEM)
    ap.add_argument("--lexical-count", type=int, default=LEXICAL_COUNT)
    ap.add_argument("--protected-suffixes", help="File of reliable suffixes (as for build-moirfeolas).")
    ap.add_argument("--extra-suffixes", help="File of suffixes to add to --suffixes for this run only.")
    ap.add_argument("--output-dir", required=True)
    args = ap.parse_args()

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    suffixes = load_suffixes(args.suffixes)
    if args.extra_suffixes:
        suffixes += [s.strip() for s in open(args.extra_suffixes, encoding="utf-8")
                     if s.strip() and s.strip() not in ("r", "t")]
    old = load_moirfeolas(args.moirfeolas)
    protected = load_protected(args.protected_suffixes)

    counts = None
    if args.corpus:
        counts = Counter()
        with open(args.corpus, encoding="utf-8") as f:
            for line in f:
                w = unicodedata.normalize("NFC", line.strip())
                if w:
                    counts[w.lower()] += 1

    if counts is not None:
        counts = with_paradigms(counts, suffixes)

    with open(args.labels, encoding="utf-8", newline="") as f:
        rdr = csv.reader(f)
        header = next(rdr)
        idx = {name: i for i, name in enumerate(header)}
        labelled = []
        for r in rdr:
            r = r + [""] * (len(header) - len(r))
            lab = r[idx["correct?"]].strip().lower()
            if lab in ("y", "n"):
                labelled.append({"suffix": r[idx["suffix"]], "word": r[idx["word"]], "label": lab,
                                 "notes": r[idx["notes"]] if "notes" in idx else ""})

    results, missing = [], 0
    tally = Counter()
    per_suffix: dict[str, Counter] = defaultdict(Counter)
    for r in labelled:
        row = old.get(r["word"])
        if row is None:
            missing += 1
            continue
        new = refine_row(r["word"], row, suffixes, counts, args.min_stem, args.lexical_count, protected=protected)
        new_row = new if new is not None else ("", "", "")
        changed = new_row != row
        same_suffix = new_row[2] == row[2]
        ok = same_suffix if r["label"] == "y" else changed
        tally[(r["label"], ok)] += 1
        per_suffix[r["suffix"]][(r["label"], ok)] += 1
        results.append({**r, "old": "|".join(row), "new": "|".join(new_row), "pass": ok})

    ny = tally[("y", True)] + tally[("y", False)]
    nn = tally[("n", True)] + tally[("n", False)]
    lines = ["# Suffix regression", "",
             f"Labelled rows found in MoirfEolas: {len(results)} (not found: {missing}).",
             f"Corpus counts used: {'yes' if counts is not None else 'no (corpus-free rules only)'}", "",
             f"- y rows (suffix was right): suffix kept in {tally[('y', True)]}/{ny}"
             + (f" = {100 * tally[('y', True)] / ny:.0f}%" if ny else ""),
             f"- n rows (suffix was wrong): row changed in {tally[('n', True)]}/{nn}"
             + (f" = {100 * tally[('n', True)] / nn:.0f}%" if nn else ""), "",
             "| suffix | y kept | y total | n changed | n total |", "|---|---|---|---|---|"]
    for s, c in sorted(per_suffix.items(), key=lambda kv: -sum(kv[1].values())):
        lines.append(f"| {s} | {c[('y', True)]} | {c[('y', True)] + c[('y', False)]} | "
                     f"{c[('n', True)]} | {c[('n', True)] + c[('n', False)]} |")
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    with open(out / "regression_rows.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["suffix", "word", "label", "old", "new", "pass", "notes"])
        w.writeheader()
        w.writerows(sorted(results, key=lambda r: (r["pass"], r["suffix"])))
    print("\n".join(lines[:9]))
    print(f"\nWrote {out / 'summary.md'} and {out / 'regression_rows.csv'}")


if __name__ == "__main__":
    main()
