"""Controlli del simulatore di research/recovery.py su percorsi di prezzo scritti a mano."""
import numpy as np

from research.recovery import BASE, GRID, RET, ZONE, _float, _margin, engine

COST = 0.2


def _run(px, fam, prm, hstart=None, finite=False, bal0=0.0, lev=100.0):
    px = np.asarray(px, dtype=np.float64)
    n = px.size
    hs = np.zeros(n, dtype=np.bool_) if hstart is None else np.asarray(hstart, dtype=np.bool_)
    return engine(px, np.zeros(n, dtype=np.bool_), hs, np.zeros(n, dtype=np.int64), np.zeros(n, dtype=np.int64), 1,
                  fam, np.asarray(prm, dtype=np.float64), finite, bal0, COST, lev, 0.5, 0.0, 0.0, 1, 1000)


def test_grid_basket_closes_in_profit_but_first_trade_is_red():
    # buy a 100, media a 99 e 98, il gruppo chiude a prezzo medio 99 + 0,5
    *_, S, I, _ = _run([100, 99, 98, 98.5, 99.5], GRID, [0.5, 1, 1.0, 1.0, 10])
    assert S[10] == 1 and S[12] == 1                       # un gruppo, chiuso in profitto
    assert abs(S[4] - (3 * 0.5 - 3 * COST)) < 1e-9          # +0,90 per tutto il gruppo
    assert S[6] == 2 and S[7] == 1                          # ma il buy a 100 chiude in perdita


def test_zone_recovery_hedge_lot_reaches_target():
    # long a 100, zona di 1, uscita 1 oltre: a 99 copertura short con il lotto che serve
    *_, S, I, _ = _run([100, 99, 97.9], ZONE, [1.0, 0, 1.0, 0.0, 10])
    assert S[10] == 1 and S[12] == 1
    # long -2,2 a 98; short 4 once da 99 a 98: +4 - 0,8 => +1,0 >= obiettivo 0,8
    assert abs(S[4] - 1.0) < 1e-9


def test_group_close_pays_stuck_trade_with_wins():
    # buy a 100 (bloccato), buy a 98 chiude a 99 (+0,8); il gruppo chiude quando il totale torna a 0
    hs = [True, False, True, False, False]
    *_, S, I, _ = _run([100, 98, 98, 99, 99.5], BASE, [1.0, 1, 0.0, 0, 0.0], hstart=hs)
    assert S[10] == 1 and I[0] == 0
    assert abs(S[4]) < 1e-9                                 # vincita +0,8, bloccata chiusa a -0,8
    assert S[6] == 1 and S[7] == 1


def test_broker_closes_worst_loser_first():
    hs = [True, True, True, False]
    *_, S, I, info = _run([100, 99, 98, 94.5], BASE, [50.0, 1, -1.0, 0, 0.0], hstart=hs, finite=True,
                          bal0=20.0, lev=20.0)
    assert S[8] == 1 and info[0] == 3                       # una chiusura d'ufficio al quarto prezzo
    assert abs(S[4] - (20.0 - 5.5 - COST)) < 1e-9           # chiusa quella comprata a 100
    assert I[0] == 2


def test_lock_freezes_the_loss_and_margin_uses_larger_side():
    S = np.zeros(16)
    S[0], S[1] = 1.0, 100.0                                 # buy 1 oncia a 100
    S[2], S[3] = 1.0, 90.0                                  # sell 1 oncia a 90 (blocco)
    vals = [_float(p, COST, S) for p in (50.0, 90.0, 100.0, 150.0)]
    assert np.allclose(vals, -10.0 - 2 * COST)              # stessa perdita a qualunque prezzo
    S[0] = 3.0
    assert _margin(100.0, 100.0, S) == 3.0


def test_retracement_exit_closes_loser_on_the_bounce():
    # buy a 100, va contro di 5 (attivata), minimo 94: chiude quando recupera il 50% della perdita, a 97
    hs = [True, False, False, False]
    *_, S, I, _ = _run([100, 95, 94, 97], RET, [1.2, 1, 5.0, 0.5, 0.0], hstart=hs)
    assert I[0] == 0 and S[6] == 0 and S[7] == 1
    assert abs(S[4] - (-3.0 - COST)) < 1e-9
    # sell a 100, massimo 106: chiude a 103
    *_, S, I, _ = _run([100, 105, 106, 103], RET, [1.2, 2, 5.0, 0.5, 0.0], hstart=hs)
    assert I[0] == 0 and abs(S[4] - (-3.0 - COST)) < 1e-9


def test_retracement_zero_is_a_stop_and_one_is_break_even():
    hs = [True, False, False, False, False]
    path = [100, 95, 94, 97, 100]
    *_, S, I, _ = _run(path, RET, [1.2, 1, 5.0, 0.0, 0.0], hstart=hs)
    assert I[0] == 0 and abs(S[4] - (-5.0 - COST)) < 1e-9     # stop a 95
    *_, S, I, _ = _run(path, RET, [1.2, 1, 5.0, 1.0, 0.0], hstart=hs)
    assert I[0] == 0 and abs(S[4] - (-COST)) < 1e-9           # torna a 100: chiude in pari, paga i costi
