"""Read the analyser output and write: an English/foreign exclusion list, eclipsis labels
and the h-prothesis word list.

    python scripts/parse_analyser.py --analyser analyser_output.txt \
        --corpus ga_words_per_line.txt --output-dir analyser_tables/

Writes (UTF-8 CSV):
  exclude_words.csv  column "English Words" (+ reason, language, count). Use with
                     `build-moirfeolas --exclude-words` and compare_moirfeolas.py.
  eclipsis_gold.csv  words with a +Ecl analysis. ecl_only = every real reading is eclipsed.
  prothesis_gold.csv words the analyser tags +hPref (h-prothesis: na heagraíochta). Feed it to
                     `build-moirfeolas --prothesis-words` so these keep their h urú.
  summary.md

--no-orthography: only exclude words the analyser tags +Foreign (default also excludes
guessed/foreign words spelt with j k q v w x y z).
"""
from __future__ import annotations

import argparse
import unicodedata
from collections import Counter
from pathlib import Path

from criochscore.analyser import exclusion_list, parse_analyser, write_csv


def real(info):
    return [(l, t) for l, t in info.analyses if not {"Guess", "Foreign", "Punct"} & set(t)]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--analyser", required=True)
    ap.add_argument("--corpus", help="One token per line (repeats = counts), for frequencies.")
    ap.add_argument("--no-orthography", action="store_true")
    ap.add_argument("--output-dir", required=True)
    args = ap.parse_args()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    words = parse_analyser(args.analyser)
    counts, lower = Counter(), Counter()
    if args.corpus:
        with open(args.corpus, encoding="utf-8") as f:
            for line in f:
                w = unicodedata.normalize("NFC", line.strip())
                if w:
                    counts[w] += 1
                    lower[w.lower()] += 1

    excl = exclusion_list(words, use_orthography=not args.no_orthography)
    write_csv(out / "exclude_words.csv",
              [{"English Words": w, "reason": r, "language": lang, "count": lower.get(w, "")}
               for w, r, lang in excl], ["English Words", "reason", "language", "count"])

    eclrows, prot = [], []
    for w, i in words.items():
        c = counts.get(w, "")
        lem = ";".join(i.lemmas)
        if i.has_ecl:
            eclrows.append({"word": w, "count": c, "ecl_only": i.ecl_only, "onset": i.ecl_onset,
                            "confirmed": i.ecl_confirmed, "lemma_agrees": i.ecl_lemma_agrees, "lemmas": lem})
        rd = real(i)
        if w[:1].lower() == "h" and len(w) > 3 and w[1].lower() in "aeiouáéíóú" and \
                any("hPref" in t for _, t in rd):
            prot.append({"word": w, "count": c, "lemmas": lem})
    write_csv(out / "eclipsis_gold.csv", eclrows, ["word", "count", "ecl_only", "onset", "confirmed", "lemma_agrees", "lemmas"])
    write_csv(out / "prothesis_gold.csv", prot, ["word", "count", "lemmas"])

    reasons = Counter(r for _, r, _ in excl)
    L = ["# Analyser tables", "", f"- words in analyser output: {len(words):,}",
         f"- excluded (lower-cased): {len(excl):,} - " + ", ".join(f"{k} {v:,}" for k, v in reasons.items()),
         f"- +Ecl words: {len(eclrows):,} ({sum(r['ecl_only'] for r in eclrows):,} ecl_only, {sum(r['confirmed'] for r in eclrows):,} confirmed)",
         f"- h-prothesis words (+hPref): {len(prot):,}"]
    if args.corpus:
        L.append(f"- corpus words missing from the analyser output: {sum(1 for w in counts if w not in words):,}")
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
