"""Controlli del simulatore tick per tick di research/small_tp.py."""
import numpy as np

from research.small_tp import equity_curve, prop_outcome, run_scheduled, run_sequential


def _walk(n: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    steps = np.random.default_rng(seed).choice(np.array([-1, 1]), size=n)
    price = 1000.0 + np.cumsum(steps) * 0.01         # passi di 1 centesimo, senza spread
    t = np.arange(n, dtype=np.int64) * 100           # un tick ogni 100 ms
    return t, price


def test_random_walk_wins_like_a_coin_and_earns_zero():
    t, p = _walk(2_000_000, 1)
    o = np.ones(t.size, dtype=bool)
    t0s = t[::1000][:-50]
    dirs = np.where(np.random.default_rng(2).random(t0s.size) < 0.5, 1.0, -1.0)
    T, S = 0.05, 0.15
    _, _, _, st, gr = run_scheduled(t0s, dirs, T, S, t, p, o, t.size - 1, t, p, o, t.size - 1)
    closed = st > 0
    assert closed.mean() > 0.99
    assert abs((st[closed] == 1).mean() - S / (S + T)) < 0.035      # 75%, come una moneta
    assert abs(gr[closed].mean()) < 0.008                            # lordo medio zero


def test_buy_and_sell_fill_on_the_right_side():
    # bid sale da 100 a 101, ask sempre 0,10 sopra il bid
    t = np.arange(0, 1000, 10, dtype=np.int64)
    bid = np.linspace(100.0, 101.0, t.size)
    ask = bid + 0.10
    o = np.ones(t.size, dtype=bool)
    args = (t, bid, o, t.size - 1, t, ask, o, t.size - 1)
    et, ep, xt, st, gr = run_scheduled(np.array([0, 0], dtype=np.int64), np.array([1.0, -1.0]), 0.2, 0.3, *args)
    assert ep[0] == ask[0] and st[0] == 1 and gr[0] == 0.2           # buy all'ask, target sul bid
    assert ep[1] == bid[0] and st[1] == 2 and gr[1] < -0.3          # sell al bid, stop sull'ask con slittamento


def test_closed_market_is_skipped_and_gap_fills_at_reopen():
    t = np.array([0, 10, 20, 30], dtype=np.int64)
    bid = np.array([100.0, 99.0, 95.0, 95.0])
    o = np.array([True, False, True, True])                         # il tick a 99 cade a mercato chiuso
    args = (t, bid, o, 3, t, bid, o, 3)
    _, _, xt, st, gr = run_scheduled(np.array([0], dtype=np.int64), np.array([1.0]), 1.0, 0.5, *args)
    assert st[0] == 2 and xt[0] == 20 and gr[0] == -5.0              # stop eseguito al gap, non a 99,5


def test_sequential_reopens_after_each_close():
    t, p = _walk(200_000, 3)
    o = np.ones(t.size, dtype=bool)
    u = np.random.default_rng(4).random(1001)
    et, ep, xt, st, gr, dirs = run_sequential(0, u, 0.05, 0.05, t, p, o, t.size - 1, t, p, o, t.size - 1, 100_000)
    assert et.size > 100
    assert np.all(et[1:] > xt[:-1])                                  # mai due operazioni insieme


def test_prop_daily_limit_counts_open_loss():
    grid = np.arange(0, 10 * 60_000, 60_000, dtype=np.int64)
    mark = np.linspace(100.0, 40.0, grid.size)
    trade = dict(et=np.array([0], dtype=np.int64), ep=np.array([100.0]), xt=np.array([grid[-1]], dtype=np.int64),
                 st=np.array([0], dtype=np.int64), gr=np.array([0.0]), dirs=np.array([1.0]))
    bal, eq = equity_curve(grid, mark, mark, trade["et"], trade["ep"], trade["xt"], trade["st"], trade["gr"],
                           trade["dirs"], 0.0, 100.0, 0)
    day = np.zeros(grid.size, dtype=np.int64)
    res, g = prop_outcome(bal, eq, day, 0, 5_000.0, 10_000.0, 10_000.0)
    assert res == 1 and eq[g] <= -5_000 and eq[g - 1] > -5_000      # bocciata dal limite giornaliero
