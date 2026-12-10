import numpy as np
import pandas as pd
import pytest

from research import fabbrica as fb
from research import giorni as gi
from research.simboli import Spec


def _giorni(barre, inizio="2024-01-01", spread=10.0):
    """barre: per ogni giorno di borsa (dal lunedì `inizio`) una barra da 1 ora alle 02:00 (o, h, l, c) in punti."""
    giorni = pd.bdate_range(inizio, periods=len(barre))
    t = np.array([g.value // 60_000_000_000 + gi.ORA_INGRESSO for g in giorni])
    o, h, l, c = (np.array([b[k] for b in barre], float) for k in range(4))
    return fb.costruisci("X", 0.01, t, o, h, l, c, np.full(24, spread), minuti_barra=60)


def _spec(swap_long=0.0, swap_short=0.0, triplo=3, modo=1):
    return Spec("X", "X", "prova", 0.01, 100.0, "USD", 0.01, 0.01, modo, swap_long, swap_short, triplo,
                np.full(24, 10.0), 10.0)


def test_rsi():
    assert gi.rsi(np.arange(1.0, 30.0))[-1] == pytest.approx(100.0)
    assert gi.rsi(np.arange(30.0, 1.0, -1.0))[-1] == pytest.approx(0.0)
    r = gi.rsi(np.array([10.0, 11.0] * 20))
    assert r[-1] == pytest.approx(200 / 3) and r[-2] == pytest.approx(100 / 3)   # Wilder a 2 giorni: 2/3 e 1/3
    assert np.isnan(gi.rsi(np.arange(1.0, 10.0))[:2]).all()


def test_notti():
    g = lambda s: np.array([pd.Timestamp(s).value // 86_400_000_000_000])
    assert gi.notti(g("2024-01-01"), g("2024-01-02"), 3)[0] == 1        # lunedì -> martedì
    assert gi.notti(g("2024-01-03"), g("2024-01-04"), 3)[0] == 3        # mercoledì: triplo
    assert gi.notti(g("2024-01-05"), g("2024-01-08"), 3)[0] == 1        # venerdì -> lunedì
    assert gi.notti(g("2024-01-05"), g("2024-01-08"), 5)[0] == 3        # triplo il venerdì
    assert gi.notti(g("2024-01-01"), g("2024-01-08"), 3)[0] == 7        # una settimana
    assert gi.notti(np.zeros(0, np.int64), np.zeros(0, np.int64), 3).size == 0


def test_segnale_di_ieri_ingresso_oggi():
    barre = [(10000, 10100, 9900, 10000)] * 30
    barre[22] = (10000, 10100, 9900, 9900)              # chiude al minimo: IBS = 0
    barre[24] = (10000, 10100, 9900, 10100)             # chiude al massimo: IBS = 1
    d = _giorni(barre)
    s = gi.segnali(d)
    d0 = gi.direzione(("ibs", 0), s, d)
    assert d0[23] == 1 and d0[25] == -1 and np.count_nonzero(d0) == 2
    assert np.count_nonzero(gi.direzione(("ibs", 1), s, d)) == 1          # solo buy
    assert gi.direzione(("ibs", -1), s, d)[25] == -1                      # solo sell


def test_giorno_della_settimana_e_fine_mese():
    barre = [(10000, 10100, 9900, 10000)] * 43          # dal 1/1/2024 al 29/2/2024
    d = _giorni(barre)
    s = gi.segnali(d)
    giorni = pd.to_datetime(d.g_giorno * 86400, unit="s")
    lun = gi.direzione(("settimana", 0, 1), s, d)
    assert (lun[1:] == (giorni.dayofweek[1:] == 0)).all()
    fm = gi.direzione(("fine mese",), s, d)
    assert list(giorni[fm == 1].strftime("%Y-%m-%d")) == ["2024-01-30"]   # febbraio non è finito nei dati


def test_esegui_costo_e_swap():
    barre = [(10000, 10100, 9900, 10000)] * 30
    barre[26] = (10050, 10100, 9900, 10000)             # il giorno dopo il buy si apre a +50 punti
    barre[28] = (9950, 10100, 9900, 10000)              # il giorno dopo il sell si apre a -50 punti
    d = _giorni(barre)
    spec = _spec(swap_long=-3.0, swap_short=1.0, triplo=3)
    d0 = np.zeros(d.g_giorno.size, np.int64)
    d0[25] = 1                                          # lunedì 5/2/2024: una notte
    d0[27] = -1                                         # mercoledì 7/2/2024: notte tripla
    op = gi.esegui(d, spec, gi.piano(d), d0, 1, 1.0, 0)
    assert list(op["dir"]) == [1, -1]
    assert op["sl"] == pytest.approx([200.0, 200.0])
    assert op["R"] == pytest.approx([(50 - 10 - 3) / 200, (50 - 10 + 3) / 200])
    assert op["R2"] == pytest.approx([(50 - 20 - 6) / 200, (50 - 20 + 3) / 200])


def test_esegui_stop():
    barre = [(10000, 10100, 9900, 10000)] * 30
    barre[26] = (10000, 10000, 9700, 9800)              # scende di 300 punti: lo stop a 200 scatta
    d = _giorni(barre)
    d0 = np.zeros(d.g_giorno.size, np.int64)
    d0[26] = 1
    op = gi.esegui(d, _spec(), gi.piano(d), d0, 2, 1.0, 0)
    assert op["esito"][0] == -1
    assert op["R"][0] == pytest.approx((-200 - 10) / 200)


def test_swap_a_interesse():
    spec = _spec(swap_long=-5.0, swap_short=1.0, modo=6)
    p = np.array([10000.0])                             # prezzo in punti
    assert gi.swap_punti(spec, p, np.array([1]))[0] == pytest.approx(-10000 * 0.05 / 360)
    assert gi.swap_punti(spec, p, np.array([-1]))[0] == pytest.approx(10000 * 0.01 / 360)


def test_cresci_insieme_rischio_sul_conto_all_ingresso():
    t_in, t_out = np.array([0, 5]), np.array([10, 15])
    u, lpf = np.array([1.0, -1.0]), np.zeros(2)
    curva, calo = gi.cresci_insieme(t_in, t_out, u, lpf, 0.1, 1000.0, 100.0, 1.0)
    assert curva == pytest.approx([110.0, 100.0])           # il secondo entra prima che il primo esca: rischia 10
    assert calo == pytest.approx(1 - 100 / 110)
    curva, _ = gi.cresci_insieme(np.array([0, 12]), t_out, u, lpf, 0.1, 1000.0, 100.0, 1.0)
    assert curva == pytest.approx([110.0, 99.0])            # entra dopo: rischia l'11% di 110
    curva, _ = gi.cresci_insieme(np.array([3]), np.array([3]), np.array([-1.0]), np.zeros(1), 0.1, 1000.0, 100.0, 1.0)
    assert curva == pytest.approx([90.0])                    # entra ed esce nella stessa barra: conta lo stesso


def test_idee():
    tutte = gi.idee()
    assert len(tutte) == len(set(tutte)) == 46
    for idea in tutte:
        assert gi.descrivi(idea) != str(idea)


def test_giudizio():
    r = pd.Series({"idea": ("ibs", 1), "t_s": 2.0, "r_anni_contro": -1.0})
    assert gi.giudizio(r) == "spinta del mercato"
    r["r_anni_contro"] = 3.0
    assert gi.giudizio(r) == "regge"
    r["t_s"] = 0.5
    assert gi.giudizio(r) == "debole nel 2007-2017"
    assert gi.giudizio(pd.Series({"idea": ("ibs", 0), "t_s": 2.0, "r_anni_contro": np.nan})) == "regge"
    assert gi.una_direzione(("settimana", 2, -1)) == -1 and gi.una_direzione(("fine mese",)) == 1


def test_fattori_annui_e_gestione_lunga():
    g = lambda s: pd.Timestamp(s).value // 60_000_000_000
    op = {"t_in": np.array([g("2020-03-02"), g("2021-03-01")]), "t_out": np.array([g("2020-03-03"), g("2021-03-02")]),
          "R": np.array([1.0, -1.0]), "E": np.array([100.0, 100.0]), "sl": np.array([1.0, 1.0]),
          "anno": np.array([2020, 2021]), "giorno": np.array([0, 365])}
    fa = gi.fattori_annui(op, 0.1)
    assert fa.to_dict() == pytest.approx({2020: 1.1, 2021: 0.9})
    lunga = gi.gestione_lunga(op, "prova", livelli=(0.1,), anni=5, n=50)
    r = lunga["tab"].iloc[0]
    assert r["fine"] == pytest.approx(99.0) and r["anno_peggiore"] == pytest.approx(0.9)
    assert lunga["per_anno"] == 2                      # due operazioni in un anno di storia


def test_swap_del_passato():
    # gennaio: differenza dei tassi 2 punti più alta di oggi (febbraio): i long incassano il 2% l'anno in più
    tassi = pd.DataFrame({"USD": [5.0, 3.0], "JPY": [0.0, 0.0]}, index=pd.PeriodIndex(["2024-01", "2024-02"], freq="M"))
    barre = [(10000, 10100, 9900, 10000)] * 40
    d = _giorni(barre)
    spec = Spec("USDJPY", "USDJPY", "prova", 0.01, 100.0, "JPY", 0.01, 0.01, 1, 0.0, 0.0, 3, np.full(24, 10.0), 10.0)
    sp = gi.spostamento(d, "USDJPY", spec, tassi)
    gennaio = pd.to_datetime(d.g_giorno * 86400, unit="s").month == 1
    assert sp[gennaio] == pytest.approx(0.02) and sp[~gennaio] == pytest.approx(0.0)
    d0 = np.zeros(d.g_giorno.size, np.int64)
    d0[20] = 1                                          # lunedì 29/1/2024, una notte
    d0[21] = -1                                         # martedì 30/1/2024, una notte
    op = gi.esegui(d, spec, gi.piano(d), d0, 1, 1.0, 0, sp)
    notte = 0.02 * 10000 / 365
    assert op["R"] == pytest.approx([(0 - 10 + notte) / 200, (0 - 10 - notte) / 200])
