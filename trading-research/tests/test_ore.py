import numpy as np
import pandas as pd
import pytest

from research import fabbrica as fb
from research import ore


def _ore(giorni, barre_per_giorno, inizio_ora=0, prezzo=10000.0, spread=1.0):
    """Barre da 1 ora piatte (o = h = l = c = prezzo, con un'escursione di 100 punti) per i giorni dati."""
    t, o, h, l, c = [], [], [], [], []
    for g in giorni:
        base = pd.Timestamp(g).value // 60_000_000_000
        for k in range(barre_per_giorno):
            t.append(base + 60 * (inizio_ora + k))
            o.append(prezzo)
            h.append(prezzo + 50)
            l.append(prezzo - 50)
            c.append(prezzo)
    return fb.costruisci("X", 0.01, np.array(t), np.array(o), np.array(h), np.array(l), np.array(c),
                         np.full(24, spread), minuti_barra=60)


def test_idee():
    tutte = ore.idee()
    assert len(tutte) == len(set(tutte)) == 21 * 10 + 7 * 3 * 2 + 3 * 3 * 2
    assert not any(i[0] == "orario" and i[1] < 120 for i in tutte)          # niente 00:00 e 01:00
    for i in tutte:
        assert ore.descrivi(i) != str(i)
    assert len(ore.uscite("orario")) == 60 and len(ore.uscite("rottura")) == 90


def test_parte_di():
    a = _ore(pd.bdate_range("2008-01-01", "2017-12-31")[::5], 24)
    assert ore.parte_di(a) == "A"
    giorni = pd.bdate_range("2012-01-01", "2019-12-31")[::5]
    b = _ore([g for g in giorni if g.year < 2019], 1)
    h = _ore([g for g in giorni if g.year >= 2019], 20)
    d = fb.costruisci("X", 0.01, np.r_[b.t, h.t], np.r_[b.o, h.o], np.r_[b.h, h.h], np.r_[b.l, h.l],
                      np.r_[b.c, h.c], np.full(24, 1.0), minuti_barra=60)
    assert ore.parte_di(d) == "B"
    assert ore.parte_di(_ore(giorni, 1)) is None


def test_fascia_tokyo_e_giorno_prima():
    d = _ore(pd.bdate_range("2024-01-01", periods=5), 24)
    k = 2 * 24 + 3                                       # terzo giorno, barra delle 03:00
    d.h[k] += 30
    d.l[k + 1] -= 40                                     # barra delle 04:00
    ing = ore.ingresso(d, ("rottura", "Tokyo 02-05", 0))
    assert ing.su[2] == pytest.approx(10080.0) and ing.giu[2] == pytest.approx(9910.0)
    assert d.t[ing.i_in[2]] % 1440 == 300 and d.t[ing.i_fine[2]] % 1440 == 600
    assert ing.modo == 1 and ore.ingresso(d, ("finta", "Tokyo 02-05", 1)).modo == 2
    ie = ore.ingresso(d, ("rottura", "giorno prima", 0))
    assert d.t[ie.i_in[1]] % 1440 == 120                  # ordini dalle 02:00, non dalla riapertura
    assert ie.i_in[0] == -1                               # il primo giorno non ha un giorno prima


def test_pessimista():
    # buy alle 02:00 a 100, stop 10, target 10; la barra va da 100 a 89 e a 111 e chiude a 105 (in salita: prima il
    # minimo, quindi stop anche di solito); nella seconda prova chiude a 95 (in discesa: prima il massimo, target)
    t = np.array([0, 60, 120, 180]) + 10_000 * 1440
    for chiusura, esito_normale in ((105.0, -1), (95.0, 1)):
        o = np.array([100.0, 100.0, 100.0, chiusura])
        h = np.array([100.0, 100.0, 111.0, chiusura])
        l = np.array([100.0, 100.0, 89.0, chiusura])
        c = np.array([100.0, 100.0, chiusura, chiusura])
        a = np.array([2])
        args = (t, o, h, l, c, a, a + 1, np.array([3]), np.array([True]), 0, np.array([1]), np.zeros(1),
                np.zeros(1), np.array([10.0]), np.array([10.0]), 0, 0)
        dd, E, X, JI, JX, ES = fb.simula(*args)
        assert ES[0] == esito_normale
        dd, E, X, JI, JX, ES = fb.simula(*args, True)
        assert ES[0] == -1 and X[0] == pytest.approx(90.0)


def test_misure_e_passa():
    anni = np.repeat(np.arange(2007, 2027), 10)
    R = np.where(anni <= 2017, 0.1, 0.3) + np.tile(np.linspace(-0.5, 0.5, 10), 20)
    R[anni == 2020] -= 1.0                               # un anno di verifica in perdita
    op = {"R": R, "R2": R - 0.05, "anno": anni, "costo": np.full(R.size, 1.0), "sl": np.full(R.size, 10.0)}
    m = ore.misure(op, "A")
    assert m["n_s"] == 110 and m["n_v"] == 90 and m["anni_positivi_v"] == 8
    assert m["media_s"] == pytest.approx(0.1) and m["costo_v"] == pytest.approx(0.1)
    mb = ore.misure(op, "B")
    assert mb["n_s"] == 40 and mb["n_v"] == 40 and mb["anni_positivi_v"] == 4
    sc = pd.DataFrame([{"parte": "A", "n_v": 90, "t_v": 2.5, "media2_v": 0.1, "anni_positivi_v": 6},
                       {"parte": "A", "n_v": 90, "t_v": 2.5, "media2_v": 0.1, "anni_positivi_v": 5},
                       {"parte": "B", "n_v": 40, "t_v": 2.5, "media2_v": 0.1, "anni_positivi_v": 3},
                       {"parte": "B", "n_v": 29, "t_v": 2.5, "media2_v": 0.1, "anni_positivi_v": 4}])
    assert list(ore.passa(sc)) == [True, False, True, False]


def test_giudizio():
    r = pd.Series({"idea": ("orario", 600, "buy"), "t_s": 2.0, "r_anni_contro": -1.0, "t_v_pessimista": 2.0})
    assert ore.giudizio(r) == "spinta del mercato"
    r["r_anni_contro"] = 2.0
    assert ore.giudizio(r) == "regge"
    r["t_v_pessimista"] = 0.5
    assert ore.giudizio(r) == "falsata dalle barre da 1 ora"
    r["t_s"] = 0.5
    assert ore.giudizio(r) == "debole nella scelta"
    assert ore.giudizio(pd.Series({"idea": ("orario", 600, "pro", "ieri"), "t_s": 2.0, "r_anni_contro": np.nan,
                                   "t_v_pessimista": 1.5})) == "regge"
