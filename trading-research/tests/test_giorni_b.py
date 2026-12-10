import numpy as np
import pandas as pd
import pytest

from research import fabbrica as fb
from research import giorni as gi
from research import giorni_b as gb


def _mercato(giorni_uno, giorni_ore, prezzo=10000.0):
    """Giorni con una sola barra (alle 00:00) e poi giorni con barre da 1 ora dalle 01:00 alle 23:00."""
    t, o, h, l, c = [], [], [], [], []
    for g in giorni_uno:
        t.append(pd.Timestamp(g).value // 60_000_000_000)
        o.append(prezzo); h.append(prezzo + 100); l.append(prezzo - 100); c.append(prezzo)
    for g in giorni_ore:
        base = pd.Timestamp(g).value // 60_000_000_000
        for k in range(1, 24):
            t.append(base + 60 * k)
            o.append(prezzo); h.append(prezzo + 10); l.append(prezzo - 10); c.append(prezzo)
    sp = np.full(24, 2.0)
    sp[0] = np.nan                                       # a mezzanotte oggi il mercato è chiuso
    sp[1] = 5.0                                          # prima ora aperta: spread più largo
    return fb.costruisci("X", 0.01, np.array(t), np.array(o, float), np.array(h, float), np.array(l, float),
                         np.array(c, float), sp, minuti_barra=60), sp


def test_piano_e_spread_dei_giorni_con_una_barra():
    giorni = pd.bdate_range("2017-12-01", periods=30)
    d, sp = _mercato(giorni[:20], giorni[20:])
    pn = gb.piano(d)
    assert np.all(pn["i_in"][:20] == d.g_primo[:20])                     # una barra: la sua apertura
    assert np.all(d.t[pn["i_in"][20:]] % 1440 == 120)                    # barre da 1 ora: le 02:00
    assert pn["uscite"][1][19] == pn["i_in"][20] and pn["uscite"][5][-1] == -1
    assert gi.piano(d)["i_in"][:20].max() == -1                          # giorni.py: nessun ingresso
    assert d.spread[d.g_primo[0]] == pytest.approx(5.0)                  # prima: lo spread più alto (nan → max)
    gb.spread_una_barra(d, sp)
    assert d.spread[d.g_primo[0]] == pytest.approx(5.0)
    sp2 = sp.copy()
    sp2[1] = 1.0
    gb.spread_una_barra(d, sp2)
    assert d.spread[d.g_primo[0]] == pytest.approx(1.0) and d.spread[d.g_primo[25] + 1] == pytest.approx(2.0)


def test_parte_b():
    giorni = pd.bdate_range("2011-01-03", "2019-12-31")
    d, _ = _mercato([g for g in giorni if g.year < 2019], [g for g in giorni if g.year >= 2019])
    assert gb.barre_al_giorno(d) == pytest.approx(1.0) and gb.di_parte_b(d)
    tardi = pd.bdate_range("2015-06-01", "2019-12-31")
    d2, _ = _mercato([g for g in tardi if g.year < 2019], [g for g in tardi if g.year >= 2019])
    assert not gb.di_parte_b(d2)                                         # meno di 3 anni prima del 2018
    d3, _ = _mercato([], giorni[::7])
    assert not gb.di_parte_b(d3)                                         # barre da 1 ora: è la parte A


def test_pessimista_nella_barra_del_giorno():
    # buy all'apertura di una barra giornaliera a 100: la barra va a 89 e a 111 e chiude a 105. Stop 10, target 10:
    # di solito (in salita: prima il minimo) stop; chiusa a 95 (in discesa: prima il massimo) target, ma da
    # pessimisti sempre stop.
    t = (np.arange(3) + 20_000) * 1440
    for chiusura, normale in ((105.0, -1), (95.0, 1)):
        o = np.array([100.0, 100.0, chiusura])
        h = np.array([100.0, 111.0, chiusura])
        l = np.array([100.0, 89.0, chiusura])
        c = np.array([100.0, chiusura, chiusura])
        a = np.array([1])
        args = (t, o, h, l, c, a, a + 1, np.array([2]), np.array([True]), 0, np.array([1]), np.zeros(1),
                np.zeros(1), np.array([10.0]), np.array([10.0]), 0, 0)
        assert fb.simula(*args)[5][0] == normale
        assert fb.simula(*args, True)[5][0] == -1


def test_swap_del_petrolio():
    op = {"lordo": np.array([10.0, -5.0]), "costo": np.array([1.0, 3.0]), "swap": np.array([2.0, -2.0]),
          "sl": np.array([10.0, 10.0])}
    # costo = spread - swap: lo swap a favore (2) tolto torna a pesare, quello a sfavore (-2) resta com'era
    assert gb.senza_swap_a_favore(op) == pytest.approx([(10 - 1 - 2) / 10, (-5 - 3) / 10])
    r = pd.Series({"idea": ("rottura", 55, 1, 1), "t_s": 2.0, "r_anni_contro": 5.0, "energia": True,
                   "t_v_senza_swap": 1.5})
    assert gb.giudizio(r) == "swap del petrolio"
    r["t_v_senza_swap"] = 2.5
    assert gb.giudizio(r) == "regge"
    r["energia"], r["t_v_senza_swap"] = False, 0.5
    assert gb.giudizio(r) == "regge"
    r["r_anni_contro"] = -1.0
    assert gb.giudizio(r) == "spinta del mercato"
