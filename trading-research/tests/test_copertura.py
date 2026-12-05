"""Test della simulazione della copertura doppia (research/copertura.py) su prezzi costruiti a mano."""
import numpy as np
import pytest

from research.blocco import block_sim
from research.copertura import hedge_sim

T, DP, C = 0.12, 1.0, 0.02          # target, soglia e costo (prezzi piccoli, conti facili)


def _run(prezzi, mode, dirs=(1.0,), gaps=(), H=None):
    px = np.array(prezzi, dtype=float)
    gap = np.zeros(px.size, dtype=np.bool_)
    gap[list(gaps)] = True
    H = np.array(H if H is not None else [0], dtype=np.int64)
    return hedge_sim(px, gap, H, np.array(dirs, dtype=float), T, DP, mode, C)


def test_target_and_no_hedge_like_the_base_method():
    xi, res, why, nh, *_ = _run([100.0, 100.05, 100.2], mode=2)
    assert (xi[0], why[0], nh[0]) == (2, 0, 0)
    assert res[0] == pytest.approx(T - C)                         # chiuso al target, non al prezzo del tick


def test_stop_closes_at_the_threshold():
    xi, res, why, nh, *_ = _run([100.0, 99.5, 98.7, 99.4], mode=1)
    assert (xi[0], why[0]) == (2, 1)
    assert res[0] == pytest.approx(-DP - C)


def test_double_hedge_needs_the_same_distance_again_to_break_even():
    # buy a 100, copertura (sell doppio) a 99: la coppia torna in pareggio solo a 98 meno i costi (97,94)
    xi, res, why, nh, *_ = _run([100.0, 99.5, 98.9, 98.5, 97.96, 97.9], mode=2)
    assert nh[0] == 1 and why[0] == 2 and xi[0] == 5
    assert res[0] == pytest.approx(0.0, abs=1e-12)


def test_double_hedge_doubles_the_loss_if_the_price_comes_back():
    # stessa copertura, ma il prezzo torna a 100,5: buy +0,5, sell doppio -3: insieme -2,5 meno i costi
    xi, res, why, nh, *_ = _run([100.0, 99.5, 98.9, 99.6, 100.5], mode=2)
    assert (xi[0], why[0], nh[0]) == (-1, 3, 1)
    assert res[0] == pytest.approx(-(100.5 - 100.0) - 2 * DP - 3 * C)
    xi0, res0, *_ = _run([100.0, 99.5, 98.9, 99.6, 100.5], mode=0)   # senza copertura il buy sarebbe al target
    assert res0[0] == pytest.approx(T - C)


def test_hedge_stop_then_target_and_reopening():
    # copertura a 99, stop della copertura a 99,5 (sell doppio: -1 meno i costi), poi target a 100,12
    xi, res, why, nh, *_ = _run([100.0, 99.0, 99.2, 99.6, 100.0, 100.2], mode=3)
    assert (why[0], nh[0]) == (0, 1)
    assert res[0] == pytest.approx(-2 * 0.5 - 2 * C + T - C)
    # due coperture: 99 -> stop a 99,5 -> di nuovo 99 -> pareggio a 97,94
    xi, res, why, nh, *_ = _run([100.0, 99.0, 99.6, 98.9, 98.0, 97.9], mode=3)
    assert (why[0], nh[0]) == (2, 2)
    assert res[0] == pytest.approx(-2 * 0.5 - 2 * C)              # solo la prima copertura chiusa in perdita


def test_gap_fills_at_the_first_price():
    # il prezzo salta da 99,5 a 98,4: la copertura si apre a 98,4, il pareggio scende a 96,74
    xi, res, why, nh, *_ = _run([100.0, 99.5, 98.4, 97.0, 96.7], mode=2, gaps=[2])
    assert why[0] == 2 and nh[0] == 1
    assert res[0] == pytest.approx(0.0, abs=1e-12)
    xi, res, *_ = _run([100.0, 99.5, 98.4, 98.8], mode=1, gaps=[2])
    assert res[0] == pytest.approx(98.4 - 100.0 - C)


def test_sell_side_is_symmetric():
    xi, res, why, nh, *_ = _run([100.0, 100.5, 101.1, 101.5, 102.04, 102.1], mode=2, dirs=(-1.0,))
    assert (why[0], nh[0]) == (2, 1)
    assert res[0] == pytest.approx(0.0, abs=1e-12)


@pytest.mark.parametrize("mode", [0, 1, 2, 3])
def test_accounting_on_a_random_walk(mode):
    rng = np.random.default_rng(5)
    px = 100.0 + np.cumsum(rng.normal(0, 0.05, 40_000))
    gap = np.zeros(px.size, dtype=np.bool_)
    gap[::997] = True
    H = np.arange(0, px.size, 60, dtype=np.int64)
    H[-1] = px.size - 1
    dirs = np.where(rng.random(H.size) < 0.5, 1.0, -1.0)
    dirs[-1] = 0.0                                                # all'ultimo tick si misura solo il conto
    xi, res, why, nh, eq, max_pos, max_units = hedge_sim(px, gap, H, dirs, T, DP, mode, C)
    assert eq[-1] == pytest.approx(res.sum(), abs=1e-9)           # conto finale = somma dei risultati
    assert (xi[:-1] != -2).all() and xi[-1] == -2
    if mode < 2:
        assert nh.sum() == 0
    else:
        assert nh.sum() > 0 and max_units >= max_pos > 0
    if mode == 0:                                                 # identico al metodo di base dello studio del blocco
        sess = np.zeros(px.size, dtype=np.int64)
        bxi, bxp, bwhy, beq, *_ = block_sim(px, gap, sess, H, dirs, T, 0.0, 0, C)
        taken = bxi != -2
        assert np.allclose(res[taken], dirs[taken] * (bxp[taken] - px[H[taken]]) - C)
        assert np.allclose(eq, beq)
