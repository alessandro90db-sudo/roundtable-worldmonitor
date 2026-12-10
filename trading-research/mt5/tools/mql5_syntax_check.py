"""Controllo APPROSSIMATIVO della sintassi di un file .mq5 con g++ (senza MetaEditor).

Traduce i costrutti MQL5 usati negli EA di questa cartella in C++ (array dinamici, input,
string, CTrade, funzioni di sistema come stub) e chiede a g++ di controllare la sintassi e
i tipi. Trova errori come identificatori sbagliati, parentesi, punti e virgola, firme di
funzioni o tipi incompatibili. NON sostituisce la compilazione in MetaEditor (F7), che resta
il riferimento: alcune differenze tra MQL5 e C++ possono dare falsi allarmi o sfuggire.

    python mt5/tools/mql5_syntax_check.py mt5/TrendPortfolio_PropGuard.mq5
"""
from __future__ import annotations

import calendar
import re
import subprocess
import sys
import tempfile
from pathlib import Path

STUB = r'''
#include <string>
#include <deque>
#include <cmath>
#include <cstdint>
#include <algorithm>
using string = std::string;
typedef unsigned long ulong;
typedef unsigned int uint;
typedef unsigned short ushort;
typedef unsigned char uchar;
typedef long long datetime;
template <typename T> struct MqlArray {
  std::deque<T> v;  // deque: evita la specializzazione di vector<bool>
  T& operator[](long i) { return v[(size_t)i]; }
  const T& operator[](long i) const { return v[(size_t)i]; }
};
template <typename T> int ArrayResize(MqlArray<T>& a, int n, int reserve = 0) { a.v.resize(n); return n; }
template <typename T> int ArraySize(const MqlArray<T>& a) { return (int)a.v.size(); }
template <typename T> bool ArraySetAsSeries(MqlArray<T>& a, bool f) { return true; }
template <typename T> int ArrayInitialize(MqlArray<T>& a, T v) { return 0; }
enum ENUM_TIMEFRAMES { PERIOD_CURRENT, PERIOD_M1, PERIOD_M15, PERIOD_H1, PERIOD_D1 };
enum ENUM_SYMBOL_TRADE_MODE { SYMBOL_TRADE_MODE_DISABLED, SYMBOL_TRADE_MODE_LONGONLY,
  SYMBOL_TRADE_MODE_SHORTONLY, SYMBOL_TRADE_MODE_CLOSEONLY, SYMBOL_TRADE_MODE_FULL };
enum ENUM_ACCOUNT_MARGIN_MODE { ACCOUNT_MARGIN_MODE_RETAIL_NETTING, ACCOUNT_MARGIN_MODE_EXCHANGE,
  ACCOUNT_MARGIN_MODE_RETAIL_HEDGING };
enum ENUM_POSITION_TYPE { POSITION_TYPE_BUY, POSITION_TYPE_SELL };
enum ENUM_SYMBOL_INFO_DOUBLE { SYMBOL_BID, SYMBOL_ASK, SYMBOL_VOLUME_MIN, SYMBOL_VOLUME_MAX,
  SYMBOL_VOLUME_STEP, SYMBOL_TRADE_TICK_VALUE, SYMBOL_TRADE_TICK_SIZE, SYMBOL_POINT,
  SYMBOL_SWAP_LONG, SYMBOL_SWAP_SHORT, SYMBOL_TRADE_CONTRACT_SIZE, SYMBOL_TRADE_TICK_VALUE_LOSS,
  SYMBOL_TRADE_TICK_VALUE_PROFIT };
enum ENUM_SYMBOL_INFO_INTEGER { SYMBOL_TRADE_MODE, SYMBOL_DIGITS, SYMBOL_SWAP_MODE, SYMBOL_TRADE_CALC_MODE,
  SYMBOL_TRADE_STOPS_LEVEL, SYMBOL_EXPIRATION_TIME, SYMBOL_VISIBLE, SYMBOL_SPREAD, SYMBOL_SPREAD_FLOAT,
  SYMBOL_SWAP_ROLLOVER3DAYS, SYMBOL_CUSTOM, SYMBOL_TIME, SYMBOL_EXPIRATION_MODE, SYMBOL_FILLING_MODE };
const int SYMBOL_EXPIRATION_GTC = 1, SYMBOL_EXPIRATION_DAY = 2, SYMBOL_EXPIRATION_SPECIFIED = 4,
  SYMBOL_EXPIRATION_SPECIFIED_DAY = 8;
enum ENUM_SYMBOL_CALC_MODE { SYMBOL_CALC_MODE_FOREX, SYMBOL_CALC_MODE_FOREX_NO_LEVERAGE, SYMBOL_CALC_MODE_FUTURES,
  SYMBOL_CALC_MODE_CFD, SYMBOL_CALC_MODE_CFDINDEX, SYMBOL_CALC_MODE_CFDLEVERAGE };
enum ENUM_SYMBOL_INFO_STRING { SYMBOL_CURRENCY_BASE, SYMBOL_CURRENCY_PROFIT, SYMBOL_CURRENCY_MARGIN,
  SYMBOL_DESCRIPTION };
enum ENUM_SYMBOL_SWAP_MODE { SYMBOL_SWAP_MODE_DISABLED, SYMBOL_SWAP_MODE_POINTS, SYMBOL_SWAP_MODE_CURRENCY_SYMBOL,
  SYMBOL_SWAP_MODE_CURRENCY_MARGIN, SYMBOL_SWAP_MODE_CURRENCY_DEPOSIT, SYMBOL_SWAP_MODE_CURRENCY_PROFIT,
  SYMBOL_SWAP_MODE_INTEREST_CURRENT, SYMBOL_SWAP_MODE_INTEREST_OPEN, SYMBOL_SWAP_MODE_REOPEN_CURRENT,
  SYMBOL_SWAP_MODE_REOPEN_BID };
enum ENUM_MQL_INFO_INTEGER { MQL_TESTER, MQL_OPTIMIZATION };
enum ENUM_ACCOUNT_INFO_DOUBLE { ACCOUNT_BALANCE, ACCOUNT_EQUITY, ACCOUNT_MARGIN, ACCOUNT_MARGIN_FREE };
enum ENUM_ACCOUNT_INFO_INTEGER { ACCOUNT_LOGIN, ACCOUNT_MARGIN_MODE, ACCOUNT_LEVERAGE, ACCOUNT_TRADE_MODE };
enum ENUM_ACCOUNT_INFO_STRING { ACCOUNT_CURRENCY };
enum ENUM_ACCOUNT_TRADE_MODE { ACCOUNT_TRADE_MODE_DEMO, ACCOUNT_TRADE_MODE_CONTEST, ACCOUNT_TRADE_MODE_REAL };
enum ENUM_SERIES_INFO_INTEGER { SERIES_BARS_COUNT, SERIES_FIRSTDATE, SERIES_LASTBAR_DATE, SERIES_SERVER_FIRSTDATE,
  SERIES_TERMINAL_FIRSTDATE, SERIES_SYNCHRONIZED };
enum ENUM_TERMINAL_INFO_INTEGER { TERMINAL_BUILD, TERMINAL_MAXBARS };
enum ENUM_CRYPT_METHOD { CRYPT_BASE64, CRYPT_AES128, CRYPT_AES256, CRYPT_DES, CRYPT_HASH_SHA1, CRYPT_HASH_SHA256,
  CRYPT_HASH_MD5, CRYPT_ARCH_ZIP };
enum ENUM_DAY_OF_WEEK { SUNDAY, MONDAY, TUESDAY, WEDNESDAY, THURSDAY, FRIDAY, SATURDAY };
enum ENUM_ORDER_TYPE { ORDER_TYPE_BUY, ORDER_TYPE_SELL, ORDER_TYPE_BUY_LIMIT, ORDER_TYPE_SELL_LIMIT,
  ORDER_TYPE_BUY_STOP, ORDER_TYPE_SELL_STOP };
enum ENUM_ORDER_TYPE_TIME { ORDER_TIME_GTC, ORDER_TIME_DAY, ORDER_TIME_SPECIFIED, ORDER_TIME_SPECIFIED_DAY };
enum ENUM_ORDER_PROPERTY_INTEGER { ORDER_TICKET, ORDER_TIME_SETUP, ORDER_TYPE, ORDER_MAGIC, ORDER_TIME_EXPIRATION };
enum ENUM_ORDER_PROPERTY_DOUBLE { ORDER_VOLUME_CURRENT, ORDER_PRICE_OPEN, ORDER_SL, ORDER_TP };
enum ENUM_ORDER_PROPERTY_STRING { ORDER_SYMBOL, ORDER_COMMENT };
enum ENUM_DEAL_TYPE { DEAL_TYPE_BUY, DEAL_TYPE_SELL, DEAL_TYPE_BALANCE };
enum ENUM_DEAL_PROPERTY_STRING { DEAL_SYMBOL, DEAL_COMMENT };
enum ENUM_DEAL_PROPERTY_DOUBLE { DEAL_VOLUME, DEAL_PRICE, DEAL_COMMISSION, DEAL_SWAP, DEAL_PROFIT, DEAL_FEE };
enum ENUM_DEAL_PROPERTY_INTEGER { DEAL_TICKET, DEAL_TYPE, DEAL_ENTRY, DEAL_TIME };
enum ENUM_POSITION_PROPERTY_STRING { POSITION_SYMBOL, POSITION_COMMENT };
enum ENUM_POSITION_PROPERTY_INTEGER { POSITION_MAGIC, POSITION_TYPE, POSITION_TICKET, POSITION_TIME };
enum ENUM_POSITION_PROPERTY_DOUBLE { POSITION_VOLUME, POSITION_PRICE_OPEN, POSITION_PROFIT, POSITION_SL,
  POSITION_TP };
enum ENUM_INIT_RETCODE { INIT_SUCCEEDED, INIT_FAILED, INIT_PARAMETERS_INCORRECT };
#undef SEEK_END
enum ENUM_FILE_POSITION { SEEK_SET_, SEEK_CUR_, SEEK_END };
const int FILE_READ = 1, FILE_WRITE = 2, FILE_BIN = 4, FILE_CSV = 8, FILE_TXT = 16, FILE_COMMON = 4096, FILE_ANSI = 32;
const int WHOLE_ARRAY = -1;
const uint CP_ACP = 0, CP_UTF8 = 65001;
const uint COPY_TICKS_INFO = 1, COPY_TICKS_TRADE = 2, COPY_TICKS_ALL = (uint)-1;
const int INVALID_HANDLE = -1;
const uint TRADE_RETCODE_PLACED = 10008, TRADE_RETCODE_DONE = 10009, TRADE_RETCODE_DONE_PARTIAL = 10010;
const int TIME_DATE = 1, TIME_MINUTES = 2, TIME_SECONDS = 4;
const string _Symbol = "XAUUSD";
struct MqlTick { datetime time; double bid; double ask; double last; ulong volume; long time_msc; uint flags;
  double volume_real; };
struct MqlRates { datetime time; double open; double high; double low; double close; long tick_volume; int spread;
  long real_volume; };
struct MqlDateTime { int year, mon, day, hour, min, sec, day_of_week, day_of_year; };
bool SymbolSelect(const string& s, bool sel);
double SymbolInfoDouble(const string& s, ENUM_SYMBOL_INFO_DOUBLE p);
long SymbolInfoInteger(const string& s, ENUM_SYMBOL_INFO_INTEGER p);
bool SymbolInfoTick(const string& s, MqlTick& t);
string SymbolInfoString(const string& s, ENUM_SYMBOL_INFO_STRING p);
int MQLInfoInteger(ENUM_MQL_INFO_INTEGER p);
double AccountInfoDouble(ENUM_ACCOUNT_INFO_DOUBLE p);
long AccountInfoInteger(ENUM_ACCOUNT_INFO_INTEGER p);
int PositionsTotal();
ulong PositionGetTicket(int i);
string PositionGetString(ENUM_POSITION_PROPERTY_STRING p);
long PositionGetInteger(ENUM_POSITION_PROPERTY_INTEGER p);
double PositionGetDouble(ENUM_POSITION_PROPERTY_DOUBLE p);
bool PositionSelectByTicket(ulong t);
int OrdersTotal();
ulong OrderGetTicket(int i);
long OrderGetInteger(ENUM_ORDER_PROPERTY_INTEGER p);
double OrderGetDouble(ENUM_ORDER_PROPERTY_DOUBLE p);
string OrderGetString(ENUM_ORDER_PROPERTY_STRING p);
int CopyClose(const string& s, ENUM_TIMEFRAMES tf, int start, int count, MqlArray<double>& out);
int CopyTime(const string& s, ENUM_TIMEFRAMES tf, int start, int count, MqlArray<datetime>& out);
int CopyRates(const string& s, ENUM_TIMEFRAMES tf, int start, int count, MqlArray<double>& out);
int CopyOpen(const string& s, ENUM_TIMEFRAMES tf, int start, int count, MqlArray<double>& out);
int CopyHigh(const string& s, ENUM_TIMEFRAMES tf, datetime from, datetime to, MqlArray<double>& out);
int CopyLow(const string& s, ENUM_TIMEFRAMES tf, datetime from, datetime to, MqlArray<double>& out);
int CopySpread(const string& s, ENUM_TIMEFRAMES tf, datetime from, datetime to, MqlArray<int>& out);
int iBarShift(const string& s, ENUM_TIMEFRAMES tf, datetime t, bool exact = false);
double iClose(const string& s, ENUM_TIMEFRAMES tf, int shift);
datetime iTime(const string& s, ENUM_TIMEFRAMES tf, int shift);
datetime TimeCurrent();
bool TimeToStruct(datetime t, MqlDateTime& dt);
string TimeToString(datetime t, int mode = TIME_DATE | TIME_MINUTES);
int MathRand();
void MathSrand(uint seed);
uint GetTickCount();
bool GlobalVariableCheck(const string& n);
double GlobalVariableGet(const string& n);
datetime GlobalVariableSet(const string& n, double v);
int GlobalVariablesDeleteAll(const string& prefix = "", datetime limit = 0);
int FileOpen(const string& n, int flags, short delimiter = ';');
unsigned long FileSize(int h);
string FileReadString(int h, int len = -1);
bool FileIsEnding(int h);
bool FileSeek(int h, long off, ENUM_FILE_POSITION origin);
template <typename... A> uint FileWrite(int h, A... a) { return 0; }
void FileClose(int h);
template <typename... A> void Print(A... a) {}
template <typename... A> bool PrintFormat(const string& f, A... a) { return true; }
template <typename... A> string StringFormat(const string& f, A... a) { return f; }
template <typename... A> void Comment(A... a) {}
bool EventSetTimer(int s);
void EventKillTimer();
int StringLen(const string& s);
int StringTrimLeft(string& s);
int StringTrimRight(string& s);
int StringSplit(const string& s, ushort sep, MqlArray<string>& out);
ushort StringGetCharacter(const string& s, int pos);
long StringToInteger(const string& s);
string IntegerToString(long v, int len = 0, ushort fill = ' ');
string DoubleToString(double v, int digits = 8);
double NormalizeDouble(double v, int digits);
double MathAbs(double x); double MathMax(double a, double b); double MathMin(double a, double b);
double MathFloor(double x); double MathRound(double x); double MathSqrt(double x);
double MathLog(double x); double MathPow(double a, double b);
int SymbolsTotal(bool selected);
string SymbolName(int pos, bool selected);
bool SymbolInfoSessionTrade(const string& s, ENUM_DAY_OF_WEEK d, uint idx, datetime& from, datetime& to);
bool SeriesInfoInteger(const string& s, ENUM_TIMEFRAMES tf, ENUM_SERIES_INFO_INTEGER p, long& v);
int Bars(const string& s, ENUM_TIMEFRAMES tf);
int Bars(const string& s, ENUM_TIMEFRAMES tf, datetime start, datetime stop);
int CopyRates(const string& s, ENUM_TIMEFRAMES tf, datetime start, int count, MqlArray<MqlRates>& out);
int CopyRates(const string& s, ENUM_TIMEFRAMES tf, datetime from, datetime to, MqlArray<MqlRates>& out);
int CopyTicksRange(const string& s, MqlArray<MqlTick>& out, uint flags = COPY_TICKS_ALL, ulong from_msc = 0, ulong to_msc = 0);
int TerminalInfoInteger(ENUM_TERMINAL_INFO_INTEGER p);
string AccountInfoString(ENUM_ACCOUNT_INFO_STRING p);
bool OrderCalcMargin(ENUM_ORDER_TYPE t, const string& s, double vol, double price, double& margin);
bool OrderCalcProfit(ENUM_ORDER_TYPE t, const string& s, double vol, double open, double close, double& profit);
bool HistorySelect(datetime from, datetime to);
int HistoryDealsTotal();
ulong HistoryDealGetTicket(int i);
string HistoryDealGetString(ulong t, ENUM_DEAL_PROPERTY_STRING p);
double HistoryDealGetDouble(ulong t, ENUM_DEAL_PROPERTY_DOUBLE p);
long HistoryDealGetInteger(ulong t, ENUM_DEAL_PROPERTY_INTEGER p);
datetime TimeTradeServer();
datetime TimeGMT();
datetime StructToTime(MqlDateTime& dt);
bool FolderCreate(const string& n, int common = 0);
template <typename T> uint FileWriteArray(int h, const MqlArray<T>& a, uint start = 0, uint count = (uint)WHOLE_ARRAY);
int StringToCharArray(const string& s, MqlArray<uchar>& a, int start = 0, int count = -1, uint cp = 0);
template <typename T> uint FileReadArray(int h, MqlArray<T>& a, int start = 0, int count = WHOLE_ARRAY);
string CharArrayToString(const MqlArray<uchar>& a, int start = 0, int count = -1, uint cp = CP_ACP);
string ShortArrayToString(const MqlArray<ushort>& a, int start = 0, int count = -1);
int CryptEncode(ENUM_CRYPT_METHOD m, const MqlArray<uchar>& data, const MqlArray<uchar>& key, MqlArray<uchar>& out);
int CryptDecode(ENUM_CRYPT_METHOD m, const MqlArray<uchar>& data, const MqlArray<uchar>& key, MqlArray<uchar>& out);
template <typename T> int ArrayCopy(MqlArray<T>& dst, const MqlArray<T>& src, int dst_start = 0, int src_start = 0,
                                    int count = WHOLE_ARRAY) {
  int n = count < 0 ? (int)src.v.size() - src_start : count;
  if ((int)dst.v.size() < dst_start + n) dst.v.resize(dst_start + n);
  for (int i = 0; i < n; i++) dst.v[dst_start + i] = src.v[src_start + i];
  return n; }
template <typename T> int ArrayCompare(const MqlArray<T>& a, const MqlArray<T>& b, int s1 = 0, int s2 = 0,
                                       int count = WHOLE_ARRAY) {
  int na = (int)a.v.size() - s1, nb = (int)b.v.size() - s2;
  if (count >= 0) { na = std::min(na, count); nb = std::min(nb, count); }
  for (int i = 0; i < std::min(na, nb); i++) { if (a.v[s1 + i] < b.v[s2 + i]) return -1; if (b.v[s2 + i] < a.v[s1 + i]) return 1; }
  return na < nb ? -1 : (na > nb ? 1 : 0); }
bool StringToUpper(string& s);
int StringFind(const string& s, const string& sub, int start = 0);
string StringSubstr(const string& s, int start, int len = -1);
int StringReplace(string& s, const string& find, const string& repl);
string ShortToString(ushort c);
bool IsStopped();
void Sleep(int ms);
int GetLastError();
void ResetLastError();
template <typename... A> void Alert(A... a) {}
double MathCeil(double x);
class CTrade {
 public:
  void SetExpertMagicNumber(ulong m);
  void SetDeviationInPoints(ulong d);
  bool SetTypeFillingBySymbol(const string& s);
  bool Buy(double vol, const string& s = "", double price = 0, double sl = 0, double tp = 0, const string& c = "");
  bool Sell(double vol, const string& s = "", double price = 0, double sl = 0, double tp = 0, const string& c = "");
  bool PositionClose(ulong ticket, ulong deviation = (ulong)-1);
  bool PositionModify(ulong ticket, double sl, double tp);
  bool BuyStop(double vol, double price, const string& s = "", double sl = 0, double tp = 0,
               ENUM_ORDER_TYPE_TIME type_time = ORDER_TIME_GTC, datetime expiration = 0, const string& c = "");
  bool SellStop(double vol, double price, const string& s = "", double sl = 0, double tp = 0,
                ENUM_ORDER_TYPE_TIME type_time = ORDER_TIME_GTC, datetime expiration = 0, const string& c = "");
  bool OrderDelete(ulong ticket);
  bool PositionClosePartial(ulong ticket, double volume, ulong deviation = (ulong)-1);
  uint ResultRetcode() const;
  ulong ResultOrder() const;
  string ResultRetcodeDescription() const;
};
'''


def translate(src: str) -> str:
    out = []
    for line in src.splitlines():
        s = line.strip()
        if s.startswith("#property") or s.startswith("#include") or s.startswith("input group"):
            out.append("")
            continue
        line = re.sub(r"^\s*input\s+", "const ", line)
        out.append(line)
    code = "\n".join(out)
    # parametri array: (const) TIPO &nome[]  -> (const) MqlArray<TIPO> &nome
    code = re.sub(r"\b(const\s+)?(\w+)\s*&\s*(\w+)\s*\[\s*\]", lambda m: f"{m.group(1) or ''}MqlArray<{m.group(2)}> &{m.group(3)}", code)
    # dichiarazioni di array dinamici: TIPO nome[];
    code = re.sub(r"\b(string|double|int|uint|bool|long|ulong|datetime|uchar|ushort|MqlRates|MqlTick)\s+(\w+)\s*\[\s*\]\s*;",
                  r"MqlArray<\1> \2;", code)
    # letterali di data: D'2021.01.01' o D'2021.01.01 10:30' -> secondi dal 1970
    code = re.sub(r"D'(\d{4})\.(\d{2})\.(\d{2})(?:\s+(\d{2}):(\d{2})(?::(\d{2}))?)?'", _data, code)
    return STUB + "\n" + code + "\n"


def _data(m: re.Match) -> str:
    y, mo, d, h, mi, se = (int(g) if g else 0 for g in m.groups())
    return f"((datetime){calendar.timegm((y, mo, d, h, mi, se, 0, 0, 0))}LL)"


def main(path: str) -> int:
    src = Path(path).read_text(encoding="utf-8", errors="replace")
    cpp = translate(src)
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "check.cpp"
        f.write_text(cpp, encoding="utf-8")
        res = subprocess.run(["g++", "-std=c++17", "-fsyntax-only", "-Wall", "-Wno-unused-variable",
                              "-Wno-unused-but-set-variable", "-Wno-unused-parameter", str(f)],
                             capture_output=True, text=True)
    stub_lines = STUB.count("\n") + 1
    msgs = res.stderr.replace(str(f), Path(path).name)
    # riporta i numeri di riga al file originale
    msgs = re.sub(rf"{re.escape(Path(path).name)}:(\d+)",
                  lambda m: f"{Path(path).name}:{max(int(m.group(1)) - stub_lines, 0)}", msgs)
    print(msgs if msgs.strip() else "OK: nessun errore di sintassi trovato (controllo approssimativo)")
    return res.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
