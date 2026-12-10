"""Test dello studio sul carry (research/carry.py) con dati finti."""
import numpy as np
import pandas as pd
import pytest

from research import carry as cy
from research import largo as lg
from test_largo import _minuti, _somma_parti, cartella_finta  # noqa: F401  (cartella_finta è una fixture)


def _tassi(mesi, **valute):
    """Tassi mensili finti (in %): valuta = numero fisso, oppure {mese: valore} sopra un valore di partenza."""
    t = pd.DataFrame(index=mesi)
    for v, x in valute.items():
        base, salti = (x, {}) if np.isscalar(x) else x
        t[v] = float(base)
        for mese, val in salti.items():
            t.loc[pd.Period(mese, "M"), v] = val
    return t


def _coppia(nome, cal, prezzi, sl, ss, tassi, spread=0.0):
    s = lg.Strumento(nome, nome, "valute", False, 0.00001, 100_000.0, nome[3:], 0.01, 0.01, ora=10, spread=spread,
                     swap_long=sl, swap_short=ss)
    s.chiusura = np.asarray(prezzi, float)
    s.esec = np.sqrt(np.r_[s.chiusura[0], s.chiusura[:-1]] * s.chiusura)
    s.t_chiusura, s.t_esec = _minuti(cal, [23]), _minuti(cal, [10])
    s.inizio = cal[0]
    mesi = pd.period_range(cal[0], cal[-1], freq="M")
    oggi = cal[-1].to_period("M")
    dl = lg.spostamento("valute", False, s.valuta, nome[:3], tassi, mesi, oggi)
    cum = lg.swap_cumulati(pd.Series(sl + dl, index=mesi), pd.Series(ss - dl, index=mesi), 3, cal)
    s.swap_cum = {"spostati": cum, "oggi": cum}
    return lg.Mercato(nome, "valute", [(s, cal[0])], s)


def test_carry_del_lato_che_incassa_con_gli_swap_del_mese_prima():
    cal = pd.bdate_range("2020-01-01", "2020-12-31")
    mesi = pd.period_range("2019-01", "2020-12", freq="M")
    tassi = _tassi(mesi, USD=(2.0, {"2020-06": 3.0}), JPY=0.0, EUR=1.0, AUD=1.0)
    piatto = np.full(len(cal), 1.0)
    mercati = [_coppia("USDJPY", cal, piatto, 0.02, -0.04, tassi),     # si incassa comprando
               _coppia("EURUSD", cal, piatto, -0.01, -0.005, tassi),   # si paga da tutti e due i lati
               _coppia("AUDUSD", cal, piatto, -0.03, 0.01, tassi),     # si incassa vendendo
               _coppia("USDSGD", cal, piatto, 0.02, -0.04, tassi)]     # manca il tasso di Singapore
    m = lg.Mondo(cal, mercati, {"USD": np.ones(len(cal))}, np.zeros(len(cal)))
    giugno, luglio = cal.month == 6, cal.month == 7
    c, ok = cy.carry_giorni(m, mercati, True, tassi)
    assert list(ok) == [True, True, True, False]
    # a giugno vale il tasso di maggio (come oggi); a luglio quello di giugno: +1 punto al dollaro
    assert np.allclose(c[giugno, 0], 0.02) and np.allclose(c[luglio, 0], 0.03)
    # col dollaro a +1 punto (luglio) vendere EURUSD rende: lo swap short passa da −0,5% a +0,5%
    assert np.allclose(c[~luglio, 1], 0.0) and np.allclose(c[luglio, 1], -0.005) and np.allclose(c[:, 3], 0.0)
    assert np.allclose(c[giugno, 2], -0.01) and np.allclose(c[luglio, 2], -0.02)
    d, _ = cy.carry_giorni(m, mercati, False, tassi)
    assert np.allclose(d[giugno, 0], 0.03) and np.allclose(d[luglio, 0], 0.04)
    assert np.allclose(d[~luglio, 1], -0.0075 + 0.005) and np.allclose(d[luglio, 1], -0.0125)
    assert [mk.nome for mk in cy.coppie(m, tassi)] == ["USDJPY", "EURUSD", "AUDUSD"]


def test_il_carry_compra_chi_incassa_e_vende_chi_paga():
    cal = pd.bdate_range("2016-01-01", periods=650)          # fino a metà 2018: c'è anche il periodo di prova
    mesi = pd.period_range("2015-01", cal[-1].to_period("M"), freq="M")
    tassi = _tassi(mesi, USD=1.0, AUD=3.0, EUR=0.0)
    rng = np.random.default_rng(3)
    mercati = [_coppia("AUDUSD", cal, 0.75 * np.exp(np.cumsum(rng.normal(0, 0.006, len(cal)))), 0.02, -0.05, tassi,
                       spread=10),
               _coppia("EURUSD", cal, 1.10 * np.exp(np.cumsum(rng.normal(0, 0.005, len(cal)))), -0.04, 0.01, tassi,
                       spread=10)]
    m = lg.Mondo(cal, mercati, {"USD": np.ones(len(cal))}, np.zeros(len(cal)))
    r = cy.prova(m, mercati, "carry", 1.0, tassi=tassi, lotti_veri=False)
    inizio = 250 + 60 + 2
    lato = r["lato"].to_numpy()
    assert (lato[:, 0] == 1).all() and (lato[:, 1] == -1).all()
    sw = r["parti"]["swap"]
    assert (sw.to_numpy() >= 0).all() and sw.to_numpy().sum() > 0
    assert r["curva"].iloc[-1] - r["curva"].iloc[0] == pytest.approx(_somma_parti(r), rel=1e-9, abs=1e-6)
    assert len(r["curva"]) == len(cal) - inizio + 1
    # senza carry è l'EA di sempre: il segnale è il trend
    r0 = cy.prova(m, mercati, "trend", 0.0, tassi=tassi, lotti_veri=False)
    r1 = lg.prova(m, mercati, "trend", lotti_veri=False)
    assert np.allclose(r0["curva"].to_numpy(), r1["curva"].to_numpy())


def test_studio_carry_dai_file(cartella_finta, tmp_path):
    m = lg.prepara(cartella_finta, cache=tmp_path / "mondo.pkl")
    res = cy.analyse(m)
    b = res["b"]
    assert b["carry"]["mercati"] == ["EURUSD"] and b["carry"]["nome"] == "Carry, 1 coppie, rischio 8%"
    assert b["ea"]["mercati"] == b["ea_carry"]["mercati"] == ["S&P 500", "DAX", "EURUSD", "Oro"]
    assert not np.allclose(b["ea"]["curva"].to_numpy(), b["ea_carry"]["curva"].to_numpy())
    assert np.allclose(b["ea"]["curva"].to_numpy(), lg.prova(m, lg.scegli(m), "EA", lotti_veri=False)["curva"])
    for r in list(b.values()) + list(res["conti"].values()):
        assert r["curva"].notna().all()
        assert r["curva"].iloc[-1] - r["curva"].iloc[0] == pytest.approx(_somma_parti(r), rel=1e-9, abs=1e-6)
    assert b["prezzi"]["parti"]["swap"].to_numpy().sum() == 0 and b["prezzi"]["parti"]["spread"].to_numpy().sum() == 0
    assert set(res["giudizio"]) == {"funziona", "aiuta_ea", "conto_minimo"}
    testo = cy.report(res)
    for pezzo in ("## In breve", "## Tutte le prove", "## Coppia per coppia", "## Soldi del carry", "EURUSD"):
        assert pezzo in testo
    cy.plot(res, tmp_path / "carry.png")
    assert (tmp_path / "carry.png").stat().st_size > 10_000
