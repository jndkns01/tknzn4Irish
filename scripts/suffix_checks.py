"""Which suffixes in MoirfEolas look wrong?

    python scripts/suffix_checks.py \
        --moirfeolas data/MoirfEolas/MoirfEolas_v1.csv \
        --corpus all_ga_input_clean.txt \
        --suffixes data/MoirfEolas/Affixes/final_suffixes.txt \
        --output-dir suffix_checks/

For every suffix in the `suffix` column it works out the stem that is left
once the urú, prefix and suffix are taken off, and measures:

    n_words           rows using this suffix
    pct_short_stem    share of rows whose stem is shorter than --min-stem letters
    pct_stem_attested share of rows whose stem (or its de-lenited form) occurs
                      in the corpus (needs --corpus). A suffix that is really
                      part of the stem (eann in cheann, eas in mheas, tas in
                      cuntas) leaves stems that are short and never occur.
    pct_root_more_frequent  share of rows whose whole root (stem + suffix) is
                      more frequent than the stem, i.e. the "suffix" is part of
                      the word
    longer_suffix_candidate  a letter that precedes the suffix in most rows
                      (e.g. a + idh = aidh) and is not yet in --suffixes

Outputs: suffix_summary.csv (all suffixes), suffix_suspects.csv, suffix_examples.csv,
summary.md. Nothing in the repo or in MoirfEolas is changed.
"""
from __future__ import annotations

import argparse
import csv
import statistics
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from criochscore.moirfeolas import load_moirfeolas

LENITABLE = set("bcdfgmpst")
REPO_DROPS = {"r", "t"}          # criochscore.affixes.load_suffixes drops these


def delenite(s: str) -> str:
    return s[0] + s[2:] if len(s) >= 3 and s[0].lower() in LENITABLE and s[1] in "hH" else s


def strip_edges(s: str) -> str:
    return s.strip("-'")


def stem_of(word: str, uru: str, prefix: str, suffix: str):
    """Return (stem, ok). ok is False if the row's pieces do not line up with the word."""
    rest = word
    if uru:
        if not rest.startswith(uru):
            return None, False
        rest = rest[len(uru):]
    if prefix:
        if not rest.lower().startswith(prefix.lower()):
            return None, False
        rest = rest[len(prefix):]
    rest = rest.lstrip("-'")
    if not suffix or not rest.lower().endswith(suffix.lower()):
        return None, False
    return rest[: len(rest) - len(suffix)].rstrip("-'"), True


def pct(a: int, b: int):
    return round(100 * a / b, 1) if b else ""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--moirfeolas", required=True)
    ap.add_argument("--corpus", help="One token per line; repeats are used as counts.")
    ap.add_argument("--suffixes", help="Suffix list (one per line) to check candidate longer suffixes against.")
    ap.add_argument("--min-stem", type=int, default=3, help="Stems shorter than this count as 'short' (default 3).")
    ap.add_argument("--min-count", type=int, default=10, help="Only judge suffixes with at least this many rows (default 10).")
    ap.add_argument("--short-flag", type=float, default=20.0, help="Suspect if %% short stems >= this (default 20).")
    ap.add_argument("--attested-flag", type=float, default=0.5,
                    help="Suspect if %% attested < this fraction of the overall rate (default 0.5).")
    ap.add_argument("--examples", type=int, default=6)
    ap.add_argument("--output-dir", required=True)
    args = ap.parse_args()

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    lower_counts: Counter | None = None
    if args.corpus:
        lower_counts = Counter()
        with open(args.corpus, encoding="utf-8") as f:
            for line in f:
                w = unicodedata.normalize("NFC", line.strip())
                if w:
                    lower_counts[w.lower()] += 1

    listed = set()
    if args.suffixes:
        listed = {s.strip() for s in open(args.suffixes, encoding="utf-8") if s.strip()}

    mo = load_moirfeolas(args.moirfeolas)
    rows_by_suffix: dict[str, list[dict]] = defaultdict(list)
    misaligned = 0
    for word, (uru, prefix, suffix) in mo.items():
        if not suffix:
            continue
        stem, ok = stem_of(word, uru, prefix, suffix)
        if not ok:
            misaligned += 1
            continue
        r = {"word": word, "stem": stem, "stem_len": len(stem)}
        if lower_counts is not None and stem:
            s = stem.lower()
            r["stem_attested"] = lower_counts[s] > 0 or lower_counts[delenite(s)] > 0
            root = (stem + suffix).lower()
            r["root_more_frequent"] = lower_counts[root] > max(lower_counts[s], lower_counts[delenite(s)])
        rows_by_suffix[suffix].append(r)

    # baseline attestation rate over all suffix rows
    allrows = [r for rs in rows_by_suffix.values() for r in rs]
    base_rate = None
    if lower_counts is not None and allrows:
        base_rate = sum(r.get("stem_attested", False) for r in allrows) / len(allrows)

    summary, examples = [], []
    for suffix, rs in rows_by_suffix.items():
        n = len(rs)
        short = [r for r in rs if r["stem_len"] < args.min_stem]
        rec = {"suffix": suffix, "n_words": n, "length": len(suffix),
               "median_stem_len": statistics.median(r["stem_len"] for r in rs),
               "n_short_stem": len(short), "pct_short_stem": pct(len(short), n),
               "in_suffix_list": (suffix in listed) if listed else "",
               "repo_drops_it": suffix in REPO_DROPS}
        if lower_counts is not None:
            att = sum(r.get("stem_attested", False) for r in rs)
            rmf = sum(r.get("root_more_frequent", False) for r in rs)
            rec.update({"pct_stem_attested": pct(att, n), "pct_root_more_frequent": pct(rmf, n)})
        # a letter that precedes the suffix in most rows -> a longer suffix?
        pre = Counter(r["stem"][-1].lower() for r in rs if r["stem"] and r["stem"][-1].lower() in "aeiouáéíóú")
        if pre and n >= args.min_count:       # vowels only: consonants just mean the stem ends in e.g. 'ch'
            letter, c = pre.most_common(1)[0]
            if c / n >= 0.7:
                cand = letter + suffix
                rec["longer_suffix_candidate"] = f"{cand} ({100 * c / n:.0f}%)" + \
                    ("" if not listed else (" already listed" if cand in listed else " NOT in list"))
        # suspect?
        reasons = []
        if suffix in REPO_DROPS:
            reasons.append("repo_drops_it")
        if n >= args.min_count:
            if rec["pct_short_stem"] != "" and rec["pct_short_stem"] >= args.short_flag:
                reasons.append("many_short_stems")
            if base_rate is not None and rec.get("pct_stem_attested") != "" and \
                    rec["pct_stem_attested"] < args.attested_flag * 100 * base_rate:
                reasons.append("stems_rarely_attested")
            if rec.get("pct_root_more_frequent", 0) != "" and rec.get("pct_root_more_frequent", 0) >= 50:
                reasons.append("root_more_frequent_than_stem")
            if "longer_suffix_candidate" in rec and "NOT in list" in rec["longer_suffix_candidate"]:
                reasons.append("longer_suffix_missing")
        rec["suspect_reasons"] = ";".join(reasons)
        summary.append(rec)

        for kind, group in (("short_stem", short),
                            ("stem_unattested", [r for r in rs if r.get("stem_attested") is False])):
            for r in group[: args.examples]:
                examples.append({"suffix": suffix, "kind": kind, "word": r["word"], "stem": r["stem"]})

    summary.sort(key=lambda r: -r["n_words"])
    fields = ["suffix", "n_words", "length", "median_stem_len", "n_short_stem", "pct_short_stem",
              "pct_stem_attested", "pct_root_more_frequent", "longer_suffix_candidate", "in_suffix_list",
              "repo_drops_it", "suspect_reasons"]

    def write(path, rows, flds):
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=flds, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)

    suspects = [r for r in summary if r["suspect_reasons"]]
    write(out / "suffix_summary.csv", summary, fields)
    write(out / "suffix_suspects.csv", suspects, fields)
    write(out / "suffix_examples.csv", examples, ["suffix", "kind", "word", "stem"])

    L = ["# Suffix checks\n",
         f"MoirfEolas rows with a suffix: {sum(len(v) for v in rows_by_suffix.values()):,} "
         f"({len(rows_by_suffix)} distinct suffixes); rows whose pieces did not line up with the word: {misaligned}."]
    if base_rate is not None:
        L.append(f"\nOverall share of stems found in the corpus: {100 * base_rate:.1f}% "
                 f"(suffixes are flagged when well below this).")
    L.append(f"\nSuspects (n ≥ {args.min_count}): {len([r for r in suspects if r['n_words'] >= args.min_count])}; "
             f"all flagged including the repo's dropped r/t: {len(suspects)}.\n")
    L.append("| suffix | words | % short stems | % stem attested | % root > stem | reasons |")
    L.append("|---|---|---|---|---|---|")
    for r in suspects[:40]:
        L.append(f"| {r['suffix']} | {r['n_words']} | {r['pct_short_stem']} | {r.get('pct_stem_attested', '')} | "
                 f"{r.get('pct_root_more_frequent', '')} | {r['suspect_reasons']} |")
    cands = [r for r in summary if r.get("longer_suffix_candidate")]
    if cands:
        L.append("\n## Possible longer suffixes\n")
        for r in cands:
            L.append(f"- `{r['suffix']}` → {r['longer_suffix_candidate']}")
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"Wrote {out / 'summary.md'} ({len(suspects)} suspects of {len(summary)} suffixes)")


if __name__ == "__main__":
    main()
