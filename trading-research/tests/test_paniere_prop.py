"""Test del conto prop ora per ora (research/paniere_prop.py) su casi fatti a mano."""
import numpy as np
import pandas as pd
import pytest

from research import fabbrica as fb
from research import paniere_prop as pp

LUNEDI = pd.Timestamp("2024-01-01").value // 60_000_000_000          # minuti, un lunedì a mezzanotte


def _P(operazioni, giorni=30):
    """Un conto finto: ore piene (24 al giorno), il giorno riparte a mezzanotte. operazioni: (ora d'ingresso, valori
    al prezzo peggiore, valori alla chiusura, risultato chiuso), in R per il peso, un valore per ora."""
    glob = LUNEDI + 60 * np.arange(24 * giorni)
    g_in = [o[0] for o in operazioni]
    g_out = [o[0] + len(o[1]) - 1 for o in operazioni]
    return pp.struttura(glob, g_in, g_out, [o[1] for o in operazioni], [o[2] for o in operazioni],
                        [o[3] for o in operazioni], ora_giorno=0)


def _uno(P, h0, f=0.01, obiettivo=0.0, difesa=False, prelievi=False, cuscino=0.0, fine=None, protezione=pp.DIFESA,
         min_giorni=pp.GIORNI_MINIMI, mobile=False, costanza=0.0):
    """Un conto solo, dall'ora h0."""
    fine = P["glob"].size if fine is None else fine
    e, h, p, m = pp._tutti(np.array([h0]), np.array([fine]), f, obiettivo, min_giorni, pp.PERDITA_GIORNO,
                           pp.PERDITA_MAX, difesa, protezione[0], protezione[1], prelievi, pp.OGNI, cuscino, mobile,
                           costanza, P["giorno"], P["ngiorni"], P["prossimo"], P["TW"], P["TC"], P["RC"], P["g_in"],
                           P["g_out"], P["RW"], P["doff"], P["VW"], P["VC"], P["primo"], P["max_dur"])
    return int(e[0]), int(h[0]), float(p[0]), float(m[0])


def _salita(h0, ore, fino, R=None):
    """Un'operazione che sale piano fino a `fino` R e si chiude lì (al prezzo peggiore sempre 0)."""
    vc = list(np.linspace(0.0, fino, ore))
    vc[-1] = 0.0
    return (h0, [0.0] * ore, vc, fino if R is None else R)


def test_obiettivo_solo_dopo_i_giorni_minimi():
    P = _P([_salita(2, 30, 12.0)])                    # chiude +12 R all'ora 31 (secondo giorno)
    e, h, _, _ = _uno(P, 0, obiettivo=0.10)
    assert e == 1 and h == 3 * 24                     # il 10% c'è già il giorno 2, ma passa il 4° giorno
    e, h, _, _ = _uno(P, 0, obiettivo=0.10, min_giorni=1)
    assert e == 1 and h == 2 + int(np.ceil(10 / (12 / 29)))


def test_perdita_del_giorno_al_prezzo_peggiore():
    vw = [0.0] * 10 + [-6.0] + [0.0] * 5              # -6 R solo al prezzo peggiore dell'ora 10 dell'ingresso
    P = _P([(4, vw, [0.0] * 15 + [0.0], 1.0)])
    e, h, _, m = _uno(P, 0)
    assert (e, h) == (2, 14) and m == pytest.approx(-0.06)
    e, _, _, _ = _uno(P, 0, f=0.008)                  # con meno rischio -4,8%: il conto regge
    assert e == 0


def test_perdita_del_giorno_dal_saldo_di_inizio_giorno():
    P = _P([(2, [0.0] * 20, [0.0] * 20, -4.0),         # chiude -4 R il primo giorno
            (30, [-2.0] * 5, [-2.0] * 4 + [0.0], -2.0)])   # -2 R il secondo giorno: in tutto -6%, nel giorno -2%
    e, _, _, m = _uno(P, 0)
    assert e == 0 and m == pytest.approx(-0.06)


def test_le_operazioni_aperte_prima_della_partenza_non_contano():
    P = _P([(2, [-9.0] * 40, [-9.0] * 39 + [0.0], -9.0), _salita(30, 10, 3.0)])
    e, _, _, m = _uno(P, 0)
    assert e == 2                                      # dall'ora 0 la prima operazione rompe il conto
    e, _, _, m = _uno(P, 24)                           # dal giorno 2 c'è solo la seconda
    assert e == 0 and m == 0.0


def test_difesa_del_giorno_chiude_tutto_e_riparte_il_giorno_dopo():
    P = _P([(2, [0.0] * 8 + [-4.5] + [0.0] * 3, [0.0] * 8 + [-1.0] + [0.0] * 3, 2.0),   # -4,5 R all'ora 10
            (12, [-10.0] * 5, [-10.0] * 4 + [0.0], -10.0),                              # stesso giorno: saltata
            _salita(24 * 5, 20, 16.0)])                                                  # giorno 6: +16 R
    e, _, _, _ = _uno(P, 0, obiettivo=0.10)
    assert e == 2                                      # senza difesa la seconda operazione rompe il conto
    e, h, _, m = _uno(P, 0, obiettivo=0.10, difesa=True)
    assert e == 1                                      # chiude a -4,5 R, salta la seconda, poi +16 R: 11,5%
    assert m == pytest.approx(-0.045)
    assert h == 24 * 5 + int(np.ceil(14.5 / (16 / 19)))


def test_difesa_perdita_massima_ferma_il_conto():
    giorni = [(24 * g + 2, [-2.4] * 3, [-2.4] * 2 + [0.0], -2.4) for g in range(4)]   # -2,4 R al giorno
    P = _P(giorni + [_salita(24 * 6, 10, 20.0)])
    e, h, _, m = _uno(P, 0, obiettivo=0.10, difesa=True)
    assert (e, h) == (3, 24 * 3 + 2) and m == pytest.approx(-0.096)
    e, _, _, _ = _uno(P, 0, obiettivo=0.10)            # senza difesa regge (-9,6%) e poi passa
    assert e == 1
    e, _, _, _ = _uno(P, 0, obiettivo=0.10, difesa=True, protezione=(0.04, 0.098))
    assert e == 1


def test_prelievi_ogni_14_giorni_con_e_senza_cuscinetto():
    P = _P([(2, [0.0] * 10, [0.0] * 10, 8.0),          # +8 R chiusi il primo giorno
            (24 * 20, [0.0] * 5, [0.0] * 5, 3.0)])     # +3 R chiusi il giorno 21
    e, _, p, _ = _uno(P, 0, prelievi=True, fine=24 * 29)
    assert e == 0 and p == pytest.approx(0.11)          # 8% al giorno 14, 3% alla fine
    e, _, p, _ = _uno(P, 0, prelievi=True, cuscino=0.05, fine=24 * 29)
    assert p == pytest.approx(0.06)                     # oltre il +5%: 3% e poi 3%


def _perdite(ultima):
    """+8 R chiusi il primo giorno (prelevati il giorno 14), poi tre perdite in tre giorni."""
    return _P([(2, [0.0] * 10, [0.0] * 10, 8.0)]
              + [(24 * g, [-x] * 5, [-x] * 4 + [0.0], -x) for g, x in ((15, 3.5), (16, 3.5), (17, ultima))])


def test_dopo_il_prelievo_la_perdita_massima_conta_dal_saldo_iniziale():
    e, _, p, m = _uno(_perdite(2.9), 0, prelievi=True, fine=24 * 29)
    assert e == 0 and p == pytest.approx(0.08) and m == pytest.approx(-0.099)
    e, h, _, _ = _uno(_perdite(3.2), 0, prelievi=True, fine=24 * 29)
    assert (e, h) == (2, 24 * 17)


def _chiuse(lista):
    """Operazioni che si chiudono dopo 10 ore senza valori aperti: (giorno, R)."""
    return [(24 * g + 2, [0.0] * 10, [0.0] * 10, r) for g, r in lista]


def test_fase_unica_perdita_massima_mobile():
    # +8% il primo giorno, poi -2,4% al giorno per 4 giorni: -1,6% dal saldo iniziale, -9,6% dal saldo più alto
    P = _P(_chiuse([(0, 8.0)]) + [(24 * g, [-2.4] * 5, [-2.4] * 4 + [0.0], -2.4) for g in (3, 4, 5, 6)])
    assert _uno(P, 0)[0] == 0                                   # perdita massima fissa: regge
    assert _uno(P, 0, mobile=True)[0] == 0                      # mobile (dal +8%): -9,6% regge
    P = _P(_chiuse([(0, 8.0)]) + [(24 * g, [-2.6] * 5, [-2.6] * 4 + [0.0], -2.6) for g in (3, 4, 5, 6)])
    assert _uno(P, 0)[0] == 0
    e, h, _, m = _uno(P, 0, mobile=True)                        # -10,4% dal saldo più alto: rotto
    assert (e, h) == (2, 24 * 6) and m == pytest.approx(-0.024)
    e, h, _, _ = _uno(P, 0, mobile=True, difesa=True)           # lo stop dell'EA è fisso (-9,5% dal saldo
    assert (e, h) == (2, 24 * 6)                                # iniziale): non vede il limite che sale
    P = _P([(24 * g, [-2.4] * 5, [-2.4] * 4 + [0.0], -2.4) for g in (1, 2, 3, 4)])
    e, h, _, _ = _uno(P, 0, mobile=True, difesa=True)           # senza guadagni prima: si ferma a -9,6%
    assert (e, h) == (3, 24 * 4)


def test_fase_unica_dopo_il_prelievo_la_perdita_mobile_riparte():
    e, _, p, m = _uno(_perdite(2.9), 0, prelievi=True, fine=24 * 29, mobile=True)
    assert e == 0 and p == pytest.approx(0.08) and m == pytest.approx(-0.099)
    assert _uno(_perdite(3.2), 0, fine=24 * 29)[0] == 0         # senza prelievi, fissa: -2,2% regge
    e, h, _, _ = _uno(_perdite(3.2), 0, fine=24 * 29, mobile=True)
    assert (e, h) == (2, 24 * 17)                               # mobile: -10,2% dal +8%, rotto


def test_fase_unica_costanza_per_l_obiettivo():
    P = _P(_chiuse([(0, 6.0), (1, 5.0), (3, 3.0)]))
    e, h, _, _ = _uno(P, 0, obiettivo=0.10, min_giorni=1)
    assert (e, h) == (1, 24 + 11)                               # +11% il secondo giorno
    e, h, _, _ = _uno(P, 0, obiettivo=0.10, min_giorni=1, costanza=0.5)
    assert (e, h) == (1, 24 * 3 + 11)                           # il giorno migliore (6%) è più della metà dell'11%
    P = _P(_chiuse([(0, 6.0)]) + [_salita(24 + 2, 30, 9.0)])   # il secondo giorno +6% e poi +9% ancora aperto
    e, h, _, _ = _uno(P, 0, obiettivo=0.10, min_giorni=1, costanza=0.5)
    assert e == 0                                               # chiudendo tutto il secondo giorno pesa troppo


def test_fase_unica_costanza_per_i_prelievi():
    e, _, p, _ = _uno(_P(_chiuse([(0, 8.0), (19, 2.0)])), 0, prelievi=True, fine=24 * 29)
    assert e == 0 and p == pytest.approx(0.10)
    e, _, p, _ = _uno(_P(_chiuse([(0, 8.0), (19, 2.0)])), 0, prelievi=True, fine=24 * 29, costanza=0.5)
    assert e == 0 and p == 0.0                                  # il giorno migliore (8%) è più della metà del 10%
    e, _, p, _ = _uno(_P(_chiuse([(0, 8.0), (19, 5.0), (20, 5.0)])), 0, prelievi=True, fine=24 * 29,
                      costanza=0.5)
    assert p == pytest.approx(0.18)


def _dati(nome, t, prezzi):
    """Un mercato con barre da 1 ora: prezzi = (o, h, l, c) per barra."""
    o, h, l, c = (np.array([x[k] for x in prezzi], float) for k in range(4))
    return fb.costruisci(nome, 1.0, np.asarray(t, np.int64), o, h, l, c, np.zeros(24), minuti_barra=60)


def test_valori_ingresso_uscita_e_ore_a_mercato_chiuso():
    ta = LUNEDI + 60 * np.arange(12)                   # un mercato aperto 12 ore
    tb = LUNEDI + 60 * np.array([0, 1, 2, 3, 8, 9, 10])   # l'altro chiuso dalle 4 alle 7
    a = _dati("AAA", ta, [(100, 100, 100, 100)] * 12)
    b = _dati("BBB", tb, [(100, 101, 99, 100), (100, 101, 97, 98), (98, 99, 96, 97), (97, 98, 95, 96),
                          (96, 104, 95, 103), (103, 106, 102, 105), (105, 106, 104, 105)])
    op = {"idea": np.array([1]), "t_in": np.array([LUNEDI + 60 + 30]), "t_out": np.array([LUNEDI + 9 * 60 + 20]),
          "dir": np.array([1]), "E": np.array([100.0]), "sl": np.array([10.0]), "R": np.array([0.4]),
          "lordo": np.array([5.0]), "w": np.array([0.5])}          # costi: 0,5 - 0,4 = 0,1 R
    P = pp.valori(op, ["AAA", "BBB"], {"AAA": a, "BBB": b}, ora_giorno=0)
    assert (P["g_in"][0], P["g_out"][0]) == (1, 9)
    # ore 1, 2, 3 e 8, 9 del mercato; dalle 4 alle 7 chiuso: conta la chiusura delle 3 (-0,5)
    assert np.allclose(P["VW"], 0.5 * np.array([-0.3, -0.5, -0.6, -0.5, -0.5, -0.5, -0.5, -0.6, 0.1]))
    assert np.allclose(P["VC"], 0.5 * np.array([-0.3, -0.4, -0.5, -0.5, -0.5, -0.5, -0.5, 0.2, 0.0]))
    assert P["RC"][9] == pytest.approx(0.2) and P["RC"].sum() == pytest.approx(0.2)


def test_valori_perdita_non_oltre_lo_stop():
    t = LUNEDI + 60 * np.arange(4)
    b = _dati("BBB", t, [(100, 100, 100, 100), (100, 100, 80, 85), (85, 90, 70, 89), (89, 90, 88, 89)])
    op = {"idea": np.array([0]), "t_in": np.array([LUNEDI + 30]), "t_out": np.array([LUNEDI + 2 * 60 + 10]),
          "dir": np.array([1]), "E": np.array([100.0]), "sl": np.array([10.0]), "R": np.array([-1.05]),
          "lordo": np.array([-10.0]), "w": np.array([1.0])}
    P = pp.valori(op, ["BBB"], {"BBB": b}, ora_giorno=0)
    assert np.allclose(P["VW"], [-0.05, -1.05, -1.05]) and np.allclose(P["VC"], [-0.05, -1.05, 0.0])


def test_catena_delle_fasi():
    P = _P([_salita(2, 5, 1.0)], giorni=60)
    nd = P["giorni"].size
    e1, h1 = np.zeros(nd, np.int64), np.zeros(nd, np.int64)
    e2, h2 = np.zeros(nd, np.int64), np.zeros(nd, np.int64)
    e1[0], h1[0] = 1, 24 * 9 + 5          # passa la fase 1 il giorno 9: la fase 2 parte il giorno 11
    e2[11], h2[11] = 1, 24 * 20           # passa la fase 2 il giorno 20: finanziato dal giorno 23
    e1[1], h1[1] = 2, 30                  # rotta nella fase 1
    e1[2], h1[2] = 1, 24 * 5              # fase 2 dal giorno 7, ferma dalla difesa
    e2[7] = 3
    eF, pF = np.full(nd, -1, np.int64), np.zeros(nd)
    eF[23], pF[23] = 0, 0.12
    c = pp.catena(P, (e1, h1, None, None), (e2, h2, None, None), (eF, None, pF, None))
    assert list(c["stato"][:4]) == ["passata", "rotta", "ferma", "aperta"]
    assert c["giorni_al_fin"][0] == 23 and c["giorni_fase1"][0] == 9
    assert c["fin_esito"][0] == 0 and c["fin_preso"][0] == pytest.approx(0.12)
    m = pp.misura_fasi(c.iloc[:4])
    assert m["finite"] == 3 and m["p_passa"] == pytest.approx(1 / 3) and m["aperte"] == 1
    eF[12], pF[12] = 0, 0.05
    c = pp.catena(P, (e1, h1, None, None), None, (eF, None, pF, None))      # una fase sola
    assert list(c["stato"][:4]) == ["passata", "rotta", "passata", "aperta"]
    assert c["giorni_al_fin"][0] == 12 and c["giorni_al_fin"][2] == 6 and c["fin_preso"][0] == pytest.approx(0.05)


def test_margine_somma_le_posizioni_aperte_insieme():
    op = {"idea": np.array([0, 1, 0]), "t_in": np.array([1, 5, 20]) + LUNEDI, "t_out": np.array([10, 15, 30]) + LUNEDI,
          "E": np.array([100.0, 2000.0, 100.0]), "sl": np.array([1.0, 10.0, 2.0]), "w": np.array([1.0, 0.5, 1.0])}
    val, leve = pp.margine(op, ["EURUSD", "XAUUSD"], da="2023-12-31", rischi=(0.001,))
    v = val.set_index("mercati")
    assert v.loc["tutti", "massimo"] == pytest.approx((100 + 100) * pp.RIF_FIN)
    assert v.loc["valute", "massimo"] == pytest.approx(100 * pp.RIF_FIN)
    assert v.loc["oro", "massimo"] == pytest.approx(100 * pp.RIF_FIN)
    l30 = leve.set_index("leve").loc["1:30 per tutto"]
    assert l30["max_0.001"] == pytest.approx(200 / 30 * 0.001)
