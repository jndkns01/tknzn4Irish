"""Choose the h-/t-prothesis rule from data instead of by judgement.

For words starting h+vowel / t+vowel / ts the analyser gives labels:
  real prothesis  h: a (non-guess) reading is tagged +hPref
                  t: lemma does not start with t but starts with the letter after it (an tathair)
                  ts: every word starting ts (no native Irish word does)
  not prothesis   the lemma itself starts with h / t (hormónach, hata, teacht, tuigeann)
Each word is measured as bare = corpus count of the word without its h/t, full = count of the
word, and every candidate rule "bare >= min_bare and bare >= ratio * full" (or bare > full, the
old rule) is scored: how many real prothesis words it keeps, how many non-prothesis it rejects.

    python scripts/calibrate_prothesis.py \
        --analyser data/MoirfEolas/analyser/irish_analyser_output.txt \
        --corpus data/ga_words_per_line.txt \
        --output-dir data/MoirfEolas/analyser/prothesis_calibration/

Writes summary.md (tables) and words.csv (every labelled word with bare, full, ratio).
"""
from __future__ import annotations

import argparse
import csv
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from criochscore.analyser import parse_analyser

VOWELS = "aeiouáéíóú"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--analyser", required=True)
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--output-dir", required=True)
    args = ap.parse_args()

    counts = Counter()
    with open(args.corpus, encoding="utf-8") as f:
        for line in f:
            w = unicodedata.normalize("NFC", line.strip()).lower()
            if w:
                counts[w] += 1

    readings = defaultdict(list)          # lower-cased word -> real (lemma, tags) readings
    for info in parse_analyser(args.analyser).values():
        for lemma, tags in info.analyses:
            if "Guess" not in tags and "Foreign" not in tags and "Punct" not in tags:
                readings[info.word.lower()].append((lemma.lower(), tags))

    data = []                             # (key, word, label, bare, full)
    for w, rs in readings.items():
        if len(w) < 4 or counts[w] == 0:
            continue
        key = label = None
        if w[0] == "h" and w[1] in VOWELS:
            key = "h"
            if any("hPref" in t for _, t in rs):
                label = True
            elif any(l.startswith("h") for l, _ in rs):
                label = False
        elif w.startswith("ts"):
            key, label = "ts", True
        elif w[0] == "t" and w[1] in VOWELS:
            key = "t"
            if any(not l.startswith("t") and l[:1] == w[1] and w[1:].startswith(l[:3]) for l, _ in rs):
                label = True
            elif any(l.startswith("t") for l, _ in rs):
                label = False
        if key and label is not None:
            data.append((key, w, label, counts.get(w[1:], 0), counts[w]))

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "words.csv", "w", encoding="utf-8", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["key", "word", "real_prothesis", "bare", "full", "ratio"])
        for key, w, lab, bare, full in sorted(data, key=lambda r: (r[0], r[2], -r[4])):
            wr.writerow([key, w, lab, bare, full, round(bare / full, 3)])

    rules = [("old: bare > full", lambda b, fl: b > fl)]
    for m in (1, 2, 3, 5):
        for rho in (0.05, 0.1, 0.25, 0.5, 1.0):
            rules.append((f"bare>=full or (bare>={m} and bare>={rho}*full)",
                          lambda b, fl, m=m, rho=rho: b > fl or (b >= m and b >= rho * fl)))
    L = ["# h-/t-prothesis calibration", ""]
    for key in ("h", "t", "ts"):
        sub = [d for d in data if d[0] == key]
        pos, neg = [d for d in sub if d[2]], [d for d in sub if not d[2]]
        L += [f"## {key}: {len(pos):,} real prothesis words, {len(neg):,} not prothesis", ""]
        if not sub:
            L += ["(no labelled words)", ""]
            continue
        L += ["| rule | real kept | not-prothesis rejected | balanced accuracy |", "|---|---|---|---|"]
        scored = []
        for name, fn in rules:
            tp = sum(fn(b, fl) for _, _, _, b, fl in pos) / len(pos) if pos else float("nan")
            tn = sum(not fn(b, fl) for _, _, _, b, fl in neg) / len(neg) if neg else float("nan")
            bal = (tp + tn) / 2 if pos and neg else float("nan")
            scored.append((bal if bal == bal else -1, name, tp, tn))
        for bal, name, tp, tn in scored:
            L.append(f"| {name} | {tp:.0%} | {tn:.0%} | {bal:.0%} |" if bal >= 0 else f"| {name} | {tp:.0%} | - | - |")
        if pos and neg:
            best = max(scored)
            L += ["", f"Best balanced accuracy: **{best[1]}** (keeps {best[2]:.0%} of real, rejects {best[3]:.0%} of non-prothesis)."]
        L.append("")
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
