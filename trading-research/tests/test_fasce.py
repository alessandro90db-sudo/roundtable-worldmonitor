"""Test della pausa oraria sul target piccolo (research/fasce.py) su prezzi costruiti a mano."""
import numpy as np
import pandas as pd
import pytest

from research.blocco import block_sim
from research.fasce import band_sim, fascia_peggiore, in_fascia, nome_fascia, ore_italiane, target_entro

T, C = 0.12, 0.02                         # target e costo (prezzi piccoli, conti facili)


def _run(prezzi, inband=(), dirs=(1.0,), H=(0,), gaps=()):
    px = np.array(prezzi, dtype=float)
    gap = np.zeros(px.size, dtype=np.bool_)
    gap[list(gaps)] = True
    band = np.zeros(px.size, dtype=np.bool_)
    band[list(inband)] = True
    sess = np.zeros(px.size, dtype=np.int64)
    return band_sim(px, gap, sess, band, np.array(H, dtype=np.int64), np.array(dirs, dtype=float), T, C)


def test_the_pause_closes_everything_at_the_price_of_the_moment():
    xi, xp, why, eq, fine, max_open = _run([100.0, 99.5, 99.0, 98.7], inband=[2, 3])
    assert (xi[0], why[0]) == (2, 1)
    assert xp[0] == 99.0
    assert fine[0] == pytest.approx(99.0 - 100.0 - C)


def test_no_new_trades_inside_the_pause():
    xi, xp, why, *_ = _run([100.0, 100.05, 100.0, 100.3], inband=[2], dirs=(1.0, 1.0), H=(0, 2))
    assert xi[1] == -2                                            # l'ora 2 è nella pausa: nessuna operazione
    assert why[0] == 1 and xp[0] == 100.0                         # e la prima si chiude entrando nella pausa


def test_target_first_then_the_pause_has_nothing_to_close():
    xi, xp, why, *_ = _run([100.0, 100.2, 99.0], inband=[1, 2])
    assert (xi[0], why[0]) == (1, 0)
    assert xp[0] == pytest.approx(100.0 + T)                      # chiuso al target, non al prezzo del tick


def test_sell_and_gap_inside_the_pause():
    xi, xp, why, eq, fine, _ = _run([100.0, 100.5, 101.4, 101.0], inband=[2], dirs=(-1.0,), gaps=[2])
    assert (xi[0], why[0]) == (2, 1)
    assert fine[0] == pytest.approx(100.0 - 101.4 - C)            # il sell chiude al primo prezzo dopo il salto


def test_without_pause_it_is_the_base_method():
    rng = np.random.default_rng(3)
    px = 100.0 + np.cumsum(rng.normal(0, 0.05, 30_000))
    gap = np.zeros(px.size, dtype=np.bool_)
    gap[::991] = True
    sess = (np.arange(px.size) // 1440).astype(np.int64)
    H = np.arange(0, px.size, 60, dtype=np.int64)
    dirs = np.where(rng.random(H.size) < 0.5, 1.0, -1.0)
    none = np.zeros(px.size, dtype=np.bool_)
    a = band_sim(px, gap, sess, none, H, dirs, T, C)
    b = block_sim(px, gap, sess, H, dirs, T, 0.0, 0, C)
    assert np.array_equal(a[0], b[0]) and np.allclose(a[1], b[1])
    assert np.allclose(a[3], b[3]) and np.allclose(a[4], b[4], equal_nan=True)
    # con la pausa: il conto finale è la somma dei risultati e nessuna operazione resta aperta oltre la pausa
    band = (np.arange(px.size) % 1440) >= 1200
    xi, xp, why, eq, fine, max_open = band_sim(px, gap, sess, band, H, dirs, T, C)
    taken = xi != -2
    res = np.where(taken, dirs * (xp - px[H]) - C, 0.0)
    assert fine[sess[-1]] == pytest.approx(res.sum())
    assert not taken[band[H]].any()
    chiuse = why == 1
    assert chiuse.any() and band[xi[chiuse]].all()
    assert max_open <= 1200 // 60


def test_band_hours_wrap_around_midnight():
    ora = np.arange(24)
    assert list(ora[in_fascia(ora, 22, 4)]) == [0, 1, 22, 23]
    assert not in_fascia(ora, 5, 0).any()
    assert nome_fascia(22, 4) == "pausa dalle 22 alle 2"
    assert nome_fascia(23, 1) == "pausa dalle 23 alle 24"
    assert nome_fascia(9, 8) == "pausa dalle 9 alle 17"


def test_italian_hours_follow_summer_time():
    t = pd.to_datetime(["2023-01-15 12:00", "2023-07-01 12:00", "2023-07-01 22:30"], utc=True)
    assert list(ore_italiane(t.as_unit("ms").asi8)) == [13, 14, 0]


def test_target_within_a_market_day():
    px = np.array([100.0, 100.05, 100.0, 99.9, 99.85, 100.2])
    H = np.array([0, 2, 4, 5], dtype=np.int64)
    ok = target_entro(px, H, T, 1)                                # entro l'ora dopo
    assert ok[0].tolist() == [False, False]
    assert ok[1].tolist() == [False, True]                        # sell a 100: 99,88 al tick 4
    assert target_entro(px, H, T, 2)[0].tolist() == [False, True]
    assert target_entro(px, H, T, 3)[0].tolist() == [True, True]  # buy a 100: 100,12 arriva solo al tick 5


def test_worst_band_of_stuck_trades():
    q = np.full(24, 0.05)
    q[[14, 15, 16]] = (0.07, 0.08, 0.09)
    q[23] = 0.5                                                   # ora senza abbastanza dati: ignorata
    inc = pd.DataFrame({"casuale": q, "trend": q, "n": [600] * 23 + [30]})
    assert fascia_peggiore(inc) == (14, 3)
