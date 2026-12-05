"""Controlli dello studio sul blocco giornaliero (research/blocco.py) su percorsi scritti a mano o casuali."""
import numpy as np

from research.blocco import block_sim
from research.ingressi import universe

C = 0.2


def _sim(path, sess, H, dirs, X, kind, gap=None, T=1.2):
    px = np.asarray(path, dtype=np.float64)
    g = np.zeros(px.size, np.bool_) if gap is None else np.asarray(gap, np.bool_)
    return block_sim(px, g, np.asarray(sess, np.int64), np.asarray(H, np.int64), np.asarray(dirs, np.float64), T,
                     float(X), kind, C)


def test_no_block_is_the_old_trade():
    rng = np.random.default_rng(5)
    n = 6000
    steps = rng.normal(0, 0.35, n)
    jumps = rng.random(n) < 0.003
    steps[jumps] += rng.normal(0, 4, jumps.sum())
    px = np.round(2000 + np.cumsum(steps), 2)
    gap = np.zeros(n, np.bool_)
    gap[rng.choice(n, 20, replace=False)] = True
    sess = np.repeat(np.arange(n // 500 + 1), 500)[:n]
    H = np.arange(0, n, 40).astype(np.int64)
    dirs = rng.choice([-1.0, 0.0, 1.0], H.size)
    xi, xp, why, eq, fine, blocks, _ = block_sim(px, gap, sess, H, dirs, 1.2, 10.0, 0, C)
    xi0, xp0, _ = universe(px, gap, H, 1.2, 1e9, 0.5)
    k = np.arange(H.size)
    side = np.where(dirs > 0, 0, 1)
    on = dirs != 0
    assert blocks == 0 and (xi[~on] == -2).all() and (why[on] != 1).all()
    assert (xi[on] == xi0[k, side][on]).all() and np.abs(xp[on] - xp0[k, side][on]).max() == 0.0
    # conto a ogni inizio ora, ricalcolato a mano: chiuse + aperte al prezzo del momento
    res = np.where(on, dirs * (xp - px[H]) - C, 0.0)
    for q in range(H.size):
        j = H[q]
        chiuse = on & (xi >= 0) & (xi <= j)
        aperte = on & (k <= q) & ~chiuse
        atteso = res[chiuse].sum() + (dirs[aperte] * (px[j] - px[H[aperte]]) - C).sum()
        assert abs(eq[q] - atteso) < 1e-6
    # conto a fine giorno: all'ultimo prezzo di ogni giorno
    for d in range(sess[-1] + 1):
        j = np.flatnonzero(sess == d)[-1]
        chiuse = on & (xi >= 0) & (xi <= j)
        aperte = on & (H <= j) & ~chiuse
        atteso = res[chiuse].sum() + (dirs[aperte] * (px[j] - px[H[aperte]]) - C).sum()
        assert abs(fine[d] - atteso) < 1e-6


def test_open_loss_block_on_a_hand_path():
    # due buy (100 e 99,9): a 99,5 la perdita aperta supera 1 $ e si chiude tutto al livello 99,65
    path = [100.0, 100.0, 99.9, 99.5, 99.6, 99.7, 99.8, 101.0]
    sess = [0, 0, 0, 0, 0, 1, 1, 1]
    H = [0, 2, 4, 5]
    xi, xp, why, eq, fine, blocks, max_open = _sim(path, sess, H, [1, 1, 1, 1], 1.0, 1)
    assert list(xi) == [3, 3, -2, 7] and list(why) == [1, 1, -1, 0]
    assert abs(xp[0] - 99.65) < 1e-9 and abs(xp[1] - 99.65) < 1e-9 and abs(xp[3] - 100.9) < 1e-9
    assert blocks == 1 and max_open == 2
    # dopo il blocco l'ora 4 dello stesso giorno resta ferma; il giorno dopo si riparte
    assert np.allclose(eq, [-0.2, -0.5, -1.0, -1.2]) and np.allclose(fine, [-1.0, 0.0])
    # nel gap si chiude al primo prezzo
    xi, xp, *_ = _sim(path, sess, H, [1, 1, 1, 1], 1.0, 1, gap=[False, False, False, True, False, False, False, False])
    assert list(xi[:2]) == [3, 3] and abs(xp[0] - 99.5) < 1e-9


def test_day_loss_block_counts_only_today():
    # il buy del giorno 0 resta aperto in perdita; il giorno 1 un target guadagna 1 $ e il blocco del giorno
    # scatta solo quando il giorno arriva a -2 $ (a 95,5), mentre il blocco sulla perdita aperta scatta prima (a 98,2)
    path = [100.0, 98.5, 98.5, 99.8, 97.0, 96.0, 95.0, 95.0, 95.2]
    sess = [0, 0, 1, 1, 1, 1, 1, 1, 2]
    H = [0, 2, 7, 8]
    xi, xp, why, eq, fine, blocks, _ = _sim(path, sess, H, [1, 1, 1, 1], 2.0, 2)
    assert list(xi) == [6, 3, -2, -1] and list(why) == [1, 0, -1, 2] and blocks == 1
    assert abs(xp[0] - 95.5) < 1e-9 and abs(xp[1] - 99.7) < 1e-9
    assert np.allclose(fine, [-1.7, -3.7, -3.9])
    xi, xp, *_ = _sim(path, sess, H, [1, 1, 1, 1], 2.0, 1)
    assert xi[0] == 4 and abs(xp[0] - 98.2) < 1e-9


def test_reopen_gap_counts_in_the_new_day():
    # il giorno 1 riapre con un salto da 100 a 97,5: il giorno parte dal prezzo di chiusura, quindi il blocco
    # scatta subito e chiude al primo prezzo
    path = [100.0, 100.0, 97.5, 97.6]
    sess = [0, 0, 1, 1]
    xi, xp, why, eq, fine, blocks, _ = _sim(path, sess, [0, 2], [1, 1], 2.0, 2, gap=[False, False, True, False])
    assert list(xi) == [2, -2] and abs(xp[0] - 97.5) < 1e-9 and blocks == 1
    assert np.allclose(fine, [-0.2, -2.7])


def test_sell_targets_and_block():
    # sell a 100: target a 98,8; il secondo sell (a 99) va contro e il blocco a -1 $ lo chiude al livello 99,8
    path = [100.0, 98.7, 99.0, 100.5, 100.6]
    sess = [0, 0, 0, 0, 0]
    xi, xp, why, *_ = _sim(path, sess, [0, 2], [-1, -1], 1.0, 1)
    assert list(xi) == [1, 3] and list(why) == [0, 1]
    assert abs(xp[0] - 98.8) < 1e-9 and abs(xp[1] - 99.8) < 1e-9
