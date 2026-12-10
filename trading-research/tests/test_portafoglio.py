import numpy as np
import pandas as pd
import pytest

from research import giorni as gi
from research import portafoglio as pf
from research.simboli import Spec


def _min(s):
    return np.array([pd.Timestamp(x).value // 60_000_000_000 for x in s], dtype=np.int64)


def _op(t_in, t_out, R, idea=None, w=None, rmin=None, E=None, sl=None):
    t_in, t_out = _min(t_in), _min(t_out)
    n = len(R)
    anno = pd.to_datetime(t_in * 60, unit="s").year.to_numpy()
    return {"giorno": t_in // 1440, "anno": anno, "t_in": t_in, "t_out": t_out, "R": np.asarray(R, float),
            "R2": np.asarray(R, float), "E": np.full(n, 100.0) if E is None else np.asarray(E, float),
            "sl": np.full(n, 1.0) if sl is None else np.asarray(sl, float),
            "idea": np.zeros(n, int) if idea is None else np.asarray(idea), "w": np.ones(n) if w is None else w,
            "rmin": np.zeros(n) if rmin is None else np.asarray(rmin, float)}


def _spec(valuta="JPY", point=0.001):
    return Spec("X", "X", "prova", point, 100000.0, valuta, 0.01, 0.01, 1, 0.0, 0.0, 3, np.full(24, 10.0), 10.0)


def _cresci(op, f, tetto=0.0, freno=1.0, rmin=None):
    rm = op["rmin"] if rmin is None else rmin
    return pf.cresci_paniere(op["t_in"], op["t_out"], op["R"], op["E"] / op["sl"], op["w"], rm, f, tetto, freno,
                             pf.SOGLIA_FRENO, 1000.0, 100.0, 1.0)


def test_base_come_giorni():
    rng = np.random.default_rng(1)
    t_in = np.sort(rng.integers(0, 10_000, 200))
    t_out = t_in + rng.integers(1, 500, 200)
    u = rng.normal(0.1, 1.0, 200)
    lpf = np.full(200, 50.0)
    a, ca = gi.cresci_insieme(t_in, t_out, u, lpf, 0.03, 1000.0, 100.0, 1.0)
    b, cb, quota = pf.cresci_paniere(t_in, t_out, u, lpf, np.ones(200), np.zeros(200), 0.03, 0.0, 1.0, 0.25, 1000.0,
                                     100.0, 1.0)
    assert b == pytest.approx(a) and cb == pytest.approx(ca)
    assert quota == pytest.approx(0.03)


def test_stessa_barra_e_tetto_che_si_libera():
    # chi entra ed esce nello stesso minuto conta, e libera il suo rischio per le operazioni dopo
    op = _op(["2024-01-01", "2024-01-02", "2024-01-03"], ["2024-01-01", "2024-01-10", "2024-01-10"], [-1.0, 1.0, 1.0])
    c, _, q = _cresci(op, 0.1, tetto=1.0)
    assert c[0] == pytest.approx(90.0) and q == pytest.approx([0.1, 0.1, 0.0])


def test_peso():
    op = _op(["2024-01-01"], ["2024-01-02"], [1.0], w=np.array([0.5]))
    c, _, q = _cresci(op, 0.1)
    assert c[-1] == pytest.approx(105.0) and q[0] == pytest.approx(0.05)


def test_tetto():
    # tre operazioni aperte insieme, tetto = 2 operazioni: la terza non entra, la seconda sì
    op = _op(["2024-01-01", "2024-01-02", "2024-01-03"], ["2024-01-10"] * 3, [1.0, 1.0, 1.0])
    c, _, q = _cresci(op, 0.1, tetto=2.0)
    assert q == pytest.approx([0.1, 0.1, 0.0])
    assert c[-1] == pytest.approx(120.0)
    # tetto a 1,5: la seconda entra a metà
    c, _, q = _cresci(op, 0.1, tetto=1.5)
    assert q == pytest.approx([0.1, 0.05, 0.0])


def test_freno():
    # tre perdite piene del 10% portano il conto a 72,9 (-27%): la quarta rischia la metà
    giorni = [f"2024-01-0{k}" for k in range(1, 6)]
    op = _op(giorni, giorni[1:] + ["2024-01-06"], [-1.0, -1.0, -1.0, 1.0, 1.0])
    op["t_out"] = op["t_in"] + 60
    c, _, q = _cresci(op, 0.1, freno=0.5)
    assert q == pytest.approx([0.1, 0.1, 0.1, 0.05, 0.05])
    assert c[3] == pytest.approx(72.9 * 1.05)


def test_lotto_minimo():
    op = _op(["2024-01-01", "2024-02-01"], ["2024-01-02", "2024-02-02"], [1.0, 1.0], rmin=[5.0, 5.0])
    c, _, q = _cresci(op, 0.02)                     # 2 € voluti, il lotto minimo ne rischia 5
    assert q[0] == pytest.approx(0.05) and c[0] == pytest.approx(105.0)
    c, _, q = _cresci(op, 0.02, rmin=np.array([5.0, 5.0]) / pf.CENT)    # conto cent: 40 lotti minimi = 2 €
    assert q[0] == pytest.approx(0.02) and c[0] == pytest.approx(102.0)
    c, _, q = _cresci(op, 0.11)                     # 11 € voluti: 2 lotti minimi (10 €), per difetto
    assert q[0] == pytest.approx(0.10)


def test_gruppi():
    mesi = pd.date_range("2020-01-15", periods=24, freq="MS") + pd.Timedelta(days=14)
    rng = np.random.default_rng(3)
    a, b = rng.normal(size=24), rng.normal(size=24)
    ops = [_op(mesi.astype(str), mesi.astype(str), x) for x in (a, a + 0.1 * b, b)]
    g, w = pf.gruppi(ops)
    assert list(g) == [0, 0, 1] and w == pytest.approx([0.5, 0.5, 1.0])


def test_cambio_e_lotto_minimo_in_euro():
    eurusd = np.array([1.1])
    assert pf.cambio_in_euro("USDJPY", _spec("JPY"), np.array([150.0]), eurusd)[0] == pytest.approx(1 / 165)
    assert pf.cambio_in_euro("EURGBP", _spec("GBP"), np.array([0.85]), eurusd)[0] == pytest.approx(1 / 0.85)
    assert pf.cambio_in_euro("GBPUSD", _spec("USD"), np.array([1.3]), eurusd)[0] == pytest.approx(1 / 1.1)
    with pytest.raises(ValueError):
        pf.cambio_in_euro("AUDCAD", _spec("CAD"), np.array([0.9]), eurusd)
    # USDJPY a 150,000 con stop di 1,500 yen: 1.000 unità perdono 1.500 yen = 1.500 / 165 euro
    op = _op(["2024-01-02"], ["2024-01-03"], [1.0], E=[150000.0], sl=[1500.0])
    d_eu = type("D", (), {"t": _min(["2024-01-01"]), "c": np.array([110000.0]), "point": 0.00001})()
    r = pf.rischio_lotto_minimo({"op": op, "spec": _spec("JPY"), "simbolo": "USDJPY"}, d_eu)
    assert r[0] == pytest.approx(1500 / 165)


def test_meta_vantaggio():
    op = _op(["2024-01-01"] * 4, ["2024-01-02"] * 4, [0.3, 0.1, 0.2, 0.0], idea=[0, 0, 1, 1])
    m = pf.meta_vantaggio(op)
    assert pd.Series(m["R"]).groupby(op["idea"]).mean().to_numpy() == pytest.approx([0.1, 0.05])
    m = pf.meta_vantaggio(op, pd.Series({0: 1.0, 1: 0.0}))       # media data da fuori
    assert m["R"] == pytest.approx([-0.2, -0.4, 0.2, 0.0])


def test_anni_e_partenze():
    op = _op(["2020-03-01", "2021-03-01", "2022-03-01"], ["2020-03-02", "2021-03-02", "2022-03-02"], [1.0, -1.0, 1.0])
    c, _, _ = pf.conto(op, 0.1)
    fa = pf.fattori_del_conto(c, 2020, 2022)
    assert fa.to_numpy() == pytest.approx([1.1, 0.9, 1.1])
    p = pf.partenze(op, 0.1, anni=2)
    assert list(p.index) == [2020, 2021] and p.to_numpy() == pytest.approx([99.0, 99.0])
    sub = pf.scegli_anni(op, 2021)
    assert sub["R"] == pytest.approx([-1.0, 1.0]) and sub["rmin"].size == 2


def test_misura():
    rng = np.random.default_rng(5)
    giorni = pd.bdate_range("2015-01-01", "2024-12-31")
    k = np.sort(rng.choice(giorni.size, 900, replace=False))
    op = _op(giorni[k].astype(str), (giorni[k] + pd.Timedelta(hours=20)).astype(str), rng.normal(0.15, 1.0, 900))
    m = pf.misura(op, 0.02, n=200)
    assert m["anni"] == 10 and m["anno_tipico"] > 1 and np.isfinite(m["meta"]) and m["partenze"] == 6
    assert pf.misura(op, 0.02, minimo=1.0)["meta"] != m["meta"]        # col lotto minimo niente percorsi
