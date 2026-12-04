"""Controllo APPROSSIMATIVO della sintassi di un file .mq5 con g++ (senza MetaEditor).

Traduce i costrutti MQL5 usati negli EA di questa cartella in C++ (array dinamici, input,
string, CTrade, funzioni di sistema come stub) e chiede a g++ di controllare la sintassi e
i tipi. Trova errori come identificatori sbagliati, parentesi, punti e virgola, firme di
funzioni o tipi incompatibili. NON sostituisce la compilazione in MetaEditor (F7), che resta
il riferimento: alcune differenze tra MQL5 e C++ possono dare falsi allarmi o sfuggire.

    python mt5/tools/mql5_syntax_check.py mt5/TrendPortfolio_PropGuard.mq5
"""
from __future__ import annotations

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
  SYMBOL_SWAP_LONG, SYMBOL_SWAP_SHORT, SYMBOL_TRADE_CONTRACT_SIZE };
enum ENUM_SYMBOL_INFO_INTEGER { SYMBOL_TRADE_MODE, SYMBOL_DIGITS, SYMBOL_SWAP_MODE, SYMBOL_TRADE_CALC_MODE,
  SYMBOL_TRADE_STOPS_LEVEL };
enum ENUM_SYMBOL_CALC_MODE { SYMBOL_CALC_MODE_FOREX, SYMBOL_CALC_MODE_FOREX_NO_LEVERAGE, SYMBOL_CALC_MODE_FUTURES,
  SYMBOL_CALC_MODE_CFD, SYMBOL_CALC_MODE_CFDINDEX, SYMBOL_CALC_MODE_CFDLEVERAGE };
enum ENUM_SYMBOL_INFO_STRING { SYMBOL_CURRENCY_BASE, SYMBOL_CURRENCY_PROFIT, SYMBOL_CURRENCY_MARGIN };
enum ENUM_SYMBOL_SWAP_MODE { SYMBOL_SWAP_MODE_DISABLED, SYMBOL_SWAP_MODE_POINTS, SYMBOL_SWAP_MODE_CURRENCY_SYMBOL,
  SYMBOL_SWAP_MODE_CURRENCY_MARGIN, SYMBOL_SWAP_MODE_CURRENCY_DEPOSIT, SYMBOL_SWAP_MODE_CURRENCY_PROFIT,
  SYMBOL_SWAP_MODE_INTEREST_CURRENT, SYMBOL_SWAP_MODE_INTEREST_OPEN, SYMBOL_SWAP_MODE_REOPEN_CURRENT,
  SYMBOL_SWAP_MODE_REOPEN_BID };
enum ENUM_MQL_INFO_INTEGER { MQL_TESTER, MQL_OPTIMIZATION };
enum ENUM_ACCOUNT_INFO_DOUBLE { ACCOUNT_BALANCE, ACCOUNT_EQUITY, ACCOUNT_MARGIN };
enum ENUM_ACCOUNT_INFO_INTEGER { ACCOUNT_LOGIN, ACCOUNT_MARGIN_MODE };
enum ENUM_POSITION_PROPERTY_STRING { POSITION_SYMBOL, POSITION_COMMENT };
enum ENUM_POSITION_PROPERTY_INTEGER { POSITION_MAGIC, POSITION_TYPE, POSITION_TICKET, POSITION_TIME };
enum ENUM_POSITION_PROPERTY_DOUBLE { POSITION_VOLUME, POSITION_PRICE_OPEN, POSITION_PROFIT };
enum ENUM_INIT_RETCODE { INIT_SUCCEEDED, INIT_FAILED, INIT_PARAMETERS_INCORRECT };
#undef SEEK_END
enum ENUM_FILE_POSITION { SEEK_SET_, SEEK_CUR_, SEEK_END };
const int FILE_READ = 1, FILE_WRITE = 2, FILE_CSV = 8, FILE_COMMON = 4096, FILE_ANSI = 32;
const int INVALID_HANDLE = -1;
const uint TRADE_RETCODE_PLACED = 10008, TRADE_RETCODE_DONE = 10009, TRADE_RETCODE_DONE_PARTIAL = 10010;
const int TIME_DATE = 1, TIME_MINUTES = 2, TIME_SECONDS = 4;
const string _Symbol = "XAUUSD";
struct MqlTick { datetime time; double bid; double ask; double last; ulong volume; };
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
class CTrade {
 public:
  void SetExpertMagicNumber(ulong m);
  void SetDeviationInPoints(ulong d);
  bool SetTypeFillingBySymbol(const string& s);
  bool Buy(double vol, const string& s = "", double price = 0, double sl = 0, double tp = 0, const string& c = "");
  bool Sell(double vol, const string& s = "", double price = 0, double sl = 0, double tp = 0, const string& c = "");
  bool PositionClose(ulong ticket, ulong deviation = (ulong)-1);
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
    code = re.sub(r"\b(string|double|int|bool|long|ulong|datetime)\s+(\w+)\s*\[\s*\]\s*;",
                  r"MqlArray<\1> \2;", code)
    return STUB + "\n" + code + "\n"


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
