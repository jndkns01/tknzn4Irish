from collections import Counter

from criochscore.surface_prefix import surface_prefix
from criochscore.refine import refine_row


def test_prefix_does_not_survive_a_rejected_uru():
    # t + éastair claimed as t-prothesis; éastair is not attested, so the urú goes and so
    # must the prefix éa- / an- (it no longer starts the word)
    counts = Counter({"téastair": 3, "tancaer": 3})
    r = refine_row("téastair", ("t", "éa", ""), [], counts)
    assert r is None or r[1] == ""
    r = refine_row("tancaer", ("t", "an", "aer"), ["aer"], counts)
    assert r is None or (r[0] == "" and r[1] == "")


def test_real_uru_keeps_its_prefix():
    counts = Counter({"tancaer": 3, "ancaer": 9})   # t- only counts when the bare word is commoner
    r = refine_row("tancaer", ("t", "an", ""), [], counts)
    assert r is not None and r[0] == "t" and r[1] == "an"


def test_lenited_prefix_cannot_overlap_the_suffix():
    counts = Counter({"bharainn": 3, "barainn": 3})
    prefix = surface_prefix("bharainn", ("", "", "ainn"), ["bara"], counts)
    assert prefix == ""                     # bhara + ainn would share the 'a'
    prefix = surface_prefix("bhaintéar", ("", "", "éar"), ["bain"], counts)
    assert prefix in ("", "bhain")          # fine either way; no crash


def test_lenited_prefix_still_found_when_a_root_remains():
    counts = Counter({"comhchoiste": 3, "coiste": 9})
    prefix = surface_prefix("chomhchoiste", ("", "", ""), ["comh"], counts)
    assert prefix == "chomh"


def test_lenited_prefix_needs_a_real_root():
    counts = Counter({"chomhairle": 50, "comhairle": 40, "bhainisteora": 5, "bainisteoir": 9,
                      "chomhaontaigh": 6, "aontaigh": 12, "chomhchoiste": 4, "coiste": 30})
    prefixes = ["comh", "bain", "bun"]
    assert surface_prefix("Chomhairle", ("", "", "e"), prefixes, counts) == ""        # airle is not a word
    assert surface_prefix("Bhainisteora", ("", "", "ra"), prefixes, counts) == ""      # isteora is not a word
    assert surface_prefix("chomhaontaigh", ("", "", ""), prefixes, counts) == "chomh"  # aontaigh is
    assert surface_prefix("chomhchoiste", ("", "", ""), prefixes, counts) == "chomh"   # choiste -> coiste


def test_a_stem_that_happens_to_be_a_word_is_not_a_root():
    # tóir, ins, ich occur in any corpus; the rest of the word (tóireacht, insí, iche) does not
    counts = Counter({"mhonatóireacht": 7, "monatóireacht": 150, "tóir": 40,
                      "fhoinsí": 40, "foinsí": 66, "ins": 12,
                      "dhúiche": 6, "dúiche": 160, "ich": 3,
                      "bhunachar": 20, "bunachar": 66, "achar": 66})
    pre = ["mona", "fo", "dú", "bun"]
    assert surface_prefix("mhonatóireacht", ("", "", "eacht"), pre, counts) == ""
    assert surface_prefix("fhoinsí", ("", "", "í"), pre, counts) == ""
    assert surface_prefix("Dhúiche", ("", "", "e"), pre, counts) == ""
    assert surface_prefix("Bhunachar", ("", "", ""), pre, counts) == "Bhun"   # achar is a word


def test_hyphen_after_a_lenited_prefix():
    counts = Counter({"bhuan-choiste": 3, "coiste": 30, "choiste": 2})
    assert surface_prefix("Bhuan-Choiste", ("", "", "te"), ["buan"], counts) == "Bhuan"


def test_prefix_is_kept_when_the_remainder_is_a_standalone_word():
    from collections import Counter
    from criochscore.refine import refine_row
    counts = Counter({"féinmheas": 1, "meas": 40, "páirtdiúscartha": 1, "diúscartha": 12,
                      "ansa": 30, "sa": 5000, "comhacht": 20, "acht": 900})
    sfx = ["eas", "tha", "a", "acht"]
    assert refine_row("féinmheas", ("", "féin", "eas"), sfx, counts) == ("", "féin", "")
    assert refine_row("páirtdiúscartha", ("", "páirt", "tha"), sfx, counts) == ("", "páirt", "")
    # a short remainder (acht) is not trusted to be a word: the prefix still goes
    r = refine_row("comhacht", ("", "comh", "acht"), sfx, counts)
    assert r is None or r[1] == ""


def test_prefix_cannot_leave_a_root_starting_cht():
    from collections import Counter
    from criochscore.refine import refine_row
    counts = Counter({"nuachtán": 42, "nuacht": 900})
    r = refine_row("nuachtán", ("", "nua", "án"), ["án"], counts)
    assert r is not None and r[1] == ""
