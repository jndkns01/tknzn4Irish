"""Check MoirfEolas urú (eclipsis) against the analyser's confirmed eclipsis labels.

    python scripts/apply_analyser_eclipsis.py \
        --old data/MoirfEolas/MoirfEolas_v1.csv \
        --new data/MoirfEolas/MoirfEolas_v2_analyser.csv \
        --eclipsis-gold data/MoirfEolas/analyser/tables/eclipsis_gold.csv \
        --analyser data/MoirfEolas/analyser/irish_analyser_output.txt \
        --exclude-words data/MoirfEolas/analyser/tables/exclude_all.csv \
        --output-dir data/MoirfEolas/analyser/eclipsis_check/

h-prothesis is judged by the analyser's +hPref tag; t-prothesis before s is self-evident (visible_ts).
Only true eclipsis (urú m g n bh b d: mb gc nd ng bhf bp dt) can be checked: the analyser's +Ecl
tag is not used for h-prothesis, t-prothesis, n- or the d' m' b' clitics, so those rows are
`not_checkable` (see dropped_uru.csv: the h and t rows need separate evidence).

Evidence values for a row's urú:
  analyser_confirmed     word spells the eclipsed onset and the analyser has an +Ecl reading
  analyser_unconfirmed   word is in the analyser output but no confirmed eclipsis
  not_in_analyser        word is not in the analyser output
  visible_ts             t-prothesis before s (tsochaí): no native Irish word starts with ts
  not_checkable          t- (before a vowel), n-, h- or a d' m' b' clitic

Files written:
  dropped_uru.csv      urú in --old, none in --new. `analyser_confirmed` rows are real eclipses
                       that v2 removed (check these first).
  added_uru.csv        urú in --new, none in --old, with evidence.
  unconfirmed_uru_in_new.csv   eclipsis urús in --new that the analyser does not confirm (false positives?)
  missed_eclipsis.csv  confirmed eclipsed words with no urú in --new (excluded words left out)
  summary.md
"""
from __future__ import annotations

import argparse
import csv
import unicodedata
from collections import Counter
from pathlib import Path

from criochscore.analyser import parse_analyser

# the urú column stores the eclipsing letter(s): gcomhar -> g, bPoblacht -> b, bhfuil -> bh
ECLIPSIS = {"m", "g", "n", "bh", "b", "d"}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--eclipsis-gold", required=True, help="eclipsis_gold.csv from parse_analyser.py")
    ap.add_argument("--analyser", required=True)
    ap.add_argument("--exclude-words")
    ap.add_argument("--output-dir", required=True)
    args = ap.parse_args()
    nfc = lambda s: unicodedata.normalize("NFC", s)

    def load(path):
        with open(path, encoding="utf-8", newline="") as f:
            return {nfc(r["word"]): r for r in csv.DictReader(f)}

    old, new = load(args.old), load(args.new)
    with open(args.eclipsis_gold, encoding="utf-8", newline="") as f:
        confirmed = {nfc(r["word"]) for r in csv.DictReader(f) if r["confirmed"] == "True"}
    infos = parse_analyser(args.analyser)
    in_analyser = set(infos)
    excluded = set()
    if args.exclude_words:
        with open(args.exclude_words, encoding="utf-8", newline="") as f:
            excluded = {nfc(r["English Words"]).lower() for r in csv.DictReader(f) if r.get("English Words")}

    def has_tag(word: str, tag: str) -> bool:
        i = infos.get(word)
        return bool(i) and any(tag in t and "Guess" not in t and "Foreign" not in t for _, t in i.analyses)

    def evidence(word: str, uru: str) -> str:
        if uru.lower() == "h" and word in in_analyser:       # the analyser tags h-prothesis +hPref
            return "analyser_confirmed" if has_tag(word, "hPref") else "analyser_unconfirmed"
        if uru.lower() == "t" and word.lower().startswith("ts"):
            return "visible_ts"                              # no native Irish word starts with ts
        if uru.lower() not in ECLIPSIS:
            return "not_checkable"
        if word in confirmed:
            return "analyser_confirmed"
        return "analyser_unconfirmed" if word in in_analyser else "not_in_analyser"

    dropped, added, unconf = [], [], []
    ev_new = Counter()
    for w, r in new.items():
        u = r.get("urú", "")
        if u:
            e = evidence(w, u)
            ev_new[e] += 1
            if e == "analyser_unconfirmed":
                unconf.append({"word": r["word"], "urú": u, "prefix": r.get("prefix", ""), "suffix": r.get("suffix", "")})
        o = old.get(w)
        if o is not None:
            ou, nu = o.get("urú", ""), u
            if ou and not nu:
                dropped.append({"word": r["word"], "old_urú": ou, "old": f"{ou}|{o.get('prefix','')}|{o.get('suffix','')}",
                                "new": f"|{r.get('prefix','')}|{r.get('suffix','')}", "evidence": evidence(w, ou)})
            elif nu and not ou:
                added.append({"word": r["word"], "new_urú": nu, "evidence": evidence(w, nu)})

    have = {w for w, r in new.items() if r.get("urú")}
    missed = sorted(w for w in confirmed if w not in have and w.lower() not in excluded)

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    def write(name, rows, cols):
        with open(out / name, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)

    order = {"analyser_confirmed": 0, "visible_ts": 1, "analyser_unconfirmed": 2, "not_in_analyser": 3,
             "not_checkable": 4}
    dropped.sort(key=lambda r: order[r["evidence"]])
    write("dropped_uru.csv", dropped, ["word", "old_urú", "old", "new", "evidence"])
    write("added_uru.csv", sorted(added, key=lambda r: order[r["evidence"]]), ["word", "new_urú", "evidence"])
    write("unconfirmed_uru_in_new.csv", unconf, ["word", "urú", "prefix", "suffix"])
    write("missed_eclipsis.csv", [{"word": w} for w in missed], ["word"])

    de, ae = Counter(r["evidence"] for r in dropped), Counter(r["evidence"] for r in added)
    L = ["# MoirfEolas urú vs analyser", "",
         f"- rows with an urú in new: {sum(ev_new.values()):,} - " + ", ".join(f"{k} {v:,}" for k, v in ev_new.most_common()),
         f"- urú dropped (old -> new): {len(dropped):,} - " + ", ".join(f"{k} {v:,}" for k, v in de.most_common()),
         f"- urú added (old -> new): {len(added):,} - " + ", ".join(f"{k} {v:,}" for k, v in ae.most_common()),
         f"- confirmed eclipsed words with no urú in new: {len(missed):,} (missed_eclipsis.csv)", "",
         "Check first: dropped_uru.csv rows marked analyser_confirmed (v2 removed a real eclipsis)."]
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
