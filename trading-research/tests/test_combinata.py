"""Test del conto con piccole e trend insieme (research/combinata.py) su prezzi costruiti a mano."""
import numpy as np
import pytest

from research.combinata import combo_sim
from research.fasce import band_sim

T, C = 0.12, 0.02                         # target e costo per oncia (prezzi piccoli, conti facili)
FIN, MIN, SALTATO, PICCOLE, TREND, SWAP, APERTE, SALTATE, MAX_PICCOLE, MAX_TREND, PRELEVATO = range(11)


def _run(prezzi, sig=1.0, newday=(0,), H=(0,), dirs=(0.0,), inband=(), roll=(), k=1, grow=False, bal0=1000.0,
         step=1000.0, swap=0.0, mese=(), frac=0.0, tutto=False):
    px = np.array(prezzi, dtype=float)
    n = px.size
    nd = np.zeros(n, dtype=np.bool_)
    nd[list(newday)] = True
    s = np.full(n, sig, dtype=float) if np.isscalar(sig) else np.array(sig, dtype=float)
    rl = np.zeros(n, dtype=np.int64)
    rl[list(roll)] = 1
    band = np.zeros(n, dtype=np.bool_)
    band[list(inband)] = True
    ms = np.zeros(n, dtype=np.bool_)
    ms[list(mese)] = True
    out = combo_sim(px, np.zeros(n, dtype=np.bool_), nd, s, rl, band, np.array(H, dtype=np.int64),
                    np.array(dirs, dtype=float), T, C, float(k), grow, bal0, step, 100.0, 0.5, swap, ms, frac)
    return out if tutto else out[:2]


def test_trend_position_is_k_times_the_lot():
    eqh, st = _run([100.0, 101.0, 102.0, 103.0], k=2)
    assert st[TREND] == pytest.approx(2 * 3.0 - 2 * C)
    assert st[FIN] == pytest.approx(1000.0 + st[TREND])
    assert (st[PICCOLE], st[MAX_TREND], st[SALTATO]) == (0.0, 2.0, -1.0)


def test_trend_flips_at_the_start_of_a_day():
    # long da 100, a inizio giornata il segnale gira: chiude a 102 (+2) e vende; il prezzo scende a 99 (+3)
    eqh, st = _run([100.0, 101.0, 102.0, 101.0, 99.0], sig=[1, 1, -1, -1, -1], newday=[0, 2])
    assert st[TREND] == pytest.approx(2.0 + 3.0 - 2 * C)
    # segnale a zero: nessuna posizione
    eqh, st = _run([100.0, 101.0, 102.0, 105.0], sig=[1, 1, 0, 0], newday=[0, 2])
    assert st[TREND] == pytest.approx(2.0 - C)


def test_growing_lots_add_to_the_trend_when_the_account_grows():
    # 0,01 ogni 1.000 $: a inizio del secondo giorno il conto supera 2.000 $ e il trend passa a 2 once
    eqh, st = _run([100.0, 1200.0, 1210.0, 1300.0], newday=[0, 2], grow=True)
    assert st[MAX_TREND] == 2.0
    assert st[TREND] == pytest.approx((1300.0 - 100.0) + (1300.0 - 1210.0) - 2 * C)
    eqh, st = _run([100.0, 1200.0, 1210.0, 1300.0], newday=[0, 2], grow=False)
    assert st[MAX_TREND] == 1.0
    # e lo riducono quando il conto scende
    eqh, st = _run([1000.0, 1000.0, 1050.0, 600.0, 610.0, 700.0], newday=[0, 2, 4], grow=True, bal0=2000.0)
    assert st[MAX_TREND] == 2.0
    # 2 once da 1000: a inizio del terzo giorno (610) il conto è 1.219,96 $ -> 1 oncia; poi da 610 a 700: +90
    assert st[TREND] == pytest.approx(2 * (610.0 - 1000.0) + (700.0 - 610.0) - 2 * C)


def test_small_trade_at_target_and_pause_close():
    eqh, st = _run([100.0, 100.05, 100.2, 100.1], H=[0], dirs=[1.0], k=0)
    assert st[PICCOLE] == pytest.approx(T - C) and st[APERTE] == 1
    # la pausa chiude le piccole, non il trend
    eqh, st = _run([100.0, 99.0, 98.0, 97.0], H=[0], dirs=[1.0], inband=[2, 3], k=1)
    assert st[PICCOLE] == pytest.approx(-2.0 - C)
    assert st[TREND] == pytest.approx(-3.0 - C)


def test_stop_out_ends_the_account_at_zero():
    # buy da 1 oncia a 1000 con 100 $: a 900 il conto è sotto il 50% del margine (9 $) e il broker chiude tutto
    eqh, st = _run([1000.0, 950.0, 900.0, 890.0], H=[0, 3], dirs=[1.0, 1.0], k=0, bal0=100.0)
    assert st[SALTATO] == 2.0
    assert st[FIN] == 0.0                                          # -0,02 $: il saldo negativo non resta
    assert st[APERTE] == 1 and eqh[1] == 0.0                       # dopo il salto non si apre più niente


def test_no_new_trade_without_margin():
    eqh, st = _run([1000.0, 1000.0], H=[0], dirs=[1.0], k=0, bal0=5.0)
    assert (st[APERTE], st[SALTATE], st[FIN]) == (0.0, 1.0, 5.0)  # servirebbero 10 $ di margine
    eqh, st = _run([1000.0, 1001.0], k=3, bal0=25.0)               # trend x3: margine 30 $, ne entrano 2 once
    assert st[MAX_TREND] == 2.0


def test_swaps_are_counted_apart():
    eqh, st = _run([100.0, 100.0, 100.0], H=[0], dirs=[-1.0], roll=[1, 2], k=2, swap=0.3)
    assert st[SWAP] == pytest.approx(2 * 0.3 * (1 + 2))
    assert st[FIN] == pytest.approx(1000.0 - C - 2 * C)            # non toccano il conto


def test_small_trades_alone_match_the_band_engine():
    rng = np.random.default_rng(8)
    px = 100.0 + np.cumsum(rng.normal(0, 0.05, 20_000))
    gap = np.zeros(px.size, dtype=np.bool_)
    gap[::777] = True
    H = np.arange(0, px.size, 60, dtype=np.int64)
    dirs = np.where(rng.random(H.size) < 0.5, 1.0, -1.0)
    band = (np.arange(px.size) % 1440) >= 1300
    sess = (np.arange(px.size) // 1440).astype(np.int64)
    nd = np.r_[True, np.diff(sess) != 0]
    zero = np.zeros(px.size)
    nomese = np.zeros(px.size, dtype=np.bool_)
    eqh, st, prh = combo_sim(px, gap, nd, zero, np.zeros(px.size, dtype=np.int64), band, H, dirs, T, C, 0.0, False,
                             1e6, 1e6, 100.0, 0.5, 0.0, nomese, 0.0)
    eq = band_sim(px, gap, sess, band, H, dirs, T, C)[3]
    assert np.allclose(eqh - 1e6, eq)
    assert not prh.any() and st[PRELEVATO] == 0.0
    # e con il trend il conto finale è la somma delle due parti
    sig = np.sign(np.sin(np.arange(px.size) / 3000.0))
    eqh, st, _ = combo_sim(px, gap, nd, sig, np.zeros(px.size, dtype=np.int64), band, H, dirs, T, C, 5.0, True,
                           1e6, 1e5, 100.0, 0.5, 0.0, nomese, 0.0)
    assert st[FIN] == pytest.approx(1e6 + st[PICCOLE] + st[TREND])
    assert st[MAX_TREND] >= 5.0 * 10


def test_withdrawing_all_the_gain_each_month():
    # trend da 1 oncia: a inizio mese (tick 2) il conto è 1.000 + 50 - C: si preleva tutto quello che supera 1.000 $
    eqh, st, prh = _run([100.0, 120.0, 150.0, 160.0, 130.0, 170.0], mese=[2, 4], frac=1.0, H=range(6),
                        dirs=[0.0] * 6, tutto=True)
    assert st[PRELEVATO] == pytest.approx(50.0 - C)
    assert prh.tolist() == pytest.approx([0, 0, 50.0 - C, 50.0 - C, 50.0 - C, 50.0 - C])
    assert eqh[2] == pytest.approx(1000.0)                             # il conto torna a 1.000 $
    # al tick 4 il conto è sotto 1.000 $ (prezzo 130): niente prelievo; il totale è quello senza prelievi
    assert st[FIN] + st[PRELEVATO] == pytest.approx(1000.0 + 70.0 - C)
    # con 10 $ di saldo il guadagno del trend si preleva solo incassandolo: chiude e riapre la posizione, costa C
    eqh, st = _run([100.0, 150.0, 150.0], mese=[2], frac=1.0, H=[0, 1, 2], dirs=[0.0] * 3, bal0=10.0)
    assert st[PRELEVATO] == pytest.approx(50.0 - C)
    assert st[TREND] == pytest.approx(50.0 - 2 * C) and st[FIN] == pytest.approx(10.0 - C)


def test_withdrawing_half_of_the_new_gain():
    # +200 nel primo mese: si prelevano 100 e il livello sale a 1.100; poi il conto scende a 1.050 (niente prelievo)
    # e risale a 1.300: si preleva metà dei 200 sopra il livello
    eqh, st = _run([100.0, 300.0, 250.0, 500.0], mese=[1, 2, 3], frac=0.5, H=[0, 1, 2, 3], dirs=[0.0] * 4,
                   bal0=1000.0 + C)
    assert st[PRELEVATO] == pytest.approx(100.0 - C / 2 + 100.0)
    assert st[FIN] + st[PRELEVATO] == pytest.approx(1000.0 + 400.0)


def test_withdrawals_are_limited_by_free_margin():
    # 2 once da 1.000 con 21 $; a 1.100 il guadagno del trend si incassa, ma resta il margine di 22 $
    eqh, st = _run([1000.0, 1100.0, 1100.0], k=2, mese=[1], frac=1.0, H=[0, 1, 2], dirs=[0.0] * 3, bal0=21.0)
    margine = 2 * 1100.0 / 100.0
    assert st[PRELEVATO] == pytest.approx(21.0 + 200.0 - 2 * C - 2 * C - margine)
    assert st[FIN] == pytest.approx(margine) and st[SALTATO] == -1.0


def test_withdrawn_money_stays_when_the_account_is_blown():
    # 200 $ prelevati a inizio mese, poi il prezzo scende di 20: con 4,98 $ nel conto il broker chiude tutto
    eqh, st, prh = _run([100.0, 300.0, 280.0], mese=[1], frac=1.0, H=[0, 1, 2], dirs=[0.0] * 3, bal0=5.0,
                        tutto=True)
    assert st[PRELEVATO] == pytest.approx(200.0 - C)
    assert (st[SALTATO], st[FIN], eqh[2]) == (2.0, 0.0, 0.0)
    assert prh[2] == pytest.approx(200.0 - C)
