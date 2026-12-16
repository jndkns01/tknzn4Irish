from collections import Counter

from criochscore.affixes import confirm_uru
from criochscore.refine import refine_row

C = Counter({"tsochaí": 84, "sochaí": 79, "heagraíochta": 56, "eagraíochta": 31, "hormónach": 3,
             "teacht": 5000, "eacht": 4, "haghaidh": 3714, "aghaidh": 1930, "hata": 200, "ata": 2, "tsunami": 9, "tsaotharstad": 3, "saotharstad": 0, "hÉireann": 5, "éireann": 1})


def test_real_prothesis_is_kept_even_when_the_prefixed_form_is_commoner():
    assert confirm_uru("tsochaí", "t", C)
    assert confirm_uru("heagraíochta", "h", C)
    assert confirm_uru("haghaidh", "h", C)


def test_h_needs_the_bare_word_only_once():
    assert confirm_uru("hÉireann", "h", C)             # bare seen once, a fifth of the prefixed form


def test_ts_words_are_always_prothesis_t_vowel_stays_strict():
    assert confirm_uru("tsochaí", "t", C)
    assert confirm_uru("tsaotharstad", "t", C)         # bare saotharstad never seen, still real
    assert not confirm_uru("teacht", "t", C)           # t + vowel stays strict


def test_known_prothesis_words_keep_their_h():
    from criochscore.affixes import set_known_prothesis
    assert not confirm_uru("héarlaise", "h", C)
    set_known_prothesis(["héarlaise"])
    try:
        assert confirm_uru("héarlaise", "h", C)        # analyser-confirmed, bare form unseen
        assert not confirm_uru("hormónach", "h", C)    # not on the list
    finally:
        set_known_prothesis(())


def test_non_prothesis_is_rejected():
    assert not confirm_uru("hormónach", "h", C)        # bare form never seen
    assert not confirm_uru("teacht", "t", C)           # eacht is tiny next to teacht
    assert not confirm_uru("hata", "h", C)             # ata is rare next to hata


def test_refine_keeps_the_uru_for_a_real_prothesis():
    r = refine_row("heagraíochta", ("h", "", "ta"), ["ta"], C)
    assert r is not None and r[0] == "h"
