"""Label the urús v2 dropped, then turn your labels into a keep-list and a rule test.

Step 1 - make the sheet (counts from the corpus, blank column for you):
    python scripts/label_dropped_uru.py \
        --dropped data/MoirfEolas/analyser/eclipsis_check/dropped_uru.csv \
        --corpus data/ga_words_per_line.txt \
        --sheet data/MoirfEolas/annotations/dropped_uru_to_label.csv
  Fill the h_is_real column: y = a real h-prothesis (na hobairí), n = the h belongs to the word
  (hormónach), ? or blank = unsure (ignored).

Step 2 - from any labelled CSV (word column + yes/no column; counts are taken from the corpus):
    python scripts/label_dropped_uru.py \
        --labels data/MoirfEolas/annotations/dropped_uru_to_label.csv \
        --corpus data/ga_words_per_line.txt \
        --keep-out data/MoirfEolas/annotations/prothesis_words_manual.txt
  --corpus is optional: without it the sheet's own bare / full columns are used.
  Columns are auto-detected (word, h_is_real ...); override with --word-col / --label-col, and
  --yes / --no for other values.
  Writes the y words (one per line) for `build-moirfeolas --prothesis-words`, and prints how many
  of your y words each frequency rule would have kept and how many n words it would have rejected,
  and how many y words have a bare form that never occurs (only a list can keep those).
"""
from __future__ import annotations

import argparse
import csv
import unicodedata
from collections import Counter
from pathlib import Path

FIELDS = ["word", "old", "new", "evidence", "bare", "full", "ratio", "h_is_real"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dropped")
    ap.add_argument("--corpus")
    ap.add_argument("--sheet")
    ap.add_argument("--only-h", action="store_true", help="only rows whose old urú is h")
    ap.add_argument("--labels", help="your labelled CSV (any layout with a word column and a yes/no column)")
    ap.add_argument("--word-col", help="name of the word column (default: 'word' or the first column)")
    ap.add_argument("--label-col", help="name of the yes/no column (default: the column with most y/n values)")
    ap.add_argument("--yes", default="y,yes,true,correct", help="values meaning: real h-prothesis, keep the h")
    ap.add_argument("--no", default="n,no,false,incorrect", help="values meaning: the h belongs to the word")
    ap.add_argument("--keep-out")
    args = ap.parse_args()

    if args.dropped:
        if not (args.corpus and args.sheet):
            raise SystemExit("--dropped needs --corpus and --sheet")
        counts = Counter()
        with open(args.corpus, encoding="utf-8") as f:
            for line in f:
                w = unicodedata.normalize("NFC", line.strip()).lower()
                if w:
                    counts[w] += 1
        rows = []
        with open(args.dropped, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if args.only_h and r["old_urú"].lower() != "h":
                    continue
                w = unicodedata.normalize("NFC", r["word"]).lower()
                k = len(r["old_urú"])
                bare, full = counts.get(w[k:], 0), counts.get(w, 0)
                rows.append({"word": r["word"], "old": r["old"], "new": r["new"], "evidence": r["evidence"],
                             "bare": bare, "full": full, "ratio": round(bare / full, 3) if full else "",
                             "h_is_real": ""})
        rows.sort(key=lambda r: (-(r["full"] or 0)))
        Path(args.sheet).parent.mkdir(parents=True, exist_ok=True)
        with open(args.sheet, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
        print(f"{len(rows)} rows -> {args.sheet}. Fill h_is_real (y / n), then run step 2.")
        return

    if not args.labels:
        raise SystemExit("give --dropped (step 1) or --labels (step 2)")
    counts = Counter()
    if args.corpus:      # optional: without it the sheet's own bare / full columns are used
        with open(args.corpus, encoding="utf-8") as f:
            for line in f:
                w = unicodedata.normalize("NFC", line.strip()).lower()
                if w:
                    counts[w] += 1

    raw = open(args.labels, encoding="utf-8-sig", newline="").read()
    try:
        dialect = csv.Sniffer().sniff(raw[:5000], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.DictReader(raw.splitlines(), dialect=dialect))
    cols = list(rows[0].keys())
    yes_vals = {v.strip().lower() for v in args.yes.split(",")}
    no_vals = {v.strip().lower() for v in args.no.split(",")}
    wcol = args.word_col or next((c for c in cols if c.strip().lower() in ("word", "words")), cols[0])
    if args.label_col:
        lcol = args.label_col
    elif "h_is_real" in cols:
        lcol = "h_is_real"
    else:   # the column whose values are mostly yes/no values
        def score(c):
            return sum(r[c].strip().lower() in yes_vals | no_vals for r in rows)
        lcol = max((c for c in cols if c != wcol), key=score)
    print(f"columns: {cols}\nusing word column '{wcol}' and label column '{lcol}'")

    yes, no, other = [], [], 0
    for r in rows:
        v = r[lcol].strip().lower()
        w = unicodedata.normalize("NFC", r[wcol].strip())
        k = 1 if w[:1].lower() in ("h", "t") else 0
        if args.corpus:
            item = {"word": w, "bare": counts.get(w.lower()[k:], 0), "full": counts.get(w.lower(), 0)}
        else:
            item = {"word": w, "bare": int(r.get("bare") or 0), "full": int(r.get("full") or 0)}
        if v in yes_vals:
            yes.append(item)
        elif v in no_vals:
            no.append(item)
        else:
            other += 1
    print(f"labelled: {len(yes)} real, {len(no)} not prothesis, {other} unsure/blank/other (ignored)")
    if args.keep_out:
        Path(args.keep_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.keep_out).write_text("\n".join(sorted({r["word"].lower() for r in yes})) + "\n", encoding="utf-8")
        print(f"keep list: {len(yes)} words -> {args.keep_out}")
    if not yes or not no:
        print("need both real and not-prothesis labels to compare rules")
        return
    print(f"\n{sum(r['bare'] == 0 for r in yes)} of {len(yes)} real words have a bare form that never "
          f"occurs (a rule cannot keep these; only the list can)")
    print("\n| rule | real kept | not-prothesis rejected |\n|---|---|---|")
    rules = [("old: bare > full", lambda b, f: b > f)]
    for rho in (0.05, 0.1, 0.25, 0.5, 1.0):
        rules.append((f"bare>=1 and bare>={rho}*full (or bare>full)",
                      lambda b, f, rho=rho: b > f or (b >= 1 and b >= rho * f)))
    for name, fn in rules:
        k = sum(fn(r["bare"], r["full"]) for r in yes)
        rej = sum(not fn(r["bare"], r["full"]) for r in no)
        print(f"| {name} | {k}/{len(yes)} | {rej}/{len(no)} |")


if __name__ == "__main__":
    main()
