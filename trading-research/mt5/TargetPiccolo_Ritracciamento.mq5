//+------------------------------------------------------------------+
//|                                 TargetPiccolo_Ritracciamento.mq5 |
//|  Un'operazione all'inizio di ogni ora, target piccolo, nessuno   |
//|  stop loss. Se va contro di InpSogliaPips, si chiude quando il   |
//|  prezzo recupera InpRecuperoPct% della perdita massima.          |
//|  Ricerca: research/recovery.py e research/ingressi.py            |
//+------------------------------------------------------------------+
#property copyright "trading-research"
#property version   "1.00"
#property description "Target piccolo + chiusura delle perdenti sul rimbalzo. Solo conti hedging."
#property description "Nei test sul 2024-2026 perde circa 0,3-0,45 $ per operazione da 0,01 lotti: usarlo in demo."

#include <Trade/Trade.mqh>

enum ENUM_DIREZIONE
  {
   DIR_CASUALE   = 0, // Casuale
   DIR_SOLO_BUY  = 1, // Solo buy
   DIR_SOLO_SELL = 2, // Solo sell
   DIR_BUY_SELL  = 3, // Buy e sell insieme
   DIR_TREND     = 4  // Trend: buy sopra la media, sell sotto
  };

input group "Ingressi"
input double         InpLots          = 0.01;        // Lotti per operazione
input ENUM_DIREZIONE InpDirezione     = DIR_CASUALE; // Direzione
input int            InpTrendOre      = 480;         // Trend: ore della media (480 = circa 20 giorni)
input int            InpMaxAperte     = 0;           // Massimo di operazioni aperte (0 = nessun limite)
input double         InpMaxSpreadPips = 5.0;         // Spread massimo per entrare (pip)
input int            InpFinestraMin   = 5;           // Minuti dall'inizio dell'ora entro cui entrare

input group "Uscite"
input double         InpPipSize       = 0.10;        // Valore di 1 pip nel prezzo (oro: 0.10)
input double         InpTargetPips    = 12.0;        // Target (pip)
input double         InpSogliaPips    = 100.0;       // Soglia: se va contro di tanti pip...
input double         InpRecuperoPct   = 50.0;        // ...chiude quando recupera questa % della perdita massima

input group "Altro"
input ulong          InpMagic         = 26120401;    // Numero magico
input int            InpSlippage      = 30;          // Slittamento massimo (punti)

CTrade   trade;
datetime g_ora        = 0;      // inizio dell'ora corrente (candela H1)
bool     g_fatto      = true;   // ingresso di quest'ora già deciso
bool     g_spreadAlto = false;  // in quest'ora lo spread ha già bloccato l'ingresso
long     g_minuto     = 0;      // ultimo aggiornamento del commento sul grafico
ulong    g_ticket[];            // posizioni seguite dall'EA
double   g_peggio[];            // prezzo peggiore dall'apertura: bid per i buy, ask per i sell
bool     g_vista[];             // trovata nell'ultimo controllo delle posizioni

//+------------------------------------------------------------------+
string NomeDirezione()
  {
   switch(InpDirezione)
     {
      case DIR_SOLO_BUY:
         return "solo buy";
      case DIR_SOLO_SELL:
         return "solo sell";
      case DIR_BUY_SELL:
         return "buy e sell insieme";
      case DIR_TREND:
         return StringFormat("trend (media di %d ore)", InpTrendOre);
      default:
         return "direzione casuale";
     }
  }

//+------------------------------------------------------------------+
double Lotti()
  {
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double v    = InpLots;
   if(step > 0.0)
      v = MathFloor(v / step + 1e-9) * step;
   return MathMin(MathMax(v, vmin), vmax);
  }

//+------------------------------------------------------------------+
//| Posizioni aperte da questo EA su questo simbolo                  |
//+------------------------------------------------------------------+
int Mie()
  {
   int c = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket != 0 && PositionGetString(POSITION_SYMBOL) == _Symbol &&
         (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic)
         c++;
     }
   return c;
  }

//+------------------------------------------------------------------+
int Trova(const ulong ticket)
  {
   for(int k = ArraySize(g_ticket) - 1; k >= 0; k--)
      if(g_ticket[k] == ticket)
         return k;
   return -1;
  }

//+------------------------------------------------------------------+
int Aggiungi(const ulong ticket, const double peggio)
  {
   int k = Trova(ticket);
   if(k >= 0)
      return k;
   k = ArraySize(g_ticket);
   ArrayResize(g_ticket, k + 1, 100);
   ArrayResize(g_peggio, k + 1, 100);
   ArrayResize(g_vista, k + 1, 100);
   g_ticket[k] = ticket;
   g_peggio[k] = peggio;
   g_vista[k]  = true;
   return k;
  }

//+------------------------------------------------------------------+
//| Toglie dall'elenco le posizioni chiuse (dal target o dall'EA)    |
//+------------------------------------------------------------------+
void Compatta()
  {
   int n = ArraySize(g_ticket);
   int j = 0;
   for(int k = 0; k < n; k++)
     {
      if(!g_vista[k])
         continue;
      g_ticket[j] = g_ticket[k];
      g_peggio[j] = g_peggio[k];
      g_vista[j]  = true;
      j++;
     }
   if(j < n)
     {
      ArrayResize(g_ticket, j, 100);
      ArrayResize(g_peggio, j, 100);
      ArrayResize(g_vista, j, 100);
     }
  }

//+------------------------------------------------------------------+
//| Prezzo peggiore dall'apertura, dalle candele da 1 minuto.        |
//| Serve solo dopo un riavvio: di norma l'EA lo segue tick per tick.|
//+------------------------------------------------------------------+
double Ricostruisci(const bool buy, const double open, const datetime aperta, const double bid, const double ask)
  {
   datetime da = (datetime)(((long)aperta / 60) * 60);   // minuto di apertura compreso
   datetime a  = TimeCurrent();
   double peggio = buy ? MathMin(open, bid) : MathMax(open, ask);
   double v[];
   int    n;
   if(buy)
     {
      n = CopyLow(_Symbol, PERIOD_M1, da, a, v);
      for(int i = 0; i < n; i++)
         peggio = MathMin(peggio, v[i]);
     }
   else
     {
      int    sp[];
      double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
      n = CopyHigh(_Symbol, PERIOD_M1, da, a, v);
      int m = CopySpread(_Symbol, PERIOD_M1, da, a, sp);
      for(int i = 0; i < n; i++)
         peggio = MathMax(peggio, v[i] + (m == n ? sp[i] : 0) * point);   // le candele sono sul bid
     }
   if(n < 0)
      Print("Storico a 1 minuto non disponibile: il prezzo peggiore riparte da adesso");
   return peggio;
  }

//+------------------------------------------------------------------+
void Chiudi(const ulong ticket, const double open, const double peggio, const double prezzo)
  {
   if(trade.PositionClose(ticket, (ulong)InpSlippage))
      PrintFormat("Chiusa sul rimbalzo: ticket %I64u, era andata contro di %s pip, chiusa a %s pip dall'entrata",
                  ticket, DoubleToString(MathAbs(open - peggio) / InpPipSize, 0),
                  DoubleToString(MathAbs(prezzo - open) / InpPipSize, 0));
   else
      PrintFormat("Chiusura non riuscita (ticket %I64u): %d %s", ticket, trade.ResultRetcode(),
                  trade.ResultRetcodeDescription());
  }

//+------------------------------------------------------------------+
//| Uscita sul ritracciamento. Il target è sul server (ordine TP).   |
//+------------------------------------------------------------------+
void GestisciUscite(const double bid, const double ask)
  {
   double A = InpSogliaPips * InpPipSize;
   double R = InpRecuperoPct / 100.0;
   int    n = ArraySize(g_ticket);
   int    attese = 0;
   for(int k = 0; k < n; k++)
      g_vista[k] = false;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol ||
         (ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      bool   buy  = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY;
      double open = PositionGetDouble(POSITION_PRICE_OPEN);
      int k = Trova(ticket);
      if(k < 0)                         // aperta prima di un riavvio: ricostruisce il prezzo peggiore
         k = Aggiungi(ticket, Ricostruisci(buy, open, (datetime)PositionGetInteger(POSITION_TIME), bid, ask));
      g_vista[k] = true;
      if(buy)
        {
         if(bid < g_peggio[k])
            g_peggio[k] = bid;
         if(g_peggio[k] <= open - A)    // è andata contro di almeno la soglia
           {
            attese++;
            double livello = g_peggio[k] + R * (open - g_peggio[k]);
            if(bid >= livello)
               Chiudi(ticket, open, g_peggio[k], bid);
           }
        }
      else
        {
         if(ask > g_peggio[k])
            g_peggio[k] = ask;
         if(g_peggio[k] >= open + A)
           {
            attese++;
            double livello = g_peggio[k] - R * (g_peggio[k] - open);
            if(ask <= livello)
               Chiudi(ticket, open, g_peggio[k], ask);
           }
        }
     }
   Compatta();
   long m = (long)TimeCurrent() / 60;
   if(m != g_minuto)
     {
      g_minuto = m;
      Comment(StringFormat("TargetPiccolo_Ritracciamento: %d aperte, %d oltre la soglia in attesa del rimbalzo",
                           ArraySize(g_ticket), attese));
     }
  }

//+------------------------------------------------------------------+
//| Buy se l'apertura dell'ora è sopra la media delle aperture delle |
//| ultime InpTrendOre ore (quella corrente compresa), sell se sotto.|
//+------------------------------------------------------------------+
int DirezioneTrend()
  {
   double o[];
   int n = CopyOpen(_Symbol, PERIOD_H1, 0, InpTrendOre, o);
   if(n < InpTrendOre)
     {
      Print("Trend: non ci sono ancora abbastanza ore di storico, nessun ingresso in quest'ora");
      return 0;
     }
   double s = 0.0;
   for(int i = 0; i < n; i++)
      s += o[i];
   double media = s / n;
   double p = o[n - 1];                 // l'array va dal più vecchio al più recente
   if(p > media)
      return 1;
   if(p < media)
      return -1;
   return 0;
  }

//+------------------------------------------------------------------+
//| +1 buy, -1 sell, 2 entrambi, 0 nessuna operazione                |
//+------------------------------------------------------------------+
int Direzione()
  {
   switch(InpDirezione)
     {
      case DIR_SOLO_BUY:
         return 1;
      case DIR_SOLO_SELL:
         return -1;
      case DIR_BUY_SELL:
         return 2;
      case DIR_TREND:
         return DirezioneTrend();
      default:
         return MathRand() < 16384 ? 1 : -1;
     }
  }

//+------------------------------------------------------------------+
bool Apri(const int dir, const MqlTick &tk)
  {
   double T      = InpTargetPips * InpPipSize;
   int    digits = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   bool   ok;
   if(dir > 0)
      ok = trade.Buy(Lotti(), _Symbol, tk.ask, 0.0, NormalizeDouble(tk.ask + T, digits), "target+rimbalzo");
   else
      ok = trade.Sell(Lotti(), _Symbol, tk.bid, 0.0, NormalizeDouble(tk.bid - T, digits), "target+rimbalzo");
   uint rc = trade.ResultRetcode();
   if(!ok || (rc != TRADE_RETCODE_DONE && rc != TRADE_RETCODE_DONE_PARTIAL && rc != TRADE_RETCODE_PLACED))
     {
      PrintFormat("Ingresso %s non riuscito: %d %s", dir > 0 ? "buy" : "sell", rc, trade.ResultRetcodeDescription());
      return false;
     }
   // conto hedging: il ticket della posizione è quello dell'ordine che l'ha aperta
   // (se non c'è, la posizione viene trovata al tick dopo e il prezzo peggiore ricostruito)
   if(trade.ResultOrder() > 0)
      Aggiungi(trade.ResultOrder(), dir > 0 ? tk.bid : tk.ask);
   return true;
  }

//+------------------------------------------------------------------+
//| Un ingresso all'inizio di ogni ora (entro InpFinestraMin minuti) |
//+------------------------------------------------------------------+
void ProvaIngresso(const MqlTick &tk)
  {
   datetime ora = iTime(_Symbol, PERIOD_H1, 0);
   if(ora <= 0)
      return;
   if(ora != g_ora)
     {
      g_ora = ora;
      g_fatto = false;
      g_spreadAlto = false;
     }
   if(g_fatto)
      return;
   if(TimeCurrent() - ora > InpFinestraMin * 60)
     {
      g_fatto = true;
      if(g_spreadAlto)
         PrintFormat("Nessun ingresso nell'ora delle %s: spread sopra %s pip per %d minuti", TimeToString(ora),
                     DoubleToString(InpMaxSpreadPips, 1), InpFinestraMin);
      return;
     }
   if(tk.ask - tk.bid > InpMaxSpreadPips * InpPipSize)
     {
      g_spreadAlto = true;              // spread troppo alto: riprova al prossimo tick
      return;
     }
   g_fatto = true;
   if(InpMaxAperte > 0 && Mie() >= InpMaxAperte)
      return;
   int dir = Direzione();
   if(dir == 2)
     {
      Apri(1, tk);
      Apri(-1, tk);
     }
   else
      if(dir != 0)
         Apri(dir, tk);
  }

//+------------------------------------------------------------------+
int OnInit()
  {
   if(InpPipSize <= 0.0 || InpTargetPips <= 0.0 || InpSogliaPips <= 0.0 || InpLots <= 0.0 ||
      InpRecuperoPct < 0.0 || InpRecuperoPct > 100.0 || InpTrendOre < 2 || InpFinestraMin < 1)
     {
      Print("Parametri non validi: pip, target, soglia e lotti devono essere maggiori di zero, ",
            "il recupero tra 0 e 100, le ore della media almeno 2, la finestra almeno 1 minuto");
      return INIT_PARAMETERS_INCORRECT;
     }
   if(AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
     {
      Print("Serve un conto hedging: su un conto netting buy e sell si compenserebbero");
      return INIT_FAILED;
     }
   long   stops = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL);
   double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   if(stops > 0 && InpTargetPips * InpPipSize < stops * point)
      PrintFormat("Attenzione: il broker vuole il target ad almeno %s di distanza dal prezzo, %s pip non bastano",
                  DoubleToString(stops * point, 2), DoubleToString(InpTargetPips, 1));
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints((ulong)InpSlippage);
   trade.SetTypeFillingBySymbol(_Symbol);
   MathSrand((uint)GetTickCount());
   ArrayResize(g_ticket, 0, 100);
   ArrayResize(g_peggio, 0, 100);
   ArrayResize(g_vista, 0, 100);
   g_ora = iTime(_Symbol, PERIOD_H1, 0);   // non entra a metà dell'ora in cui parte: aspetta la prossima
   g_fatto = true;
   g_spreadAlto = false;
   PrintFormat("Avvio: %s, target %s pip, se va contro di %s pip chiude al %s%% di recupero, %s lotti",
               NomeDirezione(), DoubleToString(InpTargetPips, 1), DoubleToString(InpSogliaPips, 1),
               DoubleToString(InpRecuperoPct, 0), DoubleToString(Lotti(), 2));
   return INIT_SUCCEEDED;
  }

//+------------------------------------------------------------------+
void OnDeinit(const int reason)
  {
   Comment("");
  }

//+------------------------------------------------------------------+
void OnTick()
  {
   MqlTick tk;
   if(!SymbolInfoTick(_Symbol, tk))
      return;
   GestisciUscite(tk.bid, tk.ask);   // prima le uscite, poi l'ingresso dell'ora (come nella simulazione)
   ProvaIngresso(tk);
  }
//+------------------------------------------------------------------+
