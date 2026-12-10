"""Esegue lo script EsportaDati.mq5 in un finto terminale C++ e controlla i file che scrive.

Lo script viene tradotto in C++ (come in mql5_syntax_check.py) e collegato a un finto terminale:
simboli con nomi da broker (suffissi, alias e trappole), barre da 1 minuto che "si scaricano" a
pezzi come dal server, tick, sessioni, operazioni passate, file veri su disco e CryptEncode fatto
con zlib. Poi controlla che:
  1. ogni simbolo sia trovato col nome giusto del broker e le trappole siano scartate;
  2. le barre rilette con research/mt5data.py siano IDENTICHE a quelle del terminale, e il testo
     di ogni anno sia byte per byte quello della codifica Python;
  3. spread dei tick, sessioni e commissioni nel file info siano quelli attesi;
  4. con la compressione spenta, o se la compressione non funziona, escano i CSV per anno con gli
     stessi dati; con una compressione "con intestazione" il lettore funzioni lo stesso;
  5. con 'Barre max nel grafico' troppo basso lo script si fermi con l'avviso e non scriva nulla;
  6. con le barre da 1 ora (H1) e l'elenco nel file lista.txt: nomi esatti del broker ("S&P.fut"),
     CFD a pronti preferiti a quelli sui future per i nomi generici, file .h1z identici ai dati,
     nessuna attesa inutile quando la prima barra arriva dopo la data del server, simboli tolti
     dal Market Watch alla fine se prima non c'erano; senza lista.txt lo script si ferma con l'avviso;
     lista.txt si legge anche se salvato in UTF-8 con BOM, in "Unicode" (UTF-16), con il fine riga
     dei vecchi Mac (solo CR) o su una riga sola con le virgole.

Non sostituisce MT5: lo scaricamento vero, i tempi e il formato esatto di CryptEncode restano da
verificare sul terminale (per questo il lettore Python prova più formati di compressione).

    python mt5/tools/esporta_test.py
"""
from __future__ import annotations

import calendar
import math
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
from research import mt5data  # noqa: E402

SCRIPT = ROOT / "mt5" / "EsportaDati.mq5"

RUNTIME = r'''
#include <map>
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cctype>
#include <ctime>
#include <fstream>
#include <sstream>
#include <iostream>
#include <zlib.h>
#include <sys/stat.h>
struct RSess { int day; long from, to; };
struct RDeal { std::string sym; double vol, comm, fee; int type; };
struct RSym {
  std::string name, desc, base_ccy, profit_ccy;
  double point = 0.01, swap_long = 0, swap_short = 0; int digits = 2, visible = 1, custom = 0, trade_mode = 4;
  long expiration = 0, server_first = 0;
  std::vector<MqlRates> bars; std::vector<MqlTick> ticks; std::vector<RSess> sess;
  size_t loaded = 0; int pending = 0; std::map<long long, int> asked;
};
static std::vector<RSym> R_syms;
static std::vector<RDeal> R_deals;
static std::string R_out;
static int R_maxbars = 100000000;
static datetime R_now = 0;
static int R_crypt = 1;          // 0 = CryptEncode non funziona, 1 = deflate grezzo con chiave {1,0,0,0}, 2 = sempre zlib
static size_t R_chunk = 5000;    // barre che arrivano a ogni richiesta di storico piu' vecchio
static long R_sleep_ms = 0;
static int R_tf = 1;             // periodo che lo script deve chiedere (valori dello stub: M1 = 1, H1 = 3, D1 = 4)
static int R_tf_bad = 0;         // richieste con un altro periodo
static RSym* R_find(const std::string& n) { for (auto& s : R_syms) if (s.name == n) return &s; return nullptr; }
static void R_tf_check(ENUM_TIMEFRAMES tf) { if ((int)tf != R_tf) R_tf_bad++; }

template <typename T> T R_arg(T v) { return v; }
inline const char* R_arg(const std::string& s) { return s.c_str(); }
template <typename... A> std::string R_StringFormat(const std::string& f, A... a) {
  char b[8192]; std::snprintf(b, sizeof b, f.c_str(), R_arg(a)...); return b; }
template <typename... A> void R_Print(A... a) { std::ostringstream o; (o << ... << a); std::cout << "PRINT " << o.str() << "\n"; }
template <typename... A> void R_Alert(A... a) { std::ostringstream o; (o << ... << a); std::cout << "ALERT " << o.str() << "\n"; }

bool SymbolSelect(const string& s, bool sel) { RSym* r = R_find(s); if (!r) return false; r->visible = sel ? 1 : 0; return true; }
int SymbolsTotal(bool selected) { return (int)R_syms.size(); }
string SymbolName(int pos, bool selected) { return pos >= 0 && pos < (int)R_syms.size() ? R_syms[pos].name : ""; }
double SymbolInfoDouble(const string& s, ENUM_SYMBOL_INFO_DOUBLE p) {
  RSym* r = R_find(s); if (!r) return 0;
  const MqlRates* last = r->bars.empty() ? nullptr : &r->bars.back();
  switch (p) {
    case SYMBOL_POINT: return r->point;
    case SYMBOL_BID: return last ? last->close : 0;
    case SYMBOL_ASK: return last ? last->close + last->spread * r->point : 0;
    case SYMBOL_VOLUME_MIN: return 0.01; case SYMBOL_VOLUME_STEP: return 0.01; case SYMBOL_VOLUME_MAX: return 100;
    case SYMBOL_TRADE_TICK_VALUE: return 1.0; case SYMBOL_TRADE_TICK_SIZE: return r->point;
    case SYMBOL_TRADE_CONTRACT_SIZE: return 100; case SYMBOL_SWAP_LONG: return r->swap_long;
    case SYMBOL_SWAP_SHORT: return r->swap_short; default: return 0; } }
long SymbolInfoInteger(const string& s, ENUM_SYMBOL_INFO_INTEGER p) {
  RSym* r = R_find(s); if (!r) return 0;
  switch (p) {
    case SYMBOL_DIGITS: return r->digits; case SYMBOL_VISIBLE: return r->visible; case SYMBOL_CUSTOM: return r->custom;
    case SYMBOL_EXPIRATION_TIME: return r->expiration; case SYMBOL_TRADE_MODE: return r->trade_mode;
    case SYMBOL_SPREAD: return r->bars.empty() ? 0 : r->bars.back().spread; case SYMBOL_SPREAD_FLOAT: return 1;
    case SYMBOL_SWAP_MODE: return 1; case SYMBOL_SWAP_ROLLOVER3DAYS: return 3; case SYMBOL_TRADE_CALC_MODE: return 2;
    case SYMBOL_TRADE_STOPS_LEVEL: return 0;
    case SYMBOL_TIME: return r->ticks.empty() ? 0 : (long)r->ticks.back().time;
    default: return 0; } }
string SymbolInfoString(const string& s, ENUM_SYMBOL_INFO_STRING p) {
  RSym* r = R_find(s); if (!r) return "";
  switch (p) {
    case SYMBOL_CURRENCY_BASE: return r->base_ccy; case SYMBOL_CURRENCY_PROFIT: return r->profit_ccy;
    case SYMBOL_CURRENCY_MARGIN: return r->base_ccy; case SYMBOL_DESCRIPTION: return r->desc; default: return ""; } }
bool SymbolInfoSessionTrade(const string& s, ENUM_DAY_OF_WEEK d, uint idx, datetime& from, datetime& to) {
  RSym* r = R_find(s); if (!r) return false; uint k = 0;
  for (auto& x : r->sess) if (x.day == (int)d) { if (k == idx) { from = x.from; to = x.to; return true; } k++; }
  return false; }

// storico: all'inizio il terminale ha solo le ultime 1000 barre; le richieste di barre piu'
// vecchie fanno arrivare R_chunk barre alla volta (la prima richiesta torna -1, come in MT5)
bool SeriesInfoInteger(const string& s, ENUM_TIMEFRAMES tf, ENUM_SERIES_INFO_INTEGER p, long& v) {
  R_tf_check(tf); RSym* r = R_find(s); if (!r || r->bars.empty()) return false;
  if (p == SERIES_SERVER_FIRSTDATE) { v = r->server_first ? r->server_first : (long)r->bars.front().time; return true; }
  if (p == SERIES_FIRSTDATE) { v = r->loaded ? (long)r->bars[r->bars.size() - r->loaded].time : 0; return true; }
  v = (long)r->loaded; return true; }
int Bars(const string& s, ENUM_TIMEFRAMES tf) { R_tf_check(tf); RSym* r = R_find(s); return r ? (int)r->loaded : 0; }
int CopyTime(const string& s, ENUM_TIMEFRAMES tf, int start, int count, MqlArray<datetime>& out) {
  R_tf_check(tf); RSym* r = R_find(s); if (!r) return -1;
  size_t n = r->bars.size();
  if ((size_t)start + count > r->loaded && r->loaded < n && r->loaded < (size_t)R_maxbars) {
    if (r->pending == 0) { r->pending = 1; return -1; }
    r->pending = 0; r->loaded = std::min(n, std::min(r->loaded + R_chunk, (size_t)R_maxbars)); }
  if ((size_t)start >= r->loaded) return -1;
  int k = (int)std::min((size_t)count, r->loaded - start);
  out.v.resize(k);
  for (int i = 0; i < k; i++) out.v[i] = r->bars[n - 1 - (start + k - 1 - i)].time;   // dalla piu' vecchia
  return k; }
int CopyRates(const string& s, ENUM_TIMEFRAMES tf, datetime from, datetime to, MqlArray<MqlRates>& out) {
  R_tf_check(tf); RSym* r = R_find(s); if (!r) return -1;
  if (r->asked[from]++ == 0) return -1;   // la prima richiesta fa solo partire la costruzione della serie
  size_t n = r->bars.size(), first = n - r->loaded;
  out.v.clear();
  for (size_t i = first; i < n; i++) if (r->bars[i].time >= from && r->bars[i].time <= to) out.v.push_back(r->bars[i]);
  return (int)out.v.size(); }
int CopyTicksRange(const string& s, MqlArray<MqlTick>& out, uint flags, ulong from_msc, ulong to_msc) {
  RSym* r = R_find(s); if (!r) return -1;
  out.v.clear();
  for (auto& t : r->ticks) if ((ulong)t.time_msc >= from_msc && (ulong)t.time_msc <= to_msc) out.v.push_back(t);
  return (int)out.v.size(); }

int TerminalInfoInteger(ENUM_TERMINAL_INFO_INTEGER p) { return p == TERMINAL_MAXBARS ? R_maxbars : 4620; }
string AccountInfoString(ENUM_ACCOUNT_INFO_STRING p) { return "USD"; }
long AccountInfoInteger(ENUM_ACCOUNT_INFO_INTEGER p) {
  if (p == ACCOUNT_LEVERAGE) return 500; if (p == ACCOUNT_TRADE_MODE) return ACCOUNT_TRADE_MODE_DEMO; return 0; }
bool OrderCalcMargin(ENUM_ORDER_TYPE t, const string& s, double vol, double price, double& margin) {
  margin = price * 100 * vol / 500; return true; }
bool HistorySelect(datetime from, datetime to) { return true; }
int HistoryDealsTotal() { return (int)R_deals.size(); }
ulong HistoryDealGetTicket(int i) { return (ulong)i + 1; }
string HistoryDealGetString(ulong t, ENUM_DEAL_PROPERTY_STRING p) { return R_deals[t - 1].sym; }
double HistoryDealGetDouble(ulong t, ENUM_DEAL_PROPERTY_DOUBLE p) {
  RDeal& d = R_deals[t - 1]; return p == DEAL_VOLUME ? d.vol : p == DEAL_COMMISSION ? d.comm : p == DEAL_FEE ? d.fee : 0; }
long HistoryDealGetInteger(ulong t, ENUM_DEAL_PROPERTY_INTEGER p) { return R_deals[t - 1].type; }

datetime TimeTradeServer() { return R_now; }
datetime TimeGMT() { return R_now - 7200; }
datetime TimeCurrent() { return R_now; }
datetime StructToTime(MqlDateTime& dt) { struct tm g = {}; g.tm_year = dt.year - 1900; g.tm_mon = dt.mon - 1;
  g.tm_mday = dt.day; g.tm_hour = dt.hour; g.tm_min = dt.min; g.tm_sec = dt.sec; return (datetime)timegm(&g); }
bool TimeToStruct(datetime t, MqlDateTime& dt) { time_t tt = (time_t)t; struct tm g; gmtime_r(&tt, &g);
  dt.year = g.tm_year + 1900; dt.mon = g.tm_mon + 1; dt.day = g.tm_mday; dt.hour = g.tm_hour; dt.min = g.tm_min;
  dt.sec = g.tm_sec; dt.day_of_week = g.tm_wday; dt.day_of_year = g.tm_yday; return true; }
string TimeToString(datetime t, int mode) { time_t tt = (time_t)t; struct tm g; gmtime_r(&tt, &g); char b[40];
  if (mode & TIME_MINUTES) std::snprintf(b, 40, "%04d.%02d.%02d %02d:%02d", g.tm_year + 1900, g.tm_mon + 1, g.tm_mday,
                                         g.tm_hour, g.tm_min);
  else std::snprintf(b, 40, "%04d.%02d.%02d", g.tm_year + 1900, g.tm_mon + 1, g.tm_mday);
  return b; }
uint GetTickCount() { return (uint)R_sleep_ms; }
void Sleep(int ms) { R_sleep_ms += ms; }
bool IsStopped() { return false; }
int GetLastError() { return 0; }
void ResetLastError() {}

static std::map<int, FILE*> R_files; static int R_next = 1;
static std::string R_path(const std::string& n) { std::string p = R_out + "/" + n; for (auto& c : p) if (c == '\\') c = '/'; return p; }
bool FolderCreate(const string& n, int common) { return mkdir(R_path(n).c_str(), 0755) == 0; }
int FileOpen(const string& n, int flags, short delimiter) {
  FILE* f = std::fopen(R_path(n).c_str(), (flags & FILE_WRITE) ? "wb" : "rb"); if (!f) return INVALID_HANDLE;
  int h = R_next++; R_files[h] = f; return h; }
void FileClose(int h) { if (R_files.count(h)) { std::fclose(R_files[h]); R_files.erase(h); } }
unsigned long FileSize(int h) { if (!R_files.count(h)) return 0; FILE* f = R_files[h]; long p = std::ftell(f);
  std::fseek(f, 0, 2 /* fine del file */); long n = std::ftell(f); std::fseek(f, p, 0); return (unsigned long)n; }
template <typename T> uint FileReadArray(int h, MqlArray<T>& a, int start, int count) {
  if (!R_files.count(h) || count < 0) return 0;
  std::vector<T> tmp((size_t)count); size_t n = std::fread(tmp.data(), sizeof(T), (size_t)count, R_files[h]);
  if (a.v.size() < (size_t)start + n) a.v.resize((size_t)start + n);
  for (size_t i = 0; i < n; i++) a.v[start + i] = tmp[i];
  return (uint)n; }
// come MT5: copia 'count' byte (o fino alla fine) e si ferma al primo 0. Qui le stringhe restano in UTF-8.
string CharArrayToString(const MqlArray<uchar>& a, int start, int count, uint cp) { std::string s;
  int end = count < 0 ? (int)a.v.size() : std::min((int)a.v.size(), start + count);
  for (int i = start; i < end && a.v[i] != 0; i++) s += (char)a.v[i];
  return s; }
string ShortArrayToString(const MqlArray<ushort>& a, int start, int count) { std::string s;
  int end = count < 0 ? (int)a.v.size() : std::min((int)a.v.size(), start + count);
  for (int i = start; i < end; i++) { unsigned c = a.v[i]; if (c == 0) break;
    if (c < 0x80) s += (char)c;
    else if (c < 0x800) { s += (char)(0xC0 | (c >> 6)); s += (char)(0x80 | (c & 0x3F)); }
    else { s += (char)(0xE0 | (c >> 12)); s += (char)(0x80 | ((c >> 6) & 0x3F)); s += (char)(0x80 | (c & 0x3F)); } }
  return s; }
template <typename T> uint FileWriteArray(int h, const MqlArray<T>& a, uint start, uint count) {
  if (!R_files.count(h)) return 0;
  uint n = count == (uint)WHOLE_ARRAY ? (uint)a.v.size() - start : count;
  std::vector<T> tmp(a.v.begin() + start, a.v.begin() + start + n);
  return (uint)std::fwrite(tmp.data(), sizeof(T), n, R_files[h]); }
int StringToCharArray(const string& s, MqlArray<uchar>& a, int start, int count, uint cp) {
  int n = count < 0 ? (int)s.size() + 1 : count; a.v.resize(start + n);
  for (int i = 0; i < n; i++) a.v[start + i] = i < (int)s.size() ? (uchar)s[i] : 0;
  return n; }

static bool R_raw(const MqlArray<uchar>& key) {
  return R_crypt == 1 && key.v.size() == 4 && key.v[0] == 1 && key.v[1] == 0 && key.v[2] == 0 && key.v[3] == 0; }
int CryptEncode(ENUM_CRYPT_METHOD m, const MqlArray<uchar>& data, const MqlArray<uchar>& key, MqlArray<uchar>& out) {
  if (m != CRYPT_ARCH_ZIP || R_crypt == 0) return 0;
  std::vector<unsigned char> src(data.v.begin(), data.v.end()), dst(compressBound(src.size()) + 64);
  z_stream z = {}; deflateInit2(&z, Z_DEFAULT_COMPRESSION, Z_DEFLATED, R_raw(key) ? -15 : 15, 8, Z_DEFAULT_STRATEGY);
  z.next_in = src.data(); z.avail_in = (uInt)src.size(); z.next_out = dst.data(); z.avail_out = (uInt)dst.size();
  int rc = deflate(&z, Z_FINISH); size_t n = z.total_out; deflateEnd(&z);
  if (rc != Z_STREAM_END) return 0;
  out.v.assign(dst.begin(), dst.begin() + n); return (int)n; }
int CryptDecode(ENUM_CRYPT_METHOD m, const MqlArray<uchar>& data, const MqlArray<uchar>& key, MqlArray<uchar>& out) {
  if (m != CRYPT_ARCH_ZIP) return 0;
  std::vector<unsigned char> src(data.v.begin(), data.v.end()), res; unsigned char buf[65536];
  z_stream z = {}; inflateInit2(&z, R_raw(key) ? -15 : 15);
  z.next_in = src.data(); z.avail_in = (uInt)src.size(); int rc;
  do { z.next_out = buf; z.avail_out = sizeof buf; rc = inflate(&z, Z_NO_FLUSH);
       res.insert(res.end(), buf, buf + (sizeof buf - z.avail_out)); } while (rc == Z_OK);
  inflateEnd(&z); if (rc != Z_STREAM_END) return 0;
  out.v.assign(res.begin(), res.end()); return (int)res.size(); }

int StringLen(const string& s) { return (int)s.size(); }
int StringTrimLeft(string& s) { size_t i = s.find_first_not_of(" \t\r\n"); int c = (int)(i == std::string::npos ? s.size() : i); s.erase(0, c); return c; }
int StringTrimRight(string& s) { size_t i = s.find_last_not_of(" \t\r\n"); int c = (int)(s.size() - (i == std::string::npos ? 0 : i + 1)); s.erase(s.size() - c); return c; }
int StringSplit(const string& s, ushort sep, MqlArray<string>& out) { out.v.clear(); if (s.empty()) return 0; std::string cur;
  for (char ch : s) { if ((ushort)ch == sep) { out.v.push_back(cur); cur.clear(); } else cur += ch; } out.v.push_back(cur); return (int)out.v.size(); }
ushort StringGetCharacter(const string& s, int pos) { return (ushort)(unsigned char)s[pos]; }
string IntegerToString(long v, int len, ushort fill) { return std::to_string(v); }
string DoubleToString(double v, int digits) { char b[64]; std::snprintf(b, 64, "%.*f", digits, v); return b; }
bool StringToUpper(string& s) { for (auto& c : s) c = (char)std::toupper((unsigned char)c); return true; }
int StringFind(const string& s, const string& sub, int start) { size_t p = s.find(sub, start); return p == std::string::npos ? -1 : (int)p; }
string StringSubstr(const string& s, int start, int len) { if (start >= (int)s.size()) return "";
  return len < 0 ? s.substr(start) : s.substr(start, len); }
int StringReplace(string& s, const string& f, const string& r) { int c = 0; size_t p = 0;
  while ((p = s.find(f, p)) != std::string::npos) { s.replace(p, f.size(), r); p += r.size(); c++; } return c; }
string ShortToString(ushort c) { return std::string(1, (char)c); }
double MathAbs(double x) { return std::fabs(x); } double MathRound(double x) { return std::round(x); }
double MathCeil(double x) { return std::ceil(x); }
'''

MAIN = r'''
int main(int argc, char** argv) {
  // argomenti: specifica, cartella di uscita, barre max, ora del server, compressione (0/1/2), periodo
  R_out = argv[2]; R_maxbars = std::atoi(argv[3]); R_now = std::atoll(argv[4]); R_crypt = std::atoi(argv[5]);
  R_tf = std::atoi(argv[6]);
  std::ifstream in(argv[1]); std::string tag;
  while (in >> tag) {
    if (tag == "SYM") { RSym s; in >> s.name >> s.point >> s.digits >> s.visible >> s.custom >> s.expiration
                         >> s.trade_mode >> s.base_ccy >> s.profit_ccy >> s.swap_long >> s.swap_short >> s.server_first;
                         std::getline(in, s.desc); StringTrimLeft(s.desc); R_syms.push_back(s); }
    else if (tag == "B") { MqlRates b = {}; in >> b.time >> b.open >> b.high >> b.low >> b.close >> b.spread;
                           R_syms.back().bars.push_back(b); }
    else if (tag == "T") { MqlTick t = {}; in >> t.time_msc >> t.bid >> t.ask; t.time = t.time_msc / 1000;
                           R_syms.back().ticks.push_back(t); }
    else if (tag == "S") { RSess x; in >> x.day >> x.from >> x.to; R_syms.back().sess.push_back(x); }
    else if (tag == "D") { RDeal d; in >> d.sym >> d.vol >> d.comm >> d.fee >> d.type; R_deals.push_back(d); }
  }
  for (auto& s : R_syms) s.loaded = std::min<size_t>(s.bars.size(), 1000);
  OnStart();
  for (auto& s : R_syms) std::cout << "VISIBILE " << s.name << " " << s.visible << "\n";
  std::cout << "PERIODO_SBAGLIATO " << R_tf_bad << "\n";
  std::cout << "FINE attese_ms " << R_sleep_ms << "\n";
  return 0;
}
'''

DA = "2024.12.23"
A = "2025.01.08 12:00"
GIORNI_TICK = 6
ELENCO = "XAUUSD,XAGUSD,US500,USOIL,EURUSD,NAS100,GER40,JPN225,XPTUSD"
ATTESI = {"XAUUSD": "XAUUSD.r", "XAGUSD": "SILVER", "US500": "US500Cash", "USOIL": "USOUSD",
          "EURUSD": "EURUSD.r", "NAS100": "Nasdaq.cash", "GER40": "DE40"}


def ts(s: str) -> int:
    return calendar.timegm(pd.Timestamp(s.replace(".", "-")).timetuple())


# (nome, point, digits, visibile, custom, scadenza, modo di trading, valuta base, valuta profitto, descrizione, prezzo)
SIMBOLI = [
    ("XAUUSD.r", 0.01, 2, 1, 0, 0, 4, "XAU", "USD", "Gold vs US Dollar", 2650.0),
    ("GOLDEUR", 0.01, 2, 1, 0, 0, 4, "XAU", "EUR", "Gold vs Euro", None),                 # profitto in EUR
    ("XAGUSD.r", 0.001, 3, 1, 0, 0, 0, "XAG", "USD", "Silver (disabled)", None),          # non negoziabile
    ("SILVER", 0.001, 3, 1, 0, 0, 4, "XAG", "USD", "Silver vs US Dollar", 30.5),
    ("US500Cash", 0.01, 2, 0, 0, 0, 4, "USD", "USD", "US 500 Cash", 5900.0),
    ("US500F", 0.01, 2, 1, 0, ts("2025.03.21"), 4, "USD", "USD", "US 500 Future", None),  # con scadenza
    ("USOUSD", 0.001, 3, 1, 0, 0, 4, "USD", "USD", "WTI Crude, spot", 70.0),
    ("EURUSD", 0.00001, 5, 1, 0, 0, 4, "EUR", "USD", "Euro vs US Dollar", None),
    ("EURUSD.r", 0.00001, 5, 0, 0, 0, 4, "EUR", "USD", "Euro vs US Dollar raw", 1.04),
    ("Nasdaq.cash", 0.01, 2, 1, 0, 0, 4, "USD", "USD", "Nasdaq 100", 21000.0),
    ("GER40", 0.01, 2, 1, 1, 0, 4, "EUR", "EUR", "custom GER40", None),                  # simbolo personalizzato
    ("DE40", 0.01, 2, 1, 0, 0, 4, "EUR", "EUR", "Germany 40", 20000.0),
    ("XPTUSD.e", 0.01, 2, 1, 0, 0, 4, "XPT", "EUR", "Platinum in euro", None),      # unico candidato, in EUR
]
INIZIO, FINE = "2024-12-02", "2025-01-11"
ORA = ts("2025.01.10 22:00")


def barre_finte(seed: int, punti_inizio: int) -> pd.DataFrame:
    """Barre M1 lun-ven, con buchi alle 23:59, minuti mancanti, spread variabile e salti all'apertura."""
    rng = np.random.default_rng(seed)
    t = pd.date_range(INIZIO, FINE, freq="1min", inclusive="left")
    t = t[(t.dayofweek < 5) & ~((t.hour == 23) & (t.minute == 59))]
    t = t[rng.random(t.size) > 0.01]
    n = t.size
    salto = np.where(rng.random(n) < 0.3, rng.integers(-3, 4, n), 0)
    corpo = rng.integers(-40, 41, n)
    o = np.empty(n, np.int64)
    c = np.empty(n, np.int64)
    prec = punti_inizio
    for i in range(n):
        o[i] = prec + salto[i]
        c[i] = o[i] + corpo[i]
        prec = c[i]
    h = np.maximum(o, c) + rng.integers(0, 30, n)
    l = np.minimum(o, c) - rng.integers(0, 30, n)
    s = np.clip(20 + np.cumsum(rng.integers(-1, 2, n)) % 15, 1, None)
    return pd.DataFrame({"minuti": t.values.astype("datetime64[m]").astype(np.int64), "o": o, "h": h, "l": l,
                         "c": c, "s": s})


def tick_finti(seed: int, punto: float, prezzo: float) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    righe = []
    for giorno in pd.date_range("2025-01-02", "2025-01-10", freq="D"):
        if giorno.dayofweek >= 5:
            continue
        ms = np.sort(rng.integers(0, 86_400_000, 400)) + giorno.value // 1_000_000
        sp = rng.integers(5, 60, ms.size)
        bid = np.round(prezzo + rng.normal(0, 1, ms.size), 2)
        for m, b, x in zip(ms, bid, sp):
            righe.append((int(m), float(b), round(float(b) + x * punto, 8)))
    # nell'ultimo giorno (che rientra sempre nel conto): un bid zero da scartare e uno spread enorme (-> 4999)
    righe[-5] = (righe[-5][0], 0.0, righe[-5][2])
    righe[-9] = (righe[-9][0], righe[-9][1], round(righe[-9][1] + 7000 * punto, 8))
    return pd.DataFrame(righe, columns=["ms", "bid", "ask"]).sort_values("ms", kind="stable")


SESSIONI = [(1, 0, 86340), (2, 0, 86340), (3, 3600, 86340), (5, 0, 79200)]
DEAL = [("EURUSD.r", 0.1, -0.35, 0.0, 0), ("EURUSD.r", 0.1, -0.35, 0.0, 1), ("EURUSD.r", 0.0, 0.0, 0.0, 2),
        ("DE40", 1.0, -2.0, -0.5, 0)]


def specifica(path: Path) -> dict:
    """Scrive il finto terminale e ritorna le barre e i tick per i controlli."""
    dati, tick = {}, {}
    with open(path, "w") as f:
        for k, (nome, pt, dg, vis, cus, scad, modo, vb, vp, desc, prezzo) in enumerate(SIMBOLI):
            f.write(f"SYM {nome} {pt!r} {dg} {vis} {cus} {scad} {modo} {vb} {vp} {-1.5 * k!r} {0.25 * k!r} 0 {desc}\n")
            if prezzo is None:
                continue
            b = barre_finte(k + 1, int(round(prezzo / pt)))
            dati[nome] = b
            for r in b.itertuples(index=False):
                f.write(f"B {r.minuti * 60} {r.o * pt!r} {r.h * pt!r} {r.l * pt!r} {r.c * pt!r} {r.s}\n")
            if nome == "XAUUSD.r":
                tk = tick_finti(99, pt, prezzo)
                tick[nome] = tk
                for r in tk.itertuples(index=False):
                    f.write(f"T {r.ms} {r.bid!r} {r.ask!r}\n")
                for d, da, a in SESSIONI:
                    f.write(f"S {d} {da} {a}\n")
        for d in DEAL:
            f.write("D " + " ".join(str(x) for x in d) + "\n")
    return {"barre": dati, "tick": tick}


def build(inputs: dict[str, str], workdir: Path, name: str) -> Path:
    src = SCRIPT.read_text(encoding="utf-8")
    for key, value in inputs.items():
        src, k = re.subn(rf"(input\s+\w+\s+{key}\s*=\s*)[^;]+;", lambda m: m.group(1) + value + ";", src)
        assert k == 1, key
    # StringFormat, Print e Alert dello stub non fanno nulla: qui servono versioni vere
    for fn in ("StringFormat", "Print", "Alert"):
        src = re.sub(rf"\b{fn}\(", f"R_{fn}(", src)
    cpp = translate(src)
    stub_end = cpp.index("class CTrade")
    body_start = cpp.index("};", stub_end) + 2
    cpp = cpp[:body_start] + RUNTIME + cpp[body_start:] + MAIN
    f = workdir / f"{name}.cpp"
    f.write_text(cpp, encoding="utf-8")
    exe = workdir / name
    res = subprocess.run(["g++", "-std=c++17", "-O2", "-w", "-o", str(exe), str(f), "-lz"], capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stderr[:4000])
        raise SystemExit("compilazione del finto terminale fallita")
    return exe


def run(exe: Path, spec: Path, out: Path, maxbars: int = 100_000_000, crypt: int = 1, tf: int = 1) -> str:
    """Avvia il finto terminale. tf = periodo che lo script deve chiedere (stub: M1 = 1, H1 = 3, D1 = 4)."""
    out.mkdir(parents=True, exist_ok=True)
    res = subprocess.run([str(exe), str(spec), str(out), str(maxbars), str(ORA), str(crypt), str(tf)],
                         capture_output=True, text=True, timeout=600)
    if res.returncode != 0:
        print(res.stdout[-3000:], res.stderr[-3000:])
        raise SystemExit("il finto terminale si è fermato con un errore")
    return res.stdout


def attese(b: pd.DataFrame) -> pd.DataFrame:
    """Barre che lo script deve salvare: quelle tra DA e A."""
    m = (b.minuti * 60 >= ts(DA)) & (b.minuti * 60 <= ts(A))
    return b[m].reset_index(drop=True)


def controlla_barre(cartella: Path, dati: dict, modo_atteso: str) -> list[str]:
    errori = []
    for base, nome in ATTESI.items():
        try:
            serie = mt5data.leggi_simbolo(cartella, base)
        except (OSError, ValueError) as e:
            errori.append(f"{base}: non si legge ({e})")
            continue
        if serie.broker != nome:
            errori.append(f"{base}: broker {serie.broker} invece di {nome}")
        att = attese(dati[nome])
        got = serie.barre
        minuti = got.index.values.astype("datetime64[m]").astype(np.int64)
        same = (len(got) == len(att) and np.array_equal(minuti, att.minuti.to_numpy())
                and all(np.array_equal(got[k].to_numpy(), att[k].to_numpy()) for k in "ohlc")
                and np.array_equal(got["spread"].to_numpy(), att.s.to_numpy()))
        if not same:
            errori.append(f"{base}: barre diverse ({len(got)} lette, {len(att)} attese)")
            continue
        pt, dg = next((x[1], x[2]) for x in SIMBOLI if x[0] == nome)
        anni = pd.to_datetime(att.minuti * 60, unit="s").dt.year.to_numpy()
        if modo_atteso == "CSV":
            testi = [(p.read_bytes(), int(p.stem.rsplit("_", 1)[1])) for p in sorted(cartella.glob(f"{base}_*.csv"))]
            modi = {"CSV"}
        else:
            bl = mt5data.blocchi(cartella / f"{base}.m1z")
            testi = [(t, anno) for _, anno, t in bl]
            modi = {m for m, _, _ in bl}
        if modi != {modo_atteso}:
            errori.append(f"{base}: modi {modi} invece di {modo_atteso}")
        if [a for _, a in testi] != sorted(set(anni.tolist())):
            errori.append(f"{base}: anni {[a for _, a in testi]}")
        for testo, anno in testi:
            x = att[anni == anno]
            atteso = mt5data.codifica(base, anno, nome, pt, dg, x.minuti, x.o, x.h, x.l, x.c, x.s)
            if testo != atteso:
                errori.append(f"{base} {anno}: testo diverso dalla codifica Python")
    if mt5data.simboli_salvati(cartella) != sorted(ATTESI):
        errori.append(f"simboli salvati: {mt5data.simboli_salvati(cartella)}")
    return errori


def spread_atteso(tk: pd.DataFrame, b: pd.DataFrame, punto: float) -> pd.DataFrame:
    """Statistiche dello spread dei tick come in StatSpread() (ultimi GIORNI_TICK giorni con tick)."""
    tk = tk[(tk.bid > 0) & (tk.ask > 0)].copy()
    tk["giorno"] = tk.ms // 86_400_000
    giorni = sorted(tk.giorno.unique())[-GIORNI_TICK:]
    tk = tk[tk.giorno.isin(giorni)]
    sp = np.round((tk.ask - tk.bid) / punto).astype(np.int64)
    tk = tk.assign(sp=np.minimum(sp, 4999), ora=(tk.ms // 1000 % 86400) // 3600)
    righe = []
    m = (b.minuti * 60 >= giorni[0] * 86400) & (b.minuti * 60 <= giorni[-1] * 86400 + 86399)
    bb = b[m].assign(ora=(b.minuti[m] * 60 % 86400) // 3600)
    for ora in range(24):
        x = np.sort(tk.sp[tk.ora == ora].to_numpy())
        y = bb.s[bb.ora == ora].to_numpy()
        if x.size == 0 and y.size == 0:
            continue
        def q(p):
            return int(x[max(math.ceil(p * x.size), 1) - 1])
        righe.append({"ora": ora, "tick": x.size, "media": x.mean(), "mediana": q(0.5), "p90": q(0.9),
                      "massimo": int(x.max()), "barre": y.size, "media_barre": y.mean()})
    return pd.DataFrame(righe)


def controlla_info(cartella: Path, dati: dict, compresso: bool) -> list[str]:
    errori = []
    info = mt5data.leggi_info(cartella)
    g = info["generale"][-1]
    if g.get("non_trovati", "").split() != ["JPN225", "XPTUSD"]:
        errori.append(f"non trovati: {g.get('non_trovati')!r}")
    if g.get("compressione") != ("si" if compresso else "no"):
        errori.append(f"compressione: {g.get('compressione')}")
    if g.get("ora_server_meno_gmt_secondi") != "7200" or g.get("conto") != "demo" or g.get("valuta_conto") != "USD":
        errori.append(f"generale: {g}")
    sim = info["simboli"].set_index("nostro")
    if dict(sim["broker"]) != ATTESI:
        errori.append(f"nomi trovati: {dict(sim['broker'])}")
    eur = sim.loc["EURUSD"]
    if (eur.commissioni, eur.lotti_storico, eur.deal_storico) != (0.7, 0.2, 2):
        errori.append(f"commissioni EURUSD: {eur.commissioni} {eur.lotti_storico} {eur.deal_storico}")
    de = sim.loc["GER40"]
    if (de.commissioni, de.lotti_storico, de.deal_storico) != (2.5, 1.0, 1):
        errori.append(f"commissioni GER40: {de.commissioni} {de.lotti_storico} {de.deal_storico}")
    xau = sim.loc["XAUUSD"]
    if (xau.point, xau.cifre, xau.descrizione) != (0.01, 2, "Gold vs US Dollar"):
        errori.append(f"XAUUSD: {xau.point} {xau.cifre} {xau.descrizione}")
    for base, nome in ATTESI.items():
        att = attese(dati["barre"][nome])
        if sim.loc[base, "barre"] != len(att):
            errori.append(f"{base}: barre nel file info {sim.loc[base, 'barre']} invece di {len(att)}")
    ses = info["sessioni"]
    ses_x = [(int(r.giorno), r.da, r.a) for r in ses[ses.simbolo == "XAUUSD"].itertuples()]
    ses_a = [(d, f"{da // 3600:02d}:{da % 3600 // 60:02d}", f"{a // 3600:02d}:{a % 3600 // 60:02d}") for d, da, a in SESSIONI]
    if ses_x != ses_a or len(ses) != len(SESSIONI):
        errori.append(f"sessioni: {ses_x}")
    st = info["spread_tick"]
    if set(st.simbolo) != {"XAUUSD"}:
        errori.append(f"spread dei tick per {set(st.simbolo)} (attesi solo per XAUUSD)")
    got = st[st.simbolo == "XAUUSD"].reset_index(drop=True)
    exp = spread_atteso(dati["tick"]["XAUUSD.r"], dati["barre"]["XAUUSD.r"], 0.01)
    if len(got) != len(exp):
        errori.append(f"spread: {len(got)} ore invece di {len(exp)}")
    else:
        for c in ("ora", "tick", "mediana", "p90", "massimo", "barre"):
            if not np.array_equal(got[c].to_numpy(np.int64), exp[c].to_numpy(np.int64)):
                errori.append(f"spread: colonna {c} diversa")
        for c in ("media", "media_barre"):
            if not np.allclose(got[c].to_numpy(float), exp[c].to_numpy(float), rtol=0, atol=1e-8):
                errori.append(f"spread: colonna {c} diversa")
        if exp.massimo.max() != 4999:
            errori.append("il test dello spread enorme non è servito")
    nomi = set(info["tutti_i_simboli"].nome)
    if nomi != {x[0] for x in SIMBOLI}:
        errori.append("elenco dei simboli del broker incompleto")
    return errori


# ----------------------------------------------------------------------------- barre da 1 ora (H1)

DA_H1 = "2023.11.01"
TF_H1 = 3                       # PERIOD_H1 nello stub
# (nome, point, digits, visibile, descrizione, prezzo, primo giorno, data del server a mezzanotte)
SIMBOLI_H1 = [
    ("S&P.fut", 0.01, 2, 1, "S&P 500 index future", 5000.0, "2023-10-02", False),
    ("US500", 0.01, 2, 0, "S&P 500 index cash", 4990.0, "2023-10-02", False),
    ("NAS100.fut", 0.01, 2, 1, "Nasdaq 100 index future", 18000.0, "2023-10-02", False),
    ("US100", 0.01, 2, 0, "US Tech 100 index cash", 17950.0, "2023-10-02", False),
    ("EURUSD", 0.00001, 5, 1, "Euro vs US Dollar", 1.08, "2023-10-02", False),
    ("COPPER.fut", 0.0001, 4, 0, "Copper", 4.1, "2024-03-05", True),   # storia che parte dopo
    ("XAUUSD", 0.01, 2, 0, "Gold", 2000.0, "2023-10-02", False),                     # non e' nell'elenco
    ("GERIDX", 0.01, 2, 0, "Germany index cash", 15000.0, "2023-10-02", False),     # 6 lettere, non e' una coppia
]
LISTA = "# elenco di prova\nS&P.fut\nUS500, NAS100\n\nCOPPER.fut\r\neurusd\nNONESISTE.fut\nGERIDX\n"
ATTESI_H1 = {"SPFUT": "S&P.fut", "US500": "US500", "NAS100": "US100", "COPPERFUT": "COPPER.fut", "EURUSD": "EURUSD",
             "GERIDX": "GERIDX"}
# lo stesso elenco (US500 ed EURUSD) salvato in modi diversi, per esempio dal Blocco note di Windows
VARIANTI_LISTA = [
    ("UTF-8 con BOM", "﻿# note\r\nUS500   # indice\r\n\r\n  eurusd\r\n", "utf-8"),
    ("Unicode (UTF-16)", "﻿# note\r\nUS500\r\neurusd\r\n", "utf-16-le"),
    ("fine riga \\r", "# note\rUS500\reurusd", "ascii"),
    ("una riga con virgole", "US500, eurusd", "ascii"),
]
VISIBILI_ALLA_FINE = {"S&P.fut": 1, "US500": 0, "NAS100.fut": 1, "US100": 0, "EURUSD": 1, "COPPER.fut": 0,
                      "XAUUSD": 0, "GERIDX": 0}


def barre_h1(seed: int, punti_inizio: int, primo_giorno: str) -> pd.DataFrame:
    """Barre da 1 ora lun-ven dalle 01:00 del primo giorno, con qualche ora mancante."""
    rng = np.random.default_rng(seed)
    t = pd.date_range(primo_giorno + " 01:00", FINE, freq="1h", inclusive="left")
    t = t[t.dayofweek < 5]
    t = t[np.r_[True, rng.random(t.size - 1) > 0.02]]
    n = t.size
    corpo = rng.integers(-400, 401, n)
    o = punti_inizio + np.cumsum(np.r_[0, corpo[:-1]]) + np.where(rng.random(n) < 0.2, rng.integers(-5, 6, n), 0)
    c = o + corpo
    h = np.maximum(o, c) + rng.integers(0, 200, n)
    l = np.minimum(o, c) - rng.integers(0, 200, n)
    s = rng.integers(5, 40, n)
    return pd.DataFrame({"minuti": t.values.astype("datetime64[m]").astype(np.int64), "o": o, "h": h, "l": l,
                         "c": c, "s": s})


def specifica_h1(path: Path) -> dict:
    dati, tick = {}, {}
    with open(path, "w") as f:
        for k, (nome, pt, dg, vis, desc, prezzo, giorno, mezzanotte) in enumerate(SIMBOLI_H1):
            primo_server = ts(giorno.replace("-", ".")) if mezzanotte else 0
            f.write(f"SYM {nome} {pt!r} {dg} {vis} 0 0 4 USD USD -1.0 0.5 {primo_server} {desc}\n")
            b = barre_h1(50 + k, int(round(prezzo / pt)), giorno)
            dati[nome] = b
            for r in b.itertuples(index=False):
                f.write(f"B {r.minuti * 60} {r.o * pt!r} {r.h * pt!r} {r.l * pt!r} {r.c * pt!r} {r.s}\n")
            if nome == "S&P.fut":
                tk = tick_finti(7, pt, prezzo)
                tick[nome] = tk
                for r in tk.itertuples(index=False):
                    f.write(f"T {r.ms} {r.bid!r} {r.ask!r}\n")
    return {"barre": dati, "tick": tick}


def prova_h1(td: Path) -> list[str]:
    errori = []
    spec = td / "terminale_h1.txt"
    dati = specifica_h1(spec)
    exe = build({"InpPeriodo": "PERIOD_H1", "InpSuffisso": '""', "InpCorrezioni": '""', "InpDa": f"D'{DA_H1}'",
                 "InpA": f"D'{A}'", "InpGiorniTick": str(GIORNI_TICK), "InpComprimi": "true"}, td, "esporta_h1")
    out = td / "uscita_h1"
    (out / "Esporta").mkdir(parents=True)
    (out / "Esporta" / "lista.txt").write_bytes(LISTA.encode("ascii"))
    log = run(exe, spec, out, tf=TF_H1)
    cartella = out / "Esporta"
    if "ALERT EsportaDati FINITO: 6 simboli su 7" not in log:
        errori.append("H1: messaggio finale mancante")
    if "PERIODO_SBAGLIATO 0" not in log:
        errori.append("H1: lo script ha chiesto barre di un altro periodo")
    attese_ms = int(re.search(r"FINE attese_ms (\d+)", log).group(1))
    if attese_ms > 60_000:
        errori.append(f"H1: {attese_ms / 1000:.0f} secondi di attesa (la prima barra dopo la data del server?)")
    visibili = dict((m.group(1), int(m.group(2))) for m in re.finditer(r"VISIBILE (\S+) (\d)", log))
    if visibili != VISIBILI_ALLA_FINE:
        errori.append(f"H1: Market Watch alla fine {visibili}")
    da, a = ts(DA_H1), ts(A)
    for base, nome in ATTESI_H1.items():
        try:
            serie = mt5data.leggi_simbolo(cartella, base, "H1")
        except (OSError, ValueError) as e:
            errori.append(f"H1 {base}: non si legge ({e})")
            continue
        b = dati["barre"][nome]
        att = b[(b.minuti * 60 >= da) & (b.minuti * 60 <= a)].reset_index(drop=True)
        got = serie.barre
        minuti = got.index.values.astype("datetime64[m]").astype(np.int64)
        if (serie.broker, serie.periodo) != (nome, "H1"):
            errori.append(f"H1 {base}: {serie.broker} {serie.periodo}")
        if not (len(got) == len(att) and np.array_equal(minuti, att.minuti.to_numpy())
                and all(np.array_equal(got[k].to_numpy(), att[k].to_numpy()) for k in "ohlc")):
            errori.append(f"H1 {base}: barre diverse ({len(got)} lette, {len(att)} attese)")
            continue
        pt, dg = next((x[1], x[2]) for x in SIMBOLI_H1 if x[0] == nome)
        anni = pd.to_datetime(att.minuti * 60, unit="s").dt.year.to_numpy()
        for _, anno, testo in mt5data.blocchi(cartella / f"{base}.h1z"):
            x = att[anni == anno]
            if testo != mt5data.codifica(base, anno, nome, pt, dg, x.minuti, x.o, x.h, x.l, x.c, x.s, "H1"):
                errori.append(f"H1 {base} {anno}: testo diverso dalla codifica Python")
    if mt5data.simboli_salvati(cartella, "H1") != sorted(ATTESI_H1) or mt5data.simboli_salvati(cartella):
        errori.append(f"H1: file salvati {sorted(p.name for p in cartella.iterdir())}")
    info = mt5data.leggi_info(cartella)
    g = info["generale"][-1]
    if (g.get("periodo"), g.get("elenco"), g.get("non_trovati", "").split()) != ("H1", "lista.txt", ["NONESISTEFUT"]):
        errori.append(f"H1: generale {g}")
    sim = info["simboli"].set_index("nostro")
    if dict(sim["broker"]) != ATTESI_H1:
        errori.append(f"H1: nomi trovati {dict(sim['broker'])}")
    rame = sim.loc["COPPERFUT"]
    if rame.nota != "" or rame.prima_barra != "2024.03.05 01:00":
        errori.append(f"H1: rame nota={rame.nota!r} prima barra {rame.prima_barra}")
    st = info["spread_tick"]
    got = st[st.simbolo == "SPFUT"].reset_index(drop=True)
    exp = spread_atteso(dati["tick"]["S&P.fut"], dati["barre"]["S&P.fut"], 0.01)
    if len(got) != len(exp) or not np.array_equal(got["tick"].to_numpy(np.int64), exp["tick"].to_numpy(np.int64)) \
            or not np.allclose(got["media_barre"].to_numpy(float), exp["media_barre"].to_numpy(float)):
        errori.append("H1: spread dei tick o delle barre diversi")
    print(f"{'barre da 1 ora con lista.txt':34s} {'ok' if not errori else 'ERRORI'}  "
          f"({len(list(cartella.iterdir()))} file, attese {attese_ms / 1000:.0f} s)")

    senza = td / "uscita_senza_lista"
    log = run(exe, spec, senza, tf=TF_H1)
    fermo = "ALERT EsportaDati: non trovo il file lista.txt" in log and not (senza / "Esporta").exists()
    print(f"{'senza lista.txt':34s} {'ok' if fermo else 'ERRORI'}")
    if not fermo:
        errori.append("senza lista.txt lo script non si ferma con l'avviso")

    for k, (nome, testo, codifica) in enumerate(VARIANTI_LISTA):
        o = td / f"uscita_lista_{k}"
        (o / "Esporta").mkdir(parents=True)
        (o / "Esporta" / "lista.txt").write_bytes(testo.encode(codifica))
        log = run(exe, spec, o, tf=TF_H1)
        ok = ("ALERT EsportaDati FINITO: 2 simboli su 2" in log and "PRINT US500 -> US500 (file US500.h1z)" in log
              and "PRINT eurusd -> EURUSD (file EURUSD.h1z)" in log)
        print(f"{'lista.txt ' + nome:34s} {'ok' if ok else 'ERRORI'}")
        if not ok:
            errori.append(f"lista.txt {nome}: elenco letto male")
    return errori


def main() -> int:
    errori: list[str] = []
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        spec = td / "terminale.txt"
        dati = specifica(spec)
        comuni = {"InpSimboli": f'"{ELENCO}"', "InpPeriodo": "PERIOD_M1", "InpSuffisso": '".r"',
                  "InpCorrezioni": '"NAS100=Nasdaq.cash"', "InpDa": f"D'{DA}'", "InpA": f"D'{A}'",
                  "InpGiorniTick": str(GIORNI_TICK)}
        exe_z = build({**comuni, "InpComprimi": "true"}, td, "esporta_z")
        exe_p = build({**comuni, "InpComprimi": "false"}, td, "esporta_p")

        prove = [("compresso (deflate grezzo)", exe_z, 1, "Z", True),
                 ("compresso con intestazione zlib", exe_z, 2, "Z", True),
                 ("compressione che non funziona", exe_z, 0, "CSV", False),
                 ("compressione spenta", exe_p, 1, "CSV", False)]
        for nome, exe, crypt, modo, compresso in prove:
            out = td / f"uscita_{crypt}_{exe.name}"
            log = run(exe, spec, out, crypt=crypt)
            if "ALERT EsportaDati FINITO: 7 simboli su 9" not in log:
                errori.append(f"{nome}: messaggio finale mancante")
            if "PERIODO_SBAGLIATO 0" not in log:
                errori.append(f"{nome}: lo script ha chiesto barre di un altro periodo")
            e = controlla_barre(out / "Esporta", dati["barre"], modo) + controlla_info(out / "Esporta", dati, compresso)
            errori += [f"{nome}: {x}" for x in e]
            mb = sum(p.stat().st_size for p in (out / "Esporta").iterdir()) / 1e6
            print(f"{nome:34s} {'ok' if not e else 'ERRORI'}  ({len(list((out / 'Esporta').iterdir()))} file, {mb:.2f} MB)")

        out = td / "uscita_poche_barre"
        log = run(exe_z, spec, out, maxbars=1000)
        fermo = "ALERT EsportaDati: in MT5 'Barre max nel grafico' vale 1000" in log and not (out / "Esporta").exists()
        print(f"{'Barre max troppo basso':34s} {'ok' if fermo else 'ERRORI'}")
        if not fermo:
            errori.append("con Barre max troppo basso lo script non si ferma")

        errori += prova_h1(td)

    for e in errori:
        print("ERRORE:", e)
    print("ESITO:", "OK" if not errori else f"{len(errori)} ERRORI")
    return 0 if not errori else 1


if __name__ == "__main__":
    sys.exit(main())
