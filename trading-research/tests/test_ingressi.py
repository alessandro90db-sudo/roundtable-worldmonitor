"""Controlli dello studio sugli ingressi (research/ingressi.py) su percorsi scritti a mano o casuali."""
import numpy as np
import pandas as pd

from research.ingressi import (CASUALE, _sign, _sma, auc, calendar, features, fit_logit, hours, one_trade, pnl,
                               predict, rules, universe)
from research.recovery import RET, engine

COST = 0.2


def _trade(path, d, T=1.2, A=5.0, R=0.5, gap=None):
    px = np.asarray(path, dtype=np.float64)
    g = np.zeros(px.size, np.bool_) if gap is None else np.asarray(gap, np.bool_)
    return one_trade(px, g, 0, float(d), T, A, R)


def test_one_trade_target_and_bounce_exit():
    # buy a 100: target a 101,2 eseguito al suo prezzo
    j, p, _ = _trade([100, 100.5, 101.5], 1)
    assert j == 2 and abs(p - 101.2) < 1e-9
    # va contro di 5 (attivata a 94), minimo 93: chiude quando torna a 93 + 0,5 * 7 = 96,5
    j, p, mae = _trade([100, 97, 94, 93, 96.6], 1)
    assert j == 4 and abs(p - 96.5) < 1e-9 and abs(mae - 7) < 1e-9
    # nel gap si esce al prezzo del tick
    j, p, _ = _trade([100, 97, 94, 93, 96.6], 1, gap=[False, False, False, False, True])
    assert j == 4 and abs(p - 96.6) < 1e-9
    # sell a 100, massimo 106: chiude a 103
    j, p, _ = _trade([100, 103, 106, 104, 102.9], -1)
    assert j == 4 and abs(p - 103.0) < 1e-9
    # R = 0 e' uno stop alla soglia; senza target ne' soglia resta aperta
    j, p, _ = _trade([100, 96, 94.5], 1, R=0.0)
    assert j == 2 and abs(p - 95.0) < 1e-9
    j, p, _ = _trade([100, 99, 98], 1)
    assert j == -1 and p == 98


def test_universe_matches_recovery_engine():
    """Con un conto infinito le operazioni sono indipendenti: la somma dell'universo e' il risultato del motore."""
    rng = np.random.default_rng(3)
    n = 6000
    steps = rng.normal(0, 0.35, n)
    jumps = rng.random(n) < 0.003                      # qualche salto, per avere anche uscite nei gap
    steps[jumps] += rng.normal(0, 4, jumps.sum())
    px = np.round(2000 + np.cumsum(steps), 2)
    gap = np.zeros(n, np.bool_)
    gap[rng.choice(n, 15, replace=False)] = True
    hs = np.zeros(n, np.bool_)
    hs[::40] = True
    H = np.flatnonzero(hs).astype(np.int64)
    T, A, R = 1.2, 5.0, 0.5
    _, xp, _ = universe(px, gap, H, T, A, R)
    P = px[H]
    for mode, tot in ((1, (xp[:, 0] - P).sum()), (2, (P - xp[:, 1]).sum())):
        out = engine(px, gap, hs, np.zeros(n, np.int64), np.zeros(n, np.int64), 1, RET,
                     np.asarray([T, mode, A, R, 0.0]), False, 0.0, COST, 100.0, 0.5, 0.0, 0.0, 1, 100_000)
        S = out[4]
        assert abs((S[4] + S[14]) - (tot - COST * H.size)) < 1e-6


def _fake_gold(n_hours=1200, per_hour=8, seed=5):
    rng = np.random.default_rng(seed)
    t0 = pd.Timestamp("2021-03-01 00:00", tz="UTC").value // 10**6
    t = t0 + np.arange(n_hours * per_hour, dtype=np.int64) * (3_600_000 // per_hour)
    px = 1800 + np.cumsum(rng.normal(0, 0.5, t.size))
    hstart = (t % 3_600_000) == 0
    return {"t": t, "px": px, "hstart": hstart}


def test_rules_use_only_past_prices():
    g = _fake_gold()
    H = hours(g)
    k = 900
    d0 = rules(features(g, H), calendar(g, H))
    g2 = dict(g, px=g["px"].copy())
    g2["px"][H[k] + 1:] += np.linspace(0, 80, g2["px"].size - H[k] - 1)   # cambia solo il futuro
    d1 = rules(features(g2, H), calendar(g2, H))
    assert d0.keys() == d1.keys()
    for name in d0:
        assert (d0[name][:k + 1] == d1[name][:k + 1]).all(), name
    # e il futuro cambiato si vede davvero (la prova non e' vuota)
    assert any((d0[name][k + 1:] != d1[name][k + 1:]).any() for name in d0)


def test_sma_and_sign():
    x = np.array([1.0, 2.0, 3.0, 4.0])
    assert np.isnan(_sma(x, 3)[1]) and _sma(x, 3)[2] == 2.0 and _sma(x, 3)[3] == 3.0
    assert (_sign(np.array([np.nan, -2.0, 0.0, 5.0])) == [0, -1, 0, 1]).all()


def test_auc_and_logit():
    rng = np.random.default_rng(0)
    y = (rng.random(20_000) < 0.3).astype(float)
    assert auc(y, y) == 1.0 and auc(-y, y) == 0.0
    assert abs(auc(rng.random(y.size), y) - 0.5) < 0.02
    X = rng.normal(size=(20_000, 2))
    p = 1 / (1 + np.exp(-(1.5 * X[:, 0] - 0.5)))
    yy = (rng.random(p.size) < p).astype(float)
    w = fit_logit(X, yy)
    assert abs(w[0] + 0.5) < 0.1 and abs(w[1] - 1.5) < 0.1 and abs(w[2]) < 0.1
    assert auc(predict(w, X), yy) > 0.7


def test_pnl_random_side_is_average_of_buy_and_sell():
    net = np.array([[1.0, -2.0], [3.0, 4.0], [-1.0, 5.0], [7.0, 7.0]])
    r, w = pnl(net, np.array([CASUALE, 1, -1, 0]))
    assert np.allclose(r[:3], [-0.5, 3.0, 5.0]) and np.isnan(r[3])
    assert np.allclose(w[:3], [0.5, 1.0, 1.0]) and np.isnan(w[3])
