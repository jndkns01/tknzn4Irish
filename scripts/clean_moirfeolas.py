"""Tidy a MoirfEolas CSV in place.

Drops blank-word rows and the stale saved-index column ("Unnamed: 0"), and
writes the columns in the standard order: word, urú, prefix, suffix.

Usage:
    python scripts/clean_moirfeolas.py [path/to/MoirfEolas.csv]

With no argument it cleans data/MoirfEolas/MoirfEolas_v2.csv.
"""
import sys

import pandas as pd

path = sys.argv[1] if len(sys.argv) > 1 else "data/MoirfEolas/MoirfEolas_v2.csv"

# dtype=str / keep_default_na=False so real words like "NA" or "nan" are
# written back exactly as they are, not turned into empty cells
df = pd.read_csv(path, dtype=str, keep_default_na=False)
before = len(df)

df = df[df["word"].str.strip() != ""]                      # drop blank rows
df = df.drop(columns=["Unnamed: 0"], errors="ignore")      # drop the stale saved-index column
df = df[["word", "urú", "prefix", "suffix"]]               # standard column order

df.to_csv(path, index=False, encoding="utf-8")
print(f"{path}: {before} rows -> {len(df)} rows ({before - len(df)} blank rows removed)")
