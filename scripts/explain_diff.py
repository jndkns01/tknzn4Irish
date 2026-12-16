"""Why is a word in the published MoirfEolas but not in the new one (and vice versa)?

    python scripts/explain_diff.py \
        --only-in-old diff_published_vs_v2/only_in_old.csv \
        --only-in-new diff_published_vs_v2/only_in_new.csv \
        --corpus ga_words_per_line.txt \
        --suffixes data/MoirfEolas/Affixes/final_suffixes.txt \
        --protected-suffixes data/MoirfEolas/Affixes/protected_suffixes.txt \
        --exclude-words data/MoirfEolas/confirmed_english.csv \
        --output-dir explain_diff/

Each only-in-old word gets one reason, tested in this order:
  not_in_corpus        the exact token is not in --corpus (the corpora differ)
  case_variant_only    only a differently-cased token is in the corpus
  noise_filter         digits (non-dates), underscores, glued capitals, repeats
  excluded_word_list   on --exclude-words
  refine_removed       the corpus-aware suffix check left it with nothing
  suffix_not_in_list   the row's only morphology is a suffix that is not in --suffixes (the dropped
                       r and t: Acht -> t, Aimsir -> r), so v2 has no rule that builds it
  unexplained          in the corpus, passes every filter, and refine keeps its row
Each only-in-new word is labelled date / morphology_or_bare_uru.

Outputs: summary.md, old_reasons.csv, new_reasons.csv.
"""
from __future__ import annotations

import argparse
import csv
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from criochscore.affixes import load_suffixes
from criochscore.noise import is_date_token, is_noise_token, load_word_list
from criochscore.refine import LEXICAL_COUNT, MIN_STEM, load_protected, refine_row, with_paradigms


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only-in-old", required=True)
    ap.add_argument("--only-in-new")
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--suffixes", required=True)
    ap.add_argument("--protected-suffixes")
    ap.add_argument("--exclude-words")
    ap.add_argument("--min-stem", type=int, default=MIN_STEM)
    ap.add_argument("--lexical-count", type=int, default=LEXICAL_COUNT)
    ap.add_argument("--examples", type=int, default=12)
    ap.add_argument("--output-dir", required=True)
    args = ap.parse_args()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    exact, lower = Counter(), Counter()
    with open(args.corpus, encoding="utf-8") as f:
        for line in f:
            w = unicodedata.normalize("NFC", line.strip())
            if w:
                exact[w] += 1
                lower[w.lower()] += 1
    suffixes = load_suffixes(args.suffixes)
    counts = with_paradigms(lower, suffixes)
    protected = load_protected(args.protected_suffixes)
    excluded = load_word_list(args.exclude_words)

    old_rows, by_reason = [], defaultdict(list)
    for r in read(args.only_in_old):
        w = r["word"]
        row = tuple((r["row"].split("|") + ["", "", ""])[:3])
        if exact[w] == 0 and lower[w.lower()] == 0:
            why = "not_in_corpus"
        elif exact[w] == 0:
            why = "case_variant_only"
        elif is_noise_token(w):
            why = "noise_filter"
        elif w.lower() in excluded:
            why = "excluded_word_list"
        elif refine_row(w, row, suffixes, counts, args.min_stem, args.lexical_count, protected=protected) is None:
            why = "refine_removed"
        elif not row[0] and not row[1] and row[2] and row[2].lower() not in {x.lower() for x in suffixes}:
            why = "suffix_not_in_list"
        else:
            why = "unexplained"
        old_rows.append({"word": w, "row": r["row"], "count": exact[w], "reason": why})
        by_reason[why].append(w)

    new_rows, new_by = [], defaultdict(list)
    if args.only_in_new:
        for r in read(args.only_in_new):
            w = r["word"]
            why = "date" if is_date_token(w) else "morphology_or_bare_uru"
            new_rows.append({"word": w, "row": r["row"], "reason": why})
            new_by[why].append(w)

    def write(name, rows, flds):
        with open(out / name, "w", encoding="utf-8", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=flds)
            wr.writeheader()
            wr.writerows(rows)

    write("old_reasons.csv", old_rows, ["word", "row", "count", "reason"])
    write("new_reasons.csv", new_rows, ["word", "row", "reason"])
    L = ["# Why words differ", "", f"## Only in old: {len(old_rows):,}", ""]
    for why, ws in sorted(by_reason.items(), key=lambda kv: -len(kv[1])):
        L.append(f"- **{why}**: {len(ws):,} ({100 * len(ws) / max(1, len(old_rows)):.0f}%) e.g. " + ", ".join(ws[:args.examples]))
    if new_rows:
        L += ["", f"## Only in new: {len(new_rows):,}", ""]
        for why, ws in sorted(new_by.items(), key=lambda kv: -len(kv[1])):
            L.append(f"- **{why}**: {len(ws):,} ({100 * len(ws) / len(new_rows):.0f}%) e.g. " + ", ".join(ws[:args.examples]))
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
