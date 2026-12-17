"""Compare two MoirfEolas CSVs: which words appear/disappear and which rows change.

    python scripts/compare_moirfeolas.py \
        --old data/MoirfEolas/MoirfEolas_v1.csv \
        --new data/MoirfEolas/MoirfEolas_v2.csv \
        --output-dir moirfeolas_diff/

Typical use (three-way):
    build with --legacy-suffixes                -> MoirfEolas_legacy.csv
    build with the new defaults                 -> MoirfEolas_v2.csv
    compare published vs legacy (known repo-vs-published differences)
    compare legacy vs v2        (what the new logic changed)

--exclude-words FILE drops those words from BOTH tables before comparing, e.g. your
hand-confirmed English list ("TKNZN_English_Detected - confirmed_english.csv", column
"English Words"; a plain one-word-per-line file also works). Matching is exact and
case-insensitive, so English words the old filter removed do not show up as differences.

Outputs: summary.md, only_in_old.csv, only_in_new.csv, changed.csv (one line per
changed word, with old and new urú|prefix|suffix and which columns differ).
Only urú, prefix and suffix are compared.
"""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path

COLS = ["urú", "prefix", "suffix"]


def load(path):
    with open(path, encoding="utf-8", newline="") as f:
        rows = {r["word"]: r for r in csv.DictReader(f)}
    return rows


def load_exclude(path):
    """Words from a CSV with an 'English Words' (or 'word') column, else one per line."""
    words = set()
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        return words
    head = [h.strip().lower() for h in rows[0]]
    col = next((head.index(h) for h in ("english words", "word", "words") if h in head), None)
    body = rows[1:] if col is not None else rows
    for r in body:
        cell = r[col if col is not None else 0].strip() if r else ""
        if cell:
            words.add(cell.lower())
    return words


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--exclude-words", help="Words to ignore in both files (e.g. the confirmed English list).")
    ap.add_argument("--output-dir", required=True)
    args = ap.parse_args()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    old, new = load(args.old), load(args.new)
    n_excluded = 0
    if args.exclude_words:
        ex = load_exclude(args.exclude_words)
        n_excluded = sum(1 for w in set(old) | set(new) if w.lower() in ex)
        old = {w: r for w, r in old.items() if w.lower() not in ex}
        new = {w: r for w, r in new.items() if w.lower() not in ex}
    only_old = sorted(set(old) - set(new))
    only_new = sorted(set(new) - set(old))
    both = sorted(set(old) & set(new))

    def fmt(r):
        return "|".join(r.get(c, "") for c in COLS)

    changed, by_col = [], Counter()
    for w in both:
        diff = [c for c in COLS if old[w].get(c, "") != new[w].get(c, "")]
        if diff:
            by_col.update(diff)
            changed.append({"word": w, "old": fmt(old[w]), "new": fmt(new[w]), "columns": ";".join(diff)})

    def write(name, rows, fields):
        with open(out / name, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)

    write("only_in_old.csv", [{"word": w, "row": fmt(old[w])} for w in only_old], ["word", "row"])
    write("only_in_new.csv", [{"word": w, "row": fmt(new[w])} for w in only_new], ["word", "row"])
    write("changed.csv", changed, ["word", "old", "new", "columns"])

    # what kinds of change? (suffix dropped / added / swapped, prefix dropped, ...)
    kinds = Counter()
    for r in changed:
        o, n = r["old"].split("|"), r["new"].split("|")
        for i, c in enumerate(COLS):
            if o[i] != n[i]:
                kinds[f"{c}: {'dropped' if not n[i] else 'added' if not o[i] else 'changed'}"] += 1
    lines = ["# MoirfEolas comparison", "",
             f"- old: {args.old} ({len(old):,} words)", f"- new: {args.new} ({len(new):,} words)", "",
             *( [f"- excluded as English/ignored (in either file): {n_excluded:,}", ""] if args.exclude_words else [] ),
             f"- only in old: {len(only_old):,}", f"- only in new: {len(only_new):,}",
             f"- in both: {len(both):,}; unchanged: {len(both) - len(changed):,}; changed: {len(changed):,}", "",
             "## Changed rows by column", ""]
    lines += [f"- {c}: {by_col[c]:,}" for c in COLS]
    lines += ["", "## Kind of change", ""] + [f"- {k}: {v:,}" for k, v in kinds.most_common()]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
