"""Scarica candele storiche dall'archivio pubblico di Binance (data.binance.vision).

Uso:
    python -m data.binance --market spot --symbol PAXGUSDT --interval 1m --start 2020-08 --end 2026-10
    python -m data.binance --market um   --symbol XAUUSDT  --interval 1m --start 2025-12 --end 2026-10

I file mensili (.zip) vengono salvati in data/raw/<market>/<symbol>/<interval>/ e possono
essere caricati con `load_klines(...)`, che restituisce un DataFrame indicizzato in UTC.

Note:
- PAXGUSDT (PAX Gold) e' un token coperto da oro fisico: segue l'oro spot ed e' un buon
  proxy per studi su XAUUSD, ma scambia anche nel weekend e ha liquidita'/spread diversi.
- XAUUSDT (perpetual USDT-M) e' disponibile solo da dicembre 2025.
"""
from __future__ import annotations

import argparse
import io
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

BASE = "https://data.binance.vision/data"
RAW_DIR = Path(__file__).resolve().parent / "raw"

KLINE_COLUMNS = [
    "open_time", "open", "high", "low", "close", "volume", "close_time",
    "quote_volume", "trades", "taker_buy_base", "taker_buy_quote", "ignore",
]


def _month_range(start: str, end: str) -> list[str]:
    months = pd.period_range(start=start, end=end, freq="M")
    return [str(m) for m in months]


def _market_path(market: str) -> str:
    if market == "spot":
        return "spot"
    if market in ("um", "cm"):
        return f"futures/{market}"
    raise ValueError(f"market sconosciuto: {market}")


def download(market: str, symbol: str, interval: str, start: str, end: str,
             retries: int = 4, verbose: bool = True) -> list[Path]:
    out_dir = RAW_DIR / market / symbol / interval
    out_dir.mkdir(parents=True, exist_ok=True)
    saved = []
    for month in _month_range(start, end):
        fname = f"{symbol}-{interval}-{month}.zip"
        dest = out_dir / fname
        if dest.exists() and dest.stat().st_size > 0:
            saved.append(dest)
            continue
        url = f"{BASE}/{_market_path(market)}/monthly/klines/{symbol}/{interval}/{fname}"
        for attempt in range(retries):
            try:
                with urllib.request.urlopen(url, timeout=60) as resp:
                    payload = resp.read()
                dest.write_bytes(payload)
                saved.append(dest)
                if verbose:
                    print(f"ok  {fname} ({len(payload) / 1e6:.1f} MB)")
                break
            except urllib.error.HTTPError as exc:
                if exc.code == 404:
                    if verbose:
                        print(f"--  {fname} non disponibile")
                    break
                time.sleep(2 ** attempt)
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                time.sleep(2 ** attempt)
        else:
            print(f"ERR {fname}: download fallito", file=sys.stderr)
    return saved


def _read_zip(path: Path) -> pd.DataFrame:
    with zipfile.ZipFile(path) as zf:
        name = zf.namelist()[0]
        raw = zf.read(name)
    first = raw[:200].decode("utf-8", errors="ignore")
    header = 0 if first.startswith("open_time") else None
    df = pd.read_csv(io.BytesIO(raw), header=header)
    df = df.iloc[:, :12]
    df.columns = KLINE_COLUMNS
    return df


def load_klines(market: str, symbol: str, interval: str,
                start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """Carica i .zip scaricati in un unico DataFrame OHLCV indicizzato per open_time (UTC)."""
    folder = RAW_DIR / market / symbol / interval
    files = sorted(folder.glob(f"{symbol}-{interval}-*.zip"))
    if not files:
        raise FileNotFoundError(f"nessun file in {folder}: esegui prima il download")
    frames = [_read_zip(f) for f in files]
    df = pd.concat(frames, ignore_index=True)
    ts = df["open_time"].astype("int64")
    # Dal 2025 Binance spot usa i microsecondi: normalizziamo a millisecondi.
    ts = np.where(ts > 10**14, ts // 1000, ts)
    df.index = pd.to_datetime(ts, unit="ms", utc=True)
    df.index.name = "time"
    df = df[["open", "high", "low", "close", "volume", "trades"]].astype(float)
    df = df[~df.index.duplicated(keep="first")].sort_index()
    if start:
        df = df[df.index >= pd.Timestamp(start, tz="UTC")]
    if end:
        df = df[df.index < pd.Timestamp(end, tz="UTC")]
    return df


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--market", default="spot", choices=["spot", "um", "cm"])
    ap.add_argument("--symbol", required=True)
    ap.add_argument("--interval", default="1d")
    ap.add_argument("--start", required=True, help="YYYY-MM")
    ap.add_argument("--end", required=True, help="YYYY-MM")
    args = ap.parse_args(argv)
    download(args.market, args.symbol.upper(), args.interval, args.start, args.end)


if __name__ == "__main__":
    main()
