from collections import Counter

from criochscore.refine import pick_suffix, refine_row, refine_table

SUF = ["a", "ra", "aí", "í", "an", "áin", "in", "ne", "te", "aithe", "as", "eoidh", "idh",
       "amh", "eamh", "ach", "ú", "r"]


def C(*words):
    return Counter(w.lower() for w in words)


def test_longest_suffix_wins_without_counts():
    assert pick_suffix("radacaí", SUF) == "aí"


def test_shorter_suffix_wins_when_only_its_stem_exists():
    counts = C("radaca", "radaca")           # radaca occurs, radac does not
    assert pick_suffix("radacaí", SUF, counts) == "í"


def test_longer_suffix_wins_when_its_stem_exists():
    counts = C("radac", "radaca")
    assert pick_suffix("radacaí", SUF, counts) == "aí"


def test_new_longer_suffix_eoidh():
    counts = C("feidhm")
    assert pick_suffix("feidhmeoidh", SUF, counts) == "eoidh"


def test_frequent_word_with_unattested_stem_stays_whole():
    counts = Counter({"seomra": 40})
    assert pick_suffix("seomra", SUF, counts) == ""
    assert refine_row("seomra", ("", "", "ra"), SUF, counts) is None


def test_rare_word_with_unattested_stem_keeps_suffix():
    counts = Counter({"chlóbhuala": 1})
    assert pick_suffix("chlóbhuala", SUF, counts) == "a"


def test_stem_shorter_than_three_is_rejected():
    for w, s in [("bean", "an"), ("mian", "an"), ("slán", "án"), ("réidh", "idh")]:
        assert pick_suffix(w, SUF + ["án"]) == "", w


def test_prefix_that_eats_the_root_is_dropped():
    # ceann + as + aithe -> the root is ceannas
    assert refine_row("ceannasaithe", ("", "ceann", "aithe"), SUF) == ("", "", "aithe")
    assert refine_row("buanaithe", ("", "buan", "aithe"), SUF) == ("", "", "aithe")
    assert refine_row("fíoraithe", ("", "fíor", "aithe"), SUF) == ("", "", "aithe")


def test_prefix_kept_when_a_real_root_remains():
    assert refine_row("neamhbhunaithe", ("", "neamh", "aithe"), SUF) == ("", "neamh", "aithe")


def test_deny_list_prefixes():
    assert refine_row("aghaidheanna", ("", "a", "anna"), SUF + ["anna"]) == ("", "", "anna")
    assert refine_row("domhain", ("", "do", "in"), SUF) == ("", "", "in")
    assert refine_row("do-ghlactha", ("", "do", "tha"), SUF + ["tha"]) == ("", "do", "tha")


def test_digits_dropped():
    assert refine_row("20-bliain", ("", "", "ain"), SUF + ["ain"]) is None      # digits, not a date


def test_invalid_uru_removed():
    counts = Counter({"seomra": 40, "tseomra": 1})
    # t-prothesis is only accepted when the bare root is the commoner word, which it is here
    assert refine_row("tseomra", ("t", "", "ra"), SUF, counts) == ("t", "", "")   # urú kept, ra is not a suffix here
    assert refine_row("n-seomra", ("n-", "", "ra"), SUF, counts) is None    # n- not valid before s


def test_refine_table_reports_only_surviving_rows():
    combined = {"seomra": ("", "", "ra"), "capaillín": ("", "", "ín")}
    out = refine_table(combined, SUF + ["ín"], Counter({"seomra": 9, "capaill": 1, "capaillín": 3}))
    assert "seomra" not in out and out["capaillín"] == ("", "", "ín")


# ---- protected suffixes and dates -------------------------------------------------

PROT = frozenset({"aigh", "aithe", "eacht", "íonn"})
VERB_SUF = SUF + ["igh", "ithe", "aigh", "eacht", "acht", "íonn"]


def test_protected_longest_suffix_beats_attested_shorter_stem():
    # the noun 'aonta' exists, but aontaigh is aont + aigh
    counts = C("aonta", "aontaigh")
    assert pick_suffix("aontaigh", VERB_SUF, counts) == "igh"            # without protection
    assert pick_suffix("aontaigh", VERB_SUF, counts, protected=PROT) == "aigh"
    assert pick_suffix("abhcóideacht", VERB_SUF, C("abhcóide"), protected=PROT) == "eacht"


def test_protected_suffix_survives_the_whole_word_rule():
    counts = Counter({"dearbhaigh": 40})                # frequent verb, stem 'dearbh' never alone
    assert pick_suffix("dearbhaigh", VERB_SUF, counts) == ""
    assert pick_suffix("dearbhaigh", VERB_SUF, counts, protected=PROT) == "aigh"


def test_dates_come_through_refine_unchanged():
    for w, row in [("106ú", ("", "", "ú")), ("1950idí", ("", "", "idí")), ("1ú", ("", "", "ú")),
                   ("11ú-12ú", ("", "", "ú")), ("2017-Lúnasa", ("", "", "sa"))]:
        counts = Counter({w.lower(): 50})
        assert refine_row(w, row, SUF + ["idí"], counts) == row, w
    assert refine_row("1980", ("", "", ""), SUF) is None      # a bare number has nothing to record


# ---- paradigm evidence for bound stems ---------------------------------------------

from criochscore.refine import with_paradigms   # noqa: E402

PSUF = ["e", "í", "ra", "a", "aigh", "aithe", "igh", "ithe", "an"]


def test_bound_stem_counts_as_real_when_it_has_other_suffix_forms():
    # abhcóid never stands alone, but abhcóide / abhcóidí both occur
    counts = with_paradigms(C(*(["abhcóide"] * 9 + ["abhcóidí"] * 6)), PSUF)
    assert pick_suffix("abhcóidí", PSUF, counts) == "í"
    assert pick_suffix("abhcóide", PSUF, counts) == "e"


def test_whole_word_with_no_other_forms_still_loses_its_suffix():
    counts = with_paradigms(C(*(["seomra"] * 40)), PSUF)
    assert pick_suffix("seomra", PSUF, counts) == ""


def test_verb_stem_wins_over_noun_stem_by_longest_attested():
    counts = with_paradigms(C(*(["aontaigh"] * 9 + ["aontaithe"] * 9 + ["aonta"] * 30)), PSUF)
    assert pick_suffix("aontaigh", PSUF, counts) == "aigh"      # aont has aigh + aithe
