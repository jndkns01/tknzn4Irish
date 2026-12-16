import pytest

from criochscore.moirfeolas import build_moirfeolas, load_moirfeolas
from criochscore.noise import filter_noise, is_date_token, is_noise_token

NOISE = ["0Cuntas", "20-bliain", "100-faoin", "AS_Jipinilla", "2424nissyaaa", "ABCCuntas", "AFPanna",
         "ACIanna", "ThePunisher", "DhonorB", "Aaaa", "000-read", "0'anna", "9rn-6in", "fo-", "-ú",
         "Chailíní,", "bhfuil)"]
DATES = ["1950idí", "1950aidí", "1990dí", "1960í", "70í", "109ú", "10ú", "62ú", "3adh", "11ú-12ú", "18-22ú",
         "30-31ú", "2ú-4ú", "18ú-21ú", "19-ú", "2017-Lúnasa", "2019-Samhain"]
NOT_DATES = ["2018-11-13Conas", "2017Cuntas", "1950hide", "2013le", "20-Bliain", "10-orlach", "2017-Foo"]
GOOD = ["bhFuil", "bhFoinse", "nGaeilge", "tAthair", "hÉirinn", "gCeann", "mBéal", "dTír", "bPáirc",
        "n-athbhreithníonn", "t-idirghabhálaí", "d'fhiontair", "m'athair", "D'fhág", "McCarthy",
        "MacCárthaigh", "O'Brien", "an-chosúil", "BHFEIRM", "GHNÓ", "Éire", "chuardach", "Abairtí",
        "gcomhchreat", "Ó"]


@pytest.mark.parametrize("w", NOISE)
def test_noise(w):
    assert is_noise_token(w), w


@pytest.mark.parametrize("w", GOOD)
def test_not_noise(w):
    assert not is_noise_token(w), w


@pytest.mark.parametrize("w", DATES)
def test_dates_are_kept(w):
    assert is_date_token(w) and not is_noise_token(w), w


@pytest.mark.parametrize("w", NOT_DATES)
def test_digit_tokens_that_are_not_dates_are_noise(w):
    assert not is_date_token(w) and is_noise_token(w), w


def test_refine_keeps_date_rows_and_drops_other_digit_rows():
    from criochscore.refine import refine_row
    assert refine_row("1950idí", ("", "", "idí"), ["idí"]) == ("", "", "idí")
    assert refine_row("0Cuntas", ("", "", "tas"), ["tas"]) is None


def test_filter_noise_counts_tokens_and_keeps_order():
    kept, n = filter_noise(["a1", "madra", "madra", "ABCCuntas", "capall"])
    assert kept == ["madra", "madra", "capall"] and n == 2


def test_build_drops_noise_and_flag_keeps_it(tmp_path):
    corpus = tmp_path / "c.txt"
    corpus.write_text("\n".join(["0Cuntas", "ABCCuntas", "20-bliain", "1950idí", "capaillín", "capaillín"]) + "\n", encoding="utf-8")
    pre = tmp_path / "p.txt"; pre.write_text("comh\n", encoding="utf-8")
    suf = tmp_path / "s.txt"; suf.write_text("tas\nín\nidí\nain\n", encoding="utf-8")
    out = tmp_path / "m.csv"
    build_moirfeolas(corpus, pre, suf, out, refine=False)
    assert set(load_moirfeolas(out)) == {"capaillín", "1950idí"}     # the date stays
    out2 = tmp_path / "m2.csv"
    build_moirfeolas(corpus, pre, suf, out2, refine=False, drop_noise=False)
    assert {"0Cuntas", "ABCCuntas", "20-bliain", "1950idí"} <= set(load_moirfeolas(out2))


def test_exclude_words_removes_listed_tokens_before_building(tmp_path):
    corpus = tmp_path / "c.txt"
    corpus.write_text("\n".join(["Able", "able", "capaillín", "capaillín"]) + "\n", encoding="utf-8")
    pre = tmp_path / "p.txt"; pre.write_text("comh\n", encoding="utf-8")
    suf = tmp_path / "s.txt"; suf.write_text("e\nín\n", encoding="utf-8")
    eng = tmp_path / "eng.csv"; eng.write_text("English Words\nable\n", encoding="utf-8")
    out = tmp_path / "m.csv"
    build_moirfeolas(corpus, pre, suf, out, refine=False, exclude_words_path=eng)
    assert set(load_moirfeolas(out)) == {"capaillín"}
