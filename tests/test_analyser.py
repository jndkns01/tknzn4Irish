from criochscore.analyser import exclusion_list, parse_analyser

SNIPPET = """ar\tis+Cop+Past+Dep+Q
ar\tar+Verb+PastInd
ar\tar+Prep+Simp

steamier\tsteamier+Foreign+English+Adj

i\ti+Prep+Simp

nGaeilge\tGaeilge+Prop+Noun+Fem+Com+Sg+Ecl

.\t.+Punct+Fin

Obair\tobair+Noun+Fem+Com+Sg+DefArt+NER
Obair\tobair+Noun+Fem+Com+Sg+Len+NER
Obair\tobair+Verbal+Noun+NStem+VI+NER

gcomhar\tcomhar+Noun+Masc+Com+Sg+Ecl

geallsealbhóir\tgeallsealbhóir+Guess+Noun+Masc+Com+Sg

chun\tcun+Noun+Masc+Gen+Sg+Len
chun\tchun+Prep+Simp

Abidjan\tAbidjan+Guess+Noun+Masc+Com+Sg
Able\table+Foreign+English+Adj
able\table+Foreign+English+Adj
Bean\tbean+Noun+Fem+Com+Sg
Bean\tBean+Foreign+English+Noun
"""


def parsed(tmp_path):
    p = tmp_path / "a.txt"
    p.write_text(SNIPPET, encoding="utf-8")
    return parse_analyser(p)


def test_classification(tmp_path):
    w = parsed(tmp_path)
    assert w["steamier"].foreign and w["steamier"].foreign_language == "English"
    assert w["geallsealbhóir"].guess_only and not w["geallsealbhóir"].foreign
    assert w["ar"].native and w["ar"].n == 3 and w["ar"].closed_class
    assert w["."].punct_only
    assert w["nGaeilge"].ecl_only and w["gcomhar"].ecl_only
    assert w["Obair"].lemmas == ["obair"] and w["Obair"].pos == ["Noun", "Verbal"]


def test_exclusion_list_removes_foreign_but_not_irish_namesakes(tmp_path):
    w = parsed(tmp_path)
    ex = dict((word, reason) for word, reason, _ in exclusion_list(w))
    assert ex["steamier"] == "foreign_tag"
    assert ex["able"] == "foreign_tag"               # Able and able are both foreign
    assert "bean" not in ex                           # Bean has an Irish reading
    assert "geallsealbhóir" not in ex                 # a guess is not removed
    assert ex["abidjan"] == "non_irish_letters"      # guessed + letter j
    assert "ar" not in ex and "i" not in ex and "." not in ex
    assert "abidjan" not in dict((a, b) for a, b, _ in exclusion_list(w, use_orthography=False))


def test_ecl_confirmed_requires_visible_eclipsis(tmp_path):
    p = tmp_path / "b.txt"
    p.write_text("gcomhar\tcomhar+Noun+Masc+Com+Sg+Ecl\n\nscéim\tscéim+Noun+Fem+Com+Sg+Ecl\n", encoding="utf-8")
    w = parse_analyser(p)
    assert w["gcomhar"].ecl_confirmed and w["gcomhar"].ecl_onset == "gc"
    assert not w["scéim"].ecl_confirmed


def test_eclipsis_confirmation_rules(tmp_path):
    p = tmp_path / "c.txt"
    p.write_text("bPoblacht\tbPoblacht+Guess+Noun+Fem+Com+Sg+Ecl\n\n"
                 "bhfuiltear\tbí+Verb+PresInd+Aut+Ecl\n\n"
                 "gcostaisí\ttaise+Noun+Fem+Com+Pl+Ecl\n\n"
                 "gcomhar\tcomhar+Noun+Masc+Com+Sg+Ecl\n", encoding="utf-8")
    w = parse_analyser(p)
    assert w["bPoblacht"].ecl_confirmed          # lower-case onset + capital
    assert w["bhfuiltear"].ecl_confirmed         # every reading eclipsed, lemma is suppletive
    assert w["gcomhar"].ecl_confirmed
    assert w["gcostaisí"].ecl_confirmed and not w["gcostaisí"].ecl_lemma_agrees
    assert w["gcomhar"].ecl_lemma_agrees


def test_ecl_tag_without_visible_eclipsis_is_not_confirmed(tmp_path):
    p = tmp_path / "d.txt"
    p.write_text("scéim\tscéim+Noun+Fem+Com+Sg+Ecl\n\nbhfeidhmchlár\tclár+Noun+Masc+Com+Sg+Ecl\n",
                 encoding="utf-8")
    w = parse_analyser(p)
    assert not w["scéim"].ecl_confirmed
    assert w["bhfeidhmchlár"].ecl_confirmed and not w["bhfeidhmchlár"].ecl_lemma_agrees


def test_non_irish_spelling_only_for_guessed_words(tmp_path):
    p = tmp_path / "b.txt"
    p.write_text("""ghee\tghee+Guess+Noun+Fem+Com+Sg

Charlie's\tCharlie's+Guess+Prop+Noun+Masc+Com+Sg

parachutists\tparachutists+Guess+Noun+Fem+Com+Sg

SHGM\tSHGM+Guess+Abr

geallsealbhóir\tgeallsealbhóir+Guess+Noun+Masc+Com+Sg

ee\tee+Noun+Masc+Com+Sg
""", encoding="utf-8")
    ex = {w: r for w, r, _ in exclusion_list(parse_analyser(p))}
    for w in ("ghee", "charlie's", "parachutists", "shgm"):
        assert ex[w] == "non_irish_spelling", w
    assert "geallsealbhóir" not in ex           # a guessed but Irish-looking word stays
    assert "ee" not in ex                        # a word the analyser knows is not touched


def test_spelling_rule_skips_fada_words_and_digit_tokens(tmp_path):
    p = tmp_path / "c.txt"
    p.write_text("""nootrópacha\tnootrópacha+Guess+Noun+Fem+Com+Sg

sé's\tsé's+Guess+Noun+Fem+Com+Sg

380d\t380d+Guess+Noun+Masc+Com+Sg

tsf\ttsf+Guess+Abr

beeing\tbeeing+Guess+Noun+Masc+Com+Sg
""", encoding="utf-8")
    ex = {w: r for w, r, _ in exclusion_list(parse_analyser(p))}
    assert "nootrópacha" not in ex and "sé's" not in ex and "380d" not in ex
    assert ex["tsf"] == "non_irish_spelling" and ex["beeing"] == "non_irish_spelling"
