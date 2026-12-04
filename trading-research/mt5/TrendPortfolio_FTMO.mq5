//+------------------------------------------------------------------+
//|              TrendPortfolio_FTMO.mq5 (versione preconfigurata)   |
//|     Portafoglio trend following multi-strumento + protezione prop |
//+------------------------------------------------------------------+
//| VERSIONE PRECONFIGURATA PER FTMO (prova gratuita / fase 1)       |
//| Basta trascinarla sul grafico XAUUSD e premere OK.               |
//| Generata da mt5/tools/make_ftmo_variant.py: non modificarla a    |
//| mano, modifica TrendPortfolio_PropGuard.mq5 e rigenerala.        |
//|                                                                  |
//| COSA FA                                                          |
//| - Ogni giorno, per ogni strumento dell'elenco, calcola il segno   |
//|   del rendimento a 20/60/120/250 giorni (barre D1 chiuse) e ne    |
//|   fa la media: segnale tra -1 e +1 (o tra 0 e +1 se solo long).   |
//| - CARRY (dalla v1.10): stima dagli swap del broker quanto si      |
//|   incassa o si paga tenendo la posizione (differenziale di tassi, |
//|   dividendi, roll) e lo aggiunge al segnale con un peso (30%).    |
//| - Pesa ogni strumento per 1/volatilita' e scala TUTTO il          |
//|   portafoglio perche' la volatilita' stimata (con le correlazioni |
//|   degli ultimi 60 giorni) sia pari all'obiettivo (es. 8% annuo).  |
//| - Tetti: nozionale massimo per strumento e leva lorda massima.    |
//| - Ribilancia una volta al giorno dopo l'ora scelta, solo se la    |
//|   posizione si discosta piu' della soglia (meno costi).           |
//| - PROTEZIONE PROP: chiude tutto prima dei limiti di perdita       |
//|   giornaliera e totale (statica o trailing) e, se impostato, al   |
//|   raggiungimento del target della challenge.                      |
//| - Scrive il P&L giornaliero in un CSV per i controlli statistici  |
//|   (validation/oos_monitor.py e validation/analyze.py).            |
//|                                                                  |
//| COSA NON FA                                                      |
//| - Nessuna martingala, griglia, media di carico o hedging.         |
//| - Non garantisce profitti: e' un vantaggio statistico piccolo,    |
//|   con anni negativi possibili. Va provato in demo prima.          |
//+------------------------------------------------------------------+
#property copyright "trading-research"
#property version   "1.11"
#property description "Trend following giornaliero multi-strumento (20/60/120/250 giorni)"
#property description "+ carry dagli swap, volatilita' obiettivo, tetti di leva e protezione prop."

#include <Trade/Trade.mqh>

//====================================================================
// PARAMETRI
//====================================================================
input group "UNIVERSO"
input string InpSymbols = "XAUUSD,XAGUSD,USOIL.cash,UKOIL.cash,US500.cash,US100.cash,US30.cash,GER40.cash,UK100.cash,JP225.cash,EURUSD,GBPUSD,USDJPY,AUDUSD,USDCAD,USDCHF,NZDUSD"; // Simboli FTMO (quelli non trovati vengono saltati e scritti nel diario)
input string InpSuffix  = "";        // Suffisso del broker per ogni simbolo (es. ".pro")

input group "SEGNALE"
input string InpLookbacks = "20,60,120,250"; // Orizzonti del momentum (giorni)
input bool   InpAllowShort = true;          // true = long e short, false = solo long/flat
input int    InpVolDays = 60;               // Giorni per volatilita' e correlazioni
input double InpTargetVolPct = 8.0;         // Volatilita' annua obiettivo del portafoglio (%)
input double InpMaxGrossLeverage = 3.0;     // Esposizione lorda massima (nozionale/equity)
input double InpMaxWeight = 0.5;            // Nozionale massimo per strumento (frazione equity)
input double InpRebalanceThresholdPct = 25.0; // Ribilancia solo se scostamento > X% dell'obiettivo
input int    InpRebalanceHour = 16;         // Ora del server dopo cui ribilanciare (1 volta/giorno)
input double InpAnnualization = 252.0;      // Giorni di borsa per anno

input group "CARRY (dagli swap del broker)"
input double InpCarryWeight = 0.3;          // Peso del carry nel segnale (0 = solo trend)
input double InpCarryScale = 3.0;           // Segnale carry = carry / volatilita' x scala (max +-1)
input bool   InpCarryInTester = false;      // Usa il carry anche nel tester (usa gli swap ATTUALI, non storici)
input bool   InpCarryForexOnly = true;      // Carry solo sulle coppie di valute (swap piu' affidabili)

input group "PROTEZIONE PROP"
input bool   InpUseGuard = true;            // Attiva la protezione
input double InpInitialBalance = 0.0;       // Saldo iniziale del conto prop (0 = saldo al primo avvio)
input double InpDailyLossPct = 5.0;         // Perdita giornaliera massima della prop (% saldo iniziale)
input double InpMaxLossPct = 10.0;          // Perdita massima totale della prop (% saldo iniziale)
input bool   InpTrailingMaxLoss = false;    // true = perdita massima trailing (fine giornata)
input double InpGuardFraction = 0.8;        // Interviene a questa frazione dei limiti (0.8 = 80%)
input double InpProfitTargetPct = 10.0; // Target fase 1 FTMO: 10% (fase 2: 5, conto finanziato: 0)
input int    InpDayResetHour = 1; // Azzeramento giornaliero FTMO = mezzanotte italiana. Metti 0 se l'ora del server e' uguale a quella italiana

input group "ESECUZIONE"
input ulong  InpMagic = 770101;             // Numero magico
input int    InpDeviationPoints = 50;       // Slippage massimo (punti)
input bool   InpWriteCsv = true;            // CSV del P&L giornaliero (cartella Common\Files)
input bool   InpResetState = false;         // Azzera lo stato salvato (blocchi e saldo iniziale)

#define MAX_SYMBOLS 60

//====================================================================
// STATO
//====================================================================
CTrade   g_trade;
string   g_sym[];
int      g_nSym = 0;
int      g_lb[];
int      g_nLb = 0;
int      g_maxLb = 0;
int      g_lastRebalanceKey[];
int      g_failCount[];
int      g_failKey = -1;
double   g_cacheW[];
int      g_cacheKey = -1;
double   g_lastTrend[];
double   g_lastCarry[];
double   g_lastCarryAnnual[];
bool     g_lastCarryUsed[];
double   g_carryW = 0.0;

double   g_initial = 0.0;
double   g_dayRef = 0.0;
int      g_dayKey = -1;
double   g_floor = 0.0;
double   g_hwm = 0.0;
bool     g_stopToday = false;
bool     g_stopForever = false;
bool     g_targetHit = false;
double   g_lastLogEquity = 0.0;
string   g_gv = "";
bool     g_hedging = false;

//====================================================================
// UTILITA'
//====================================================================
string Trim(string s)
{
   StringTrimLeft(s);
   StringTrimRight(s);
   return s;
}

int DayKey(datetime t)
{
   datetime shifted = t - (datetime)(InpDayResetHour * 3600);
   MqlDateTime dt;
   TimeToStruct(shifted, dt);
   return dt.year * 10000 + dt.mon * 100 + dt.day;
}

string DayKeyToDate(int key)
{
   int y = key / 10000;
   int m = (key / 100) % 100;
   int d = key % 100;
   return StringFormat("%04d-%02d-%02d", y, m, d);
}

int ServerHour()
{
   MqlDateTime dt;
   TimeToStruct(TimeCurrent(), dt);
   return dt.hour;
}

bool ParseLookbacks()
{
   string parts[];
   ushort sep = StringGetCharacter(",", 0);
   int n = StringSplit(InpLookbacks, sep, parts);
   ArrayResize(g_lb, 0);
   g_nLb = 0;
   g_maxLb = 0;
   for(int i = 0; i < n; i++)
   {
      string s = Trim(parts[i]);
      if(StringLen(s) == 0)
         continue;
      int v = (int)StringToInteger(s);
      if(v < 2)
         continue;
      ArrayResize(g_lb, g_nLb + 1);
      g_lb[g_nLb] = v;
      g_nLb++;
      if(v > g_maxLb)
         g_maxLb = v;
   }
   return g_nLb > 0;
}

bool ParseSymbols()
{
   string parts[];
   ushort sep = StringGetCharacter(",", 0);
   int n = StringSplit(InpSymbols, sep, parts);
   ArrayResize(g_sym, 0);
   g_nSym = 0;
   for(int i = 0; i < n && g_nSym < MAX_SYMBOLS; i++)
   {
      string s = Trim(parts[i]);
      if(StringLen(s) == 0)
         continue;
      s = s + InpSuffix;
      if(!SymbolSelect(s, true))
      {
         PrintFormat("Simbolo %s non trovato presso questo broker: lo salto", s);
         continue;
      }
      ArrayResize(g_sym, g_nSym + 1);
      g_sym[g_nSym] = s;
      g_nSym++;
   }
   ArrayResize(g_lastRebalanceKey, g_nSym);
   ArrayResize(g_failCount, g_nSym);
   ArrayResize(g_lastTrend, g_nSym);
   ArrayResize(g_lastCarry, g_nSym);
   ArrayResize(g_lastCarryAnnual, g_nSym);
   ArrayResize(g_lastCarryUsed, g_nSym);
   for(int j = 0; j < g_nSym; j++)
   {
      g_lastRebalanceKey[j] = -1;
      g_failCount[j] = 0;
      g_lastTrend[j] = 0.0;
      g_lastCarry[j] = 0.0;
      g_lastCarryAnnual[j] = 0.0;
      g_lastCarryUsed[j] = false;
   }
   return g_nSym > 0;
}

//====================================================================
// STATO PERSISTENTE (sopravvive ai riavvii del terminale)
//====================================================================
void SaveState()
{
   GlobalVariableSet(g_gv + "INIT", g_initial);
   GlobalVariableSet(g_gv + "FLOOR", g_floor);
   GlobalVariableSet(g_gv + "HWM", g_hwm);
   GlobalVariableSet(g_gv + "STOP", g_stopForever ? 1.0 : 0.0);
   GlobalVariableSet(g_gv + "TARGET", g_targetHit ? 1.0 : 0.0);
}

void LoadState()
{
   if(InpResetState)
      GlobalVariablesDeleteAll(g_gv);

   double bal = AccountInfoDouble(ACCOUNT_BALANCE);
   if(InpInitialBalance > 0.0)
      g_initial = InpInitialBalance;
   else if(GlobalVariableCheck(g_gv + "INIT"))
      g_initial = GlobalVariableGet(g_gv + "INIT");
   else
      g_initial = bal;

   if(GlobalVariableCheck(g_gv + "FLOOR"))
      g_floor = GlobalVariableGet(g_gv + "FLOOR");
   else
      g_floor = g_initial * (1.0 - InpMaxLossPct / 100.0);

   if(GlobalVariableCheck(g_gv + "HWM"))
      g_hwm = GlobalVariableGet(g_gv + "HWM");
   else
      g_hwm = g_initial;

   g_stopForever = GlobalVariableCheck(g_gv + "STOP") && GlobalVariableGet(g_gv + "STOP") > 0.5;
   g_targetHit   = GlobalVariableCheck(g_gv + "TARGET") && GlobalVariableGet(g_gv + "TARGET") > 0.5;
   SaveState();
}

//====================================================================
// POSIZIONI
//====================================================================
double NetVolume(const string sym)
{
   double net = 0.0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0)
         continue;
      if(PositionGetString(POSITION_SYMBOL) != sym)
         continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      double v = PositionGetDouble(POSITION_VOLUME);
      if(PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY)
         net += v;
      else
         net -= v;
   }
   return net;
}

void ClosePositionsOf(const string sym)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0)
         continue;
      if(PositionGetString(POSITION_SYMBOL) != sym)
         continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      g_trade.SetTypeFillingBySymbol(sym);
      if(!g_trade.PositionClose(ticket, InpDeviationPoints))
         PrintFormat("%s: chiusura non riuscita (%u %s)", sym, g_trade.ResultRetcode(), g_trade.ResultRetcodeDescription());
   }
}

void CloseAll()
{
   for(int pass = 0; pass < 3; pass++)
   {
      bool any = false;
      for(int i = PositionsTotal() - 1; i >= 0; i--)
      {
         ulong ticket = PositionGetTicket(i);
         if(ticket == 0)
            continue;
         if((ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic)
            continue;
         string sym = PositionGetString(POSITION_SYMBOL);
         g_trade.SetTypeFillingBySymbol(sym);
         g_trade.PositionClose(ticket, InpDeviationPoints);
         any = true;
      }
      if(!any)
         break;
   }
}

// Arrotonda per difetto al passo del broker; 0 se sotto il lotto minimo
double NormalizeVolume(const string sym, double vol)
{
   double step = SymbolInfoDouble(sym, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(sym, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(sym, SYMBOL_VOLUME_MAX);
   if(step <= 0.0)
      step = 0.01;
   double v = MathFloor(MathAbs(vol) / step + 1e-9) * step;
   if(v < vmin - 1e-12)
      return 0.0;
   if(vmax > 0.0 && v > vmax)
      v = vmax;
   int digits = 0;
   double s = step;
   while(digits < 8 && MathAbs(s - MathRound(s)) > 1e-9)
   {
      s *= 10.0;
      digits++;
   }
   return NormalizeDouble(v, digits);
}

bool ReducePositions(const string sym, double volume, bool isLong)
{
   g_trade.SetTypeFillingBySymbol(sym);
   if(!g_hedging)
   {
      // conto netting: un ordine opposto riduce la posizione
      return isLong ? g_trade.Sell(volume, sym) : g_trade.Buy(volume, sym);
   }
   double left = volume;
   for(int i = PositionsTotal() - 1; i >= 0 && left > 1e-12; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0)
         continue;
      if(PositionGetString(POSITION_SYMBOL) != sym)
         continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      double v = PositionGetDouble(POSITION_VOLUME);
      double part = NormalizeVolume(sym, MathMin(v, left));
      if(part <= 0.0)
         break;
      bool ok;
      if(part >= v - 1e-9)
         ok = g_trade.PositionClose(ticket, InpDeviationPoints);
      else
         ok = g_trade.PositionClosePartial(ticket, part, InpDeviationPoints);
      if(!ok)
      {
         PrintFormat("%s: riduzione non riuscita (%u %s)", sym, g_trade.ResultRetcode(), g_trade.ResultRetcodeDescription());
         return false;
      }
      left -= part;
   }
   return true;
}

bool AdjustPosition(const string sym, double targetLots)
{
   double cur = NetVolume(sym);
   double step = SymbolInfoDouble(sym, SYMBOL_VOLUME_STEP);
   if(step <= 0.0)
      step = 0.01;
   if(MathAbs(targetLots - cur) < step * 0.5)
      return true;
   g_trade.SetTypeFillingBySymbol(sym);

   // azzeramento o inversione: chiude prima tutto il lato attuale
   if(MathAbs(cur) > 1e-12 && (MathAbs(targetLots) < 1e-12 || (cur > 0.0) != (targetLots > 0.0)))
   {
      ClosePositionsOf(sym);
      cur = 0.0;
      if(MathAbs(targetLots) < 1e-12)
         return true;
   }

   if(MathAbs(targetLots) > MathAbs(cur))
   {
      double add = NormalizeVolume(sym, MathAbs(targetLots) - MathAbs(cur));
      if(add <= 0.0)
         return true;
      bool ok = (targetLots > 0.0) ? g_trade.Buy(add, sym) : g_trade.Sell(add, sym);
      if(!ok)
         PrintFormat("%s: ordine non eseguito (%u %s)", sym, g_trade.ResultRetcode(), g_trade.ResultRetcodeDescription());
      return ok;
   }

   double reduce = NormalizeVolume(sym, MathAbs(cur) - MathAbs(targetLots));
   if(reduce <= 0.0)
      return true;
   return ReducePositions(sym, reduce, cur > 0.0);
}

//====================================================================
// MERCATO E SEGNALI
//====================================================================
bool MarketOpen(const string sym)
{
   if((ENUM_SYMBOL_TRADE_MODE)SymbolInfoInteger(sym, SYMBOL_TRADE_MODE) != SYMBOL_TRADE_MODE_FULL)
      return false;
   MqlTick tick;
   if(!SymbolInfoTick(sym, tick))
      return false;
   if(tick.bid <= 0.0 || tick.ask <= 0.0)
      return false;
   return (TimeCurrent() - tick.time) < 600;   // quotazioni degli ultimi 10 minuti
}

// Valore nella valuta del conto di 1 lotto (nozionale).
// Se il simbolo non ha ancora quotazioni usa l'ultima chiusura giornaliera.
double NotionalPerLot(const string sym)
{
   double tickValue = SymbolInfoDouble(sym, SYMBOL_TRADE_TICK_VALUE);
   double tickSize  = SymbolInfoDouble(sym, SYMBOL_TRADE_TICK_SIZE);
   double price     = SymbolInfoDouble(sym, SYMBOL_BID);
   if(price <= 0.0)
      price = iClose(sym, PERIOD_D1, 1);
   if(tickValue <= 0.0 || tickSize <= 0.0 || price <= 0.0)
      return 0.0;
   return price * tickValue / tickSize;
}

//====================================================================
// CARRY DAGLI SWAP
//====================================================================
// Conversione: 1 unita' della valuta di profitto -> valuta del conto
double ProfitToDeposit(const string sym)
{
   double tickValue = SymbolInfoDouble(sym, SYMBOL_TRADE_TICK_VALUE);
   double tickSize  = SymbolInfoDouble(sym, SYMBOL_TRADE_TICK_SIZE);
   double contract  = SymbolInfoDouble(sym, SYMBOL_TRADE_CONTRACT_SIZE);
   if(tickValue <= 0.0 || tickSize <= 0.0 || contract <= 0.0)
      return 0.0;
   return tickValue / (tickSize * contract);
}

// Conversione: 1 unita' della valuta base -> valuta del conto
double BaseToDeposit(const string sym)
{
   if(SymbolInfoString(sym, SYMBOL_CURRENCY_BASE) == SymbolInfoString(sym, SYMBOL_CURRENCY_PROFIT))
      return ProfitToDeposit(sym);
   return SymbolInfoDouble(sym, SYMBOL_BID) * ProfitToDeposit(sym);
}

// Rendimento annuo dello swap (frazione del nozionale) per chi tiene 1 lotto
// long (dir = +1) o short (dir = -1). Positivo = si incassa, negativo = si paga.
double SwapYield(const string sym, int dir)
{
   double swap = SymbolInfoDouble(sym, dir > 0 ? SYMBOL_SWAP_LONG : SYMBOL_SWAP_SHORT);
   ENUM_SYMBOL_SWAP_MODE mode = (ENUM_SYMBOL_SWAP_MODE)SymbolInfoInteger(sym, SYMBOL_SWAP_MODE);
   if(mode == SYMBOL_SWAP_MODE_DISABLED || swap == 0.0)
      return 0.0;
   if(mode == SYMBOL_SWAP_MODE_INTEREST_CURRENT || mode == SYMBOL_SWAP_MODE_INTEREST_OPEN)
      return swap / 100.0;                       // gia' un tasso annuo in %
   double npl = NotionalPerLot(sym);
   if(npl <= 0.0)
      return 0.0;
   double perDay = 0.0;                          // valuta del conto, per lotto, per giorno
   if(mode == SYMBOL_SWAP_MODE_POINTS || mode == SYMBOL_SWAP_MODE_REOPEN_CURRENT || mode == SYMBOL_SWAP_MODE_REOPEN_BID)
      perDay = swap * SymbolInfoDouble(sym, SYMBOL_POINT) * SymbolInfoDouble(sym, SYMBOL_TRADE_TICK_VALUE) /
               SymbolInfoDouble(sym, SYMBOL_TRADE_TICK_SIZE);
   else if(mode == SYMBOL_SWAP_MODE_CURRENCY_DEPOSIT)
      perDay = swap;
   else if(mode == SYMBOL_SWAP_MODE_CURRENCY_PROFIT)
      perDay = swap * ProfitToDeposit(sym);
   else if(mode == SYMBOL_SWAP_MODE_CURRENCY_SYMBOL)
      perDay = swap * BaseToDeposit(sym);
   else if(mode == SYMBOL_SWAP_MODE_CURRENCY_MARGIN)
   {
      if(SymbolInfoString(sym, SYMBOL_CURRENCY_MARGIN) == SymbolInfoString(sym, SYMBOL_CURRENCY_PROFIT))
         perDay = swap * ProfitToDeposit(sym);
      else
         perDay = swap * BaseToDeposit(sym);
   }
   return perDay * 365.0 / npl;                  // 7 swap a settimana (mercoledi' triplo) = 1 al giorno
}

// Carry annuo a favore di chi e' long: (swap long - swap short) / 2.
// Il ricarico del broker, uguale sui due lati, si annulla.
double CarryAnnual(const string sym)
{
   return (SwapYield(sym, 1) - SwapYield(sym, -1)) / 2.0;
}

// Il carry si usa solo dove gli swap riflettono davvero i tassi: le coppie di valute.
// Sugli indici e sulle materie prime gli swap delle prop includono ricarichi e dividendi
// in modo non uniforme (es. lo short che paga piu' del long) e il carry stimato e' rumore.
bool CarryEligible(const string sym)
{
   if(!InpCarryForexOnly)
      return true;
   ENUM_SYMBOL_CALC_MODE cm = (ENUM_SYMBOL_CALC_MODE)SymbolInfoInteger(sym, SYMBOL_TRADE_CALC_MODE);
   return (cm == SYMBOL_CALC_MODE_FOREX || cm == SYMBOL_CALC_MODE_FOREX_NO_LEVERAGE);
}

// Segnale = media dei segni dei rendimenti sui vari orizzonti (barre D1 chiuse)
bool SymbolSignal(const string sym, double &signal)
{
   double c[];
   ArraySetAsSeries(c, false);
   int need = g_maxLb + 1;
   if(CopyClose(sym, PERIOD_D1, 1, need, c) != need)
      return false;
   double last = c[need - 1];
   if(last <= 0.0)
      return false;
   double s = 0.0;
   for(int k = 0; k < g_nLb; k++)
   {
      double past = c[need - 1 - g_lb[k]];
      if(past <= 0.0)
         return false;
      double ret = last / past - 1.0;
      if(InpAllowShort)
         s += (ret > 0.0) ? 1.0 : ((ret < 0.0) ? -1.0 : 0.0);
      else
         s += (ret > 0.0) ? 1.0 : 0.0;
   }
   signal = s / g_nLb;
   return true;
}

// Rendimenti log giornalieri allineati sulle date del simbolo del grafico.
// rets e' una matrice N x T in un vettore: rets[j*T + t]
bool BuildReturns(double &rets[], bool &valid[], int &T)
{
   T = InpVolDays;
   if(T < 10)
      return false;
   datetime grid[];
   ArraySetAsSeries(grid, false);
   if(CopyTime(_Symbol, PERIOD_D1, 1, T + 1, grid) != T + 1)
      return false;
   ArrayResize(rets, g_nSym * T);
   ArrayResize(valid, g_nSym);
   for(int j = 0; j < g_nSym; j++)
   {
      valid[j] = true;
      double prev = 0.0;
      for(int k = 0; k <= T; k++)
      {
         int sh = iBarShift(g_sym[j], PERIOD_D1, grid[k], false);
         double c = (sh >= 0) ? iClose(g_sym[j], PERIOD_D1, sh) : 0.0;
         if(c <= 0.0)
         {
            valid[j] = false;
            break;
         }
         if(k > 0)
            rets[j * T + (k - 1)] = MathLog(c / prev);
         prev = c;
      }
   }
   return true;
}

double Covariance(const double &rets[], int a, int b, int T)
{
   double ma = 0.0, mb = 0.0;
   for(int t = 0; t < T; t++)
   {
      ma += rets[a * T + t];
      mb += rets[b * T + t];
   }
   ma /= T;
   mb /= T;
   double s = 0.0;
   for(int t = 0; t < T; t++)
      s += (rets[a * T + t] - ma) * (rets[b * T + t] - mb);
   return s / (T - 1);
}

// Pesi obiettivo (nozionale / equity) per ogni strumento.
// Restituisce quanti strumenti hanno dati sufficienti (0 = riprovare piu' tardi).
int ComputeTargets(double &w[])
{
   ArrayResize(w, g_nSym);
   for(int j = 0; j < g_nSym; j++)
      w[j] = 0.0;

   double rets[];
   bool valid[];
   int T = 0;
   if(!BuildReturns(rets, valid, T))
   {
      Print("Storico giornaliero insufficiente sul simbolo del grafico: riprovo piu' tardi");
      return 0;
   }
   int usable = 0;

   double raw[];
   ArrayResize(raw, g_nSym);
   for(int j = 0; j < g_nSym; j++)
   {
      raw[j] = 0.0;
      if(!valid[j])
         continue;
      double sig = 0.0;
      if(!SymbolSignal(g_sym[j], sig))
         continue;
      double var = Covariance(rets, j, j, T) * InpAnnualization;
      if(var <= 0.0)
         continue;
      double vol = MathSqrt(var);
      double carryAnnual = CarryAnnual(g_sym[j]);
      bool useCarry = (g_carryW > 0.0 && CarryEligible(g_sym[j]));
      double carrySig = 0.0;
      double s = sig;                    // dove il carry non si usa resta il trend pieno
      if(useCarry)
      {
         carrySig = MathMax(-1.0, MathMin(1.0, carryAnnual / vol * InpCarryScale));
         s = (1.0 - g_carryW) * sig + g_carryW * carrySig;
      }
      if(!InpAllowShort)
         s = MathMax(s, 0.0);
      g_lastTrend[j] = sig;
      g_lastCarry[j] = carrySig;
      g_lastCarryAnnual[j] = carryAnnual;
      g_lastCarryUsed[j] = useCarry;
      raw[j] = s / vol;
      usable++;
   }

   double pv = 0.0;
   for(int a = 0; a < g_nSym; a++)
   {
      if(raw[a] == 0.0)
         continue;
      for(int b = 0; b < g_nSym; b++)
      {
         if(raw[b] == 0.0)
            continue;
         pv += raw[a] * raw[b] * Covariance(rets, a, b, T) * InpAnnualization;
      }
   }
   if(pv <= 0.0)
      return usable;                     // tutti i segnali a zero: portafoglio flat

   double k = (InpTargetVolPct / 100.0) / MathSqrt(pv);
   double gross = 0.0;
   for(int j = 0; j < g_nSym; j++)
   {
      w[j] = MathMax(-InpMaxWeight, MathMin(InpMaxWeight, raw[j] * k));
      gross += MathAbs(w[j]);
   }
   if(gross > InpMaxGrossLeverage && gross > 0.0)
   {
      for(int j = 0; j < g_nSym; j++)
         w[j] *= InpMaxGrossLeverage / gross;
   }
   // riepilogo giornaliero: perche' l'EA tiene ogni posizione
   for(int j = 0; j < g_nSym; j++)
      PrintFormat("Segnali %s: trend %+.2f, carry %+.2f (%+.2f%% annuo%s), peso %+.3f", g_sym[j], g_lastTrend[j],
                  g_lastCarry[j], 100.0 * g_lastCarryAnnual[j], g_lastCarryUsed[j] ? "" : ", non usato", w[j]);
   return usable;
}

//====================================================================
// RIBILANCIAMENTO GIORNALIERO
//====================================================================
void TryRebalance()
{
   if(g_stopForever || g_targetHit || g_stopToday)
      return;
   if(ServerHour() < InpRebalanceHour)
      return;
   int key = DayKey(TimeCurrent());
   bool pending = false;
   for(int j = 0; j < g_nSym; j++)
   {
      if(g_lastRebalanceKey[j] != key)
      {
         pending = true;
         break;
      }
   }
   if(!pending)
      return;

   if(g_cacheKey != key)
   {
      if(ComputeTargets(g_cacheW) == 0)
         return;                         // dati non ancora pronti: riprova al prossimo minuto
      g_cacheKey = key;
   }
   if(g_failKey != key)
   {
      for(int j = 0; j < g_nSym; j++)
         g_failCount[j] = 0;
      g_failKey = key;
   }

   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   for(int j = 0; j < g_nSym; j++)
   {
      if(g_lastRebalanceKey[j] == key)
         continue;
      string sym = g_sym[j];
      if(!MarketOpen(sym))
         continue;                       // riprova piu' tardi nella giornata
      double npl = NotionalPerLot(sym);
      if(npl <= 0.0)
      {
         g_lastRebalanceKey[j] = key;
         continue;
      }
      double target = g_cacheW[j] * equity / npl;
      double tgtAbs = NormalizeVolume(sym, target);
      double signedTarget = (target >= 0.0) ? tgtAbs : -tgtAbs;
      double cur = NetVolume(sym);
      double vmin = SymbolInfoDouble(sym, SYMBOL_VOLUME_MIN);
      bool need = MathAbs(signedTarget - cur) > (InpRebalanceThresholdPct / 100.0) * MathMax(MathAbs(signedTarget), vmin);
      if(MathAbs(signedTarget) < 1e-12 && MathAbs(cur) > 1e-12)
         need = true;
      if(need)
      {
         PrintFormat("Ribilancio %s: trend %.2f, carry %.2f, peso %.3f, lotti attuali %.2f -> obiettivo %.2f",
                     sym, g_lastTrend[j], g_lastCarry[j], g_cacheW[j], cur, signedTarget);
         if(!AdjustPosition(sym, signedTarget))
         {
            g_failCount[j]++;
            if(g_failCount[j] < 5)
               continue;                 // riprova al prossimo minuto (massimo 5 volte al giorno)
            PrintFormat("%s: troppi errori oggi, riprovo domani", sym);
         }
      }
      g_lastRebalanceKey[j] = key;
   }
}

//====================================================================
// PROTEZIONE PROP
//====================================================================
void WriteDailyLog(double equity)
{
   if(!InpWriteCsv || g_dayKey < 0)
      return;
   string name = "TrendPortfolio_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_" +
                 IntegerToString((long)InpMagic) + ".csv";
   int h = FileOpen(name, FILE_READ | FILE_WRITE | FILE_CSV | FILE_COMMON | FILE_ANSI, ',');
   if(h == INVALID_HANDLE)
      return;
   if(FileSize(h) == 0)
      FileWrite(h, "date", "pnl", "equity", "balance");
   FileSeek(h, 0, SEEK_END);
   double pnl = (g_lastLogEquity > 0.0) ? equity - g_lastLogEquity : 0.0;
   FileWrite(h, DayKeyToDate(g_dayKey), DoubleToString(pnl, 2), DoubleToString(equity, 2),
             DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE), 2));
   FileClose(h);
   g_lastLogEquity = equity;
}

double DailyStopLevel()
{
   return g_dayRef - InpGuardFraction * InpDailyLossPct / 100.0 * g_initial;
}

double TotalStopLevel()
{
   return g_floor + (1.0 - InpGuardFraction) * InpMaxLossPct / 100.0 * g_initial;
}

void UpdateGuard()
{
   double equity  = AccountInfoDouble(ACCOUNT_EQUITY);
   double balance = AccountInfoDouble(ACCOUNT_BALANCE);
   int key = DayKey(TimeCurrent());
   if(key != g_dayKey)
   {
      if(g_dayKey != -1)
      {
         WriteDailyLog(equity);
         if(InpTrailingMaxLoss)
         {
            g_hwm = MathMax(g_hwm, balance);
            double trail = g_hwm - InpMaxLossPct / 100.0 * g_initial;
            g_floor = MathMax(g_floor, MathMin(trail, g_initial));
         }
      }
      g_dayKey = key;
      g_dayRef = MathMax(balance, equity);
      g_stopToday = false;
      SaveState();
   }
   if(InpProfitTargetPct > 0.0 && !g_targetHit && equity >= g_initial * (1.0 + InpProfitTargetPct / 100.0))
   {
      PrintFormat("TARGET raggiunto: equity %.2f. Chiudo tutto e mi fermo.", equity);
      CloseAll();
      g_targetHit = true;
      SaveState();
      return;
   }
   if(!InpUseGuard)
      return;

   if(!g_stopForever && equity <= TotalStopLevel())
   {
      PrintFormat("PROTEZIONE: equity %.2f <= soglia totale %.2f. Chiudo tutto e mi fermo.", equity, TotalStopLevel());
      CloseAll();
      g_stopForever = true;
      SaveState();
      return;
   }
   if(!g_stopToday && equity <= DailyStopLevel())
   {
      PrintFormat("PROTEZIONE: equity %.2f <= soglia giornaliera %.2f. Chiudo tutto fino a domani.", equity, DailyStopLevel());
      CloseAll();
      g_stopToday = true;
   }
}

void ShowStatus()
{
   string s = StringFormat("TrendPortfolio | strumenti %d | equity %.2f | saldo iniziale %.2f\n",
                           g_nSym, AccountInfoDouble(ACCOUNT_EQUITY), g_initial);
   if(InpUseGuard)
      s += StringFormat("Stop giornaliero %.2f | Stop totale %.2f\n", DailyStopLevel(), TotalStopLevel());
   s += StringFormat("Fermo oggi: %s | Fermo definitivo: %s | Target raggiunto: %s",
                     g_stopToday ? "SI" : "no", g_stopForever ? "SI" : "no", g_targetHit ? "SI" : "no");
   Comment(s);
}

//====================================================================
// EVENTI
//====================================================================
int OnInit()
{
   g_trade.SetExpertMagicNumber(InpMagic);
   g_trade.SetDeviationInPoints(InpDeviationPoints);
   g_hedging = ((ENUM_ACCOUNT_MARGIN_MODE)AccountInfoInteger(ACCOUNT_MARGIN_MODE) == ACCOUNT_MARGIN_MODE_RETAIL_HEDGING);

   if(!ParseLookbacks())
   {
      Print("Orizzonti (InpLookbacks) non validi");
      return INIT_PARAMETERS_INCORRECT;
   }
   if(!ParseSymbols())
   {
      Print("Nessun simbolo valido: controlla InpSymbols e InpSuffix");
      return INIT_PARAMETERS_INCORRECT;
   }
   if(InpGuardFraction <= 0.0 || InpGuardFraction > 1.0)
   {
      Print("InpGuardFraction deve essere tra 0 e 1");
      return INIT_PARAMETERS_INCORRECT;
   }
   if(InpCarryWeight < 0.0 || InpCarryWeight > 1.0)
   {
      Print("InpCarryWeight deve essere tra 0 e 1");
      return INIT_PARAMETERS_INCORRECT;
   }
   g_carryW = InpCarryWeight;
   if(MQLInfoInteger(MQL_TESTER) != 0 && !InpCarryInTester)
   {
      g_carryW = 0.0;
      Print("Tester: carry disattivato (gli swap disponibili sono quelli di oggi, non quelli storici)");
   }
   for(int j = 0; j < g_nSym; j++)
   {
      string use = CarryEligible(g_sym[j]) ? "" : " | non usato: non e' una coppia di valute";
      if(NotionalPerLot(g_sym[j]) <= 0.0)
         PrintFormat("Carry %s: in attesa delle quotazioni (lo calcolo al ribilanciamento)%s", g_sym[j], use);
      else
         PrintFormat("Carry stimato %s: %+.2f%% annuo (swap long %.2f, short %.2f, modalita' %d)%s", g_sym[j],
                     100.0 * CarryAnnual(g_sym[j]), SymbolInfoDouble(g_sym[j], SYMBOL_SWAP_LONG),
                     SymbolInfoDouble(g_sym[j], SYMBOL_SWAP_SHORT), (int)SymbolInfoInteger(g_sym[j], SYMBOL_SWAP_MODE), use);
   }

   g_gv = "TP_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_" + IntegerToString((long)InpMagic) + "_";
   LoadState();
   g_lastLogEquity = AccountInfoDouble(ACCOUNT_EQUITY);
   PrintFormat("TrendPortfolio avviato: %d strumenti, conto %s, saldo iniziale di riferimento %.2f",
               g_nSym, g_hedging ? "hedging" : "netting", g_initial);
   EventSetTimer(60);
   UpdateGuard();
   ShowStatus();
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason)
{
   EventKillTimer();
   Comment("");
}

void OnTimer()
{
   UpdateGuard();
   TryRebalance();
   ShowStatus();
}

void OnTick()
{
   UpdateGuard();
}
//+------------------------------------------------------------------+
