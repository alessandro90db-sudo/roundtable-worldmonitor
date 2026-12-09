"""Test dello studio sui 16 simboli del broker (research/simboli.py)."""
import math

import numpy as np
import pandas as pd
import pytest

from research import simboli as sm
from research.trend_portfolio import Params


def _spec(nome="XAUUSD", broker="XAUUSD", descrizione="Gold", point=0.01, contratto=100.0, valuta="USD",
          lotto_min=0.01, lotto_passo=0.01, swap_modo=1, swap_long=-52.8, swap_short=33.3, swap_triplo=3,
          spread_16=16.0):
    return sm.Spec(nome, broker, descrizione, point, contratto, valuta, lotto_min, lotto_passo, swap_modo,
                   swap_long, swap_short, swap_triplo, np.full(24, spread_16), spread_16)


def _barre(*righe):
    o, h, l, c = (np.array(x, dtype=np.int64) for x in zip(*righe))
    return o, h, l, c


# ----------------------------------------------------------------------------- uscita dal target piccolo

def test_candela_in_salita_tocca_prima_il_minimo():
    # buy a 100, target 110, stop 80; sell a 100, target 90, stop 120. Candela in salita: prima il minimo.
    o, h, l, c = _barre((100, 115, 75, 105))
    assert sm.uscita(o, h, l, c, 0, 1, 10, 20) == (0, -20, -1)     # il buy prende lo stop
    assert sm.uscita(o, h, l, c, 0, -1, 10, 20) == (0, 10, 1)      # il sell prende il target


def test_candela_in_discesa_tocca_prima_il_massimo():
    o, h, l, c = _barre((100, 115, 75, 95))
    assert sm.uscita(o, h, l, c, 0, 1, 10, 20) == (0, 10, 1)       # il buy prende il target
    assert sm.uscita(o, h, l, c, 0, -1, 10, 20) == (0, 10, 1)      # il massimo (115) non arriva allo stop del sell


def test_salto_in_apertura_si_esce_al_prezzo_di_apertura():
    o, h, l, c = _barre((100, 105, 95, 100), (130, 135, 128, 132))
    assert sm.uscita(o, h, l, c, 0, 1, 10, 20) == (1, 30, 1)       # target del buy a 110, apre a 130: +30
    assert sm.uscita(o, h, l, c, 0, -1, 10, 20) == (1, -30, -1)    # stop del sell a 120, apre a 130: −30
    o, h, l, c = _barre((100, 105, 95, 100), (70, 72, 65, 71))
    assert sm.uscita(o, h, l, c, 0, 1, 10, 20) == (1, -30, -1)     # stop del buy a 80, apre a 70: −30
    assert sm.uscita(o, h, l, c, 0, -1, 10, 20) == (1, 30, 1)      # target del sell a 90, apre a 70: +30


def test_operazione_ancora_aperta_alla_fine():
    o, h, l, c = _barre((100, 105, 95, 102), (102, 108, 96, 104))
    assert sm.uscita(o, h, l, c, 0, 1, 10, 20) == (1, 4, 0)
    assert sm.uscita(o, h, l, c, 0, -1, 10, 20) == (1, -4, 0)


def test_tutte_mette_buy_e_sell_in_colonna():
    o, h, l, c = _barre((100, 105, 95, 100), (100, 112, 99, 111), (111, 112, 85, 90))
    ingressi = np.array([0, 1], dtype=np.int64)
    usc, lordo, esito = sm.tutte(o, h, l, c, ingressi, 10, 20)
    assert usc.shape == lordo.shape == esito.shape == (2, 2)
    for k, i in enumerate(ingressi):
        for col, d in enumerate((1, -1)):
            assert (usc[k, col], lordo[k, col], esito[k, col]) == sm.uscita(o, h, l, c, i, d, 10, 20)


# ----------------------------------------------------------------------------- barre: ore e giorni

GIORNO = 20_000 * sm.MIN_GIORNO     # minuti dal 1970: inizio di un giorno del server


def test_inizi_ora():
    t = np.array([GIORNO + 60 * 15 + 58, GIORNO + 60 * 15 + 59, GIORNO + 60 * 16, GIORNO + 60 * 16 + 1,
                  GIORNO + 60 * 18 + 30])
    assert sm.inizi_ora(t).tolist() == [0, 2, 4]


def test_chiusure_giornaliere_e_prezzi_delle_16():
    t = np.array([GIORNO + 60 * 15 + 59, GIORNO + 60 * 16, GIORNO + 60 * 16 + 1, GIORNO + 60 * 23 + 59,
                  GIORNO + sm.MIN_GIORNO + 60 * 10, GIORNO + sm.MIN_GIORNO + 60 * 16 + 5,
                  GIORNO + 2 * sm.MIN_GIORNO + 60 * 9])
    o = np.array([10, 11, 12, 13, 20, 21, 30])
    c = o + 100
    g0 = pd.Timestamp(GIORNO * 60, unit="s")
    chiusure = sm.chiusure_giornaliere(t, c, 0.5)
    assert chiusure.index.tolist() == [g0, g0 + pd.Timedelta(days=1), g0 + pd.Timedelta(days=2)]
    assert chiusure.tolist() == [113 * 0.5, 121 * 0.5, 130 * 0.5]
    ore16 = sm.prezzi_ora(t, o, 0.5)
    # primo prezzo dalle 16 in poi; il terzo giorno non arriva alle 16 e manca
    assert ore16.index.tolist() == [g0, g0 + pd.Timedelta(days=1)]
    assert ore16.tolist() == [11 * 0.5, 21 * 0.5]


# ----------------------------------------------------------------------------- costi: swap e lotti

def test_notti_e_swap_triplo():
    lun, mer, ven = pd.Timestamp("2025-06-02"), pd.Timestamp("2025-06-04"), pd.Timestamp("2025-06-06")
    giorno = pd.Timedelta(days=1)
    assert sm.notti(lun, lun + giorno, 3) == 1
    assert sm.notti(mer, mer + giorno, 3) == 3
    assert sm.notti(mer, mer + giorno, 5) == 1
    assert sm.notti(ven, ven + 3 * giorno, 5) == 3          # indici e petrolio: il venerdì vale tre notti
    assert sm.notti(ven, ven + 3 * giorno, 3) == 1          # valute e metalli: il fine settimana è già nel mercoledì
    assert sm.notti(lun, lun + 7 * giorno, 3) == sm.notti(lun, lun + 7 * giorno, 5) == 7
    assert sm.notti(lun, lun, 3) == 0


def test_swap_per_lotto():
    oro = _spec()
    assert sm.swap_per_lotto(oro, 2000.0, 1.0) == pytest.approx(-52.8)       # punti x point x contratto
    assert sm.swap_per_lotto(oro, 2000.0, -0.5) == pytest.approx(33.3)
    indice = _spec("US500", contratto=1.0, swap_modo=6, swap_long=-7.0, swap_short=1.0, swap_triplo=5)
    assert sm.swap_per_lotto(indice, 6000.0, 1.0) == pytest.approx(-6000.0 * 7 / 100 / 360)
    assert sm.swap_per_lotto(indice, 6000.0, -1.0) == pytest.approx(6000.0 * 1 / 100 / 360)
    soldi = _spec(swap_modo=2, swap_long=-1.5)
    assert sm.swap_per_lotto(soldi, 123.0, 2.0) == -1.5
    assert sm.swap_per_lotto(_spec(swap_modo=0), 100.0, 1.0) == 0.0


def test_lotti_come_l_ea():
    s = _spec()
    assert sm.lotti_ea(0.0149, s) == 0.01
    assert sm.lotti_ea(0.03, s) == 0.03                      # niente errori di arrotondamento sul passo
    assert sm.lotti_ea(-0.257, s) == -0.25
    assert sm.lotti_ea(0.0099, s) == 0.0                     # sotto il lotto minimo: niente
    grosso = _spec(lotto_min=0.1, lotto_passo=0.1)
    assert sm.lotti_ea(0.19, grosso) == 0.1
    assert sm.lotti_ea(-0.05, grosso) == 0.0


def test_future_riconosciuto():
    assert _spec("NAS100", broker="NAS100.fs").future
    assert _spec("NAS100", broker="USTECH", descrizione="US Tech 100 Future").future
    assert not _spec("NAS100", broker="USTECH", descrizione="US Tech 100 Index").future


# ----------------------------------------------------------------------------- riassunto del target piccolo

def test_riassunto_piccole():
    t = pd.to_datetime(["2022-01-03 10:00", "2022-01-03 11:00", "2023-12-29 10:00", "2023-12-29 11:00",
                        "2024-01-02 10:00", "2025-01-02 10:00"])
    op = pd.DataFrame({"t": t, "costo": 2.0, "T": 10, "S": 80,
                       "lordo_buy": [10, -80, 10, 10, 10, 3], "lordo_sell": [-80, 10, 10, -80, -80, -3],
                       "esito_buy": [1, -1, 1, 1, 1, 0], "esito_sell": [-1, 1, 1, -1, -1, 0],
                       "trend": [1.0, -1.0, 1.0, np.nan, -1.0, 1.0]})
    r = sm.riassunto_piccole(op, valore_punto=0.5)
    dev = r[("dev", "casuale")]
    assert dev["operazioni"] == 4
    assert dev["vinte_pct"] == pytest.approx(100 * 5 / 8)
    assert dev["servono_pct"] == pytest.approx(100 * (80 + 2) / (10 + 80))
    assert dev["netto_medio"] == pytest.approx((-35 - 35 + 10 - 35) / 4 - 2)
    tr = r[("dev", "trend")]                                  # il giorno senza segnale non si conta
    assert tr["operazioni"] == 3 and tr["vinte_pct"] == pytest.approx(100.0)
    assert tr["netto_medio"] == pytest.approx(10 - 2)
    test = r[("test", "trend")]
    assert test["operazioni"] == 2 and test["aperte"] == pytest.approx(1.0)
    assert test["netto_anno_usd"] == pytest.approx(((-80 - 2) + (3 - 2)) * 0.5 / (366 / 365.25))


# ----------------------------------------------------------------------------- misure del conto

def test_misure_parte_dal_giorno_prima():
    idx = pd.to_datetime(["2023-12-28", "2023-12-29", "2024-01-02", "2024-01-03", "2024-02-01"])
    curva = pd.Series([100.0, 110.0, 99.0, 121.0, 132.0], index=idx)
    m = sm.misure(curva, "2024-01-01")                        # il 1° gennaio non c'è: si parte dal 29/12
    assert m["inizio"] == pd.Timestamp("2023-12-29")
    assert m["totale_pct"] == pytest.approx(20.0)
    assert m["calo_max_pct"] == pytest.approx(-10.0)
    assert m["fine_usd"] == 132.0
    assert m["mesi_positivi_pct"] == pytest.approx(100.0)
    tutto = sm.misure(curva)
    assert tutto["inizio"] == idx[0] and tutto["totale_pct"] == pytest.approx(32.0)


def test_anni():
    idx = pd.to_datetime(["2022-03-16", "2022-12-30", "2023-12-29", "2024-06-03"])
    a = sm.anni(pd.Series([100.0, 110.0, 99.0, 108.9], index=idx))
    assert a.index.tolist() == [2022, 2023, 2024]
    assert a.tolist() == pytest.approx([10.0, -10.0, 10.0])


# ----------------------------------------------------------------------------- il conto con l'EA TrendPortfolio

def _mercato(n=460, swap_modo=0, swap_long=0.0, lotto_min=0.01, seme=1):
    rng = np.random.default_rng(seme)
    giorni = pd.bdate_range("2024-01-01", periods=n)
    specs, chiusure, ore16 = {}, {}, {}
    for k, nome in enumerate(("AAA", "BBB")):
        r = 0.002 + 0.006 * rng.standard_normal(n)            # sale piano, con un po' di rumore
        prezzo = 100.0 * (1 + k) * np.exp(np.cumsum(r))
        chiusure[nome] = pd.Series(prezzo, index=giorni)
        ore16[nome] = pd.Series(prezzo * (1 - 0.001), index=giorni)
        specs[nome] = _spec(nome, broker=nome, point=0.01, contratto=10.0, lotto_min=lotto_min, lotto_passo=0.01,
                            swap_modo=swap_modo, swap_long=swap_long, swap_short=swap_long, spread_16=5.0)
    return {"specs": specs, "giorni": chiusure, "ore16": ore16}


def test_portafoglio_somma_dei_contributi():
    g = _mercato(swap_modo=2, swap_long=-0.05)
    r = sm.portafoglio(g, ["AAA", "BBB"], lotti_veri=False)
    assert r["curva"].iloc[0] == sm.CONTO
    assert r["curva"].iloc[-1] == pytest.approx(sm.CONTO + r["contrib"].to_numpy().sum())
    assert (r["costi"] > 0).all() and (r["swap"] < 0).all() and r["scambi"] > 0
    lordo = sm.portafoglio(g, ["AAA", "BBB"], lotti_veri=False, costo_x=0.0, swap=False)
    assert lordo["curva"].iloc[-1] > sm.CONTO                 # prezzi in salita: il trend guadagna
    assert (lordo["costi"] == 0).all() and (lordo["swap"] == 0).all()
    assert lordo["curva"].iloc[-1] > r["curva"].iloc[-1]


def test_portafoglio_lotto_minimo_troppo_grande():
    g = _mercato(lotto_min=50.0)                              # la posizione giusta è molto più piccola
    r = sm.portafoglio(g, ["AAA", "BBB"], lotti_veri=True)
    assert r["scambi"] == 0
    assert (r["curva"] == sm.CONTO).all()
    ideale = sm.portafoglio(g, ["AAA", "BBB"], lotti_veri=False)
    assert ideale["scambi"] > 0


def test_portafoglio_lotti_veri_sul_passo_del_broker():
    g = _mercato()
    r = sm.portafoglio(g, ["AAA", "BBB"], lotti_veri=True, p=Params(target_vol=0.08))
    assert r["scambi"] > 0
    assert r["curva"].iloc[-1] == pytest.approx(sm.CONTO + r["contrib"].to_numpy().sum())


# ----------------------------------------------------------------------------- testo del rapporto

@pytest.mark.parametrize("numero, prep, atteso", [
    ("86,5%", "da", "dall'86,5%"), ("90,4%", "a", "al 90,4%"), ("20%", "de", "del 20%"), ("5%", "il", "il 5%"),
    ("8%", "il", "l'8%"), ("11%", "da", "dall'11%"), ("1,5%", "a", "all'1,5%"), ("18%", "de", "del 18%"),
    ("110%", "il", "il 110%"), ("−45%", "da", "dal −45%"), ("+35%", "a", "al +35%"), ("80%", "a", "all'80%"),
])
def test_articoli_davanti_ai_numeri(numero, prep, atteso):
    assert sm._art(numero, prep) == atteso


def test_numeri_all_italiana():
    assert sm._n(12515.4) == "12.515"
    assert sm._n(-1404.2, 0, True) == "−1.404"
    assert sm._p(25.08) == "+25,1%"
    assert sm._p(86.5, 1, False) == "86,5%"
    assert math.isfinite(sm.CONTO)
