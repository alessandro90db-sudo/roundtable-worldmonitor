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
        "# XAUUSD 2025 broker=XAUUSD.r point=0.01 digits=2 ora=server formato=dt,o,h,l,c,s versione=1",
        f"{T0},265000,20,10,10,25",
        ",,,10,-10,",          # barra consecutiva, apre alla chiusura di prima, spread uguale
        ",1,4,,4,5",
        "2,-5,,10,-5,-2",      # mancano 2 minuti
    ]


def test_decodifica_gives_back_the_bars():
    info, b = mt5data.decodifica(_testo())
    assert info == {"simbolo": "XAUUSD", "anno": 2025, "broker": "XAUUSD.r", "point": 0.01, "digits": 2,
                    "ora": "server", "formato": "dt,o,h,l,c,s", "versione": "1"}
    assert list(b.index.values.astype("datetime64[m]").astype(np.int64)) == BARRE["minuti"]
    for k in "ohlc":
        assert list(b[k]) == BARRE[k]
    assert list(b["spread"]) == BARRE["s"]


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
