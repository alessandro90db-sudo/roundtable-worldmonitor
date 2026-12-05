"""Controlli dello studio sull'allarme del trend (research/allerta.py) su percorsi scritti a mano o casuali."""
import numpy as np
import pandas as pd

from research.allerta import equity, max_drop, sessions, trade_alert, trend_signal, universe_alert
from research.ingressi import universe


def _alert(path, d, st, X, T=1.2, A=5.0, R=0.5, gap=None):
    px = np.asarray(path, dtype=np.float64)
    s = np.broadcast_to(np.asarray(st, dtype=np.float64), px.shape).copy()
    g = np.zeros(px.size, np.bool_) if gap is None else np.asarray(gap, np.bool_)
    return trade_alert(px, g, s, 0, float(d), T, A, R, X)


def test_no_alarm_is_the_old_trade():
    rng = np.random.default_rng(3)
    n = 8000
    steps = rng.normal(0, 0.35, n)
    jumps = rng.random(n) < 0.003
    steps[jumps] += rng.normal(0, 4, jumps.sum())
    px = np.round(2000 + np.cumsum(steps), 2)
    gap = np.zeros(n, np.bool_)
    gap[rng.choice(n, 20, replace=False)] = True
    st = np.repeat(rng.choice([-1.0, -0.5, 0.0, 0.5, 1.0], n // 400 + 1), 400)[:n]
    H = np.arange(0, n, 40).astype(np.int64)
    xi0, xp0, _ = universe(px, gap, H, 1.2, 5.0, 0.5)
    xi1, xp1 = universe_alert(px, gap, st, H, 1.2, 5.0, 0.5, -1.0)
    assert (xi0 == xi1).all() and np.abs(xp0 - xp1).max() == 0.0
    # con il trend sempre a favore l'allarme non scatta mai
    xi2, xp2 = universe_alert(px, gap, np.ones(n), H[:, None].ravel(), 1.2, 5.0, 0.5, 0.0)
    assert (xi2[:, 0] == xi0[:, 0]).all() and (xp2[:, 0] == xp0[:, 0]).all()


def test_alarm_on_hand_paths():
    # buy a 100 con il trend contro: la perdita supera 0,5 e chiude al livello 99,5
    j, p = _alert([100, 99.8, 99.4], 1, -1, 0.5)
    assert j == 2 and abs(p - 99.5) < 1e-9
    # nel gap chiude al prezzo del tick
    j, p = _alert([100, 99.8, 99.4], 1, -1, 0.5, gap=[False, False, True])
    assert j == 2 and abs(p - 99.4) < 1e-9
    # il trend gira contro quando la perdita e' gia' oltre la soglia: chiude al prezzo del momento
    j, p = _alert([100, 99.4, 99.3, 99.2], 1, [1, 1, 1, -1], 0.5)
    assert j == 3 and abs(p - 99.2) < 1e-9
    # trend a favore o neutro: nessun allarme, resta aperta
    assert _alert([100, 99.4, 99.3], 1, 1, 0.5)[0] == -1
    assert _alert([100, 99.4, 99.3], 1, 0, 0.5)[0] == -1
    # sell a 100 con il trend contro (positivo): chiude a 100,5
    j, p = _alert([100, 100.3, 100.7], -1, 1, 0.5)
    assert j == 2 and abs(p - 100.5) < 1e-9
    # il target viene prima dell'allarme
    j, p = _alert([100, 99.9, 101.5], 1, -1, 0.5)
    assert j == 2 and abs(p - 101.2) < 1e-9
    # allarme a 0: chiude appena va in perdita, al prezzo di entrata
    j, p = _alert([100, 100.4, 99.7], 1, -1, 0.0)
    assert j == 2 and abs(p - 100.0) < 1e-9
    # soglia dell'allarme oltre quella del rimbalzo: con il trend a favore vale il rimbalzo
    j, p = _alert([100, 96, 94, 93, 96.6], 1, 1, 6.0)
    assert j == 4 and abs(p - 96.5) < 1e-9


def _fake_ticks(n_days=430, seed=7):
    """Un prezzo ogni 15 minuti, solo negli orari del CFD (17-18 di New York chiuso, niente weekend)."""
    rng = np.random.default_rng(seed)
    ny = pd.date_range("2022-01-03 00:00", periods=n_days * 96, freq="15min", tz="America/New_York")
    keep = (ny.dayofweek < 5) & (ny.hour != 17)
    ny = ny[keep]
    t = (ny.as_unit("ms").asi8).astype(np.int64)
    px = 1800 + np.cumsum(rng.normal(0, 0.8, t.size))
    return t, px


def test_sessions_change_at_five_pm_new_york():
    ny = pd.DatetimeIndex(["2024-03-05 16:30", "2024-03-05 18:00", "2024-03-06 09:00", "2024-03-06 18:15"],
                          tz="America/New_York")
    t = (ny.as_unit("ms").asi8).astype(np.int64)
    code, days = sessions(t)
    assert list(code) == [0, 1, 1, 2]
    assert [d.strftime("%Y-%m-%d") for d in days] == ["2024-03-05", "2024-03-06", "2024-03-07"]


def test_trend_signal_uses_only_past_sessions():
    t, px = _fake_ticks()
    sess, _ = sessions(t)
    st = trend_signal(px, sess)
    assert np.isnan(st[sess < 251]).all() and not np.isnan(st[sess >= 251]).any()
    assert set(np.unique(st[~np.isnan(st)])) <= {-1.0, -0.5, 0.0, 0.5, 1.0}
    s = 280
    first = np.flatnonzero(sess == s)
    k = first[first.size // 2]                      # a meta' del giorno s
    px2 = px.copy()
    px2[k:] += np.linspace(0, 300, px.size - k)     # cambia solo da li' in avanti
    st2 = trend_signal(px2, sess)
    known = sess <= s                               # il segnale del giorno s usa le chiusure fino a s - 1
    assert np.array_equal(st[known], st2[known], equal_nan=True)
    assert (st[~known] != st2[~known]).any()        # e il futuro cambiato si vede davvero


def test_equity_marks_open_trades():
    px = np.array([100.0, 101, 102, 103, 104, 105])
    H = np.array([0, 2, 4], np.int64)
    # buy all'ora 0 (100) chiuso all'indice 3 a 103; sell all'ora 1 (102) chiuso all'indice 5 a 105
    xi = np.array([[3, 1], [1, 5], [1, 1]], np.int64)
    net = np.array([[2.8, 999.0], [999.0, -3.2], [999.0, 999.0]])
    w = np.array([[1.0, 0.0], [0.0, 1.0], [0.0, 0.0]])
    eq = equity(px, H, xi, net, w)
    assert np.allclose(eq, [-0.2, 1.6, 0.6])
    assert abs(max_drop(eq) - (0.6 - 1.6)) < 1e-12
