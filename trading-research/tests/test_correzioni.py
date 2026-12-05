"""Controlli dello studio sulle correzioni (research/correzioni.py) su percorsi scritti a mano o casuali."""
import numpy as np

from research.correzioni import (BRACKET, TRAIL, every_hour, exit_any, exit_trail, hold_equity, one_at_a_time,
                                 open_count, results)
from research.ingressi import one_trade


def _trail(path, d, S=1.0, gap=None):
    px = np.asarray(path, dtype=np.float64)
    g = np.zeros(px.size, np.bool_) if gap is None else np.asarray(gap, np.bool_)
    return exit_trail(px, g, 0, float(d), S)


def test_trailing_stop_on_hand_paths():
    # buy a 100: il prezzo migliore sale a 101,2, lo stop a 100,2; chiude lì quando il prezzo scende a 100,1
    j, p = _trail([100, 100.5, 101.2, 100.6, 100.1], 1)
    assert j == 4 and abs(p - 100.2) < 1e-9
    # sell a 100: migliore 98,8, stop a 99,8
    j, p = _trail([100, 99.5, 98.8, 99.4, 99.9], -1)
    assert j == 4 and abs(p - 99.8) < 1e-9
    # all'inizio lo stop è a 1 dal prezzo di entrata
    j, p = _trail([100, 99.5, 98.9], 1)
    assert j == 2 and abs(p - 99.0) < 1e-9
    # nel gap chiude al prezzo del tick
    j, p = _trail([100, 99.5, 98.7], 1, gap=[False, False, True])
    assert j == 2 and abs(p - 98.7) < 1e-9
    # mai toccato: resta aperta
    j, p = _trail([100, 100.5, 101.0, 100.4], 1)
    assert j == -1 and p == 100.4


def _walk(n=6000, seed=4):
    rng = np.random.default_rng(seed)
    steps = rng.normal(0, 0.35, n)
    jumps = rng.random(n) < 0.003
    steps[jumps] += rng.normal(0, 4, jumps.sum())
    px = np.round(2000 + np.cumsum(steps), 2)
    gap = np.zeros(n, np.bool_)
    gap[rng.choice(n, 15, replace=False)] = True
    H = np.arange(0, n, 40).astype(np.int64)
    dirs = rng.choice(np.array([-1, 0, 1]), H.size).astype(np.int64)
    return px, gap, H, dirs


def test_bracket_is_the_old_trade_with_a_stop():
    px, gap, H, dirs = _walk()
    for k in range(0, H.size, 7):
        for d in (1.0, -1.0):
            j, p = exit_any(px, gap, H[k], d, BRACKET, 3.0, 9.0)
            j0, p0, _ = one_trade(px, gap, H[k], d, 9.0, 3.0, 0.0)
            assert j == j0 and p == p0


def test_one_at_a_time_never_overlaps():
    px, gap, H, dirs = _walk()
    for kind in (TRAIL, BRACKET):
        xa, pa = every_hour(px, gap, H, dirs, kind, 3.0, 9.0)
        xs, ps = one_at_a_time(px, gap, H, dirs, kind, 3.0, 9.0)
        ta, ts = xa != -2, xs != -2
        assert (ta.any(axis=1) == (dirs != 0)).all()          # ogni ora con un trend apre
        assert not (ts & ~ta).any()                          # le operazioni sono un sottoinsieme...
        assert (xs[ts] == xa[ts]).all() and (ps[ts] == pa[ts]).all()   # ...con le stesse uscite
        k, s = np.nonzero(ts)
        o = np.argsort(k)
        k, s = k[o], s[o]
        ex = xs[k, s]
        assert (H[k[1:]] > ex[:-1]).all() and (ex[:-1] >= 0).all()      # la successiva apre dopo la chiusura
        net, taken = results(px, H, xs, ps)
        assert open_count(H, xs, taken) == 1 and (net[~taken] == 0).all()


def test_hold_equity_by_hand():
    px = np.array([100.0, 101, 103, 102, 104])
    pos = np.array([0.0, 1, 1, -1, -1])                  # compra a 101, a 102 gira e vende
    eq = hold_equity(px, pos, np.arange(5, dtype=np.int64))
    assert np.allclose(eq, [0.0, -0.2, 1.8, 0.6, -1.4])
