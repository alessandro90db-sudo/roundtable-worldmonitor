"""Test del lettore dei file salvati dallo script MT5 EsportaDati.mq5 (research/mt5data.py)."""
import gzip
import io
import zipfile
import zlib

import numpy as np
import pandas as pd
import pytest

from research import mt5data

T0 = 29_000_000   # minuti dal 1970 (fine 2025)
BARRE = dict(minuti=[T0, T0 + 1, T0 + 2, T0 + 5],
             o=[265000, 265010, 265001, 265000],
             h=[265020, 265010, 265005, 265000],
             l=[264990, 265000, 265001, 264990],
             c=[265010, 265000, 265005, 264995],
             s=[25, 25, 30, 28])


def _testo(anno=2025, **kw):
    b = {**BARRE, **kw}
    return mt5data.codifica("XAUUSD", anno, "XAUUSD.r", 0.01, 2, *(np.array(b[k]) for k in ("minuti", "o", "h", "l", "c", "s")))


def _deflate_grezzo(dati: bytes) -> bytes:
    c = zlib.compressobj(6, zlib.DEFLATED, -15)
    return c.compress(dati) + c.flush()


def test_codifica_is_the_documented_format():
    # prima riga: valori assoluti (si parte dal minuto -1, prezzo 0, spread 0); poi solo differenze
    assert _testo().decode().splitlines() == [
        "# XAUUSD 2025 broker=XAUUSD.r point=0.01 digits=2 ora=server periodo=M1 formato=dt,o,h,l,c,s versione=2",
        f"{T0},265000,20,10,10,25",
        ",,,10,-10,",          # barra consecutiva, apre alla chiusura di prima, spread uguale
        ",1,4,,4,5",
        "2,-5,,10,-5,-2",      # mancano 2 minuti
    ]


def test_decodifica_gives_back_the_bars():
    info, b = mt5data.decodifica(_testo())
    assert info == {"simbolo": "XAUUSD", "anno": 2025, "broker": "XAUUSD.r", "point": 0.01, "digits": 2,
                    "ora": "server", "periodo": "M1", "formato": "dt,o,h,l,c,s", "versione": "2"}
    assert list(b.index.values.astype("datetime64[m]").astype(np.int64)) == BARRE["minuti"]
    for k in "ohlc":
        assert list(b[k]) == BARRE[k]
    assert list(b["spread"]) == BARRE["s"]


def test_file_della_versione_1_sono_barre_da_1_minuto():
    vecchio = _testo().replace(b" periodo=M1", b"").replace(b"versione=2", b"versione=1")
    info, b = mt5data.decodifica(vecchio)
    assert info["periodo"] == "M1" and info["versione"] == "1"
    assert list(b["c"]) == BARRE["c"]


def _testo_h1(anno=2025):
    ore = [T0 - T0 % 60 + 60 * k for k in (0, 1, 2, 5)]              # barre da 1 ora (in minuti dal 1970)
    return mt5data.codifica("SPFUT", anno, "S&P.fut", 0.01, 2, np.array(ore),
                            *(np.array(BARRE[k]) for k in ("o", "h", "l", "c", "s")), periodo="H1")


def test_barre_da_1_ora_in_h1z_e_csv(tmp_path):
    t = _testo_h1()
    assert t.decode().splitlines()[0].endswith("periodo=H1 formato=dt,o,h,l,c,s versione=2")
    assert t.decode().splitlines()[2].startswith("59,")             # un'ora dopo: 59 minuti "mancanti"
    with open(tmp_path / "SPFUT.h1z", "wb") as f:
        z = _deflate_grezzo(t)
        f.write(f"Z 2025 {len(t)} {len(z)}\n".encode() + z)
    (tmp_path / "SPFUT_H1_2025.csv").write_bytes(t)                    # stessi dati senza compressione
    (tmp_path / "XAUUSD_2025.csv").write_bytes(_testo())              # un file M1 nella stessa cartella
    a = mt5data.leggi_simbolo(tmp_path, "SPFUT", "H1")
    assert (a.broker, a.periodo, len(a.barre)) == ("S&P.fut", "H1", 4)
    assert (a.barre.index[1] - a.barre.index[0]) == pd.Timedelta(hours=1)
    (tmp_path / "SPFUT.h1z").unlink()
    b = mt5data.leggi_simbolo(tmp_path, "SPFUT", "H1")
    pd.testing.assert_frame_equal(a.barre, b.barre)
    assert mt5data.simboli_salvati(tmp_path, "H1") == ["SPFUT"]
    assert mt5data.simboli_salvati(tmp_path) == ["XAUUSD"]
    with pytest.raises(FileNotFoundError):
        mt5data.leggi_simbolo(tmp_path, "SPFUT")                       # non ci sono barre M1 di SPFUT
    (tmp_path / "SPFUT.m1z").write_bytes(f"P 2025 {len(t)} {len(t)}\n".encode() + t)
    with pytest.raises(ValueError):
        mt5data.leggi_simbolo(tmp_path, "SPFUT")                       # barre H1 in un file M1


def test_decomprimi_accepts_every_likely_mt5_format():
    testo = _testo() * 50
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("dati.csv", testo)
    for dati in (zlib.compress(testo), _deflate_grezzo(testo), gzip.compress(testo), zbuf.getvalue()):
        assert mt5data.decomprimi(dati, len(testo)) == testo
    with pytest.raises(ValueError):
        mt5data.decomprimi(b"non sono dati compressi")
    with pytest.raises(ValueError):
        mt5data.decomprimi(zlib.compress(testo), len(testo) + 1)


def test_leggi_simbolo_from_m1z_and_from_csv(tmp_path):
    t24 = _testo(2024, minuti=[m - 525_600 for m in BARRE["minuti"]])   # stesso giorno un anno prima
    t25 = _testo(2025)
    with open(tmp_path / "XAUUSD.m1z", "wb") as f:
        z = _deflate_grezzo(t24)
        f.write(f"Z 2024 {len(t24)} {len(z)}\n".encode() + z)
        f.write(f"P 2025 {len(t25)} {len(t25)}\n".encode() + t25)
    assert [(m, a) for m, a, _ in mt5data.blocchi(tmp_path / "XAUUSD.m1z")] == [("Z", 2024), ("P", 2025)]
    csv_dir = tmp_path / "csv"
    csv_dir.mkdir()
    (csv_dir / "XAUUSD_2025.csv").write_bytes(t25)
    (csv_dir / "XAUUSD_2024.csv").write_bytes(t24)
    a = mt5data.leggi_simbolo(tmp_path, "XAUUSD")
    b = mt5data.leggi_simbolo(csv_dir, "XAUUSD")
    assert (a.broker, a.point, a.digits) == ("XAUUSD.r", 0.01, 2)
    pd.testing.assert_frame_equal(a.barre, b.barre)
    assert len(a.barre) == 8 and a.barre.index.is_monotonic_increasing
    p = a.prezzi()
    assert p["open"].iloc[-1] == 2650.0 and p["low"].iloc[-1] == 2649.9 and p["spread_px"].iloc[-1] == 0.28
    assert mt5data.simboli_salvati(tmp_path) == ["XAUUSD"] and mt5data.simboli_salvati(csv_dir) == ["XAUUSD"]
    with open(tmp_path / "ROTTO.m1z", "wb") as f:
        f.write(f"Z 2025 {len(t25)} 999\n".encode() + b"troppo corto")
    with pytest.raises(ValueError):
        mt5data.leggi_simbolo(tmp_path, "ROTTO")


def test_leggi_info_keeps_the_latest_run_per_symbol(tmp_path):
    def info(nome, righe_simboli, generale):
        (tmp_path / nome).write_text(
            "[generale]\n" + generale + "\n\n[simboli]\nnostro,broker,point,barre,commissioni\n" + righe_simboli
            + "\n[spread_tick]\nsimbolo,ora,tick,media\nXAUUSD,3,10,25.5\n\n[tutti_i_simboli]\nnome,descrizione\nXAUUSD.r,Oro\n")
    info("info_20261201_1000.txt", "XAUUSD,XAUUSD.r,0.01,100,\nUSOIL,WTI,0.001,50,1.5\n", "versione=1\nnon_trovati=JPN225 ")
    info("info_20261202_0900.txt", "USOIL,USOUSD,0.001,70,0.5\n", "versione=1\nnon_trovati=")
    out = mt5data.leggi_info(tmp_path)
    assert [g["file_info"] for g in out["generale"]] == ["info_20261201_1000.txt", "info_20261202_0900.txt"]
    assert out["generale"][0]["non_trovati"] == "JPN225 "
    sim = out["simboli"].set_index("nostro")
    assert dict(sim["broker"]) == {"XAUUSD": "XAUUSD.r", "USOIL": "USOUSD"}
    assert sim.loc["USOIL", "barre"] == 70 and np.isnan(sim.loc["XAUUSD", "commissioni"])
    assert out["spread_tick"]["media"].tolist() == [25.5]


# ----------------------------------------------------------------------------- secondi (EsportaSecondi.mq5)

S0 = int(pd.Timestamp("2026-11-30 11:04:12").value // 1_000_000_000)   # secondi dal 1970 (ora del server)


def test_barre_da_1_secondo_in_s1z_un_giorno_per_blocco(tmp_path):
    sec = [S0, S0 + 1, S0 + 4]
    giorno1 = mt5data.codifica("XAUUSD", 20261130, "XAUUSD", 0.01, 2, np.array(sec),
                               np.array([365743, 365740, 365700]), np.array([365746, 365741, 365705]),
                               np.array([365736, 365720, 365690]), np.array([365740, 365725, 365691]),
                               np.array([16, 16, 20]), periodo="S1")
    assert giorno1.decode().splitlines()[0] == ("# XAUUSD 20261130 broker=XAUUSD point=0.01 digits=2 ora=server "
                                                "periodo=S1 formato=dt,o,h,l,c,s versione=2")
    assert giorno1.decode().splitlines()[2:] == [",,1,20,-15,", "2,-25,5,10,-9,4"]   # secondo dopo; 3 secondi vuoti
    d2 = S0 + 86_400
    giorno2 = mt5data.codifica("XAUUSD", 20261201, "XAUUSD", 0.01, 2, np.array([d2]), np.array([366000]),
                               np.array([366010]), np.array([365990]), np.array([366005]), np.array([18]),
                               periodo="S1")
    with open(tmp_path / "XAUUSD.s1z", "wb") as f:
        z = _deflate_grezzo(giorno1)
        f.write(f"Z 20261130 {len(giorno1)} {len(z)}\n".encode() + z)
        f.write(f"P 20261201 {len(giorno2)} {len(giorno2)}\n".encode() + giorno2)
    s = mt5data.leggi_simbolo(tmp_path, "XAUUSD", "S1")
    assert s.periodo == "S1" and len(s.barre) == 4
    assert list(s.barre.index) == [pd.Timestamp("2026-11-30 11:04:12"), pd.Timestamp("2026-11-30 11:04:13"),
                                   pd.Timestamp("2026-11-30 11:04:16"), pd.Timestamp("2026-12-01 11:04:12")]
    p = s.prezzi()
    assert p["high"].iloc[0] == 3657.46 and p["close"].iloc[2] == 3656.91 and p["spread_px"].iloc[3] == 0.18
    assert mt5data.simboli_salvati(tmp_path, "S1") == ["XAUUSD"]
    with pytest.raises(FileNotFoundError):
        mt5data.leggi_simbolo(tmp_path, "XAUUSD", "M1")   # i secondi non si leggono come barre da 1 minuto
