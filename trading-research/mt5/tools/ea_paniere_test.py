"""Esegue l'EA PaniereGrande in un mini-simulatore C++ e confronta ogni operazione con quelle degli studi.

Il file .mq5 viene tradotto in C++ (come in mql5_syntax_check.py) e collegato a un piccolo "server" con i 14
mercati delle 35 idee: le barre da 1 ora vere (le stesse degli studi) diventano 4 tick per barra (apertura, minimo
e massimo nell'ordine degli studi, chiusura), con spread zero. Il server esegue ordini stop, stop e target lungo il
percorso del prezzo (nei salti all'apertura: ordini e stop al prezzo del salto, target al livello, come negli
studi), costruisce le barre da 1 ora e da 1 giorno e da' all'EA gli orari delle sedute del giorno (il mercato che
chiude prima). A ogni tick tutti i mercati arrivano prima al loro prezzo, poi l'EA li vede insieme. Controlla che:
  1. le 35 idee dell'EA siano quelle degli studi (research/portafoglio.py, punto F) con gli stessi pesi;
  2. le operazioni dell'EA siano le stesse delle funzioni degli studi (research/giorni.py, fabbrica.py, ore.py,
     giorni_b.py) sulle stesse barre e con spread zero, operazione per operazione: ingresso, direzione, prezzi,
     uscita ed esito; il lotto rischia la quota giusta del saldo per il peso dell'idea;
  3. dopo riavvii a meta' barra l'EA ritrovi il piano del giorno e faccia le stesse operazioni;
  4. lo stesso confronto valga su prezzi con piu' salti all'apertura (con i prezzi veri un ordine stop non parte
     quasi mai da un salto): ordini presi da un salto, stop e target rifatti dal prezzo d'ingresso vero;
  5. su un conto netting o con un rischio sbagliato l'EA non parta.
  6. la difesa per i conti prop (con il conto vero: risultati chiusi e aperti) dal 2024: con la perdita del giorno
     all'1% l'EA si ferma quando il conto scende dell'1% sotto il saldo di inizio giorno, chiude tutto entro il
     giorno, non apre niente fino al giorno dopo e poi riparte; con l'obiettivo al 3% e con la perdita massima
     allo 0,5% chiude tutto e si ferma per sempre; con l'obiettivo al 3% e la regola del giorno migliore al 50%
     (prove a una fase) continua finche' un giorno vale piu' di meta' del guadagno (risultati chiusi dalla storia
     del conto; oggi anche quelli aperti) e si ferma al primo momento in cui la regola e' rispettata, controllata
     qui dalle operazioni chiuse; con i riavvii a meta' barra tutto resta uguale. La stessa regola anche su una
     storia del conto scritta a mano (giorni che ripartono alle 01:00, swap e commissioni, un prelievo).

Differenze ammesse (contate a parte nel rapporto): le operazioni di piu' giorni che negli studi mancano perche' il
giorno d'uscita non c'e' ancora o non ha la barra delle 02:00 (lo studio lo guarda in anticipo; l'EA esce quando
puo'), e l'uscita d'ufficio su una barra che apre gia' oltre lo stop o il target (lo studio esce all'apertura per
tempo; sul server parte prima lo stop, allo stesso prezzo, o il target, al suo livello).

Non sostituisce lo Strategy Tester di MT5: spread, slittamenti e tick veri mancano.

    MT5_H1=/cartella/1h FABBRICA_CACHE=/cartella/lavoro python mt5/tools/ea_paniere_test.py
"""
from __future__ import annotations

import os
import pickle
import re
import subprocess
import sys
import tempfile
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from mt5.tools.mql5_syntax_check import translate  # noqa: E402

EA = ROOT / "mt5" / "PaniereGrande.mq5"
INIZIO = "2021-01-01"             # l'EA parte qui (dal 2021 ci sono le barre da 1 minuto negli studi)
STORIA = "2019-06-01"             # barre caricate prima della partenza: servono alle medie di 200 giorni
SALDO = 1e9                       # saldo del simulatore (fisso): il lotto si controlla senza arrotondamenti
INIZIO_PROP = "2024-01-01"        # prova della difesa prop (conto vero): gli ultimi anni bastano
RISCHIO = 0.005                   # InpRischio = 0.5 (%)
PASSO = 0.01

# Le 35 idee nell'ordine dell'EA: (studio, mercato, idea dello studio, uscita, peso). Uscita: (tenuta, stop in
# escursioni, target) per gli studi di piu' giorni, ((tipo, stop), target, durata) per quelli dentro la giornata.
IDEE = [
    ("giorni", "EURGBP", ("rottura", 10, -1, -1), (5, 2.0, 1), 1.0),
    ("giorni", "USDJPY", ("rottura", 20, -1, 1), (5, 2.0, 2), 0.5),
    ("giorni", "USDJPY", ("rsi2", 1), (10, 1.0, 1), 1.0),
    ("giorni", "USDCAD", ("serie3", 1), (1, 2.0, 1), 1.0),
    ("giorni", "USDSEK", ("rsi2", 1), (10, 2.0, 2), 1.0),
    ("giorni", "USDJPY", ("rottura", 10, -1, 1), (5, 2.0, 0), 0.5),
    ("giorni", "USDZAR", ("rsi2 sopra media 200",), (3, 0.5, 1), 1.0),
    ("giorni", "GBPUSD", ("rsi2 sopra media 200",), (1, 1.0, 2), 1.0),
    ("giorni", "USDCHF", ("giorno forte", 1, 0), (3, 0.5, 2), 1.0),
    ("fabbrica", "USDJPY", ("rottura", "notte asiatica 01-10", 1), (("F", 0.5), 5, 0), 0.5),
    ("fabbrica", "USDJPY", ("rottura", "notte asiatica 01-09", 1), (("V", 0.5), 2, 0), 0.5),
    ("ore", "USDJPY", ("rottura", "Europa 10-12", 1), (("F", 1.0), 0, 240), 1.0),
    ("ore", "JPN225", ("rottura", "giorno prima", 1), (("V", 0.5), 5, 0), 0.25),
    ("ore", "USDJPY", ("orario", 540, "pro", "apertura"), (("V", 0.35), 5, 0), 1 / 3),
    ("ore", "XAUUSD", ("orario", 480, "pro", 240), (("V", 0.5), 3, 0), 1.0),
    ("ore", "USDJPY", ("rottura", "Tokyo 02-05", 1), (("F", 1.0), 2, 240), 0.5),
    ("ore", "JPN225", ("orario", 240, "buy"), (("V", 0.2), 0, 0), 0.25),
    ("ore", "USDJPY", ("rottura", "Tokyo 02-05", 0), (("F", 1.0), 2, 240), 0.5),
    ("ore", "JPN225", ("orario", 420, "buy"), (("V", 0.5), 5, 0), 0.25),
    ("ore", "USDJPY", ("orario", 660, "pro", "apertura"), (("V", 0.35), 0, 0), 1 / 3),
    ("ore", "XAUUSD", ("rottura", "giorno prima", 0), (("F", 0.5), 5, 0), 0.5),
    ("ore", "XAUUSD", ("rottura", "Tokyo 02-05", 1), (("V", 1.0), 1, 0), 1.0),
    ("ore", "USDJPY", ("orario", 780, "pro", "apertura"), (("V", 0.5), 0, 240), 1.0),
    ("ore", "GBPJPY", ("rottura", "notte asiatica 01-09", 1), (("V", 0.35), 5, 0), 1.0),
    ("ore", "JPN225", ("orario", 300, "buy"), (("V", 0.35), 0, 0), 0.25),
    ("ore", "USDJPY", ("orario", 540, "pro", "ieri"), (("V", 0.35), 5, 0), 1 / 3),
    ("ore", "XAUUSD", ("orario", 660, "pro", "ieri"), (("V", 0.2), 0, 0), 0.5),
    ("giorni_b", "UKOIL", ("rottura", 55, 1, 1), (5, 2.0, 1), 1.0),
    ("giorni_b", "USOIL", ("rottura", 55, 1, 1), (10, 1.0, 1), 1.0),
    ("giorni_b", "SPA35", ("rottura", 20, -1, 1), (10, 2.0, 2), 0.5),
    ("giorni_b", "UKOIL", ("settimana", 2, 1), (3, 0.5, 0), 1.0),
    ("giorni_b", "USOIL", ("settimana", 2, 1), (10, 0.5, 0), 1.0),
    ("giorni_b", "UKOIL", ("rottura", 20, 1, 1), (5, 0.5, 2), 1.0),
    ("giorni_b", "XAUUSD", ("settimana", 4, 1), (1, 1.0, 0), 1.0),
    ("giorni_b", "EU50", ("rottura", 20, -1, 1), (10, 2.0, 2), 0.5),
]
# nome dell'input dell'EA (M_xxx) -> mercato degli studi (i nomi predefiniti degli input dell'EA)
MERCATI_EA = {"EURGBP": "EURGBP", "USDJPY": "USDJPY", "USDCAD": "USDCAD", "USDSEK": "USDSEK", "USDZAR": "USDZAR",
              "GBPUSD": "GBPUSD", "USDCHF": "USDCHF", "GBPJPY": "GBPJPY", "NIKKEI": "JPN225", "ORO": "XAUUSD",
              "BRENT": "UKOIL", "WTI": "USOIL", "IBEX": "SPA35", "STOXX": "EU50"}


# ----------------------------------------------------------------------------- le idee dell'EA

def _num(x: str) -> float:
    return 1 / 3 if x.strip() == "t3" else float(x)


def idee_dell_ea(src: str | None = None) -> list[tuple]:
    """Le 35 idee scritte in Definisci() dell'EA, tradotte nella forma di IDEE."""
    from research import fabbrica as fb
    from research import ore
    src = EA.read_text(encoding="utf-8") if src is None else src
    corpo = src[src.index("void Definisci()"):]
    corpo = corpo[:corpo.index("\n}\n")]
    out = {}
    for m in re.finditer(r"PiuGiorni\((\d+), M_(\w+), R_(\w+), (\d+), (-?\d+), (-?\d+), (\d+), (\d+), ([\d.]+), "
                         r"([\d.]+), ([\w.]+), \"", corpo):
        i, merc, regola, N, verso, lato, giorno, tenuta, stop, target, peso = m.groups()
        N, verso, lato, giorno = int(N), int(verso), int(lato), int(giorno)
        studio = "giorni_b" if merc in ("BRENT", "WTI", "IBEX", "STOXX", "ORO") else "giorni"
        idea = {"ROTTURA": ("rottura", N, verso, lato), "RSI2": ("rsi2", lato), "SERIE3": ("serie3", lato),
                "RSI2_MEDIA": ("rsi2 sopra media 200",), "FORTE": ("giorno forte", verso, lato),
                "SETTIMANA": ("settimana", giorno - 1, lato)}[regola]
        out[int(i)] = (studio, MERCATI_EA[merc], idea, (int(tenuta), float(stop), int(float(target))), _num(peso))
    for m in re.finditer(r"Fascia\((\d+), M_(\w+), T_(\w+), (\d+), (\d+), (\d+), (-?\d+), S_(\w), ([\d.]+), "
                         r"([\d.]+), (\d+), (\d+), ([\w.]+), \"", corpo):
        i, merc, tipo, a, b, fo, lato, st, stop, target, durata, fine, peso = m.groups()
        a, b, fo, fine = int(a), int(b), int(fo), int(fine)
        studio = "fabbrica" if fine == fb.FINE_GIORNO else ("ore" if fine == ore.ORA_FINE else "?")
        if tipo == "IERI":
            nome = ore.IERI[0] if (a, fo) == (ore.IERI[1], ore.IERI[3]) else "?"
        else:
            fasce = fb.FASCE if studio == "fabbrica" else ore.FASCE
            nome = next((f[0] for f in fasce if f[1:] == (a, b, fo)), "?")
        out[int(i)] = (studio, MERCATI_EA[merc], ("rottura", nome, int(lato)),
                       ((st, float(stop)), int(float(target)), int(durata)), _num(peso))
    for m in re.finditer(r"Orario\((\d+), M_(\w+), (\d+), RIF_(\w+), ([\d.]+), ([\d.]+), (\d+), (\d+), ([\w.]+), "
                         r"\"", corpo):
        i, merc, ora, rif, stop, target, durata, fine, peso = m.groups()
        idea = ("orario", int(ora), "buy") if rif == "SEMPRE" else \
            ("orario", int(ora), "pro", {"APERTURA": "apertura", "IERI": "ieri", "240": 240}[rif])
        studio = "ore" if int(fine) == ore.ORA_FINE else "?"
        out[int(i)] = (studio, MERCATI_EA[merc], idea, (("V", float(stop)), int(float(target)), int(durata)),
                       _num(peso))
    return [out.get(i) for i in range(max(out) + 1)] if out else []


def idee_degli_studi(cache: Path) -> list[tuple] | None:
    """Le 35 idee come le sceglie research/portafoglio.py (punto F) dai risultati salvati degli studi, con i pesi del
    paniere grande; None se mancano i file."""
    nomi = ("giorni_analisi.pkl", "analisi.pkl", "ore_analisi.pkl", "giorni_b_analisi.pkl", "paniere_grande.pkl")
    if not all((cache / f).exists() for f in nomi):
        return None
    ga = pickle.load(open(cache / "giorni_analisi.pkl", "rb"))["storici"]["passate"]
    fa = pickle.load(open(cache / "analisi.pkl", "rb"))["passate"]
    oa = pickle.load(open(cache / "ore_analisi.pkl", "rb"))["passate"]
    ba = pickle.load(open(cache / "giorni_b_analisi.pkl", "rb"))["passate"]
    pesi = pickle.load(open(cache / "paniere_grande.pkl", "rb"))["idee"]["peso"].to_numpy()
    out = []
    for _, r in ga[ga["giudizio"] == "regge"].iterrows():
        out.append(("giorni", r["simbolo"], r["idea"], (int(r["tenuta"]), float(r["stop"]), int(r["target"]))))
    for _, r in fa[fa["giudizio"] == "confermata"].iterrows():
        out.append(("fabbrica", r["simbolo"], r["idea"], (r["stop"], int(r["target"]), int(r["durata"]))))
    for _, r in oa[oa["giudizio"] == "regge"].iterrows():
        out.append(("ore", r["simbolo"], r["idea"], (r["stop"], int(r["target"]), int(r["durata"]))))
    for _, r in ba[ba["giudizio"] == "regge"].iterrows():
        out.append(("giorni_b", r["simbolo"], r["idea"], (int(r["tenuta"]), float(r["stop"]), int(r["target"]))))
    if len(out) != len(pesi):
        return None
    return [(*x, float(p)) for x, p in zip(out, pesi)]


def stesse_idee(a: list[tuple], b: list[tuple]) -> bool:
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if x is None or y is None or x[:4] != y[:4] or abs(x[4] - y[4]) > 1e-9:
            return False
    return True


# ----------------------------------------------------------------------------- simulatore C++

RUNTIME = r'''
#include <vector>
#include <map>
#include <unordered_map>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <algorithm>
struct R_Sym {
  string name;
  std::vector<long long> t, fineGiorno;            // inizio di ogni barra da 1 ora; fine dell'ultima barra del giorno
  std::vector<double> o, h, l, c;
  std::vector<long long> gT;                       // giorni: mezzanotte
  std::vector<long> gPrimo, gDi;                   // prima barra di ogni giorno; giorno di ogni barra
  long kb = -1; double px = 0, ph = 0, pl = 0; long long tt = 0;
};
struct R_Ord { ulong ticket, magic; int s, dir; double level, sl, tp, vol; long long exp, setup; };
struct R_Pos { ulong ticket, magic; int s, dir; double open, sl, tp, vol; long long time; long long nato; };
struct R_Done { ulong ticket, magic; int s, dir; long long t_in; double p_in; long long t_out; double p_out; int how;
  double vol; };
static std::vector<R_Sym> R_S;
static std::unordered_map<string, int> R_nomi;
static std::vector<R_Ord> R_ord;
static std::vector<R_Pos> R_pos;
static std::vector<R_Done> R_done;
static std::map<string, double> R_gv;
static long long R_now = 0, R_tick = 0;
static long R_selP = -1, R_selO = -1, R_modifiche = 0, R_cancellati = 0, R_scaduti = 0, R_rifiutati = 0, R_salti = 0;
static ulong R_ticket = 1, R_magic = 0;
static uint R_ret = 10009;
static bool R_hedge = true;
static double R_saldo = 1e9;
static bool R_conto = false;                     // conto vero: saldo con i risultati chiusi, conto con quelli aperti
static double R_chiuso = 0;
struct R_Gv { long long t; string n; double v, conto; };
static std::vector<R_Gv> R_gvlog;                // variabili della difesa prop, con il conto del momento
struct R_Deal { long long t; int tipo; double profitto, swap, commissione, tassa; };
static std::vector<R_Deal> R_deals;              // storia del conto: il saldo iniziale e le chiusure
static std::vector<long> R_scelte;               // operazioni della storia scelte da HistorySelect
static const ulong R_DEAL0 = 1000000000UL;       // ticket nella storia: R_DEAL0 + posizione in R_deals
static long R_storie = 0;                        // quante volte l'EA ha letto la storia

static int R_find(const string& n) { auto it = R_nomi.find(n); return it == R_nomi.end() ? -1 : it->second; }
static void R_record(const R_Pos& p, double price, int how) {
  R_chiuso += p.dir * (price - p.open) * p.vol;
  R_deals.push_back({R_now, p.dir > 0 ? (int)DEAL_TYPE_SELL : (int)DEAL_TYPE_BUY, p.dir * (price - p.open) * p.vol,
                      0, 0, 0});
  R_done.push_back({p.ticket, p.magic, p.s, p.dir, p.time, p.open, R_now, price, how, p.vol}); }

bool SymbolSelect(const string& s, bool sel) { return R_find(s) >= 0; }
double SymbolInfoDouble(const string& s, ENUM_SYMBOL_INFO_DOUBLE p) {
  int k = R_find(s);
  switch (p) {
    case SYMBOL_BID: case SYMBOL_ASK: return k >= 0 ? R_S[k].px : 0.0;
    case SYMBOL_VOLUME_MIN: case SYMBOL_VOLUME_STEP: return 0.01;
    case SYMBOL_VOLUME_MAX: return 1e12;
    default: return 0.0; } }              // passo del prezzo 0: prezzi in punti senza arrotondamenti
long SymbolInfoInteger(const string& s, ENUM_SYMBOL_INFO_INTEGER p) {
  if (p == SYMBOL_DIGITS) return 16;
  if (p == SYMBOL_EXPIRATION_MODE) return 15;
  if (p == SYMBOL_TRADE_MODE) return SYMBOL_TRADE_MODE_FULL;
  return 0; }
bool SymbolInfoTick(const string& s, MqlTick& t) {
  int k = R_find(s); if (k < 0 || R_S[k].kb < 0) return false;
  t.time = R_S[k].tt; t.bid = t.ask = t.last = R_S[k].px; t.volume = 1; t.time_msc = t.time * 1000; t.flags = 0;
  t.volume_real = 1; return true; }
// la seduta di oggi finisce con l'ultima barra del giorno (come se il broker desse gli orari giusti anche nelle feste)
bool SymbolInfoSessionTrade(const string& s, ENUM_DAY_OF_WEEK d, uint idx, datetime& from, datetime& to) {
  int k = R_find(s); if (k < 0 || R_S[k].kb < 0 || idx > 0) return false;
  const R_Sym& S = R_S[k]; from = 0; to = S.fineGiorno[S.kb] - (S.t[S.kb] / 86400) * 86400; return true; }
int MQLInfoInteger(ENUM_MQL_INFO_INTEGER p) { return p == MQL_TESTER ? 1 : 0; }
static double R_aperto() { double f = 0; for (const auto& q : R_pos) f += q.dir * (R_S[q.s].px - q.open) * q.vol; return f; }
double AccountInfoDouble(ENUM_ACCOUNT_INFO_DOUBLE p) {
  if (p == ACCOUNT_MARGIN_FREE) return 1e18;
  if (!R_conto) return R_saldo;
  return p == ACCOUNT_EQUITY ? R_saldo + R_chiuso + R_aperto() : R_saldo + R_chiuso; }
// sopra il conto R_soglia si scrive ogni momento in cui l'EA guarda (fino a quando la difesa prop lo ferma)
static double R_soglia = 0;
struct R_Eq { long long t; double conto; };
static std::vector<R_Eq> R_eqlog;
static void R_guarda() {
  if (R_soglia > 0) { double e = R_saldo + R_chiuso + R_aperto(); if (e >= R_soglia) R_eqlog.push_back({R_now, e}); } }
bool HistorySelect(datetime from, datetime to) {
  R_scelte.clear(); R_storie++;
  for (size_t k = 0; k < R_deals.size(); k++) if (R_deals[k].t >= from && R_deals[k].t <= to) R_scelte.push_back((long)k);
  return true; }
int HistoryDealsTotal() { return (int)R_scelte.size(); }
ulong HistoryDealGetTicket(int i) { return i >= 0 && i < (int)R_scelte.size() ? R_DEAL0 + (ulong)R_scelte[i] : 0; }
long HistoryDealGetInteger(ulong t, ENUM_DEAL_PROPERTY_INTEGER p) { const R_Deal& d = R_deals[(size_t)(t - R_DEAL0)];
  if (p == DEAL_TIME) return d.t; if (p == DEAL_TYPE) return d.tipo; if (p == DEAL_TICKET) return (long)t; return 1; }
double HistoryDealGetDouble(ulong t, ENUM_DEAL_PROPERTY_DOUBLE p) { const R_Deal& d = R_deals[(size_t)(t - R_DEAL0)];
  if (p == DEAL_PROFIT) return d.profitto; if (p == DEAL_SWAP) return d.swap; if (p == DEAL_COMMISSION) return d.commissione;
  if (p == DEAL_FEE) return d.tassa; return 0.0; }
string HistoryDealGetString(ulong t, ENUM_DEAL_PROPERTY_STRING p) { return ""; }
long AccountInfoInteger(ENUM_ACCOUNT_INFO_INTEGER p) {
  if (p == ACCOUNT_MARGIN_MODE) return R_hedge ? ACCOUNT_MARGIN_MODE_RETAIL_HEDGING : ACCOUNT_MARGIN_MODE_RETAIL_NETTING;
  return 1; }
bool OrderCalcMargin(ENUM_ORDER_TYPE t, const string& s, double vol, double price, double& margin) { return false; }
bool OrderCalcProfit(ENUM_ORDER_TYPE t, const string& s, double vol, double open, double close, double& profit) {
  profit = (t == ORDER_TYPE_BUY ? close - open : open - close) * vol; return true; }
int PositionsTotal() { return (int)R_pos.size(); }
ulong PositionGetTicket(int i) { if (i < 0 || i >= (int)R_pos.size()) return 0; R_selP = i; return R_pos[i].ticket; }
bool PositionSelectByTicket(ulong t) {
  for (size_t k = 0; k < R_pos.size(); k++) if (R_pos[k].ticket == t) { R_selP = (long)k; return true; } return false; }
string PositionGetString(ENUM_POSITION_PROPERTY_STRING p) { return R_S[R_pos[R_selP].s].name; }
long PositionGetInteger(ENUM_POSITION_PROPERTY_INTEGER p) { const R_Pos& q = R_pos[R_selP];
  if (p == POSITION_MAGIC) return (long)q.magic; if (p == POSITION_TYPE) return q.dir > 0 ? POSITION_TYPE_BUY : POSITION_TYPE_SELL;
  if (p == POSITION_TICKET) return (long)q.ticket; return q.time; }
double PositionGetDouble(ENUM_POSITION_PROPERTY_DOUBLE p) { const R_Pos& q = R_pos[R_selP];
  if (p == POSITION_PRICE_OPEN) return q.open; if (p == POSITION_SL) return q.sl; if (p == POSITION_TP) return q.tp;
  if (p == POSITION_VOLUME) return q.vol; return q.dir * (R_S[q.s].px - q.open) * q.vol; }
int OrdersTotal() { return (int)R_ord.size(); }
ulong OrderGetTicket(int i) { if (i < 0 || i >= (int)R_ord.size()) return 0; R_selO = i; return R_ord[i].ticket; }
long OrderGetInteger(ENUM_ORDER_PROPERTY_INTEGER p) { const R_Ord& q = R_ord[R_selO];
  if (p == ORDER_MAGIC) return (long)q.magic; if (p == ORDER_TIME_SETUP) return q.setup;
  if (p == ORDER_TYPE) return q.dir > 0 ? ORDER_TYPE_BUY_STOP : ORDER_TYPE_SELL_STOP;
  if (p == ORDER_TIME_EXPIRATION) return q.exp; return (long)q.ticket; }

// barre visibili: fino a quella in corso (fatta dei tick arrivati finora)
static MqlRates R_barra(const R_Sym& S, long j) {
  MqlRates r; r.time = S.t[j]; r.open = S.o[j]; r.tick_volume = 4; r.spread = 0; r.real_volume = 0;
  if (j == S.kb) { r.high = S.ph; r.low = S.pl; r.close = S.px; } else { r.high = S.h[j]; r.low = S.l[j]; r.close = S.c[j]; }
  return r; }
static MqlRates R_giorno(const R_Sym& S, long g) {
  long a = S.gPrimo[g], b = g + 1 < (long)S.gPrimo.size() ? S.gPrimo[g + 1] : (long)S.t.size();
  b = std::min(b, S.kb + 1);
  MqlRates r = R_barra(S, a); r.time = S.gT[g];
  for (long j = a + 1; j < b; j++) { MqlRates x = R_barra(S, j); r.high = std::max(r.high, x.high); r.low = std::min(r.low, x.low);
    r.close = x.close; }
  return r; }
static long R_ultimo(const R_Sym& S, ENUM_TIMEFRAMES tf) { return tf == PERIOD_D1 ? (S.kb < 0 ? -1 : S.gDi[S.kb]) : S.kb; }
static long long R_tempo(const R_Sym& S, ENUM_TIMEFRAMES tf, long j) { return tf == PERIOD_D1 ? S.gT[j] : S.t[j]; }
static MqlRates R_una(const R_Sym& S, ENUM_TIMEFRAMES tf, long j) { return tf == PERIOD_D1 ? R_giorno(S, j) : R_barra(S, j); }
static long R_cerca(const R_Sym& S, ENUM_TIMEFRAMES tf, long long t) {   // ultima barra visibile con tempo <= t
  const std::vector<long long>& v = tf == PERIOD_D1 ? S.gT : S.t;
  long j = (long)(std::upper_bound(v.begin(), v.end(), t) - v.begin()) - 1;
  return std::min(j, R_ultimo(S, tf)); }
int CopyRates(const string& s, ENUM_TIMEFRAMES tf, datetime start, int count, MqlArray<MqlRates>& out) {
  int k = R_find(s); if (k < 0 || (tf != PERIOD_D1 && tf != PERIOD_H1)) return -1;
  const R_Sym& S = R_S[k]; long j = R_cerca(S, tf, start);
  long a = std::max(0L, j - count + 1); out.v.clear();
  for (long q = a; q <= j; q++) out.v.push_back(R_una(S, tf, q));
  return (int)out.v.size(); }
int CopyRates(const string& s, ENUM_TIMEFRAMES tf, datetime from, datetime to, MqlArray<MqlRates>& out) {
  int k = R_find(s); if (k < 0 || (tf != PERIOD_D1 && tf != PERIOD_H1)) return -1;
  const R_Sym& S = R_S[k]; long j = R_cerca(S, tf, to); out.v.clear();
  long a = j; while (a >= 0 && R_tempo(S, tf, a) >= from) a--;
  for (long q = a + 1; q <= j; q++) out.v.push_back(R_una(S, tf, q));
  return (int)out.v.size(); }
int Bars(const string& s, ENUM_TIMEFRAMES tf, datetime from, datetime to) {
  int k = R_find(s); if (k < 0) return 0;
  const R_Sym& S = R_S[k]; long j = R_cerca(S, tf, to); long a = j;
  while (a >= 0 && R_tempo(S, tf, a) >= from) a--;
  return (int)(j - a); }
datetime TimeCurrent() { return R_now; }
datetime TimeTradeServer() { return R_now; }
datetime TimeGMT() { return R_now - 7200; }
bool TimeToStruct(datetime t, MqlDateTime& dt) {
  long long z = t / 86400 + 719468; long long era = (z >= 0 ? z : z - 146096) / 146097;
  long long doe = z - era * 146097, yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
  long long doy = doe - (365 * yoe + yoe / 4 - yoe / 100), mp = (5 * doy + 2) / 153;
  dt.day = (int)(doy - (153 * mp + 2) / 5 + 1); dt.mon = (int)(mp < 10 ? mp + 3 : mp - 9);
  dt.year = (int)(yoe + era * 400 + (dt.mon <= 2)); long long s = t % 86400;
  dt.hour = (int)(s / 3600); dt.min = (int)(s % 3600 / 60); dt.sec = (int)(s % 60);
  dt.day_of_week = (int)((t / 86400 + 4) % 7); dt.day_of_year = 0; return true; }
bool GlobalVariableCheck(const string& n) { return R_gv.count(n) > 0; }
double GlobalVariableGet(const string& n) { return R_gv[n]; }
datetime GlobalVariableSet(const string& n, double v) { R_gv[n] = v;
  if (n.find("_prop") != string::npos) R_gvlog.push_back({R_now, n, v, R_saldo + R_chiuso + R_aperto()});
  if (n.find("_propFine") != string::npos) R_soglia = 0;
  return R_now; }
bool EventSetTimer(int s) { return true; }
void EventKillTimer() {}
int StringLen(const string& s) { return (int)s.size(); }
int StringTrimLeft(string& s) { size_t a = s.find_first_not_of(' '); s = a == string::npos ? "" : s.substr(a); return 0; }
int StringTrimRight(string& s) { size_t b = s.find_last_not_of(' '); s = b == string::npos ? "" : s.substr(0, b + 1); return 0; }
int StringSplit(const string& s, ushort sep, MqlArray<string>& out) {
  out.v.clear(); if (s.empty()) return 0; size_t a = 0;
  while (true) { size_t b = s.find((char)sep, a); out.v.push_back(s.substr(a, b == string::npos ? string::npos : b - a));
    if (b == string::npos) break; a = b + 1; }
  return (int)out.v.size(); }
long StringToInteger(const string& s) { return std::atol(s.c_str()); }
string IntegerToString(long v, int len, ushort fill) { return std::to_string(v); }
double NormalizeDouble(double v, int digits) {
  if (digits > 10) return v; double m = std::pow(10.0, digits); return std::round(v * m) / m; }
double MathAbs(double x) { return std::fabs(x); }
double MathMax(double a, double b) { return a > b ? a : b; }
double MathMin(double a, double b) { return a < b ? a : b; }
double MathFloor(double x) { return std::floor(x); }
double MathRound(double x) { return std::round(x); }

static void R_apri(int s, int dir, double prezzo, double vol, double sl, double tp, ulong magic, ulong ticket) {
  R_pos.push_back({ticket, magic, s, dir, prezzo, sl, tp, vol, R_now, R_tick}); }
void CTrade::SetExpertMagicNumber(ulong m) { R_magic = m; }
void CTrade::SetDeviationInPoints(ulong d) {}
bool CTrade::SetTypeFillingBySymbol(const string& s) { return true; }
bool CTrade::Buy(double vol, const string& s, double price, double sl, double tp, const string& c) {
  int k = R_find(s); if (k < 0) { R_ret = 10013; return false; }
  R_apri(k, 1, R_S[k].px, vol, sl, tp, R_magic, R_ticket++); R_ret = 10009; return true; }
bool CTrade::Sell(double vol, const string& s, double price, double sl, double tp, const string& c) {
  int k = R_find(s); if (k < 0) { R_ret = 10013; return false; }
  R_apri(k, -1, R_S[k].px, vol, sl, tp, R_magic, R_ticket++); R_ret = 10009; return true; }
static bool R_stop(int dir, double vol, double price, const string& s, double sl, double tp, ENUM_ORDER_TYPE_TIME tt,
                   datetime exp) {
  int k = R_find(s); if (k < 0) { R_ret = 10013; return false; }
  if ((dir > 0 && price <= R_S[k].px) || (dir < 0 && price >= R_S[k].px)) { R_ret = 10015; R_rifiutati++; return false; }
  R_ord.push_back({R_ticket++, R_magic, k, dir, price, sl, tp, vol, tt == ORDER_TIME_SPECIFIED ? (long long)exp : 0LL, R_now});
  R_ret = 10008; return true; }
bool CTrade::BuyStop(double vol, double price, const string& s, double sl, double tp, ENUM_ORDER_TYPE_TIME tt,
                     datetime exp, const string& c) { return R_stop(1, vol, price, s, sl, tp, tt, exp); }
bool CTrade::SellStop(double vol, double price, const string& s, double sl, double tp, ENUM_ORDER_TYPE_TIME tt,
                      datetime exp, const string& c) { return R_stop(-1, vol, price, s, sl, tp, tt, exp); }
bool CTrade::PositionClose(ulong t, ulong dev) {
  for (size_t k = 0; k < R_pos.size(); k++) if (R_pos[k].ticket == t) {
    R_record(R_pos[k], R_S[R_pos[k].s].px, 0); R_pos.erase(R_pos.begin() + k); R_ret = 10009; return true; }
  R_ret = 10013; return false; }
bool CTrade::PositionModify(ulong t, double sl, double tp) {
  for (auto& p : R_pos) if (p.ticket == t) { p.sl = sl; p.tp = tp; R_modifiche++; R_ret = 10009; return true; }
  R_ret = 10013; return false; }
bool CTrade::OrderDelete(ulong t) {
  for (size_t k = 0; k < R_ord.size(); k++) if (R_ord[k].ticket == t) {
    R_ord.erase(R_ord.begin() + k); R_cancellati++; R_ret = 10009; return true; }
  R_ret = 10013; return false; }
uint CTrade::ResultRetcode() const { return R_ret; }
string CTrade::ResultRetcodeDescription() const { return R_ret == 10009 || R_ret == 10008 ? "done" : "invalid request"; }
ulong CTrade::ResultOrder() const { return R_ticket - 1; }

void OnTick();
// salto all'apertura della barra: ordini e stop al prezzo del salto, target al livello (come negli studi)
static void R_salto(int k, double P) {
  for (size_t j = 0; j < R_ord.size();) {
    const R_Ord o = R_ord[j];
    if (o.s == k && ((o.dir > 0 && P >= o.level) || (o.dir < 0 && P <= o.level))) {
      R_ord.erase(R_ord.begin() + j); R_apri(k, o.dir, P, o.vol, o.sl, o.tp, o.magic, o.ticket); R_salti++; }
    else j++; }
  for (size_t j = 0; j < R_pos.size();) {
    const R_Pos p = R_pos[j];
    int how = 0; double X = 0;
    if (p.s == k && p.nato != R_tick) {
      if (p.dir > 0) { if (P <= p.sl) { how = -1; X = P; } else if (p.tp > 0 && P >= p.tp) { how = 1; X = p.tp; } }
      else { if (P >= p.sl) { how = -1; X = P; } else if (p.tp > 0 && P <= p.tp) { how = 1; X = p.tp; } } }
    if (how != 0) { R_record(p, X, how); R_pos.erase(R_pos.begin() + j); } else j++; } }
// tratto continuo da px a b: ordini, stop e target ai loro livelli, nell'ordine in cui il prezzo li incontra; dopo ogni
// evento l'EA vede il tick (per cancellare l'altro ordine, rifare stop e target)
static void R_tratto(int k, double b, long long t0) {
  R_Sym& S = R_S[k];
  for (int guard = 0; guard < 10000; guard++) {
    double a = S.px; if (b == a) return; bool su = b > a, trovato = false; double x = 0;
    for (const auto& o : R_ord) if (o.s == k) {
      if (su && o.dir > 0 && a < o.level && o.level <= b && (!trovato || o.level < x)) { x = o.level; trovato = true; }
      if (!su && o.dir < 0 && a > o.level && o.level >= b && (!trovato || o.level > x)) { x = o.level; trovato = true; } }
    for (const auto& p : R_pos) if (p.s == k) {
      double y = 0; bool c = false;
      if (su) { if (p.dir > 0 && p.tp > 0 && p.tp <= b) { y = p.tp; c = true; } else if (p.dir < 0 && p.sl <= b) { y = p.sl; c = true; } }
      else { if (p.dir > 0 && p.sl >= b) { y = p.sl; c = true; } else if (p.dir < 0 && p.tp > 0 && p.tp >= b) { y = p.tp; c = true; } }
      if (c && (!trovato || (su ? y < x : y > x))) { x = y; trovato = true; } }
    if (!trovato) return;
    R_now = t0; S.tt = t0; S.px = x; S.ph = std::max(S.ph, x); S.pl = std::min(S.pl, x);
    for (size_t j = 0; j < R_ord.size();) {
      const R_Ord o = R_ord[j];
      if (o.s == k && o.level == x && (su ? o.dir > 0 : o.dir < 0)) {
        R_ord.erase(R_ord.begin() + j); R_apri(k, o.dir, x, o.vol, o.sl, o.tp, o.magic, o.ticket); }
      else j++; }
    for (size_t j = 0; j < R_pos.size();) {
      const R_Pos p = R_pos[j]; int how = 0;
      if (p.s == k) {
        if (su) { if (p.dir > 0 && p.tp > 0 && p.tp == x) how = 1; else if (p.dir < 0 && p.sl == x) how = -1; }
        else { if (p.dir > 0 && p.sl == x) how = -1; else if (p.dir < 0 && p.tp > 0 && p.tp == x) how = 1; } }
      if (how != 0) { R_record(p, x, how); R_pos.erase(R_pos.begin() + j); } else j++; }
    R_guarda(); OnTick(); } }
'''

MAIN = r'''
template <typename T> static std::vector<T> R_read(const std::string& f) {
  std::ifstream in(f, std::ios::binary); std::vector<T> v; T x;
  while (in.read((char*)&x, sizeof x)) v.push_back(x); return v; }
int main(int argc, char** argv) {
  std::string pre = argv[1]; long long start = std::atoll(argv[2]); R_hedge = std::atoi(argv[3]) == 1;
  long riavvia = argc > 4 ? std::atol(argv[4]) : 0;
  std::ifstream fs(pre + ".sym"); std::string nm;
  while (std::getline(fs, nm)) if (!nm.empty()) { R_Sym S; S.name = nm; R_nomi[nm] = (int)R_S.size(); R_S.push_back(S); }
  struct Ev { long long T; int s; long j; };
  std::vector<Ev> ev;
  for (size_t k = 0; k < R_S.size(); k++) {
    R_Sym& S = R_S[k]; std::string b = pre + "_" + std::to_string(k);
    S.t = R_read<long long>(b + ".t"); S.o = R_read<double>(b + ".o"); S.h = R_read<double>(b + ".h");
    S.l = R_read<double>(b + ".l"); S.c = R_read<double>(b + ".c");
    long n = (long)S.t.size(); S.gDi.resize(n); S.fineGiorno.resize(n);
    for (long j = 0; j < n; j++) {
      if (j == 0 || S.t[j] / 86400 != S.t[j - 1] / 86400) { S.gT.push_back((S.t[j] / 86400) * 86400); S.gPrimo.push_back(j); }
      S.gDi[j] = (long)S.gT.size() - 1; }
    for (long j = n - 1; j >= 0; j--)
      S.fineGiorno[j] = (j == n - 1 || S.gDi[j + 1] != S.gDi[j]) ? S.t[j] + 3600 : S.fineGiorno[j + 1];
    for (long j = 0; j < n; j++) {
      if (S.t[j] < start) { S.kb = j; S.px = S.c[j]; S.ph = S.h[j]; S.pl = S.l[j]; S.tt = S.t[j] + 3599; }
      else ev.push_back({S.t[j], (int)k, j}); } }
  std::stable_sort(ev.begin(), ev.end(), [](const Ev& a, const Ev& b) { return a.T < b.T; });
  R_now = start; R_saldo = std::atof(argv[5]); R_conto = argc > 6 && std::atoi(argv[6]) == 1;
  R_soglia = argc > 7 ? std::atof(argv[7]) : 0.0;
  R_deals.push_back({start - 1, (int)DEAL_TYPE_BALANCE, R_saldo, 0, 0, 0});
  int rc = OnInit();
  if (rc != INIT_SUCCEEDED) { std::cout << "INIT " << rc << "\n"; return 3; }
  static const long long off[4] = {0, 1, 2, 3599};
  auto prezzo = [](const R_Sym& S, long j, int q) {      // 4 tick per barra: apertura, i due estremi, chiusura
    bool sale = S.c[j] >= S.o[j];
    return q == 0 ? S.o[j] : (q == 1 ? (sale ? S.l[j] : S.h[j]) : (q == 2 ? (sale ? S.h[j] : S.l[j]) : S.c[j])); };
  long riavvii = 0;
  for (size_t a = 0; a < ev.size();) {
    size_t b = a; while (b < ev.size() && ev[b].T == ev[a].T) b++;
    for (int q = 0; q < 4; q++) {
      long long tau = ev[a].T + off[q];
      R_tick++;
      if (riavvia > 0 && R_tick % riavvia == 0) { OnDeinit(1); if (OnInit() != INIT_SUCCEEDED) return 5; riavvii++; }
      R_now = tau;
      for (size_t z = 0; z < R_ord.size();)
        if (R_ord[z].exp > 0 && R_ord[z].exp <= tau) { R_ord.erase(R_ord.begin() + z); R_scaduti++; } else z++;
      // prima tutti i mercati arrivano al loro tick (ordini, stop e target lungo la strada), poi l'EA li vede insieme:
      // cosi' l'EA non vede mai l'ora nuova con il prezzo vecchio di un altro mercato
      for (size_t e = a; e < b; e++) {
        int k = ev[e].s; long j = ev[e].j; R_Sym& S = R_S[k]; double P = prezzo(S, j, q);
        if (q == 0) { R_now = tau; S.kb = j; R_salto(k, P); S.px = S.ph = S.pl = P; S.tt = tau; }
        else R_tratto(k, P, S.tt); }
      for (size_t e = a; e < b; e++) {
        R_Sym& S = R_S[ev[e].s]; double P = prezzo(S, ev[e].j, q);
        S.px = P; S.ph = std::max(S.ph, P); S.pl = std::min(S.pl, P); S.tt = tau; }
      R_now = tau;
      R_guarda();
      OnTick(); }
    a = b; }
  for (auto& p : R_pos) R_done.push_back({p.ticket, p.magic, p.s, p.dir, p.time, p.open, -1, R_S[p.s].px, 9, p.vol});
  std::printf("ticket,magic,s,dir,t_in,p_in,t_out,p_out,how,vol\n");
  for (auto& d : R_done) std::printf("%lu,%lu,%d,%d,%lld,%.17g,%lld,%.17g,%d,%.17g\n", (unsigned long)d.ticket,
                                     (unsigned long)d.magic, d.s, d.dir, d.t_in, d.p_in, d.t_out, d.p_out, d.how, d.vol);
  std::printf("# riavvii %ld salti %ld modifiche %ld cancellati %ld scaduti %ld rifiutati %ld aperti %ld ordini %ld "
              "storie %ld\n", riavvii, R_salti, R_modifiche, R_cancellati, R_scaduti, R_rifiutati, (long)R_pos.size(),
              (long)R_ord.size(), R_storie);
  for (const auto& g : R_gvlog) std::printf("@ %s %lld %.17g %.17g\n", g.n.c_str(), g.t, g.v, g.conto);
  for (const auto& q : R_eqlog) std::printf("%% %lld %.17g\n", q.t, q.conto);
  return 0;
}
'''

# la regola del giorno migliore dell'EA su una storia del conto scritta a mano (righe da stdin): "deal t tipo profitto
# swap commissioni tasse" aggiunge un'operazione alla storia; "vedi t saldo conto" chiede all'EA la regola in quel
# momento e scrive il giorno migliore prima di oggi, il saldo di inizio oggi e se l'EA si fermerebbe (1) o no (0)
MAIN_STORIA = r'''
#include <sstream>
int main() {
  R_conto = true; std::string riga;
  while (std::getline(std::cin, riga)) {
    std::istringstream in(riga); std::string cmd; in >> cmd;
    if (cmd == "deal") { R_Deal d; in >> d.t >> d.tipo >> d.profitto >> d.swap >> d.commissione >> d.tassa;
      R_deals.push_back(d); }
    else if (cmd == "vedi") { long long t; double saldo, conto; in >> t >> saldo >> conto;
      R_now = t; R_saldo = saldo; R_chiuso = 0; g_propStoria = -1;
      int ok = GiornoMiglioreOk(GiornoProp(t), conto) ? 1 : 0;
      std::printf("%.17g %.17g %d\n", g_propMeglio, g_propBaseOggi, ok); } }
  return 0; }
'''


def build(inputs: dict[str, str], workdir: Path, name: str, main: str = MAIN) -> Path:
    src = EA.read_text(encoding="utf-8")
    for key, value in inputs.items():
        src, k = re.subn(rf"(input\s+\w+\s+{key}\s*=\s*)[^;]+;", rf"\g<1>{value};", src)
        assert k == 1, key
    cpp = translate(src)
    stub_end = cpp.index("class CTrade")
    body_start = cpp.index("};", stub_end) + 2
    cpp = cpp[:body_start] + RUNTIME + cpp[body_start:] + main
    f = workdir / f"{name}.cpp"
    f.write_text(cpp, encoding="utf-8")
    exe = workdir / name
    res = subprocess.run(["g++", "-std=c++17", "-O2", "-w", "-o", str(exe), str(f)], capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stderr[:6000])
        raise SystemExit("compilazione del simulatore fallita")
    return exe


def run(exe: Path, pre: Path, start: int, hedging: bool = True, riavvia: int = 0,
        saldo: float = SALDO, conto: bool = False, soglia: float = 0.0) -> tuple[int, str]:
    """`conto`: saldo e conto veri (risultati chiusi e aperti), per la difesa prop; di base il saldo e' fisso.
    `soglia` > 0: scrive ogni momento in cui l'EA guarda con il conto almeno a questo livello (righe "%")."""
    res = subprocess.run([str(exe), str(pre), str(start), "1" if hedging else "0", str(riavvia), repr(saldo),
                          "1" if conto else "0", repr(soglia)],
                         capture_output=True, text=True)
    return res.returncode, res.stdout


def parse(out: str, base: int = 880000) -> tuple[pd.DataFrame, dict]:
    lines = out.splitlines()
    meta = {}
    for ln in lines:
        if ln.startswith("#"):
            w = ln[1:].split()
            meta.update({w[k]: int(w[k + 1]) for k in range(0, len(w) - 1, 2)})
    df = pd.read_csv(StringIO("\n".join(ln for ln in lines if not ln.startswith(("#", "@", "%")))))
    df["idea"] = df["magic"] - base - 1
    return df.sort_values(["idea", "t_in", "ticket"], kind="stable").reset_index(drop=True), meta


# ----------------------------------------------------------------------------- dati e operazioni degli studi

def carica(d_h1: Path, cache: Path | None) -> dict:
    """Le barre da 1 ora dei 14 mercati come negli studi (research/giorni.py carica), con spread zero."""
    from research import giorni as gi
    out = {}
    for sim in dict.fromkeys(x[1] for x in IDEE):
        d, spec = gi.carica(sim, d_h1, cache)
        d.spread = np.zeros_like(d.spread)
        out[sim] = (d, spec)
    return out


def con_salti(dati: dict, seme: int = 1, quota: float = 0.25, ampiezza: float = 0.5) -> dict:
    """Le stesse barre, ma in una barra su quattro l'apertura salta lontano dalla chiusura di prima (fino a mezza
    escursione tipica di un'ora, nei due versi). Nei prezzi veri un ordine stop non parte quasi mai da un salto:
    con questi prezzi la prova passa anche dagli ordini presi da un salto e dagli stop rifatti dal prezzo vero."""
    from research import fabbrica as fb
    rng = np.random.default_rng(seme)
    out = {}
    for sim, (d, spec) in dati.items():
        o, h, l, c = (np.asarray(v, float).copy() for v in (d.o, d.h, d.l, d.c))
        stesso = np.r_[False, d.t[1:] // 1440 == d.t[:-1] // 1440]
        r = float(np.median(h - l))
        q = np.flatnonzero(stesso & (rng.random(o.size) < quota))
        o[q] = c[q - 1] + np.rint(rng.uniform(-ampiezza, ampiezza, q.size) * r)
        h, l = np.maximum(h, o), np.minimum(l, o)
        out[sim] = (fb.costruisci(sim, d.point, d.t, o, h, l, c, np.zeros(24), minuti_barra=d.minuti_barra), spec)
    return out


def operazioni_studio(k: int, d, spec) -> dict:
    """Le operazioni dell'idea k con le funzioni degli studi (spread zero, senza l'ipotesi pessimista)."""
    from research import fabbrica as fb
    from research import giorni as gi
    from research import giorni_b as gb
    from research import ore
    studio, _, idea, u, _ = IDEE[k]
    if studio in ("giorni", "giorni_b"):
        tenuta, stop, target = u
        pn = gi.piano(d) if studio == "giorni" else gb.piano(d)
        op = gi.esegui(d, spec, pn, gi.direzione(idea, gi.segnali(d), d), tenuta, stop, target)
        # le operazioni che lo studio salta perche' il giorno d'uscita non ha la barra delle 02:00 (o non c'e')
        d0 = gi.direzione(idea, gi.segnali(d), d)
        salta = (d0 != 0) & (pn["i_in"] >= 0) & (pn["uscite"][tenuta] < 0)
        op["saltate"] = d.t[pn["i_in"][salta]]
        return op
    stop, target, durata = u
    if studio == "fabbrica":
        return fb.esegui(d, fb.ingresso(d, idea), stop, target, durata)
    return fb.esegui(d, ore.ingresso(d, idea), stop, target, durata, ore.fine_giornata(d))


def confronta(ea: pd.DataFrame, dati: dict, inizio_min: int) -> pd.DataFrame:
    """Per ogni idea: operazioni uguali e diverse tra l'EA e lo studio, con le differenze ammesse."""
    righe = []
    for k, (studio, sim, idea, u, peso) in enumerate(IDEE):
        d, spec = dati[sim]
        op = operazioni_studio(k, d, spec)
        m = op["t_in"] >= inizio_min
        st = pd.DataFrame({"t_in": op["t_in"][m], "dir": op["dir"][m], "E": op["E"][m], "t_out": op["t_out"][m],
                           "X": op["X"][m], "esito": op["esito"][m], "sl": op["sl"][m]})
        e = ea[ea["idea"] == k]
        e = pd.DataFrame({"t_in_m": (e["t_in"] // 3600) * 60, "dir_e": e["dir"], "p_in": e["p_in"],
                          "t_out_m": np.where(e["t_out"] >= 0, (e["t_out"] // 3600) * 60, -1),
                          "all_apertura": (e["t_out"] >= 0) & (e["t_out"] % 3600 == 0), "p_out": e["p_out"],
                          "how": e["how"], "vol": e["vol"]})
        x = st.merge(e, left_on="t_in", right_on="t_in_m", how="outer", indicator=True)
        entrambe = x["_merge"] == "both"
        stesso_ingresso = entrambe & (x["dir"] == x["dir_e"]) & (np.abs(x["E"] - x["p_in"]) < 1e-6)
        stessa_uscita = (x["t_out_m"] == x["t_out"]) & (np.abs(x["X"] - x["p_out"]) < 1e-6)
        uguale = stesso_ingresso & stessa_uscita & (x["esito"] == x["how"])
        # l'uscita d'ufficio cade su una barra che apre oltre lo stop o il target: lo studio esce all'apertura per
        # tempo; sul server parte prima lo stop (stesso prezzo, l'apertura) o il target (al suo livello)
        salto = (stesso_ingresso & ~uguale & (x["t_out_m"] == x["t_out"]) & (x["esito"] == 0)
                 & x["all_apertura"].fillna(False).astype(bool)
                 & (((x["how"] == -1) & (np.abs(x["X"] - x["p_out"]) < 1e-6))
                    | ((x["how"] == 1) & (x["dir"] * (x["X"] - x["p_out"]) > 0))))
        saltate = set(op.get("saltate", np.zeros(0, np.int64)).tolist())
        solo_ea = x["_merge"] == "right_only"
        ammesse_ea = solo_ea & x["t_in_m"].isin(saltate)
        # lotto atteso come nell'EA: rischio x peso x saldo / perdita allo stop di un lotto, giu' al passo
        # (errore in passi del lotto: 0 se uguale; al piu' 1 se l'arrotondamento in giu' cade proprio sul bordo)
        lotto = np.nan
        if uguale.any():
            atteso = np.floor(RISCHIO * peso * SALDO / x.loc[uguale, "sl"] / PASSO + 1e-9) * PASSO
            lotto = float(np.max(np.abs(x.loc[uguale, "vol"] - atteso)) / PASSO)
        righe.append({"n": k + 1, "studio": studio, "mercato": sim, "op_studio": int(len(st)), "op_ea": int(len(e)),
                      "uguali": int(uguale.sum()), "salto_uscita": int(salto.sum()),
                      "saltate_studio": int(ammesse_ea.sum()), "solo_ea": int((solo_ea & ~ammesse_ea).sum()),
                      "solo_studio": int((x["_merge"] == "left_only").sum()),
                      "diverse": int((entrambe & ~uguale & ~salto).sum()), "errore_lotto": lotto})
    return pd.DataFrame(righe)


def esporta(dati: dict, wd: Path) -> tuple[Path, int, list[str]]:
    pre = wd / "prezzi"
    nomi = list(dati)
    (Path(str(pre) + ".sym")).write_text("\n".join(nomi) + "\n")
    da = pd.Timestamp(STORIA).value // 60_000_000_000
    for k, sim in enumerate(nomi):
        d = dati[sim][0]
        m = d.t >= da
        b = f"{pre}_{k}"
        (d.t[m] * 60).astype(np.int64).tofile(b + ".t")
        for nome, v in (("o", d.o), ("h", d.h), ("l", d.l), ("c", d.c)):
            np.asarray(v[m], np.float64).tofile(f"{b}.{nome}")
    return pre, int(pd.Timestamp(INIZIO).value // 1_000_000_000), nomi


COLONNE = ["op_studio", "op_ea", "uguali", "salto_uscita", "saltate_studio", "solo_ea", "solo_studio", "diverse"]


def prova(nome: str, dati: dict, wd: Path, tabella: bool) -> tuple[bool, Path, Path, int, str, dict]:
    """Fa girare l'EA sui prezzi `dati` e confronta le operazioni con gli studi; stampa il riassunto."""
    wd.mkdir(parents=True, exist_ok=True)
    pre, start, _ = esporta(dati, wd)
    exe = build({}, wd, "paniere")
    rc, out = run(exe, pre, start)
    if rc != 0:
        print(f"[{nome}] il simulatore si e' fermato (codice {rc}): {out[:500]}")
        return False, exe, pre, start, out, {}
    ea, meta = parse(out)
    tab = confronta(ea, dati, start // 60)
    fine = pd.Timestamp(max(dati[s][0].t[-1] for s in dati) * 60, unit="s")
    print(f"[{nome}] {pd.Timestamp(start, unit='s'):%d/%m/%Y} - {fine:%d/%m/%Y}: {len(ea)} operazioni dell'EA "
          f"({meta.get('aperti', 0)} ancora aperte alla fine), {meta.get('salti', 0)} ordini stop presi da un salto, "
          f"{meta.get('modifiche', 0)} stop e target rifatti dal prezzo vero, {meta.get('cancellati', 0)} ordini "
          f"cancellati dall'EA, {meta.get('scaduti', 0)} scaduti")
    if tabella:
        with pd.option_context("display.width", 200, "display.max_columns", 20):
            print(tab.to_string(index=False))
    tot = tab[COLONNE].sum()
    lotto = float(tab["errore_lotto"].max())
    buone = (tot["diverse"] == 0 and tot["solo_ea"] == 0 and tot["solo_studio"] == 0 and lotto <= 1.0001
             and tot["uguali"] > 0.99 * tot["op_studio"])
    print(f"[{nome}] {tot['uguali']} operazioni uguali allo studio su {tot['op_studio']}; ammesse: "
          f"{tot['salto_uscita']} con l'uscita d'ufficio su una barra che apre oltre lo stop o il target, "
          f"{tot['saltate_studio']} che lo studio salta (manca il giorno d'uscita); non spiegate: {tot['diverse']} "
          f"diverse, {tot['solo_ea']} solo nell'EA, {tot['solo_studio']} solo nello studio; "
          f"lotto giusto: {'sì' if lotto <= 1.0001 else 'NO'}")
    return bool(buone), exe, pre, start, out, meta


# ----------------------------------------------------------------------------- difesa prop

def eventi_prop(out: str) -> pd.DataFrame:
    """Le variabili della difesa prop scritte dall'EA: nome (Giorno, Inizio, Blocco, Fine), istante, valore, conto."""
    righe = [ln.split() for ln in out.splitlines() if ln.startswith("@ ")]
    return pd.DataFrame([{"nome": r[1].split("_prop")[-1], "t": int(r[2]), "v": float(r[3]), "conto": float(r[4])}
                         for r in righe], columns=["nome", "t", "v", "conto"])


def momenti(out: str) -> list[tuple[int, float]]:
    """I momenti in cui l'EA ha guardato il conto sopra la soglia di run() (righe "%"): istante e conto."""
    return [(int(r[1]), float(r[2])) for r in (ln.split() for ln in out.splitlines() if ln.startswith("% "))]


def regola_giorno_migliore(ea: pd.DataFrame, quando: list[tuple[int, float]], ora: int, quota: float,
                           saldo: float = SALDO) -> np.ndarray:
    """Per ogni momento (istante, conto): quota x guadagno meno il giorno migliore della prop, calcolato dalle
    operazioni chiuse (i giorni prima di oggi con i risultati chiusi, oggi con il conto meno il saldo di inizio
    giorno). >= 0: regola rispettata. Il giorno della prop riparte all'ora `ora`."""
    c = ea[ea["t_out"] >= 0]
    risultato = (c["dir"] * (c["p_out"] - c["p_in"]) * c["vol"]).to_numpy(float)
    giorno = (c["t_out"].to_numpy(np.int64) - ora * 3600) // 86400
    s = pd.Series(risultato).groupby(giorno).sum().sort_index()
    giorni, somme = s.index.to_numpy(np.int64), s.to_numpy(float)
    massimo, prima = np.maximum.accumulate(np.maximum(somme, 0.0)), np.cumsum(somme)
    out = []
    for t, conto in quando:
        j = int(np.searchsorted(giorni, (t - ora * 3600) // 86400))     # giorni chiusi prima di oggi: [0, j)
        meglio = max(massimo[j - 1] if j else 0.0, conto - saldo - (prima[j - 1] if j else 0.0))
        out.append(quota * (conto - saldo) - meglio)
    return np.array(out, float)


def _senza_meta(out: str) -> str:
    return "\n".join(ln for ln in out.splitlines() if not ln.startswith("#"))


def _chiuse_e_ferme(ea: pd.DataFrame, t: int, fine: int, ultimo: int) -> tuple[bool, bool]:
    """Dopo l'istante t: nessun ingresso prima di `fine`; le posizioni aperte a t chiuse prima di `fine`."""
    entrate = ((ea["t_in"] > t) & (ea["t_in"] < fine)).sum() == 0
    aperte = ea[(ea["t_in"] <= t) & ((ea["t_out"] > t) | (ea["t_out"] < 0))]
    chiuse = fine > ultimo or bool(((aperte["t_out"] >= 0) & (aperte["t_out"] < fine)).all())
    return bool(entrate), chiuse


def prova_prop(wd: Path, pre: Path, start: int, ultimo: int, ora: int = 1) -> bool:
    """La difesa prop con il conto vero (saldo iniziale = SALDO, rischio di base): perdita del giorno all'1%, obiettivo
    al 3%, perdita massima allo 0,5%; anche con i riavvii a meta' barra (stesse operazioni, stessi blocchi)."""
    ok = True
    base = {"InpPropSaldo": repr(SALDO), "InpPropPerditaGiorno": "90.0", "InpPropPerditaMax": "90.0"}
    # A. perdita del giorno: si ferma quando il conto scende dell'1% sotto il saldo di inizio giorno, fino al giorno dopo
    exe = build({**base, "InpPropPerditaGiorno": "1.0"}, wd, "prop_giorno")
    rc, out = run(exe, pre, start, conto=True)
    rc1, out1 = run(exe, pre, start, riavvia=1009, conto=True)
    ea, _ = parse(out)
    ev = eventi_prop(out)
    inizi = ev[ev["nome"] == "Inizio"]
    blocchi = ev[ev["nome"] == "Blocco"]
    giusti = entrate_ok = chiuse_ok = riprese = 0
    for _, b in blocchi.iterrows():
        prima = inizi[inizi["t"] <= b["t"]]
        if len(prima) and b["conto"] <= prima["v"].iloc[-1] - 0.01 * SALDO * (1 - 1e-12):
            giusti += 1
        fine = (int(b["v"]) + 1) * 86400 + ora * 3600
        e, c = _chiuse_e_ferme(ea, int(b["t"]), fine, ultimo)
        entrate_ok += e
        chiuse_ok += c
        riprese += bool((ea["t_in"] >= fine).any()) or fine > ultimo
    n = len(blocchi)
    a_ok = (rc == 0 and rc1 == 0 and n >= 5 and giusti == n and entrate_ok == n and chiuse_ok == n and riprese == n
            and _senza_meta(out1) == _senza_meta(out))
    print(f"[prop: perdita del giorno 1%] {n} giorni fermati: limite giusto {giusti}, niente ingressi fino al giorno "
          f"dopo {entrate_ok}, tutto chiuso entro il giorno {chiuse_ok}, ripartito il giorno dopo {riprese}; "
          f"uguale con i riavvii: {'sì' if _senza_meta(out1) == _senza_meta(out) else 'NO'}")
    ok &= a_ok
    # B e C. obiettivo e perdita massima: chiude tutto e si ferma per sempre (anche dopo i riavvii)
    fermi = {}
    for nome, extra, codice, soglia in (("obiettivo 3%", {"InpPropObiettivo": "3.0"}, 2, 1.03),
                                        ("perdita massima 0,5%", {"InpPropPerditaMax": "0.5"}, 1, 0.995)):
        exe = build({**base, **extra}, wd, "prop_fine")
        rc, out = run(exe, pre, start, conto=True)
        rc1, out1 = run(exe, pre, start, riavvia=1009, conto=True)
        ea, _ = parse(out)
        ev = eventi_prop(out)
        fine = ev[ev["nome"] == "Fine"]
        if rc != 0 or len(fine) != 1:
            print(f"[prop: {nome}] l'EA non si e' fermato una volta sola ({len(fine)})")
            ok = False
            continue
        t, v, conto = int(fine["t"].iloc[0]), int(fine["v"].iloc[0]), float(fine["conto"].iloc[0])
        fermi[nome] = (t, conto)
        limite = conto >= soglia * SALDO * (1 - 1e-12) if codice == 2 else conto <= soglia * SALDO * (1 + 1e-12)
        e, c = _chiuse_e_ferme(ea, t, 10**12, ultimo)
        chiuse = bool((ea.loc[ea["t_in"] <= t, "t_out"].between(0, t + 3 * 86400)).all())
        prima = int((ea["t_in"] <= t).sum())
        uguale = rc1 == 0 and _senza_meta(out1) == _senza_meta(out)
        b_ok = v == codice and limite and e and chiuse and prima > 0 and uguale
        print(f"[prop: {nome}] fermo il {pd.Timestamp(t, unit='s'):%d/%m/%Y %H:%M} dopo {prima} operazioni, conto "
              f"{conto / SALDO * 100 - 100:+.2f}%: limite giusto {'sì' if limite else 'NO'}, nessun ingresso dopo "
              f"{'sì' if e else 'NO'}, tutto chiuso {'sì' if chiuse else 'NO'}, uguale con i riavvii "
              f"{'sì' if uguale else 'NO'}")
        ok &= b_ok
    # D. regola del giorno migliore (prove a una fase): all'obiettivo del 3% si ferma solo se nessun giorno della prop
    # vale piu' del 50% del guadagno (oggi con i risultati aperti). Ogni momento in cui l'EA guarda il conto sopra
    # l'obiettivo viene scritto dal simulatore: prima dello stop la regola non deve valere mai, allo stop si'
    nome = "obiettivo 3% e giorno migliore al 50%"
    tol = 1e-9 * SALDO
    soglia = SALDO * (1.0 + 3.0 / 100.0)                   # come nell'EA: saldo x (1 + obiettivo / 100)
    exe = build({**base, "InpPropObiettivo": "3.0", "InpPropCostanza": "50.0"}, wd, "prop_costanza")
    rc, out = run(exe, pre, start, conto=True, soglia=soglia)
    rc1, out1 = run(exe, pre, start, riavvia=1009, conto=True, soglia=soglia)
    ea, meta = parse(out)
    fine = eventi_prop(out).query("nome == 'Fine'")
    quando = momenti(out)
    if rc != 0 or len(fine) != 1 or len(quando) < 2 or "obiettivo 3%" not in fermi:
        print(f"[prop: {nome}] l'EA non si e' fermato una volta sola dopo aver aspettato ({len(fine)}, "
              f"{len(quando)} momenti sopra l'obiettivo)")
        return False
    t, v, conto = int(fine["t"].iloc[0]), int(fine["v"].iloc[0]), float(fine["conto"].iloc[0])
    margine = regola_giorno_migliore(ea, quando, ora, 0.5)
    t0, c0 = fermi["obiettivo 3%"]
    toccato = quando[0][0] == t0 and abs(quando[0][1] - c0) <= tol    # dove si ferma l'EA senza la regola
    aspetta = bool((margine[:-1] < tol).all())
    ferma = v == 2 and margine[-1] > -tol and quando[-1][0] == t and abs(quando[-1][1] - conto) <= tol
    e, _ = _chiuse_e_ferme(ea, t, 10**12, ultimo)
    chiuse = bool((ea.loc[ea["t_in"] <= t, "t_out"].between(0, t + 3 * 86400)).all())
    storie = 0 < meta.get("storie", 0) <= len(quando)
    uguale = rc1 == 0 and _senza_meta(out1) == _senza_meta(out)
    print(f"[prop: {nome}] obiettivo toccato il {pd.Timestamp(t0, unit='s'):%d/%m/%Y %H:%M} "
          f"({c0 / SALDO * 100 - 100:+.2f}%, dove si ferma senza la regola: {'sì' if toccato else 'NO'}), regola non "
          f"rispettata nei {len(quando) - 1} momenti fino allo stop: {'sì' if aspetta else 'NO'}; fermo il "
          f"{pd.Timestamp(t, unit='s'):%d/%m/%Y %H:%M} a {conto / SALDO * 100 - 100:+.2f}% con la regola rispettata: "
          f"{'sì' if ferma else 'NO'}, nessun ingresso dopo {'sì' if e else 'NO'}, tutto chiuso "
          f"{'sì' if chiuse else 'NO'}, storia del conto letta {meta.get('storie', 0)} volte, uguale con i riavvii "
          f"{'sì' if uguale else 'NO'}")
    return ok and toccato and aspetta and ferma and e and chiuse and storie and uguale


COMPRA, VENDE, DEPOSITO = 0, 1, 2                       # tipi delle operazioni nella storia (ENUM_DEAL_TYPE)


def giorno_migliore_atteso(storia: list[tuple], t: int, saldo: float, conto: float, ora: int = 1,
                           iniziale: float = 100000.0, quota: float = 0.5) -> tuple[float, float, int]:
    """La regola scritta qui da capo: (giorno migliore prima di oggi, saldo di inizio oggi, 1 = si ferma). Contano le
    compravendite (profitto, swap, commissioni, tasse) dopo l'ultima operazione sul saldo, per giorno della prop."""
    da = max(x[0] for x in storia if x[1] == DEPOSITO)
    oggi = (t - ora * 3600) // 86400
    somme: dict[int, float] = {}
    for q, tipo, *soldi in storia:
        g = (q - ora * 3600) // 86400
        if tipo in (COMPRA, VENDE) and q >= da and g <= oggi:
            somme[g] = somme.get(g, 0.0) + sum(soldi)
    meglio = max([0.0] + [v for g, v in somme.items() if g < oggi])
    base = saldo - somme.get(oggi, 0.0)
    return meglio, base, int(max(meglio, conto - base) <= quota * (conto - iniziale))


def prova_storia(wd: Path) -> bool:
    """La regola del giorno migliore dell'EA (prove a una fase) su una storia del conto scritta a mano: giorni della
    prop che ripartono alle 01:00 (un'uscita alle 00:30 conta nel giorno prima), swap, commissioni e tasse, una
    commissione all'ingresso, un prelievo (conta solo quello che viene dopo), oggi con i risultati aperti (anche
    quando i chiusi di oggi sono piu' alti dei chiusi piu' aperti). Ogni risposta dell'EA va confrontata con la regola
    scritta qui da capo."""
    wd.mkdir(parents=True, exist_ok=True)
    exe = build({"InpPropSaldo": "100000.0", "InpPropObiettivo": "10.0", "InpPropCostanza": "50.0"}, wd, "storia",
                main=MAIN_STORIA)
    D = int(pd.Timestamp("2025-03-03").value // 1_000_000_000)           # un lunedi', mezzanotte del server
    ore = lambda h: D + int(h * 3600)  # noqa: E731
    passi = [("deal", (ore(-240), DEPOSITO, 100000.0, 0, 0, 0)),
             ("deal", (ore(0.5), VENDE, 300.0, 0, 0, 0)),                 # 00:30: giorno della prop di prima
             ("deal", (ore(1.5), VENDE, 200.0, -5.0, -3.0, -2.0)),
             ("deal", (ore(2), COMPRA, 0.0, 0, -4.0, 0)),                 # commissione all'ingresso
             ("deal", (ore(24.9), COMPRA, 50.0, 0, 0, 0)),                # 00:54 del giorno dopo: ancora lunedi'
             ("deal", (ore(27), VENDE, 400.0, -30.0, -7.0, -3.0)),         # il giorno migliore: 360
             ("deal", (ore(50), COMPRA, 100.0, 0, 0, 0)),
             ("vedi", (ore(53), 100996.0, 101060.0)),                     # regola rispettata
             ("vedi", (ore(53), 100996.0, 100660.0)),                     # guadagno troppo piccolo
             ("vedi", (ore(53), 100996.0, 101960.0)),                     # oggi, con gli aperti, e' il giorno migliore
             ("deal", (ore(51), COMPRA, 700.0, 0, 0, 0)),
             ("vedi", (ore(53), 101696.0, 101396.0)),                     # chiusi di oggi 800, con gli aperti 500
             ("deal", (ore(52), DEPOSITO, -1000.0, 0, 0, 0)),             # prelievo
             ("deal", (ore(54), VENDE, 100.0, 0, 0, 0)),
             ("vedi", (ore(55), 100796.0, 100860.0))]
    righe = "\n".join(f"{c} " + " ".join(repr(v) for v in x) for c, x in passi) + "\n"
    res = subprocess.run([str(exe)], input=righe, capture_output=True, text=True)
    risposte = [tuple(float(v) for v in r.split()) for r in res.stdout.splitlines()]
    attese, storia = [], []
    for c, x in passi:
        if c == "deal":
            storia.append(x)
        else:
            attese.append(giorno_migliore_atteso(list(storia), *x))
    giuste = sum(1 for a, b in zip(risposte, attese) if abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6
                 and int(a[2]) == b[2])
    fermi = sum(b[2] for b in attese)
    print(f"[prop: giorno migliore su una storia scritta a mano] risposte giuste {giuste} su {len(attese)} "
          f"(si ferma in {fermi}, continua in {len(attese) - fermi})")
    return res.returncode == 0 and len(risposte) == len(attese) and giuste == len(attese) and 0 < fermi < len(attese)


# ----------------------------------------------------------------------------- prova

def main() -> int:
    from research import giorni as gi
    ok = True
    ea_idee = idee_dell_ea()
    uguali = stesse_idee(ea_idee, [tuple(x) for x in IDEE])
    ok &= uguali
    print(f"[idee] le 35 idee dell'EA sono quelle di questa prova: {'sì' if uguali else 'NO'}")
    cache = Path(os.environ["FABBRICA_CACHE"]) if os.environ.get("FABBRICA_CACHE") else None
    studi = idee_degli_studi(cache) if cache is not None else None
    if studi is not None:
        same = stesse_idee(studi, [tuple(x) for x in IDEE])
        ok &= same
        print(f"[idee] sono quelle scelte dagli studi, con gli stessi pesi: {'sì' if same else 'NO'}")
    else:
        print("[idee] risultati degli studi non trovati (FABBRICA_CACHE): confronto con gli studi saltato")
    d_h1 = Path(os.environ.get("MT5_H1", gi.cartella_h1()))
    dati = carica(d_h1, cache)
    with tempfile.TemporaryDirectory() as td:
        wd = Path(td)
        buone, exe, pre, start, out, _ = prova("prezzi veri", dati, wd / "veri", tabella=True)
        ok &= buone
        if not out.startswith("ticket"):
            print("ESITO: DA CONTROLLARE")
            return 1

        # riavvii a meta' barra: stesse operazioni
        rc, out1 = run(exe, pre, start, riavvia=1009)
        _, meta1 = parse(out1) if rc == 0 else (None, {})
        same = rc == 0 and out1.split("#")[0] == out.split("#")[0]
        ok &= same and meta1.get("riavvii", 0) > 100
        print(f"[riavvii] {meta1.get('riavvii', 0)} riavvii dell'EA a meta' barra: operazioni identiche: "
              f"{'sì' if same else 'NO'}")

        # prezzi con piu' salti all'apertura: ordini presi da un salto e stop rifatti dal prezzo vero
        buone, _, _, _, _, meta2 = prova("prezzi con salti", con_salti(dati), wd / "salti", tabella=False)
        ok &= buone and meta2.get("salti", 0) > 50 and meta2.get("modifiche", 0) > 50

        # conto netting e rischio sbagliato: l'EA non deve partire
        rc, o2 = run(exe, pre, start, hedging=False)
        netting = rc == 3 and o2.strip() == "INIT 1"
        exe2 = build({"InpRischio": "20.0"}, wd / "veri", "rischio")
        rc, o3 = run(exe2, pre, start)
        param = rc == 3 and o3.strip() == "INIT 2"
        ok &= netting and param
        print(f"[conto netting] l'EA si ferma all'avvio: {'sì' if netting else 'NO'}; "
              f"[rischio 20%] si ferma all'avvio: {'sì' if param else 'NO'}")

        # difesa per i conti prop, sugli ultimi anni con il conto vero
        ultimo = int(max(dati[s][0].t[-1] for s in dati) * 60)
        ok &= prova_prop(wd / "veri", pre, int(pd.Timestamp(INIZIO_PROP).value // 1_000_000_000), ultimo)
        ok &= prova_storia(wd / "storia")
    print("ESITO:", "OK" if ok else "DA CONTROLLARE")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
