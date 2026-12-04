"""Esegue la LOGICA dell'EA TargetPiccolo_Ritracciamento in un mini-simulatore C++ e la confronta con Python.

Il file .mq5 viene tradotto in C++ (come in mql5_syntax_check.py) e collegato a un piccolo
"server" che gli passa i prezzi dell'oro tick per tick (4 per candela da 1 minuto, spread zero,
periodo XAUUSDT da dicembre 2025), esegue i target sul server e costruisce le candele da 1 ora
e da 1 minuto. Poi controlla che:
  1. ingressi, uscite al target e uscite sul rimbalzo siano identici, operazione per operazione,
     a una versione Python delle stesse regole (solo buy, solo sell, buy e sell, trend, casuale,
     limite di operazioni aperte);
  2. dopo un riavvio a metà ora l'EA ricostruisca il prezzo peggiore dallo storico a 1 minuto
     e faccia esattamente le stesse operazioni;
  3. su un conto netting o con parametri sbagliati l'EA non parta.

Non sostituisce lo Strategy Tester di MT5: spread, slittamenti e tick veri mancano.

    python mt5/tools/ea_ritracciamento_test.py
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from mt5.tools.mql5_syntax_check import translate  # noqa: E402

EA = ROOT / "mt5" / "TargetPiccolo_Ritracciamento.mq5"
STORIA_GIORNI = 60            # storico prima del periodo di prova: serve alla media del trend
COSTO = 0.20                  # $ per oncia andata e ritorno, come nello studio
# stessi calcoli dell'EA (InpTargetPips * InpPipSize, ...), per avere gli stessi numeri al bit
T_EA = 12.0 * 0.10
A_EA = 100.0 * 0.10
R_EA = 50.0 / 100.0
FINESTRA_MIN = 5
TREND_ORE = 480

RUNTIME = r'''
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <fstream>
#include <iostream>
#include <algorithm>
struct Pos { ulong ticket; int type; double vol; double open; double tp; datetime time; long i_in; ulong magic; };
struct Fatto { ulong ticket; int dir; long i_in; double p_in; long i_out; double p_out; int how; };
static std::vector<long long> R_t;        // secondi
static std::vector<double> R_px;
static std::vector<unsigned char> R_gap;
static std::vector<long> R_bar;           // primo tick di ogni ora
static long R_i = 0, R_kb = 0, R_rebuilt = 0;
static std::vector<Pos> R_pos;
static std::vector<Fatto> R_done;
static long R_sel = -1;
static ulong R_ticket = 1, R_last = 0, R_magic = 0;
static uint R_ret = 10009, R_seed = 1;
static bool R_hedge = true;

static double R_P() { return R_px[R_i]; }
static void R_record(const Pos& p, double price, int how) {
  R_done.push_back({p.ticket, p.type == 0 ? 1 : -1, p.i_in, p.open, R_i, price, how}); }

double SymbolInfoDouble(const string& s, ENUM_SYMBOL_INFO_DOUBLE p) {
  switch (p) { case SYMBOL_BID: case SYMBOL_ASK: return R_P(); case SYMBOL_VOLUME_MIN: return 0.01;
    case SYMBOL_VOLUME_STEP: return 0.01; case SYMBOL_VOLUME_MAX: return 100.0; case SYMBOL_POINT: return 0.01;
    default: return 0.0; } }
long SymbolInfoInteger(const string& s, ENUM_SYMBOL_INFO_INTEGER p) { return p == SYMBOL_DIGITS ? 2 : 0; }
bool SymbolInfoTick(const string& s, MqlTick& t) { t.time = R_t[R_i]; t.bid = t.ask = t.last = R_P(); t.volume = 1; return true; }
long AccountInfoInteger(ENUM_ACCOUNT_INFO_INTEGER p) {
  if (p == ACCOUNT_MARGIN_MODE) return R_hedge ? ACCOUNT_MARGIN_MODE_RETAIL_HEDGING : ACCOUNT_MARGIN_MODE_RETAIL_NETTING;
  return 12345; }
int PositionsTotal() { return (int)R_pos.size(); }
ulong PositionGetTicket(int i) { if (i < 0 || i >= (int)R_pos.size()) return 0; R_sel = i; return R_pos[i].ticket; }
string PositionGetString(ENUM_POSITION_PROPERTY_STRING p) { return _Symbol; }
long PositionGetInteger(ENUM_POSITION_PROPERTY_INTEGER p) { const Pos& q = R_pos[R_sel];
  if (p == POSITION_MAGIC) return (long)q.magic; if (p == POSITION_TYPE) return q.type;
  if (p == POSITION_TICKET) return (long)q.ticket; return q.time; }
double PositionGetDouble(ENUM_POSITION_PROPERTY_DOUBLE p) { const Pos& q = R_pos[R_sel];
  if (p == POSITION_PRICE_OPEN) return q.open; if (p == POSITION_VOLUME) return q.vol;
  return (R_P() - q.open) * (q.type == 0 ? 1 : -1) * q.vol * 100.0; }
int CopyOpen(const string& s, ENUM_TIMEFRAMES tf, int start, int count, MqlArray<double>& out) {
  if (tf != PERIOD_H1) return -1;
  long last = R_kb - start; if (last < 0) return -1;
  long first = std::max(0L, last - count + 1); out.v.resize(last - first + 1);
  for (long q = first; q <= last; q++) out.v[q - first] = R_px[R_bar[q]];
  return (int)(last - first + 1); }
// candele da 1 minuto (sul bid; qui spread zero) con i tick fino a quello corrente compreso
static int R_m1(datetime from, datetime to, MqlArray<double>* hi, MqlArray<double>* lo, MqlArray<int>* sp) {
  R_rebuilt++;
  long j = std::lower_bound(R_t.begin(), R_t.begin() + R_i + 1, (long long)from) - R_t.begin();
  std::vector<double> H, L; long long cur = -1;
  for (; j <= R_i; j++) {
    long long m = R_t[j] / 60; if (m * 60 > to) break;
    double p = R_px[j];
    if (m != cur) { cur = m; H.push_back(p); L.push_back(p); }
    else { H.back() = std::max(H.back(), p); L.back() = std::min(L.back(), p); } }
  if (hi) hi->v.assign(H.begin(), H.end());
  if (lo) lo->v.assign(L.begin(), L.end());
  if (sp) sp->v.assign(H.size(), 0);
  return (int)H.size(); }
int CopyHigh(const string& s, ENUM_TIMEFRAMES tf, datetime from, datetime to, MqlArray<double>& out) {
  return tf == PERIOD_M1 ? R_m1(from, to, &out, nullptr, nullptr) : -1; }
int CopyLow(const string& s, ENUM_TIMEFRAMES tf, datetime from, datetime to, MqlArray<double>& out) {
  return tf == PERIOD_M1 ? R_m1(from, to, nullptr, &out, nullptr) : -1; }
int CopySpread(const string& s, ENUM_TIMEFRAMES tf, datetime from, datetime to, MqlArray<int>& out) {
  R_rebuilt--; return tf == PERIOD_M1 ? R_m1(from, to, nullptr, nullptr, &out) : -1; }
datetime iTime(const string& s, ENUM_TIMEFRAMES tf, int shift) { return (R_t[R_i] / 3600) * 3600; }
datetime TimeCurrent() { return R_t[R_i]; }
string TimeToString(datetime t, int mode) { time_t tt = (time_t)t; struct tm g; gmtime_r(&tt, &g); char b[32];
  std::strftime(b, sizeof b, "%Y.%m.%d %H:%M", &g); return b; }
int MathRand() { return std::rand() & 0x7fff; }
void MathSrand(uint seed) { std::srand(seed); }
uint GetTickCount() { return R_seed; }
string DoubleToString(double v, int digits) { char b[64]; std::snprintf(b, 64, "%.*f", digits, v); return b; }
double NormalizeDouble(double v, int digits) { double m = std::pow(10.0, digits); return std::round(v * m) / m; }
double MathAbs(double x) { return std::fabs(x); }
double MathMax(double a, double b) { return a > b ? a : b; }
double MathMin(double a, double b) { return a < b ? a : b; }
double MathFloor(double x) { return std::floor(x); }

static void R_open(int type, double vol, double tp) {
  Pos p{R_ticket++, type, vol, R_P(), tp, (datetime)R_t[R_i], R_i, R_magic};
  R_pos.push_back(p); R_last = p.ticket; R_ret = 10009; }
void CTrade::SetExpertMagicNumber(ulong m) { R_magic = m; }
void CTrade::SetDeviationInPoints(ulong d) {}
bool CTrade::SetTypeFillingBySymbol(const string& s) { return true; }
bool CTrade::Buy(double vol, const string& s, double price, double sl, double tp, const string& c) { R_open(0, vol, tp); return true; }
bool CTrade::Sell(double vol, const string& s, double price, double sl, double tp, const string& c) { R_open(1, vol, tp); return true; }
bool CTrade::PositionClose(ulong t, ulong dev) {
  for (size_t k = 0; k < R_pos.size(); k++) if (R_pos[k].ticket == t) {
    R_record(R_pos[k], R_P(), 2); R_pos.erase(R_pos.begin() + k); R_ret = 10009; return true; }
  R_ret = 10013; return false; }
uint CTrade::ResultRetcode() const { return R_ret; }
string CTrade::ResultRetcodeDescription() const { return R_ret == 10009 ? "done" : "invalid request"; }
ulong CTrade::ResultOrder() const { return R_last; }

// target sul server: prima che l'EA veda il tick; nei gap al prezzo del tick
static void R_server() {
  double P = R_P(); bool g = R_gap[R_i] != 0;
  for (size_t k = 0; k < R_pos.size();) {
    const Pos& p = R_pos[k];
    bool hit = p.tp > 0 && (p.type == 0 ? P >= p.tp : P <= p.tp);
    if (hit) { R_record(p, g ? P : p.tp, 1); R_pos.erase(R_pos.begin() + k); } else k++; } }
'''

MAIN = r'''
template <typename T> static std::vector<T> R_read(const std::string& f) {
  std::ifstream in(f, std::ios::binary); std::vector<T> v; T x;
  while (in.read((char*)&x, sizeof x)) v.push_back(x); return v; }
int main(int argc, char** argv) {
  std::string pre = argv[1]; long start = std::atol(argv[2]); R_hedge = std::atoi(argv[3]) == 1;
  R_seed = (uint)std::atol(argv[4]);
  R_t = R_read<long long>(pre + ".t"); R_px = R_read<double>(pre + ".px"); R_gap = R_read<unsigned char>(pre + ".gap");
  std::vector<long long> rs; if (argc > 5) rs = R_read<long long>(argv[5]);
  long n = (long)R_px.size();
  for (long j = 0; j < n; j++) if (j == 0 || R_t[j] / 3600 != R_t[j - 1] / 3600) R_bar.push_back(j);
  R_i = start; R_kb = 0;
  while (R_kb + 1 < (long)R_bar.size() && R_bar[R_kb + 1] <= R_i) R_kb++;
  int rc = OnInit();
  if (rc != INIT_SUCCEEDED) { std::cout << "INIT " << rc << "\n"; return 3; }
  size_t r = 0; long riavvii = 0;
  for (R_i = start; R_i < n; R_i++) {
    while (R_kb + 1 < (long)R_bar.size() && R_bar[R_kb + 1] <= R_i) R_kb++;
    while (r < rs.size() && rs[r] < R_i) r++;
    if (r < rs.size() && rs[r] == R_i) { OnDeinit(1); if (OnInit() != INIT_SUCCEEDED) return 5; riavvii++; }
    R_server();
    OnTick();
  }
  R_i = n - 1;
  for (auto& p : R_pos) R_done.push_back({p.ticket, p.type == 0 ? 1 : -1, p.i_in, p.open, -1, R_px[n - 1], 0});
  std::printf("ticket,dir,i_in,p_in,i_out,p_out,how\n");
  for (auto& d : R_done) std::printf("%lu,%d,%ld,%.17g,%ld,%.17g,%d\n", (unsigned long)d.ticket, d.dir, d.i_in, d.p_in,
                                     d.i_out, d.p_out, d.how);
  std::printf("# riavvii %ld ricostruzioni %ld\n", riavvii, R_rebuilt);
  return 0;
}
'''


def build(inputs: dict[str, str], workdir: Path, name: str) -> Path:
    src = EA.read_text(encoding="utf-8")
    for key, value in inputs.items():
        src, k = re.subn(rf"(input\s+\w+\s+{key}\s*=\s*)[^;]+;", rf"\g<1>{value};", src)
        assert k == 1, key
    cpp = translate(src)
    # le dichiarazioni dello stub diventano implementazioni subito dopo la classe CTrade
    stub_end = cpp.index("class CTrade")
    body_start = cpp.index("};", stub_end) + 2
    cpp = cpp[:body_start] + RUNTIME + cpp[body_start:] + MAIN
    f = workdir / f"{name}.cpp"
    f.write_text(cpp, encoding="utf-8")
    exe = workdir / name
    res = subprocess.run(["g++", "-std=c++17", "-O2", "-w", "-o", str(exe), str(f)], capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stderr[:4000])
        raise SystemExit("compilazione del simulatore fallita")
    return exe


def run(exe: Path, pre: Path, start: int, hedging: bool = True, seed: int = 7,
        restarts: Path | None = None) -> tuple[int, str]:
    cmd = [str(exe), str(pre), str(start), "1" if hedging else "0", str(seed)]
    if restarts is not None:
        cmd.append(str(restarts))
    res = subprocess.run(cmd, capture_output=True, text=True)
    return res.returncode, res.stdout


def parse(out: str) -> tuple[pd.DataFrame, dict]:
    lines = out.splitlines()
    meta = {}
    for ln in lines:
        if ln.startswith("#"):
            w = ln[1:].split()
            meta.update({w[k]: int(w[k + 1]) for k in range(0, len(w) - 1, 2)})
    df = pd.read_csv(StringIO("\n".join(ln for ln in lines if not ln.startswith("#"))))
    return df.sort_values(["i_in", "dir"], kind="stable").reset_index(drop=True), meta


# ----------------------------------------------------------------------------- versione Python

@njit(cache=True)
def uscite(px, gap, ii, dd, T, A, R, al_livello):
    """Uscita di ogni operazione come la gestiscono server ed EA: (indice, prezzo, 1 target / 2 rimbalzo / 0 aperta).

    Target sul server a NormalizeDouble(entrata +- T, 2), eseguito prima dell'EA, al suo prezzo
    (nei gap al prezzo del tick). L'EA segue il prezzo peggiore dall'apertura e, se è andata
    contro di almeno A, chiude a mercato quando il prezzo torna a peggiore + R (entrata - peggiore).
    Con al_livello la chiusura sul rimbalzo avviene al livello esatto, come nello studio.
    """
    m = ii.size
    xo = np.full(m, -1, np.int64)
    xp = np.full(m, px[px.size - 1])
    how = np.zeros(m, np.int64)
    for q in range(m):
        i = ii[q]
        d = dd[q]
        e = px[i]
        tp = np.floor((e + d * T) * 100.0 + 0.5) / 100.0
        w = e
        for j in range(i + 1, px.size):
            P = px[j]
            if (d > 0 and P >= tp) or (d < 0 and P <= tp):
                xo[q] = j
                xp[q] = P if gap[j] else tp
                how[q] = 1
                break
            if d > 0:
                if P < w:
                    w = P
                if w <= e - A and P >= w + R * (e - w):
                    xo[q] = j
                    xp[q] = (w + R * (e - w)) if (al_livello and not gap[j]) else P
                    how[q] = 2
                    break
            else:
                if P > w:
                    w = P
                if w >= e + A and P <= w - R * (w - e):
                    xo[q] = j
                    xp[q] = (w - R * (w - e)) if (al_livello and not gap[j]) else P
                    how[q] = 2
                    break
    return xo, xp, how


@njit(cache=True)
def trend(opens, kbs, n):
    """Come DirezioneTrend: apertura dell'ora contro la media delle ultime n aperture (sommate in ordine)."""
    out = np.zeros(kbs.size, np.int64)
    for q in range(kbs.size):
        k = kbs[q]
        if k + 1 < n:
            continue
        s = 0.0
        for i in range(k - n + 1, k + 1):
            s += opens[i]
        media = s / n
        p = opens[k]
        out[q] = 1 if p > media else (-1 if p < media else 0)
    return out


def hour_bars(t: np.ndarray) -> np.ndarray:
    hr = t // 3600
    return np.r_[0, np.flatnonzero(np.diff(hr)) + 1].astype(np.int64)


def entry_bars(t: np.ndarray, bars: np.ndarray, start: int) -> np.ndarray:
    """Ore in cui l'EA prova a entrare: dopo quella dell'avvio, primo tick entro FINESTRA_MIN minuti."""
    kb0 = int(np.searchsorted(bars, start, side="right")) - 1
    kbs = np.arange(kb0 + 1, bars.size)
    late = t[bars[kbs]] - (t[bars[kbs]] // 3600) * 3600
    return kbs[late <= FINESTRA_MIN * 60]


def cap_filter(ii: np.ndarray, xo: np.ndarray, cap: int) -> np.ndarray:
    """Come InpMaxAperte: niente ingresso se al tick dell'ora sono gia' aperte cap operazioni."""
    keep = np.zeros(ii.size, bool)
    open_exits: list[int] = []
    for q in range(ii.size):
        i = int(ii[q])
        open_exits = [x for x in open_exits if x == -1 or x > i]
        if len(open_exits) < cap:
            keep[q] = True
            open_exits.append(int(xo[q]))
    return keep


def compare(ea: pd.DataFrame, ii: np.ndarray, dd: np.ndarray, px: np.ndarray, gap: np.ndarray) -> tuple[bool, int]:
    o = np.lexsort((dd, ii))
    ii, dd = ii[o], dd[o]
    xo, xp, how = uscite(px, gap, ii, dd.astype(np.float64), T_EA, A_EA, R_EA, False)
    if len(ea) != ii.size:
        return False, abs(len(ea) - ii.size)
    bad = ((ea["i_in"].to_numpy() != ii) | (ea["dir"].to_numpy() != dd) | (ea["i_out"].to_numpy() != xo)
           | (np.abs(ea["p_out"].to_numpy() - xp) > 1e-9) | (ea["how"].to_numpy() != how)
           | (np.abs(ea["p_in"].to_numpy() - px[ii]) > 1e-9))
    return not bad.any(), int(bad.sum())


def money(ea: pd.DataFrame) -> float:
    return float((ea["dir"] * (ea["p_out"] - ea["p_in"])).sum() - COSTO * len(ea))


def _n(x: float) -> str:
    return f"{x:+,.0f}".replace(",", ".")


def describe(ea: pd.DataFrame) -> str:
    c = ea["how"].value_counts()
    return (f"{len(ea)} operazioni: {c.get(1, 0)} al target, {c.get(2, 0)} sul rimbalzo, "
            f"{c.get(0, 0)} ancora aperte, risultato {_n(money(ea))} $")


# ----------------------------------------------------------------------------- prova

def main(g: dict | None = None) -> int:
    from research.ingressi import _sign, _sma, hours, universe
    from research.recovery import SPLICE, load_gold

    if g is None:
        g = load_gold()
    s0 = pd.Timestamp(SPLICE, tz="UTC")
    a = int(np.searchsorted(g["t"], (s0 - pd.Timedelta(days=STORIA_GIORNI)).value // 10**6))
    s = int(np.searchsorted(g["t"], s0.value // 10**6))
    t = (g["t"][a:] // 1000).astype(np.int64)
    px = np.round(g["px"][a:], 2)                 # prezzi a 2 decimali, come sul conto
    gap = g["gap"][a:].astype(bool)
    start = s - a
    bars = hour_bars(t)
    kbs = entry_bars(t, bars, start)
    ii_all = bars[kbs]
    ok = True
    with tempfile.TemporaryDirectory() as td:
        wd = Path(td)
        pre = wd / "prezzi"
        t.tofile(str(pre) + ".t")
        px.tofile(str(pre) + ".px")
        gap.astype(np.uint8).tofile(str(pre) + ".gap")
        print(f"Periodo di prova: {pd.Timestamp(t[start], unit='s'):%d/%m/%Y} - {pd.Timestamp(t[-1], unit='s'):%d/%m/%Y}, "
              f"{_n(t.size - start)[1:]} tick, {_n(kbs.size)[1:]} ore con ingresso")

        def check(nome: str, ea: pd.DataFrame, ii: np.ndarray, dd: np.ndarray) -> pd.DataFrame:
            nonlocal ok
            same, nbad = compare(ea, ii, dd, px, gap)
            ok &= same
            print(f"[{nome}] {describe(ea)}; identiche alla versione Python: {'sì' if same else f'NO ({nbad})'}")
            return ea

        outs = {}
        for nome, inp, dirs in (("solo buy", "DIR_SOLO_BUY", (1,)), ("solo sell", "DIR_SOLO_SELL", (-1,)),
                                ("buy e sell", "DIR_BUY_SELL", (1, -1))):
            exe = build({"InpDirezione": inp}, wd, nome.replace(" ", "_"))
            rc, out = run(exe, pre, start)
            ea, _ = parse(out)
            outs[nome] = (exe, out)
            ii = np.concatenate([ii_all] * len(dirs))
            dd = np.concatenate([np.full(ii_all.size, d) for d in dirs])
            check(nome, ea, ii, dd)

        # trend: stessa direzione della versione Python (stessa media) e, quasi sempre, dello studio
        exe = build({"InpDirezione": "DIR_TREND"}, wd, "trend")
        ea, _ = parse(run(exe, pre, start)[1])
        dt = trend(px[bars], kbs, TREND_ORE)
        check("trend 480 ore", ea, ii_all[dt != 0], dt[dt != 0])
        H = hours(g)
        P = g["px"][H]
        d_studio = _sign(P - _sma(P, TREND_ORE))
        rows = np.searchsorted(H, ea["i_in"].to_numpy() + a)
        found = H[np.minimum(rows, H.size - 1)] == ea["i_in"].to_numpy() + a
        uguali = float(np.mean(d_studio[rows[found]] == ea["dir"].to_numpy()[found]))
        print(f"           direzione uguale a quella dello studio (prezzi non arrotondati) nel "
              f"{100 * uguali:.1f}% delle ore".replace(".", ","))
        ok &= found.all() and uguali > 0.99

        # casuale: un'operazione per ora, circa metà buy, uscite giuste per la direzione scelta
        exe = build({"InpDirezione": "DIR_CASUALE"}, wd, "casuale")
        ea, _ = parse(run(exe, pre, start)[1])
        quota = float((ea["dir"] > 0).mean())
        una = len(ea) == ii_all.size and (np.sort(ea["i_in"].to_numpy()) == ii_all).all()
        ok &= una and 0.45 < quota < 0.55
        check("casuale", ea, ea["i_in"].to_numpy(), ea["dir"].to_numpy())
        print(f"           una per ora: {'sì' if una else 'NO'}, buy {100 * quota:.0f}%")

        # limite di operazioni aperte insieme
        exe = build({"InpDirezione": "DIR_SOLO_SELL", "InpMaxAperte": "2"}, wd, "limite")
        ea, _ = parse(run(exe, pre, start)[1])
        dd = -np.ones(ii_all.size, np.int64)
        xo, _, _ = uscite(px, gap, ii_all, dd.astype(np.float64), T_EA, A_EA, R_EA, False)
        keep = cap_filter(ii_all, xo, 2)
        check("solo sell, massimo 2 aperte", ea, ii_all[keep], dd[keep])

        # riavvii a metà ora: il prezzo peggiore va ricostruito dallo storico e tutto resta uguale
        exe, out0 = outs["buy e sell"]
        rs = np.flatnonzero((t % 3600 == 1800) & ((t // 3600) % 5 == 0))
        rs = rs[rs > start].astype(np.int64)
        rs.tofile(str(wd / "riavvii.bin"))
        rc, out1 = run(exe, pre, start, restarts=wd / "riavvii.bin")
        _, meta = parse(out1)
        same = rc == 0 and out1.split("#")[0] == out0.split("#")[0]
        ok &= same and meta.get("riavvii", 0) > 100 and meta.get("ricostruzioni", 0) > 100
        print(f"[riavvii] {meta.get('riavvii', 0)} riavvii a metà ora, {meta.get('ricostruzioni', 0)} prezzi peggiori "
              f"ricostruiti dalle candele da 1 minuto: operazioni identiche: {'sì' if same else 'NO'}")

        # conto netting e parametri sbagliati: l'EA non deve partire
        rc, out = run(exe, pre, start, hedging=False)
        netting = rc == 3 and out.strip() == "INIT 1"
        exe = build({"InpRecuperoPct": "150.0"}, wd, "parametri")
        rc, out = run(exe, pre, start)
        param = rc == 3 and out.strip() == "INIT 2"
        ok &= netting and param
        print(f"[conto netting] l'EA si ferma all'avvio: {'sì' if netting else 'NO'}; "
              f"[recupero 150%] si ferma all'avvio: {'sì' if param else 'NO'}")

        # confronto con lo studio (prezzi non arrotondati, chiusura sul rimbalzo al livello esatto)
        Hs = ii_all + a
        _, xp_s, _ = universe(g["px"], g["gap"], Hs, 12 * 0.10, 100 * 0.10, 0.5)
        Ps = g["px"][Hs]
        studio = np.column_stack([xp_s[:, 0] - Ps, Ps - xp_s[:, 1]]) - COSTO
        for nome, col, d in (("solo buy", 0, 1.0), ("solo sell", 1, -1.0)):
            ea, _ = parse(outs[nome][1])
            _, xpl, _ = uscite(px, gap, ii_all, np.full(ii_all.size, d), T_EA, A_EA, R_EA, True)
            liv = float((d * (xpl - px[ii_all])).sum() - COSTO * ii_all.size)
            st = float(studio[:, col].sum())
            ok &= abs(liv - st) < 0.01 * abs(st) + 10
            print(f"[{nome}] nel simulatore {_n(money(ea))} $; chiudendo sul rimbalzo al livello esatto {_n(liv)} $, "
                  f"nello studio {_n(st)} $")
        print("           (qui i tick sono 4 al minuto e spesso superano il livello di molti pip: con i tick veri "
              "l'EA chiude vicino al livello, come nello studio)")
    print("ESITO:", "OK" if ok else "DA CONTROLLARE")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
