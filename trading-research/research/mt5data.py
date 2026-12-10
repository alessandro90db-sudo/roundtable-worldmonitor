"""Legge i file salvati in MetaTrader 5 dallo script mt5/EsportaDati.mq5.

File dei prezzi, uno per simbolo della ricerca (XAUUSD, US500, SPFUT per "S&P.fut", ...) e per periodo
delle barre (M1 = 1 minuto, H1 = 1 ora, D1 = 1 giorno):
- compresso: ``<SIMBOLO>.m1z`` (o ``.h1z``, ``.d1z``), una fila di blocchi (uno per anno). Ogni blocco è
  una riga di testa ``"<modo> <anno> <byte del testo> <byte del blocco>\\n"`` seguita dai byte del
  blocco: modo ``Z`` = testo compresso con CryptEncode(CRYPT_ARCH_ZIP), modo ``P`` = testo non compresso;
- non compresso (se in MT5 la compressione non va): ``<SIMBOLO>_<anno>.csv`` (M1) oppure
  ``<SIMBOLO>_<PERIODO>_<anno>.csv``, un testo per anno.

Il testo di un anno ha una riga di commento (``# SIMBOLO ANNO broker=... point=... digits=...
periodo=...``) e poi una riga per ogni barra, ``dt,o,h,l,c,s`` (vedi :func:`codifica`). I file della
versione 1 dello script non hanno ``periodo``: sono barre da 1 minuto.

Lo script mt5/EsportaSecondi.mq5 salva barre da 1 secondo fatte dai tick (bid; spread dell'ultimo tick)
in ``<SIMBOLO>.s1z``, con lo stesso formato ma un blocco per giorno: al posto dell'anno c'è il giorno
(AAAAMMGG), ``periodo=S1`` e ``dt`` è in secondi.

Le caratteristiche dei simboli (costi, sessioni, spread dei tick, nomi del broker) sono nei file
``info_AAAAMMGG_HHMM.txt`` (uno per ogni volta che lo script è stato avviato).

Le ore sono quelle del server del broker, come in MT5.
"""
from __future__ import annotations

import io
import zipfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

COLONNE = ("dt", "o", "h", "l", "c", "s")
VERSIONE = "2"
PERIODI = {"S1": ".s1z", "M1": ".m1z", "H1": ".h1z", "D1": ".d1z"}


# ----------------------------------------------------------------------------- formato del testo

def dec(v: float) -> str:
    """Come Dec() nello script: 10 decimali, senza zeri finali (0.01, 0.00001, 100)."""
    s = f"{v:.10f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


def codifica(simbolo: str, anno: int, broker: str, point: float, digits: int,
             minuti: np.ndarray, o: np.ndarray, h: np.ndarray, l: np.ndarray, c: np.ndarray,
             s: np.ndarray, periodo: str = "M1") -> bytes:
    """Testo di un anno, identico a quello scritto da Codifica() nello script MT5.

    ``minuti`` = ora della barra in minuti dal 1970 (ora del server); prezzi in punti interi;
    ``s`` = spread della barra in punti. Una riga per barra, numeri interi, campo vuoto = 0:

    - dt = minuti dalla barra precedente meno 1 (vuoto se le barre sono consecutive)
    - o = apertura - chiusura precedente; h = massimo - apertura; l = apertura - minimo;
      c = chiusura - apertura
    - s = spread - spread precedente

    Prima della prima riga si parte da zero (minuto -1, prezzo 0, spread 0): così le somme
    cumulate ridanno i valori assoluti.
    """
    def f(v: int) -> str:
        return "" if v == 0 else str(v)

    righe = [f"# {simbolo} {anno} broker={broker} point={dec(point)} digits={digits} ora=server "
             f"periodo={periodo} formato=dt,o,h,l,c,s versione={VERSIONE}\n"]
    pt, pc, ps = -1, 0, 0
    for t_, o_, h_, l_, c_, s_ in zip(*(np.asarray(x, dtype=np.int64).tolist() for x in (minuti, o, h, l, c, s))):
        righe.append(f"{f(t_ - pt - 1)},{f(o_ - pc)},{f(h_ - o_)},{f(o_ - l_)},{f(c_ - o_)},{f(s_ - ps)}\n")
        pt, pc, ps = t_, c_, s_
    return "".join(righe).encode("ascii")


def testata(testo: bytes) -> dict:
    """Dati della riga ``# ...`` iniziale di un testo."""
    riga = testo[:testo.index(b"\n")].decode("ascii")
    parti = riga.lstrip("#").split()
    info: dict = {"simbolo": parti[0], "anno": int(parti[1])}
    for p in parti[2:]:
        k, _, v = p.partition("=")
        info[k] = v
    info["point"] = float(info["point"])
    info["digits"] = int(info["digits"])
    info.setdefault("periodo", "M1")
    return info


def decodifica(testo: bytes) -> tuple[dict, pd.DataFrame]:
    """Testo di un anno -> (testata, barre).

    Barre: indice ``time`` (ora del server), colonne ``o, h, l, c`` in punti interi e ``spread``
    in punti.
    """
    info = testata(testo)
    df = pd.read_csv(io.BytesIO(testo), comment="#", header=None, names=list(COLONNE), dtype="float64")
    v = {k: df[k].fillna(0).to_numpy(np.int64) for k in COLONNE}
    unita = np.cumsum(v["dt"] + 1) - 1          # minuti dal 1970 (secondi per le barre S1)
    c = np.cumsum(v["o"] + v["c"])
    o = c - v["c"]
    secondi = unita if info["periodo"] == "S1" else unita * 60
    barre = pd.DataFrame({"o": o, "h": o + v["h"], "l": o - v["l"], "c": c, "spread": np.cumsum(v["s"])},
                         index=pd.DatetimeIndex(pd.to_datetime(secondi, unit="s"), name="time"))
    return info, barre


# ----------------------------------------------------------------------------- compressione

def decomprimi(dati: bytes, attesi: int | None = None) -> bytes:
    """Decomprime un blocco fatto in MT5 con CryptEncode(CRYPT_ARCH_ZIP).

    Il formato preciso di MT5 non è documentato con certezza: si provano zlib (con intestazione),
    deflate grezzo, gzip e archivio zip. Con ``attesi`` si controlla anche la lunghezza del testo.
    """
    candidati = []
    if dati[:2] == b"PK":
        try:
            with zipfile.ZipFile(io.BytesIO(dati)) as z:
                candidati.append(z.read(z.namelist()[0]))
        except (zipfile.BadZipFile, IndexError, KeyError):
            pass
    for wbits in (15, -15, 31):
        try:
            d = zlib.decompressobj(wbits)
            out = d.decompress(dati) + d.flush()
        except zlib.error:
            continue
        if d.eof:
            candidati.append(out)
    for out in candidati:
        if attesi is None or len(out) == attesi:
            return out
    raise ValueError("blocco non decomprimibile: formato sconosciuto o file rovinato")


def blocchi(path: str | Path) -> list[tuple[str, int, bytes]]:
    """Blocchi di un file ``.m1z`` (o ``.h1z``, ``.d1z``): [(modo, anno, testo)]."""
    raw = Path(path).read_bytes()
    out, pos = [], 0
    while pos < len(raw):
        fine = raw.index(b"\n", pos)
        modo, anno, n_testo, n_blocco = raw[pos:fine].decode("ascii").split()
        pos = fine + 1
        blocco = raw[pos:pos + int(n_blocco)]
        if len(blocco) != int(n_blocco):
            raise ValueError(f"{path}: file troncato (anno {anno})")
        pos += int(n_blocco)
        testo = decomprimi(blocco, int(n_testo)) if modo == "Z" else blocco
        if len(testo) != int(n_testo):
            raise ValueError(f"{path}: lunghezza sbagliata (anno {anno})")
        out.append((modo, int(anno), testo))
    return out


# ----------------------------------------------------------------------------- lettura

@dataclass
class Serie:
    """Barre di un simbolo (da 1 minuto, 1 ora o 1 giorno), come salvate dal broker."""
    simbolo: str
    broker: str
    point: float
    digits: int
    barre: pd.DataFrame = field(repr=False)
    periodo: str = "M1"

    def prezzi(self) -> pd.DataFrame:
        """Barre con i prezzi veri (open, high, low, close) e lo spread in prezzo (spread_px)."""
        b = self.barre
        out = pd.DataFrame({k: (b[c] * self.point).round(self.digits) for k, c in
                            (("open", "o"), ("high", "h"), ("low", "l"), ("close", "c"))}, index=b.index)
        out["spread_px"] = (b["spread"] * self.point).round(self.digits)
        return out


def _csv(cartella: Path, simbolo: str, periodo: str) -> list[Path]:
    """File CSV di un simbolo per un periodo: ``X_2024.csv`` (M1) o ``X_H1_2024.csv``."""
    if periodo == "M1":
        return sorted(p for p in cartella.glob(f"{simbolo}_*.csv") if p.stem.rsplit("_", 1)[0] == simbolo)
    return sorted(cartella.glob(f"{simbolo}_{periodo}_*.csv"))


def testi(cartella: str | Path, simbolo: str, periodo: str = "M1") -> list[bytes]:
    """Tutti i testi annuali di un simbolo: dal file compresso se c'è, altrimenti dai .csv."""
    cartella = Path(cartella)
    z = cartella / f"{simbolo}{PERIODI[periodo]}"
    if z.exists():
        return [t for _, _, t in blocchi(z)]
    return [p.read_bytes() for p in _csv(cartella, simbolo, periodo)]


def leggi_simbolo(cartella: str | Path, simbolo: str, periodo: str = "M1") -> Serie:
    """Legge tutte le barre di un simbolo (tutti gli anni), in ordine di tempo."""
    parti, info = [], None
    for testo in testi(cartella, simbolo, periodo):
        i, b = decodifica(testo)
        chiave = (i["broker"], i["point"], i["digits"], i["periodo"])
        if info is not None and chiave != (info["broker"], info["point"], info["digits"], info["periodo"]):
            raise ValueError(f"{simbolo}: file di esportazioni diverse mescolati")
        if i["periodo"] != periodo:
            raise ValueError(f"{simbolo}: barre {i['periodo']} in un file {periodo}")
        info = i
        parti.append(b)
    if info is None:
        raise FileNotFoundError(f"nessun file {periodo} per {simbolo} in {cartella}")
    barre = pd.concat(parti).sort_index(kind="stable")
    barre = barre[~barre.index.duplicated(keep="last")]
    return Serie(simbolo, info["broker"], info["point"], info["digits"], barre, periodo)


def simboli_salvati(cartella: str | Path, periodo: str = "M1") -> list[str]:
    """Simboli della ricerca che hanno un file di prezzi del periodo nella cartella."""
    cartella = Path(cartella)
    nomi = {p.stem for p in cartella.glob(f"*{PERIODI[periodo]}")}
    for p in cartella.glob("*_*.csv"):
        parti = p.stem.split("_")
        if periodo == "M1" and len(parti) >= 2 and parti[-1].isdigit() and parti[-2] not in PERIODI:
            nomi.add("_".join(parti[:-1]))
        elif periodo != "M1" and len(parti) >= 3 and parti[-2] == periodo and parti[-1].isdigit():
            nomi.add("_".join(parti[:-2]))
    return sorted(nomi)


def _sezioni(testo: str) -> dict[str, list[str]]:
    sezioni: dict[str, list[str]] = {}
    nome = None
    for riga in testo.splitlines():
        if riga.startswith("[") and riga.endswith("]"):
            nome = riga[1:-1]
            sezioni[nome] = []
        elif nome is not None and riga.strip():
            sezioni[nome].append(riga)
    return sezioni


def leggi_info(cartella: str | Path) -> dict:
    """Unisce i file ``info_*.txt``: per ogni simbolo vale l'esportazione più recente.

    Ritorna ``{"generale": [dict per file], "simboli": DataFrame, "file": DataFrame,
    "sessioni": DataFrame, "spread_tick": DataFrame, "tutti_i_simboli": DataFrame}``.
    """
    generale, tabelle = [], {}
    for f in sorted(Path(cartella).glob("info_*.txt")):
        sez = _sezioni(f.read_bytes().decode("cp1252", errors="replace"))
        g = dict(r.split("=", 1) for r in sez.get("generale", []) if "=" in r)
        g["file_info"] = f.name
        generale.append(g)
        for nome, righe in sez.items():
            if nome == "generale" or not righe:
                continue
            df = pd.read_csv(io.StringIO("\n".join(righe)), dtype=str, keep_default_na=False)
            chiave = "nostro" if "nostro" in df.columns else ("simbolo" if "simbolo" in df.columns else None)
            if nome in tabelle and chiave is not None:
                vecchio = tabelle[nome]
                df = pd.concat([vecchio[~vecchio[chiave].isin(df[chiave])], df], ignore_index=True)
            tabelle[nome] = df
    num = {"simboli": ["cifre", "point", "tick_size", "tick_value", "contratto", "calcolo", "lotto_min",
                       "lotto_passo", "lotto_max", "swap_modo", "swap_long", "swap_short", "swap_triplo",
                       "spread_ora", "stop_livello", "margine_1_lotto", "bid", "ask", "barre", "commissioni",
                       "lotti_storico", "deal_storico"],
           "file": ["anno", "barre", "byte_testo", "byte_file"],
           "sessioni": ["giorno"],
           "spread_tick": ["ora", "tick", "media", "mediana", "p90", "massimo", "barre", "media_barre"]}
    for nome, colonne in num.items():
        if nome in tabelle:
            for c in colonne:
                if c in tabelle[nome].columns:
                    tabelle[nome][c] = pd.to_numeric(tabelle[nome][c].replace("", np.nan))
    return {"generale": generale, **tabelle}
