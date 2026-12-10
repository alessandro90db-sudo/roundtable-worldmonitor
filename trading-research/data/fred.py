"""Tassi d'interesse storici (mensili) dall'archivio pubblico FRED della Federal Reserve di St. Louis.

Servono a ricostruire gli swap del passato: lo swap di oggi del broker si sposta di quanto si è spostato il tasso
della valuta (o la differenza tra i tassi di una coppia di valute). Vedi research/largo.py.

    python -m data.fred            # scarica in data/raw/fred/ e scrive data/tassi.csv

Per ogni valuta un tasso a brevissimo termine (overnight o "call money"); dove la serie finisce prima di oggi si
continua con i movimenti di una seconda serie (stesso livello all'ultimo mese della prima), poi si tiene l'ultimo
valore. Per lo yuan c'è solo il tasso interbancario a 3 mesi; per il dollaro di Singapore nessuna serie (si usano gli
swap di oggi senza spostarli) e il dollaro di Hong Kong è agganciato al dollaro USA (si usa il tasso USA).
UST20 è il rendimento dei titoli di stato USA a 20 anni (le cedole dei fondi sui titoli a lunga scadenza).
"""
from __future__ import annotations

import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"
RAW = Path(__file__).resolve().parent / "raw" / "fred"
USCITA = Path(__file__).resolve().parent / "tassi.csv"

# valuta: (serie principale, serie per continuare dopo la sua fine o None)
SERIE = {
    "USD": ("FEDFUNDS", None),
    "EUR": ("IRSTCI01EZM156N", "ECBDFR"),
    "GBP": ("IUDSOIA", None),
    "JPY": ("IRSTCI01JPM156N", "IR3TIB01JPM156N"),
    "CHF": ("IRSTCI01CHM156N", "IR3TIB01CHM156N"),
    "CAD": ("IRSTCI01CAM156N", "IR3TIB01CAM156N"),
    "AUD": ("IRSTCI01AUM156N", "IR3TIB01AUM156N"),
    "NZD": ("IRSTCI01NZM156N", "IR3TIB01NZM156N"),
    "NOK": ("IRSTCI01NOM156N", "IR3TIB01NOM156N"),
    "SEK": ("IRSTCI01SEM156N", "IR3TIB01SEM156N"),
    "PLN": ("IRSTCI01PLM156N", "IR3TIB01PLM156N"),
    "MXN": ("IRSTCI01MXM156N", "IR3TIB01MXM156N"),
    "ZAR": ("IRSTCI01ZAM156N", "IR3TIB01ZAM156N"),
    "CNY": ("IR3TIB01CNM156N", None),
    "UST20": ("GS20", "DGS20"),
}
INIZIO = "2000-01"


def scarica(serie: str) -> Path:
    RAW.mkdir(parents=True, exist_ok=True)
    f = RAW / f"{serie}.csv"
    if not f.exists():
        for k in range(4):
            try:
                with urllib.request.urlopen(URL.format(serie), timeout=60) as r:
                    f.write_bytes(r.read())
                break
            except OSError:
                if k == 3:
                    raise
                time.sleep(2 ** k)
    return f


def mensile(serie: str) -> pd.Series:
    """Media del mese (le serie giornaliere hanno giorni vuoti, scritti come '.')."""
    d = pd.read_csv(scarica(serie), na_values=".")
    s = pd.Series(d.iloc[:, 1].to_numpy(float), index=pd.to_datetime(d.iloc[:, 0])).dropna()
    return s.groupby(s.index.to_period("M")).mean()


def unisci(principale: pd.Series, seconda: pd.Series | None, mesi: pd.PeriodIndex) -> pd.Series:
    """La prima serie; dopo la sua fine i movimenti della seconda; poi l'ultimo valore."""
    out = principale.copy()
    if seconda is not None and len(seconda) and seconda.index[-1] > out.index[-1]:
        fine = out.index[-1]
        base = seconda[seconda.index <= fine]
        if len(base):
            dopo = seconda[seconda.index > fine]
            out = pd.concat([out, out.iloc[-1] + (dopo - base.iloc[-1])])
    return out.reindex(mesi).ffill()


def costruisci(fine: str | None = None) -> pd.DataFrame:
    fine = fine or pd.Timestamp.today().strftime("%Y-%m")
    mesi = pd.period_range(INIZIO, fine, freq="M")
    cols = {}
    for valuta, (a, b) in SERIE.items():
        cols[valuta] = unisci(mensile(a), mensile(b) if b else None, mesi)
        time.sleep(0.5)
    t = pd.DataFrame(cols, index=mesi)
    t.index.name = "mese"
    return t.round(4)


def leggi(path: Path = USCITA) -> pd.DataFrame:
    t = pd.read_csv(path, index_col="mese")
    t.index = pd.PeriodIndex(t.index, freq="M")
    return t


def main() -> int:
    t = costruisci(sys.argv[1] if len(sys.argv) > 1 else None)
    t.to_csv(USCITA)
    print(f"{USCITA}: {len(t)} mesi, {t.index[0]} - {t.index[-1]}")
    print(t.iloc[[0, 96, 180, 264, -1]].to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
