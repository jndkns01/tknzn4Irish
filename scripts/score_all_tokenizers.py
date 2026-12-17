"""Score every trained tokenizer with CríochScore, against MoirfEolas v1 and v2.

Usage (from the repository root):
    python scripts/score_all_tokenizers.py                      # all words
    python scripts/score_all_tokenizers.py --exclude-single-token
    python scripts/score_all_tokenizers.py --absorption         # also absorption CSVs
    python scripts/score_all_tokenizers.py --absorption --exclude-single-token

--exclude-single-token skips words the tokenizer keeps as one token. The scorer
adds "_excl-single-token" to those output filenames, so both kinds of run live
side by side in the same folders; the summary is summary_excl-single-token.csv
instead of summary.csv.

Expects tokenizers in tokenizers/trained/<Family>/<file> and writes, for each
MoirfEolas version, tokenizers/results/críochscore_<version>/<Family>/ (one
score file and one morphological summary per tokenizer) plus a summary.csv
with one row per tokenizer.

Special-token markers (what the tokenizer puts on word pieces):
    BPE, UnigramLM   none (Whitespace pre-tokenizer)
    Byte-BPE         Ġ
    WordPiece        ##
    SentencePiece*   ▁
"""
import argparse
import csv
import re
import subprocess
import sys
from pathlib import Path

# family folder -> (--model-type, special token or None)
FAMILIES = {
    "BPE": ("standard", None),
    "Byte-BPE": ("byte-level", "Ġ"),
    "SentencePieceBPE": ("sentencepiece", "▁"),
    "SentencePieceULM": ("sentencepiece", "▁"),
    "UnigramLM": ("standard", None),
    "WordPiece": ("standard", "##"),
}

# version label -> MoirfEolas table
VERSIONS = {
    "v1": "data/MoirfEolas/MoirfEolas_legacy.csv",
    "v2": "data/MoirfEolas/releases/MoirfEolas_v2.0.csv",
}

CATEGORIES = ["uru_only", "prefix_only", "suffix_only", "uru+prefix",
              "uru+suffix", "prefix+suffix", "all_affixes"]
OVERALL_RE = re.compile(r"Overall CríochScore:\s*([\d.]+)%")
CATEGORY_RES = {c: re.compile(r"^\s+" + re.escape(c) + r":\s*([\d.]+)%\s*$", re.M)
                for c in CATEGORIES}


def vocab_k(path: Path) -> int:
    m = re.search(r"(\d+)k", path.stem)
    return int(m.group(1)) if m else 0


def tokenizer_files(folder: Path):
    files = [p for p in folder.iterdir() if p.suffix in (".json", ".model")]
    return sorted(files, key=vocab_k)


def parse_scores(stdout: str) -> dict:
    out = {}
    m = OVERALL_RE.search(stdout)
    if m:
        out["overall"] = float(m.group(1))
    for name, rx in CATEGORY_RES.items():
        m = rx.search(stdout)          # first match only
        if m:
            out[name] = float(m.group(1))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trained", default="tokenizers/trained")
    ap.add_argument("--results", default="tokenizers/results")
    ap.add_argument("--exclude-single-token", action="store_true",
                    help="skip words the tokenizer splits into a single token")
    ap.add_argument("--absorption", action="store_true",
                    help="also write the absorption analysis CSV for each tokenizer")
    args = ap.parse_args()

    trained, results = Path(args.trained), Path(args.results)
    failures = 0

    for version, table in VERSIONS.items():
        if not Path(table).exists():
            sys.exit(f"MoirfEolas table not found: {table}")
        root = results / f"críochscore_{version}"
        rows = []
        for family, (model_type, special) in FAMILIES.items():
            folder = trained / family
            if not folder.is_dir():
                print(f"skip {family}: {folder} not found")
                continue
            for tok in tokenizer_files(folder):
                cmd = [sys.executable, "-m", "criochscore.cli", "score",
                       "--moirfeolas", table, "--tokenizer", str(tok),
                       "--model-type", model_type,
                       "--output-dir", str(root / family)]
                cmd += ["--special-token", special] if special else ["--no-special-token"]
                if args.exclude_single_token:
                    cmd.append("--exclude-single-token")
                if args.absorption:
                    cmd.append("--absorption")
                print(f"[{version}] {family}/{tok.name}")
                proc = subprocess.run(cmd, capture_output=True, text=True)
                scores = parse_scores(proc.stdout)
                if proc.returncode != 0 or "overall" not in scores:
                    failures += 1
                    print(f"   FAILED:\n{proc.stdout[-500:]}\n{proc.stderr[-500:]}")
                    continue
                rows.append({"family": family, "vocab_k": vocab_k(tok),
                             "tokenizer": tok.name, **scores})

        root.mkdir(parents=True, exist_ok=True)
        fields = ["family", "vocab_k", "tokenizer", "overall"] + CATEGORIES
        name = "summary_excl-single-token.csv" if args.exclude_single_token else "summary.csv"
        with open(root / name, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        print(f"[{version}] wrote {root / name} ({len(rows)} tokenizers)")

    if failures:
        sys.exit(f"{failures} run(s) failed")


if __name__ == "__main__":
    main()
