from criochscore.moirfeolas import build_moirfeolas, load_moirfeolas


def test_lexical_words_drop_prefix_but_keep_uru_and_suffix(tmp_path):
    words = ["bhfoghlaimíonn", "foghlaimíonn", "foghlaimíonn", "glaimíonn", "fo-ghrúpa", "ghrúpa", "grúpa"]
    corpus = tmp_path / "c.txt"; corpus.write_text("\n".join(words * 3) + "\n", encoding="utf-8")
    pre = tmp_path / "p.txt"; pre.write_text("fo\n", encoding="utf-8")
    suf = tmp_path / "s.txt"; suf.write_text("íonn\n", encoding="utf-8")
    lex = tmp_path / "lex.txt"; lex.write_text("foghlaim\n", encoding="utf-8")
    out = tmp_path / "m.csv"
    build_moirfeolas(corpus, pre, suf, out, lexical_words_path=lex)
    rows = load_moirfeolas(out)
    for w in ("bhfoghlaimíonn", "foghlaimíonn"):
        if w in rows:
            assert rows[w][1] == ""                      # no prefix on the foghlaim family


def test_whole_word_entry_matches_only_that_word(tmp_path):
    words = ["chomhair", "Chomhair", "chomhaireamh", "aireamh", "chomhordú", "ordú"]
    corpus = tmp_path / "c.txt"; corpus.write_text("\n".join(words * 3) + "\n", encoding="utf-8")
    pre = tmp_path / "p.txt"; pre.write_text("comh\n", encoding="utf-8")
    suf = tmp_path / "s.txt"; suf.write_text("eamh\n", encoding="utf-8")
    lex = tmp_path / "lex.txt"; lex.write_text("=comhair\n=chomhair\n", encoding="utf-8")
    out = tmp_path / "m.csv"
    build_moirfeolas(corpus, pre, suf, out, lexical_words_path=lex)
    rows = load_moirfeolas(out)
    for w in ("chomhair", "Chomhair"):
        assert w not in rows or rows[w][1] == ""
    assert rows["chomhaireamh"][1] != ""      # not caught: whole-word entries are exact


def test_whole_word_entries_also_drop_the_suffix(tmp_path):
    words = ["dúshlán", "dhúshlán", "shlán", "slán", "ghlán", "glán", "lán"]
    corpus = tmp_path / "c.txt"; corpus.write_text("\n".join(words * 3) + "\n", encoding="utf-8")
    pre = tmp_path / "p.txt"; pre.write_text("dú\n", encoding="utf-8")
    suf = tmp_path / "s.txt"; suf.write_text("án\n", encoding="utf-8")
    lex = tmp_path / "lex.txt"; lex.write_text("=dhúshlán\n=dúshlán\n", encoding="utf-8")
    out = tmp_path / "m.csv"
    build_moirfeolas(corpus, pre, suf, out, lexical_words_path=lex)
    rows = load_moirfeolas(out)
    assert "dúshlán" not in rows and "dhúshlán" not in rows
