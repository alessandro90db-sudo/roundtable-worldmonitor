"""Esegue la LOGICA dell'EA TrendPortfolio in un mini-simulatore C++ e la confronta con Python.

Il file .mq5 viene tradotto in C++ (come in mql5_syntax_check.py) e collegato a una
implementazione funzionante delle API usate (prezzi giornalieri, posizioni hedging/netting,
CTrade, equity, variabili globali). Poi:
  1. confronta i pesi decisi dall'EA con quelli della versione Python (research/trend_portfolio.py);
  2. controlla che la protezione chiuda tutto e si fermi ai limiti.

Non sostituisce lo Strategy Tester di MT5 (niente spread, swap, sessioni reali), ma verifica
che i calcoli dell'EA siano quelli previsti.

    python mt5/tools/ea_logic_test.py
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from mt5.tools.mql5_syntax_check import translate  # noqa: E402

EA = ROOT / "mt5" / "TrendPortfolio_PropGuard.mq5"
SYMBOLS = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "LTCUSDT", "PAXGUSDT", "SOLUSDT", "LINKUSDT"]

RUNTIME = r'''
#include <map>
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <fstream>
#include <sstream>
#include <iostream>
#include <algorithm>
struct Pos { ulong ticket; std::string sym; int type; double vol; double open; ulong magic; };
static std::vector<Pos> R_pos;
static double R_balance = 100000.0;
static datetime R_now = 0;
static std::map<std::string, std::vector<double>> R_close;
static std::vector<datetime> R_dates;
static int R_day = 0;
static bool R_hedge = true;
static std::map<std::string, double> R_gv;
static long R_sel = -1;
static ulong R_ticket = 1;
static int R_orders = 0;

static double CurPrice(const std::string& s) { return R_close[s][R_day - 1]; }
static double Floating() {
  double f = 0; for (auto& p : R_pos) f += (CurPrice(p.sym) - p.open) * p.vol * (p.type == 0 ? 1 : -1); return f; }

static std::map<std::string, std::pair<double, double>> R_swaps;  // swap long/short in punti
bool SymbolSelect(const string& s, bool sel) { return R_close.count(s) > 0; }
double SymbolInfoDouble(const string& s, ENUM_SYMBOL_INFO_DOUBLE p) {
  switch (p) { case SYMBOL_BID: case SYMBOL_ASK: return CurPrice(s); case SYMBOL_VOLUME_MIN: return 0.01;
    case SYMBOL_VOLUME_STEP: return 0.01; case SYMBOL_VOLUME_MAX: return 1e9; case SYMBOL_TRADE_TICK_VALUE: return 1.0;
    case SYMBOL_TRADE_TICK_SIZE: return 1.0; case SYMBOL_POINT: return 0.01; case SYMBOL_TRADE_CONTRACT_SIZE: return 1.0;
    case SYMBOL_SWAP_LONG: return R_swaps.count(s) ? R_swaps[s].first : 0.0;
    case SYMBOL_SWAP_SHORT: return R_swaps.count(s) ? R_swaps[s].second : 0.0; default: return 0.0; } }
static std::map<std::string, int> R_forex;   // 1 = coppia di valute (carry ammesso)
long SymbolInfoInteger(const string& s, ENUM_SYMBOL_INFO_INTEGER p) {
  if (p == SYMBOL_SWAP_MODE) return SYMBOL_SWAP_MODE_POINTS;
  if (p == SYMBOL_TRADE_CALC_MODE) return (R_forex.count(s) && R_forex[s]) ? SYMBOL_CALC_MODE_FOREX : SYMBOL_CALC_MODE_CFD;
  return p == SYMBOL_TRADE_MODE ? SYMBOL_TRADE_MODE_FULL : 2; }
string SymbolInfoString(const string& s, ENUM_SYMBOL_INFO_STRING p) { return "USD"; }
int MQLInfoInteger(ENUM_MQL_INFO_INTEGER p) { return 0; }
bool SymbolInfoTick(const string& s, MqlTick& t) { t.time = R_now; t.bid = t.ask = t.last = CurPrice(s); t.volume = 1; return true; }
double AccountInfoDouble(ENUM_ACCOUNT_INFO_DOUBLE p) { return p == ACCOUNT_BALANCE ? R_balance : R_balance + Floating(); }
long AccountInfoInteger(ENUM_ACCOUNT_INFO_INTEGER p) {
  if (p == ACCOUNT_MARGIN_MODE) return R_hedge ? ACCOUNT_MARGIN_MODE_RETAIL_HEDGING : ACCOUNT_MARGIN_MODE_RETAIL_NETTING; return 12345; }
int PositionsTotal() { return (int)R_pos.size(); }
ulong PositionGetTicket(int i) { if (i < 0 || i >= (int)R_pos.size()) return 0; R_sel = i; return R_pos[i].ticket; }
string PositionGetString(ENUM_POSITION_PROPERTY_STRING p) { return R_pos[R_sel].sym; }
long PositionGetInteger(ENUM_POSITION_PROPERTY_INTEGER p) { return p == POSITION_MAGIC ? (long)R_pos[R_sel].magic : R_pos[R_sel].type; }
double PositionGetDouble(ENUM_POSITION_PROPERTY_DOUBLE p) { return p == POSITION_VOLUME ? R_pos[R_sel].vol : R_pos[R_sel].open; }
bool PositionSelectByTicket(ulong t) { return false; }
int CopyClose(const string& s, ENUM_TIMEFRAMES tf, int start, int count, MqlArray<double>& out) {
  int first = R_day - start - (count - 1); if (first < 0) return -1; out.v.resize(count);
  for (int i = 0; i < count; i++) out.v[i] = R_close[s][first + i]; return count; }
int CopyTime(const string& s, ENUM_TIMEFRAMES tf, int start, int count, MqlArray<datetime>& out) {
  int first = R_day - start - (count - 1); if (first < 0) return -1; out.v.resize(count);
  for (int i = 0; i < count; i++) out.v[i] = R_dates[first + i]; return count; }
int CopyRates(const string& s, ENUM_TIMEFRAMES tf, int start, int count, MqlArray<double>& out) { return -1; }
int iBarShift(const string& s, ENUM_TIMEFRAMES tf, datetime t, bool exact) {
  for (int k = R_day; k >= 0; k--) if (R_dates[k] <= t) return R_day - k; return -1; }
double iClose(const string& s, ENUM_TIMEFRAMES tf, int shift) { return shift == 0 ? CurPrice(s) : R_close[s][R_day - shift]; }
datetime iTime(const string& s, ENUM_TIMEFRAMES tf, int shift) { return R_dates[R_day - shift]; }
datetime TimeCurrent() { return R_now; }
bool TimeToStruct(datetime t, MqlDateTime& dt) { time_t tt = (time_t)t; struct tm g; gmtime_r(&tt, &g);
  dt.year = g.tm_year + 1900; dt.mon = g.tm_mon + 1; dt.day = g.tm_mday; dt.hour = g.tm_hour; dt.min = g.tm_min;
  dt.sec = g.tm_sec; dt.day_of_week = g.tm_wday; dt.day_of_year = g.tm_yday; return true; }
bool GlobalVariableCheck(const string& n) { return R_gv.count(n) > 0; }
double GlobalVariableGet(const string& n) { return R_gv[n]; }
datetime GlobalVariableSet(const string& n, double v) { R_gv[n] = v; return R_now; }
int GlobalVariablesDeleteAll(const string& prefix, datetime limit) { int c = 0;
  for (auto it = R_gv.begin(); it != R_gv.end();) { if (it->first.rfind(prefix, 0) == 0) { it = R_gv.erase(it); c++; } else ++it; } return c; }
int FileOpen(const string& n, int flags, short delimiter) { return INVALID_HANDLE; }
unsigned long FileSize(int h) { return 0; }
bool FileSeek(int h, long off, ENUM_FILE_POSITION origin) { return true; }
void FileClose(int h) {}
bool EventSetTimer(int s) { return true; }
void EventKillTimer() {}
int StringLen(const string& s) { return (int)s.size(); }
int StringTrimLeft(string& s) { size_t i = s.find_first_not_of(" \t\r\n"); int c = (int)(i == std::string::npos ? s.size() : i); s.erase(0, c); return c; }
int StringTrimRight(string& s) { size_t i = s.find_last_not_of(" \t\r\n"); int c = (int)(s.size() - (i == std::string::npos ? 0 : i + 1)); s.erase(s.size() - c); return c; }
int StringSplit(const string& s, ushort sep, MqlArray<string>& out) { out.v.clear(); std::string cur;
  for (char ch : s) { if ((ushort)ch == sep) { out.v.push_back(cur); cur.clear(); } else cur += ch; } out.v.push_back(cur); return (int)out.v.size(); }
ushort StringGetCharacter(const string& s, int pos) { return (ushort)s[pos]; }
long StringToInteger(const string& s) { return std::atol(s.c_str()); }
string IntegerToString(long v, int len, ushort fill) { return std::to_string(v); }
string DoubleToString(double v, int digits) { char b[64]; std::snprintf(b, 64, "%.*f", digits, v); return b; }
double NormalizeDouble(double v, int digits) { double m = std::pow(10.0, digits); return std::round(v * m) / m; }
double MathAbs(double x) { return std::fabs(x); } double MathMax(double a, double b) { return a > b ? a : b; }
double MathMin(double a, double b) { return a < b ? a : b; } double MathFloor(double x) { return std::floor(x); }
double MathRound(double x) { return std::round(x); } double MathSqrt(double x) { return std::sqrt(x); }
double MathLog(double x) { return std::log(x); } double MathPow(double a, double b) { return std::pow(a, b); }

static void R_open(const std::string& s, int type, double vol, ulong magic) {
  R_orders++;
  if (!R_hedge) {
    for (size_t i = 0; i < R_pos.size(); i++) if (R_pos[i].sym == s && R_pos[i].magic == magic) {
      Pos& p = R_pos[i]; double price = CurPrice(s);
      if (p.type == type) { p.open = (p.open * p.vol + price * vol) / (p.vol + vol); p.vol += vol; return; }
      double closed = std::min(vol, p.vol); R_balance += (price - p.open) * closed * (p.type == 0 ? 1 : -1);
      p.vol -= closed; double rest = vol - closed;
      if (p.vol <= 1e-12) { R_pos.erase(R_pos.begin() + i); if (rest > 1e-12) R_pos.push_back({R_ticket++, s, type, rest, price, magic}); }
      return; }
  }
  R_pos.push_back({R_ticket++, s, type, vol, CurPrice(s), magic});
}
static ulong R_magic = 0;
void CTrade::SetExpertMagicNumber(ulong m) { R_magic = m; }
void CTrade::SetDeviationInPoints(ulong d) {}
bool CTrade::SetTypeFillingBySymbol(const string& s) { return true; }
bool CTrade::Buy(double vol, const string& s, double, double, double, const string&) { R_open(s, 0, vol, R_magic); return true; }
bool CTrade::Sell(double vol, const string& s, double, double, double, const string&) { R_open(s, 1, vol, R_magic); return true; }
bool CTrade::PositionClose(ulong t, ulong) { for (size_t i = 0; i < R_pos.size(); i++) if (R_pos[i].ticket == t) {
  Pos& p = R_pos[i]; R_balance += (CurPrice(p.sym) - p.open) * p.vol * (p.type == 0 ? 1 : -1); R_pos.erase(R_pos.begin() + i); R_orders++; return true; } return false; }
bool CTrade::PositionClosePartial(ulong t, double v, ulong) { for (auto& p : R_pos) if (p.ticket == t) {
  R_balance += (CurPrice(p.sym) - p.open) * v * (p.type == 0 ? 1 : -1); p.vol -= v; R_orders++; return true; } return false; }
uint CTrade::ResultRetcode() const { return 10009; }
string CTrade::ResultRetcodeDescription() const { return "done"; }
'''

MAIN = r'''
int main(int argc, char** argv) {
  std::ifstream f(argv[1]); std::string line; std::getline(f, line);
  std::vector<std::string> names; { std::stringstream ss(line); std::string c; std::getline(ss, c, ','); while (std::getline(ss, c, ',')) names.push_back(c); }
  while (std::getline(f, line)) { std::stringstream ss(line); std::string c; std::getline(ss, c, ','); R_dates.push_back(std::atoll(c.c_str()));
    for (auto& n : names) { std::getline(ss, c, ','); R_close[n].push_back(std::atof(c.c_str())); } }
  R_hedge = std::atoi(argv[2]) == 1; int start = std::atoi(argv[3]);
  if (argc > 4) { std::ifstream sw(argv[4]); std::string l2; while (std::getline(sw, l2)) { std::stringstream ss(l2); std::string a, b, c;
      std::string e; std::getline(ss, a, ','); std::getline(ss, b, ','); std::getline(ss, c, ','); std::getline(ss, e, ',');
      R_swaps[a] = {std::atof(b.c_str()), std::atof(c.c_str())}; R_forex[a] = std::atoi(e.c_str()); } }
  R_day = start; R_now = R_dates[R_day] + 300;
  if (OnInit() != INIT_SUCCEEDED) { std::cerr << "init failed" << std::endl; return 1; }
  std::cout << "date,equity,orders,stop_forever,stop_today";
  for (auto& n : names) std::cout << ",w_" << n;
  std::cout << "\n";
  for (int d = start; d < (int)R_dates.size(); d++) {
    R_day = d; R_now = R_dates[d] + 300; OnTick(); OnTimer();
    R_now = R_dates[d] + 16 * 3600; OnTick(); OnTimer();
    double eq = AccountInfoDouble(ACCOUNT_EQUITY);
    std::cout << R_dates[d] << "," << eq << "," << R_orders << "," << (g_stopForever ? 1 : 0) << "," << (g_stopToday ? 1 : 0);
    for (auto& n : names) { double lots = 0; for (auto& p : R_pos) if (p.sym == n) lots += p.vol * (p.type == 0 ? 1 : -1);
      std::cout << "," << lots * CurPrice(n) / eq; }
    std::cout << "\n";
  }
  return 0;
}
'''


def build(inputs: dict[str, str], workdir: Path) -> Path:
    src = EA.read_text(encoding="utf-8")
    for name, value in inputs.items():
        src, k = re.subn(rf"(input\s+\w+\s+{name}\s*=\s*)[^;]+;", rf"\g<1>{value};", src)
        assert k == 1, name
    cpp = translate(src)
    # le dichiarazioni dello stub diventano implementazioni: tolgo i prototipi duplicati
    stub_end = cpp.index("class CTrade")
    body_start = cpp.index("};", stub_end) + 2
    cpp = cpp[:body_start] + RUNTIME + cpp[body_start:] + MAIN
    f = workdir / "ea.cpp"
    f.write_text(cpp, encoding="utf-8")
    exe = workdir / "ea"
    res = subprocess.run(["g++", "-std=c++17", "-O2", "-w", "-o", str(exe), str(f)], capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stderr[:4000])
        raise SystemExit("compilazione del simulatore fallita")
    return exe


def load_data() -> pd.DataFrame:
    from data.binance import load_klines
    closes = pd.DataFrame({s: load_klines("spot", s, "1d")["close"] for s in SYMBOLS}).sort_index()
    closes.index = closes.index.normalize()
    closes = closes.dropna()          # solo giorni con tutti i prezzi (SOL dal 2020-08)
    return closes


# swap di prova (punti, long/short) per verificare il carry: segni e intensita' diversi
SWAPS = {"BTCUSDT": (-400.0, 100.0), "ETHUSDT": (20.0, -60.0), "BNBUSDT": (-5.0, -5.0), "LTCUSDT": (2.0, -4.0),
         "PAXGUSDT": (-30.0, 5.0), "SOLUSDT": (0.0, 0.0), "LINKUSDT": (-1.0, 0.5)}
# simboli trattati come coppie di valute (carry ammesso con InpCarryForexOnly = true)
FOREX = {"BTCUSDT", "ETHUSDT", "LTCUSDT", "PAXGUSDT"}


def carry_row(closes: pd.DataFrame, d: int) -> np.ndarray:
    """Carry annuo come lo calcola l'EA in modalita' punti (POINT 0.01, tick value/size 1)."""
    price = closes.iloc[d - 1].to_numpy(dtype=float)
    lng = np.array([SWAPS[s][0] for s in closes.columns])
    sht = np.array([SWAPS[s][1] for s in closes.columns])
    return (0.01 * lng * 365 / price - 0.01 * sht * 365 / price) / 2


def run(exe: Path, closes: pd.DataFrame, workdir: Path, hedging: bool, start: int) -> pd.DataFrame:
    csv = workdir / "prices.csv"
    out = closes.copy()
    # secondi Unix (robusto rispetto all'unita' interna dell'indice: ns, us o ms)
    secs = (closes.index - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)
    out.insert(0, "t", np.asarray(secs, dtype=np.int64))
    out.to_csv(csv, index=False, header=["t", *closes.columns])
    swaps = workdir / "swaps.csv"
    swaps.write_text("\n".join(f"{k},{v[0]},{v[1]},{int(k in FOREX)}" for k, v in SWAPS.items()) + "\n")
    res = subprocess.run([str(exe), str(csv), "1" if hedging else "0", str(start), str(swaps)],
                         capture_output=True, text=True)
    if res.returncode != 0:
        raise SystemExit(res.stderr)
    from io import StringIO
    return pd.read_csv(StringIO(res.stdout))


def main() -> int:
    from research.trend_portfolio import Params, target_weights_row

    closes = load_data()
    start = 320
    base = {
        "InpSymbols": '"' + ",".join(SYMBOLS) + '"',
        "InpRebalanceThresholdPct": "0.0",
        "InpUseGuard": "false",
        "InpTargetVolPct": "8.0",
        "InpAnnualization": "252.0",
        "InpRebalanceHour": "16",
        "InpCarryWeight": "0.0",
    }
    ok = True
    with tempfile.TemporaryDirectory() as td:
        wd = Path(td)
        logr = np.log(closes / closes.shift(1)).to_numpy()
        from research.trend_portfolio import signals
        for carry_w in (0.0, 0.3):
            exe = build(dict(base, InpCarryWeight=str(carry_w)), wd)
            p = Params(allow_short=True, target_vol=0.08, annualization=252, carry_weight=carry_w, carry_scale=3.0)
            sig = signals(closes, p).to_numpy()
            for hedging in (True, False):
                res = run(exe, closes, wd, hedging, start)
                errs = []
                for i in range(0, len(res), 37):
                    d = start + i
                    carry = carry_row(closes, d) if carry_w > 0 else None
                    elig = np.array([s in FOREX for s in closes.columns])
                    w_py = target_weights_row(sig[d - 1], logr[d - p.vol_days: d], p, carry=carry,
                                              carry_eligible=elig)
                    w_ea = res.iloc[i][[f"w_{s}" for s in SYMBOLS]].to_numpy(dtype=float)
                    errs.append(np.abs(w_ea - w_py).max())
                err = float(np.max(errs))
                mode = "hedging" if hedging else "netting"
                print(f"[carry {carry_w:.1f}, {mode}] differenza massima pesi EA vs Python su {len(errs)} giorni: "
                      f"{err:.4f}")
                ok &= err < 0.02
        exe = build(base, wd)
        cols = [f"w_{s}" for s in SYMBOLS]
        # 1) perdita massima: limite totale 1% con volatilita' alta -> deve fermarsi per sempre
        g1 = dict(base, InpUseGuard="true", InpDailyLossPct="5.0", InpMaxLossPct="1.0",
                  InpGuardFraction="0.8", InpTargetVolPct="30.0")
        res = run(build(g1, wd), closes, wd, True, start)
        stopped = res["stop_forever"].to_numpy()
        first = int(np.argmax(stopped > 0)) if stopped.any() else -1
        soglia = 100000 * (1 - 0.01) + 0.2 * 0.01 * 100000
        flat_after = first >= 0 and np.allclose(res.iloc[first:][cols].to_numpy(), 0.0)
        eq_stop = float(res["equity"].iloc[first]) if first >= 0 else float("nan")
        print(f"[protezione totale] fermo definitivo al giorno {first}, equity {eq_stop:.0f} "
              f"(soglia {soglia:.0f}), posizioni nulle da quel giorno: {flat_after}")
        ok &= first >= 0 and flat_after and soglia - 3000 < eq_stop <= soglia + 1
        # 2) perdita giornaliera: limite 0,5% -> nei giorni di stop le posizioni devono essere chiuse
        g2 = dict(base, InpUseGuard="true", InpDailyLossPct="0.5", InpMaxLossPct="50.0",
                  InpGuardFraction="0.8", InpTargetVolPct="30.0")
        res = run(build(g2, wd), closes, wd, True, start)
        stop_days = res["stop_today"].to_numpy() > 0
        flat_on_stop = np.allclose(res.loc[stop_days, cols].to_numpy(), 0.0)
        print(f"[protezione giornaliera] giorni con stop: {int(stop_days.sum())} su {len(res)}, "
              f"posizioni chiuse in quei giorni: {flat_on_stop}, ancora operativo dopo: "
              f"{bool((res.loc[~stop_days, cols].abs().sum(axis=1) > 0).any())}")
        ok &= stop_days.sum() > 0 and flat_on_stop
        # 3) target della challenge: si ferma e resta flat
        g3 = dict(base, InpUseGuard="true", InpProfitTargetPct="5.0", InpTargetVolPct="20.0")
        res = run(build(g3, wd), closes, wd, True, start)
        eq = res["equity"].to_numpy()
        hit = int(np.argmax(eq >= 105000)) if (eq >= 105000).any() else -1
        flat_t = hit >= 0 and np.allclose(res.iloc[hit:][cols].to_numpy(), 0.0)
        print(f"[target 5%] raggiunto al giorno {hit}, poi tutto chiuso: {flat_t}")
        ok &= hit >= 0 and flat_t
    print("ESITO:", "OK" if ok else "DA CONTROLLARE")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
