# Tokenization for Irish: MoirfEolas and CríochScore

CríochScore measures how well a subword tokenizer's splits respect Irish
morpheme boundaries: urú (initial mutation), prefixes and suffixes. It is
scored against **MoirfEolas**, a reference table of Irish words and their
morphological boundaries.

> **Note**
> This work appears in the paper [MoirfEolas and CríochScore: Developing Resources for and the Evaluation of Tokenization Alignment with Irish Morphology](https://arxiv.org/abs/2609.15528), which was presented at The Second Tokenization Workshop (TokShop) at COLM 2026. Since uploading to arXiv and presenting this work at TokShop, some errors have been found in the MoirfEolas dataset and have been resolved. If you use the tokenizers hosted in this repository with the MoirfEolas dataset hosted here, the results will be slightly different from those reported in the paper, but they support the same findings.

This repository contains

- the **CríochScore** scorer (`criochscore score`);
- the **MoirfEolas builder** (`criochscore build-moirfeolas`) and the published
  MoirfEolas table (`data/MoirfEolas/MoirfEolas_v1.csv`);
- **MoirfEolas v2**, a rebuilt table with corpus-checked affixes and an
  analyser-based English/foreign filter (`data/MoirfEolas/releases/MoirfEolas_v2.0.csv`);
- the scripts used to produce and check v2 (`scripts/`).

Contents: [1 Install](#1-install) · [2 Score a tokenizer](#2-calculate-críochscore) ·
[3 Build MoirfEolas](#3-build-your-own-moirfeolas) · [4 v2 vs published](#4-how-v2-differs-from-the-published-moirfeolas) ·
[5 The analyser](#5-how-the-finite-state-analyser-was-used) · [6 Reproducing v2](#6-reproducing-v2-step-by-step) ·
[7 Columns](#7-column-reference) · [8 Limitations](#8-known-limitations) · [9 Layout](#9-repository-layout)

---

## 1. Install

```bash
git clone https://github.com/jndkns01/tknzn4Irish.git
cd tknzn4Irish
pip install -e ".[dev]"
python -m pytest tests -q
```

This installs the `criochscore` command. Optional extras:
`pip install -e ".[english-filter]"` (fastText English filter, used only by
`--filter-english`) and `pip install -e ".[huggingface]"` (to score models from
the Hugging Face Hub).

## 2. Calculate CríochScore

```bash
criochscore score \
    --moirfeolas data/MoirfEolas/releases/MoirfEolas_v2.0.csv \
    --tokenizer path/to/your_tokenizer.model \
    --model-type sentencepiece \
    --special-token "▁" \
    --output-dir results/
```

- `--moirfeolas` is any MoirfEolas CSV: the published
  `data/MoirfEolas/MoirfEolas_v1.csv`, v2 (above), or one you built.
  **Scores against different tables are not comparable.** To compare with the
  paper, use the published file.
- Only the columns `word, urú, prefix, suffix` are read; extra columns are ignored.
- In v2 a lenited prefix is stored in its surface form (`chomh`, `phríomh`, not
  `comh`, `príomh`), because that is what the word contains.
- `--model-type` is `sentencepiece`, `byte-level`, `standard` (other
  `tokenizers` models) or `huggingface`. For `byte-level` use
  `--special-token "Ġ"`, for WordPiece `--special-token "##"`; pass
  `--no-special-token` if there is none. Omit them and the CLI asks.
- `--exclude-single-token` leaves out words the tokenizer keeps whole (they
  cannot show boundary behaviour). Output files get an `_excl-single-token`
  suffix.
- `--absorption` also writes an absorption summary (see `criochscore absorption --help`).
- Results (in `--output-dir`, default `results/`, not committed):
  `<name>_morphological_summary.json` (per-word boundary classification) and
  `<name>_criochscore.txt` (overall score and per-category breakdown).

A Hub model:

```bash
criochscore score \
    --tokenizer DCU-NLP/bert-base-irish-cased-v1 \
    --model-type huggingface --special-token "##" \
    --output-dir results/
```

## 3. Build your own MoirfEolas

**Minimal** (the original method; any one-word-per-line corpus):

```bash
criochscore build-moirfeolas \
    --corpus my_words.txt \
    --output my_moirfeolas.csv
```

**With the v2 refinements** (what `MoirfEolas_v2.0.csv` was built with):

```bash
criochscore build-moirfeolas \
    --corpus data/ga_words_per_line.txt \
    --protected-suffixes data/MoirfEolas/Affixes/protected_suffixes.txt \
    --exclude-words data/MoirfEolas/analyser/tables/exclude_all.csv \
    --lexical-words data/MoirfEolas/Affixes/lexical_words.txt \
    --prothesis-words data/MoirfEolas/analyser/tables/prothesis_gold.csv \
                      data/MoirfEolas/annotations/prothesis_words_manual.txt \
    --min-stem 3 \
    --output data/MoirfEolas/MoirfEolas_v2.csv
```

| Flag | Meaning |
|---|---|
| `--corpus` | one word per line (see the two corpus files below) |
| `--prefixes`, `--suffixes` | affix lists; default `data/MoirfEolas/Affixes/final_prefixes.txt`, `final_suffixes.txt` |
| `--exclude-words` | words to remove before building (English, foreign, junk); CSV with an `English Words` column, or one word per line |
| `--lexical-words` | roots and words that are single morphemes (see below) |
| `--prothesis-words` | words known to carry real h-/t-prothesis, so the urú is kept |
| `--protected-suffixes` | suffixes that are always allowed (`aigh`, `aithe`, `each`, `eacht`, `eadh`, `far`, `íonn`, `ófar`) |
| `--min-stem N` | shortest stem allowed once a suffix is removed (default 3) |
| `--lexical-count N` | a word seen at least this often with no attested stem is treated as a whole word (default 5) |
| `--keep-noise` | do not drop digit/underscore/glued tokens |
| `--legacy-suffixes`, `--legacy-no-bare-uru` | behave like the original builder |
| `--filter-english` | fastText language-ID filter (not used for v2) |

`lexical_words.txt`, one entry per line:

| Line | Matches | Removed | Kept |
|---|---|---|---|
| `foghlaim` | anywhere in the word | prefix | urú, suffix |
| `=comhair` | that exact word only | prefix, suffix | urú |

Use `=` for a word that is a single morpheme (`comhair`, `dúshlán`). Each spelling
(`dúshlán`, `dhúshlán`) needs its own line.

**Corpus files**

| File | What it is |
|---|---|
| `data/ga_words_per_line.txt` | one word per line; the input to MoirfEolas v2 (supersedes `data/GA/all_ga_input.txt`) |
| `data/GA/all_ga_input.txt` | the word list used for the published (v1) MoirfEolas; kept so v1 can be reproduced |
| `data/ga_running_clean.txt` | clean running text, used to train tokenizers |

## 4. How v2 differs from the published MoirfEolas

The published table is `data/MoirfEolas/MoirfEolas_v1.csv` (`word, urú, prefix,
suffix`). v2 keeps the same four columns and changes how they are filled.

### 4.1 What changed

| Area | Published | v2 |
|---|---|---|
| **Corpus** | `all_ga_input.txt` | `ga_words_per_line.txt` |
| **Which words** | corpus words after the English filter used for the paper | corpus words minus an exclusion list (about 33,000 words) built from the Finite-State analyser's `+Foreign` tag, plus guessed words with letters Irish does not use (`j k q v w x y z`) or spellings it does not use (`ee oo pp uu`, `'s`, `-ists`, no vowels), plus a hand-confirmed English list and hand-labelled junk |
| **Noise** | – | tokens with digits, underscores, glued or camelCase words and repeats are dropped; dates (`109ú`, `1800í`) are kept |
| **Suffixes** | longest listed suffix that matches | a suffix is accepted only if the remaining stem is at least 3 letters (`--min-stem`) **and** is attested in the corpus (alone or with another suffix). A frequent word with no attested stem is treated as whole (`seomra`, not `seom+ra`). `protected_suffixes.txt` are always allowed. The one-letter suffixes `r` and `t` are dropped. `eamar` and `eadar` were added; `m'` and `b'` clitics were added |
| **Prefixes** | any listed prefix | a prefix must really start the word; `a`, `ro`, `do`, `dia`, `réa` are rejected (wrong 13 times out of 13 when annotated) unless a hyphen follows; a prefix may not overlap the suffix or eat the root (`ceann+as+aithe` keeps `ceann` in the root); the remainder after a prefix must not begin `cht-`; if the remainder is itself a frequent word of 5+ letters the prefix is kept and the spurious suffix is dropped (`féin+mheas`, `páirt+diúscartha`) |
| **Prefixes in surface form** | – | stored in surface form (`chomh`, `bhun`) only when the whole remaining root occurs in the corpus (`chomhaontaigh`: `aontaigh`) |
| **Urú** | any match | confirmed against the corpus: `h-` prothesis needs the bare form to occur (`bare >= 1` and `bare × 4 >= full`) or the word on the analyser's `+hPref` list or the hand-confirmed list; `ts-` is always accepted; unhyphenated `t-`+vowel needs `bare > full`; a prefix found only on text after a rejected urú is dropped |
| **Lexical words** | – | `lexical_words.txt` (section 3) |

### 4.2 How much changed

Run steps 4 and 5 of section 6 for the exact totals of your build
(`compare_moirfeolas.py` writes `summary.md`). For the words that are in both
tables, the last comparison found:

| Change in the shared words (22,843 words in both; 16,798 unchanged) | count |
|---|---|
| suffix changed | 2,448 |
| suffix dropped | 1,439 |
| suffix added | 3 |
| prefix dropped | 2,013 |
| prefix added | 523 |
| prefix changed | 17 |
| urú added / dropped | 32 / 27 |

Why words are only in the published file (`scripts/explain_diff.py`): about 75% are not in the
v2 corpus at all (digit tokens such as `106ú`, and words from the older
corpus); 11% were removed because a refinement rule left nothing on the row
(for example one-letter prefixes and unattested suffixes); 9% differ only in
capitalisation; 3% had a suffix that is no longer on the suffix list (`r`, `t`).
About 1% (148 words, for example `Contae`, `German`, `Lipéad`) had a single
suffix that the v2 rules do not confirm; the ones sampled were judged correctly
absent (they are not words with morphology).

Spot checks of random samples, reviewed by hand: 36 of 40 prefixes added by v2 were judged
correct, and in a sample of about 140 dropped prefixes only about 10 were real compounds
that should have kept one (those rules were then fixed). A suffix regression test
against hand-labelled suffix rows kept 84% of the rows labelled correct and
changed 82% of those labelled wrong.

## 5. How the finite-state analyser was used

The finite-state analyser (the tool the published MoirfEolas also used)
was run over the word list. `irish_analyser_output.txt` is its output: one line per
reading, `word<TAB>lemma+tags`, a blank line between words (125,948 distinct forms).
`scripts/parse_analyser.py` turns it into tables:

- **The exclusion list.** Words whose every reading is `+Foreign` are removed
  (14,922 words), as are words the analyser only *guessed* at (`+Guess`) when
  they contain letters Irish does not use (`j k q v w x y z`; 14,396 words) or
  spellings it does not use (`ee oo pp uu`, `'s`, `-ists`, no vowels). Words with
  a fada are never judged by the spelling rule. A hand-confirmed English list and
  hand-labelled junk are added in `exclude_all.csv`.
- **Eclipsis.** `+Ecl` readings (13,617 words) are used to check the urú column
  (`scripts/apply_analyser_eclipsis.py`). An urú is confirmed when the word spells an
  eclipsed onset (`bhf mb gc nd ng bp dt`) and has a non-foreign `+Ecl` reading.
  Vowel eclipsis (`n-`) and clitics cannot be checked this way.
- **h-prothesis.** `+hPref` readings give 946 words with real h-prothesis
  (`na heagraíochta`), which keep their `h` urú (`prothesis_gold.csv`).

Hand labels are in `data/MoirfEolas/annotations/`: h-prothesis words
(`prothesis_words_manual.txt`), suffix rows (`suffix_labels.csv`) and dropped urús.

## 6. Reproducing v2 step by step

Everything except the analyser output is in the repository.
`data/MoirfEolas/analyser/irish_analyser_output.txt` (296 MB) is too large for
GitHub and is not committed: run the finite-state analyser over
`data/ga_words_per_line.txt` and save its output there (format in section 5).
Steps 1 and 3 need it; the committed tables under `data/MoirfEolas/analyser/tables/`
and `exclude_all.csv` let you do step 2 without it.

```bash
# 1  analyser tables: exclude_words.csv (the exclusion list), eclipsis_gold.csv and the
#    h-prothesis words. exclude_all.csv (committed) is
#    exclude_words.csv plus the hand-confirmed English words and hand-labelled junk.
python scripts/parse_analyser.py \
    --analyser data/MoirfEolas/analyser/irish_analyser_output.txt \
    --corpus data/ga_words_per_line.txt \
    --output-dir data/MoirfEolas/analyser/tables/

# 2  build (section 3, "With the v2 refinements")

# 3  check the urú column against the analyser's +Ecl / +hPref readings
python scripts/apply_analyser_eclipsis.py \
    --old data/MoirfEolas/MoirfEolas_v1.csv \
    --new data/MoirfEolas/MoirfEolas_v2.csv \
    --eclipsis-gold data/MoirfEolas/analyser/tables/eclipsis_gold.csv \
    --analyser data/MoirfEolas/analyser/irish_analyser_output.txt \
    --exclude-words data/MoirfEolas/analyser/tables/exclude_all.csv \
    --output-dir data/MoirfEolas/analyser/eclipsis_check/

# 4  compare with the published file
python scripts/compare_moirfeolas.py \
    --old data/MoirfEolas/MoirfEolas_v1.csv \
    --new data/MoirfEolas/MoirfEolas_v2.csv \
    --exclude-words data/MoirfEolas/analyser/tables/exclude_all.csv \
    --output-dir data/MoirfEolas/compare_v2_analyser_vs_published/

# 5  explain every difference
python scripts/explain_diff.py \
    --only-in-old data/MoirfEolas/compare_v2_analyser_vs_published/only_in_old.csv \
    --only-in-new data/MoirfEolas/compare_v2_analyser_vs_published/only_in_new.csv \
    --corpus data/ga_words_per_line.txt \
    --suffixes data/MoirfEolas/Affixes/final_suffixes.txt \
    --protected-suffixes data/MoirfEolas/Affixes/protected_suffixes.txt \
    --exclude-words data/MoirfEolas/analyser/tables/exclude_all.csv \
    --min-stem 3 \
    --output-dir data/MoirfEolas/compare_v2_analyser_vs_published/explain/
```

The released table is `MoirfEolas_v2.csv`, frozen as
`data/MoirfEolas/releases/MoirfEolas_v2.0.csv` together with the
`exclude_all` and `lexical_words` files it was built with.

Other scripts in `scripts/` (each has usage in its header or `--help`):
`debug_word.py` (trace one word through each build step), `calibrate_prothesis.py`
(how the h-prothesis rule was chosen), `label_dropped_uru.py` (labelling sheet for
dropped urús), `suffix_regression.py` (suffix rows against hand labels).

## 7. Column reference

| Column | Values |
|---|---|
| `word` | the surface form, as in the corpus |
| `urú` | the eclipsis or prothesis letters at the start of the word: `m g n bh b d` (for `mb gc nd/ng bhf bp dt`), `n-`, `h`, `h-`, `t`, `t-`, and clitics `d'`, `m'`, `b'` |
| `prefix` | the prefix, in the surface form of the word (`chomh`, not `comh`, in `chomhaontaigh`) |
| `suffix` | the suffix |

## 8. Known limitations

- Eclipsis of vowels (`n-`) and clitics cannot be checked against the analyser.
- A real compound can lose its prefix when the remainder is shorter than 5 letters or rare
  (`comhréir`, `aontíos`); a few lexicalised words keep a wrong prefix and are fixed one by one
  in `lexical_words.txt`.
- `im` and two-letter stems (`léim`, `Téim`) are limited by `--min-stem 3`.
- Scores on v2 are not comparable with scores on the published table.

## 9. Repository layout

```
src/criochscore/      builder, scorer, analyser parsing and refinement rules
scripts/              build checks, analyser tables and comparison tools
tests/                pytest suite
data/
├── GA/all_ga_input.txt            word list used for the published MoirfEolas
├── ga_words_per_line.txt          word list used for v2
├── ga_running_clean.txt           running text for training tokenizers
└── MoirfEolas/
    ├── MoirfEolas_v1.csv             published table
    ├── releases/                  frozen v2.0 table and the files it was built with
    ├── Affixes/                   prefix, suffix, protected-suffix and lexical-word lists
    ├── analyser/tables/           tables derived from the analyser output (exclusion list, gold tables)
    ├── analyser/prothesis_calibration/
    ├── annotations/               hand labels
    └── confirmed_english.csv      hand-confirmed English words
```

## MoirfEolas files

| File | What it is | Use it for |
|---|---|---|
| `data/MoirfEolas/releases/MoirfEolas_v2.0.csv` | The v2 release (58,079 words), built with the analyser-based exclusion list | **Recommended** for new work |
| `data/MoirfEolas/MoirfEolas_v2_replicable.csv` | v2 built with the fastText English filter plus the exclusion list (55,155 words). It needs no analyser, only a ParaCrawl corpus you supply | Rebuilding or adapting MoirfEolas yourself |
| `data/MoirfEolas/MoirfEolas_v1.csv` | The published v1 table (35,517 words), kept for the paper. Previously named `MoirfEolas.csv` | Reproducing the paper's results |

## Filtering English and foreign words when you build your own

**Why so many words are filtered.** MoirfEolas is built from ParaCrawl, which is web-crawled text. Web-crawled data is noisy: it contains text in other languages, names, typos and tokens that are not words at all, so a large share of the distinct words in the corpus are not Irish. Code-switching with English, which is common in Irish-language text, is another reason so many English words are in the corpus to begin with. Filtering is therefore a necessary step in building MoirfEolas and not a minor clean-up. For v2, 431,198 of the 2,836,750 tokens in the corpus were removed as noise (digits, underscores, glued words), and the exclusion list, which has 32,009 words, removed a further 99,304 tokens.

`build-moirfeolas` can remove English and other non-Irish words from the corpus before building the table. There are two filters, and they catch different words, so using both gives the cleanest table.

- `--exclude-words` removes the words in a file. `data/MoirfEolas/releases/exclude_all_v2.0.csv` is the list used for v2 (about 32,000 words), made from the analyser's `+Foreign` tag, letter and spelling rules, and manual additions. You can use it without the analyser.
- `--filter-english` runs the fastText language-identification model once on each distinct word and removes the words it identifies as English and not Irish. Install it with `pip install -e ".[english-filter]"`. The first run downloads the model, which is about 1 GB.

Use both:

    python -m criochscore.cli build-moirfeolas \
        --corpus data/ga_words_per_line.txt \
        --filter-english \
        --exclude-words data/MoirfEolas/releases/exclude_all_v2.0.csv \
        --protected-suffixes data/MoirfEolas/Affixes/protected_suffixes.txt \
        --lexical-words data/MoirfEolas/Affixes/lexical_words.txt \
        --prothesis-words data/MoirfEolas/analyser/tables/prothesis_gold.csv \
                          data/MoirfEolas/annotations/prothesis_words_manual.txt \
        --min-stem 3 \
        --output my_moirfeolas.csv

`data/ga_words_per_line.txt` is not included in this repository; see "Corpus and data sources" below.

On the ParaCrawl corpus, with the other v2 settings:

| Filters | Words in the table |
|---|---|
| Exclusion list only | 58,079 |
| fastText only | 57,568 |
| Both | 55,155 |

The exclusion list removed 2,413 words that fastText kept, and fastText removed 2,924 words that the list kept. In a sample of 40 of those 2,924, most were names or English and other foreign words (for example Catania, feline, nitrile), but fastText also removed a few Irish words (for example ridirí, olca, asal). It is useful as an additional filter, but it over-removes some Irish, so look at what it removes before relying on it. To see this, build once with `--filter-english` and once without, then compare the first columns of the two tables:

    cut -d, -f1 without.csv | sort -u > a.txt
    cut -d, -f1 with.csv | sort -u > b.txt
    comm -23 a.txt b.txt | head -100

## Results

CríochScore results for the six tokenizer families in `tokenizers/trained/`, scored against both versions of MoirfEolas. The scores come from `scripts/score_all_tokenizers.py`.

| Family | Model type | Word-piece marker | Vocabulary sizes |
|---|---|---|---|
| `BPE` | `standard` | none | 8k, 16k, 32k, 64k |
| `Byte-BPE` | `byte-level` | `Ġ` | 8k, 16k, 32k, 64k |
| `SentencePieceBPE` | `sentencepiece` | `▁` | 8k, 16k, 32k, 64k |
| `SentencePieceULM` | `sentencepiece` | `▁` | 8k, 16k, 32k, 43k |
| `UnigramLM` | `standard` | none | 8k, 16k, 32k, 64k |
| `WordPiece` | `standard` | `##` | 8k, 16k, 32k, 64k |

### Where the results are

| Folder | Scored against |
|---|---|
| [`tokenizers/results/críochscore_v1/`](tokenizers/results/cr%C3%ADochscore_v1) | MoirfEolas v1 (`data/MoirfEolas/MoirfEolas_v1.csv`) |
| [`tokenizers/results/críochscore_v2/`](tokenizers/results/cr%C3%ADochscore_v2) | MoirfEolas v2 (`data/MoirfEolas/releases/MoirfEolas_v2.0.csv`) |

Each folder has one summary table per kind of run, with a row per tokenizer, and a subfolder per family with the individual files.

| File | What it holds |
|---|---|
| `summary.csv` | All words. The overall CríochScore, the score broken down by which affixes a word has (`uru_only`, `prefix_only`, `suffix_only`, `uru+prefix`, `uru+suffix`, `prefix+suffix`, `all_affixes`), and the absorption columns. |
| `summary_excl-single-token.csv` | The same, with words the tokenizer keeps as a single token left out. |
| `<Family>/<tokenizer>_criochscore.txt` | The CríochScore output for one tokenizer. |
| `<Family>/<tokenizer>_absorption.csv` | The absorption results for one tokenizer. |
| `<Family>/<tokenizer>_excl-single-token_*` | The same two files for the run that leaves out single-token words. |

**Excluding single-token words.** A word that a tokenizer keeps as one token has no boundaries to split, so it cannot show boundary-splitting behaviour. The `_excl-single-token` runs leave those words out. All denominators, including the absorption percentages, then count only the words actually evaluated, and `n_words_evaluated` in the summary shows how many that was.

**Absorption.** Absorption measures how often a tokenizer swallows a morpheme into a larger token instead of leaving it as its own piece. The summary columns are:

| Column | Meaning |
|---|---|
| `uru_absorbed_%` | % of words with an urú whose first token is not exactly the urú. |
| `uru_mapping_%` | % of words with an urú whose first token is exactly the urú plus the letter that follows it (the mutation fused with the next letter, e.g. `bhf`). |
| `suffix_fully_absorbed_%` | % of words with a suffix where the suffix was tokenized incorrectly and sits inside a longer token. |
| `suffix_split_absorbed_%` | % of words with a suffix where it was tokenized incorrectly and is spread over several tokens that each carry part of it. |
| `prefix_fully_absorbed_%`, `prefix_split_absorbed_%` | The same two measures for prefixes. |
| `n_words_evaluated`, `n_uru`, `n_prefix`, `n_suffix` | The number of words evaluated and the number of those with an urú, a prefix and a suffix; these are the denominators. |

The "fully absorbed" test checks every token and is not tied to the position of the affix, to stay comparable with the published numbers. See `src/criochscore/absorption.py` for the details.

The per-word detail files (`*_morphological_summary.json`, about 12 MB each) are not included in the repository. They are written when you run the scorer.

### Reproducing the results

```bash
python scripts/score_all_tokenizers.py --absorption
python scripts/score_all_tokenizers.py --absorption --exclude-single-token
```

Add `--merge-absorption` to put absorption results from existing files into the summaries without scoring again. Each run scores all 24 tokenizers against both versions of MoirfEolas.

The v1 results use the corrected v1 table in this repository, so they differ slightly from the numbers reported in the paper (see the note at the top of this README).

## Citation

If you use MoirfEolas or CríochScore, please cite the paper: [MoirfEolas and CríochScore: Developing Resources for and the Evaluation of Tokenization Alignment with Irish Morphology](https://arxiv.org/abs/2609.15528), presented at The Second Tokenization Workshop (TokShop) at COLM 2026.

## Credits and licence

MoirfEolas, CríochScore and the finite-state analyser are described in the
accompanying [paper](https://arxiv.org/abs/2609.15528).
Code is released under the [MIT licence](LICENSE). The MoirfEolas tables and annotations (`data/MoirfEolas/`) are released under [CC BY 4.0](LICENSE-DATA); please cite the paper at https://arxiv.org/abs/2609.15528. The text MoirfEolas was derived from is ParaCrawl v9; see "Corpus and data sources" above.
