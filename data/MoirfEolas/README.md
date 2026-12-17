# MoirfEolas

This folder holds the MoirfEolas tables, the lists used to build them, and the label files made with the finite-state analyser. All tables have the columns `word, urú, prefix, suffix`.

## The tables

| File | What it is |
|---|---|
| `releases/MoirfEolas_v2.0.csv` | **The v2 release (recommended).** 58,079 words. English and foreign words are removed with an exclusion list made from the analyser's output; suffixes are checked against the corpus and prefixes are refined. See "How v2 differs from the published MoirfEolas" in the main README. |
| `MoirfEolas_v2_replicable.csv` | v2 built with the fastText English filter and the exclusion list together (55,155 words). Anyone can rebuild it from a ParaCrawl corpus, without the analyser. |
| `MoirfEolas_v1.csv` | The published v1 table (about 35,500 words), the dataset created for the paper [MoirfEolas and CríochScore: Developing Resources for and the Evaluation of Tokenization Alignment with Irish Morphology](https://arxiv.org/abs/2609.15528), presented at TokShop 2026. It was previously named `MoirfEolas.csv`. Errors found in the dataset after the arXiv upload have been resolved. |
| `MoirfEolas_replicable.csv` | A v1-style table (about 41,200 words) that anyone can rebuild with `build-moirfeolas --filter-english`. Its English filter (fastText) differs from the one used for the paper, since that original tool isn't available for use in this repository, so results should be broadly similar to v1 but not identical. |

A table you build from your own corpus will not match these tables exactly. To build your own, see "Build your own MoirfEolas" and "Filtering English and foreign words" in the main README.

## Other files and folders

- `Affixes/`: the prefix and suffix lists (`final_prefixes.txt`, `final_suffixes.txt`), `protected_suffixes.txt` (suffixes that annotation showed to be reliable) and `lexical_words.txt` (words that look like prefix plus root but are single words).
- `analyser/tables/`: label tables made from the analyser's output: `exclude_all.csv` (words to exclude), `prothesis_gold.csv` (h-prothesis words), `eclipsis_gold.csv` and `summary.md`. The analyser and its raw output are not distributed.
- `annotations/`: hand-made labels used to check and tune the build, including the suffix labels, the dropped-urú labels and the manual prothesis list.
- `releases/`: frozen copies of the v2.0 table, the exclusion list and the lexical-words list.
- `confirmed_english.csv`: hand-confirmed English words.

The ParaCrawl corpora the tables were built from are not in this repository (see "Corpus and data sources" in the main README). The tables are released under CC BY 4.0 (see `LICENSE-DATA` at the repository root).
