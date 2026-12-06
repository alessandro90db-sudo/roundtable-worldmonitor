"""Test della scelta e della verifica nello studio dei prelievi (research/prelievi.py)."""
import pandas as pd

from research.prelievi import promosse, scelta


def _tab(righe):
    tab = pd.DataFrame(righe)
    for per in ("dev", "test", "xau"):
        for c in ("totale", "n_sopra", "n_prove"):
            if f"{c}_{per}" not in tab:
                tab[f"{c}_{per}"] = 1
    return tab.set_index(["prova", "frac"])


def test_the_choice_keeps_every_rule_tied_on_2021_2023():
    base = {"direzione": "trend", "pausa": 0, "grow": False}
    tab = _tab([
        {**base, "prova": "a", "frac": 0.0, "k": 2, "totale_dev": 20_000.0},     # senza prelievi: non si sceglie
        {**base, "prova": "a", "frac": 1.0, "k": 2, "totale_dev": 12_000.0},
        {**base, "prova": "a", "frac": 0.5, "k": 2, "totale_dev": 12_000.0},
        {**base, "prova": "b", "frac": 1.0, "k": 5, "totale_dev": 11_000.0},
        {**base, "prova": "c", "frac": 1.0, "k": 0, "totale_dev": 30_000.0},     # niente trend: non si sceglie
        {**base, "prova": "d", "frac": 1.0, "k": 2, "totale_dev": 50_000.0, "direzione": None},   # niente piccole
        {**base, "prova": "e", "frac": 1.0, "k": 2, "totale_dev": 15_000.0, "direzione": "casuale"},
    ])
    sc = scelta(tab)
    assert sc["trend"] == [("a", 1.0), ("a", 0.5)]
    assert sc["casuale"] == [("e", 1.0)]


def test_it_works_only_above_the_deposit_in_every_period_and_sequence():
    tab = _tab([
        {"prova": "tutte sopra", "frac": 1.0, "n_sopra_dev": 20, "n_prove_dev": 20, "n_sopra_test": 20,
         "n_prove_test": 20, "n_sopra_xau": 20, "n_prove_xau": 20},
        {"prova": "una sotto", "frac": 1.0, "n_sopra_dev": 20, "n_prove_dev": 20, "n_sopra_test": 19,
         "n_prove_test": 20, "n_sopra_xau": 20, "n_prove_xau": 20},
        {"prova": "un periodo sotto", "frac": 0.5, "n_sopra_dev": 1, "n_prove_dev": 1, "n_sopra_test": 1,
         "n_prove_test": 1, "n_sopra_xau": 0, "n_prove_xau": 1},
    ])
    assert list(promosse(tab).index) == [("tutte sopra", 1.0)]
