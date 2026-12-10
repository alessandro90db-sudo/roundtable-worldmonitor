//+------------------------------------------------------------------+
//|                                                  EsportaDati.mq5 |
//|  Script: salva i prezzi (barre da 1 minuto, 1 ora o 1 giorno)    |
//|  e i costi dei simboli in file compatti, per la ricerca.         |
//|  Legge solo prezzi e caratteristiche dei simboli. Dal conto      |
//|  prende solo valuta, leva, tipo (demo/reale) e le commissioni    |
//|  medie per lotto: niente numero di conto, nome o saldo.          |
//+------------------------------------------------------------------+
#property copyright   "trading-research"
#property version     "2.00"
#property description "Salva i prezzi e i costi dei simboli in MQL5\\Files\\Esporta."
#property description "Prima: Strumenti > Opzioni > Grafici > Barre max nel grafico = Unlimited, poi riavvia MT5."
#property description "Non salva numero di conto, nome o saldo."
#property script_show_inputs

input string          InpSimboli    = "lista.txt";   // Simboli separati da virgola, oppure un file .txt nella cartella qui sotto
input ENUM_TIMEFRAMES InpPeriodo    = PERIOD_H1;     // Barre: M1 (1 minuto), H1 (1 ora) o D1 (1 giorno)
input string          InpSuffisso   = "";            // Suffisso dei nomi del broker (es. .r), se serve
input string          InpCorrezioni = "";            // Nomi diversi, es. USOIL=WTI,NAS100=USTEC
input datetime        InpDa         = D'2007.01.01'; // Dal giorno
input datetime        InpA          = 0;             // Al giorno (0 = oggi)
input int             InpGiorniTick = 5;             // Giorni di tick per misurare lo spread (0 = salta)
input bool            InpComprimi   = true;          // Comprimi i file (meno MB da inviare)
input string          InpCartella   = "Esporta";     // Cartella dentro MQL5\Files

const string VERSIONE = "2";
#define MAX_SPREAD 5000    // spread massimo (in punti) contato nelle statistiche dei tick

string g_nomi[];           // tutti i simboli del server
string g_puliti[];         // gli stessi nomi, solo lettere e cifre maiuscole
uchar  g_buf[];            // testo delle barre, in byte
int    g_len      = 0;     // byte usati in g_buf
int    g_hist[];           // quanti tick per ogni spread: 24 ore x MAX_SPREAD
string g_simboli  = "";    // righe delle sezioni di info.txt
string g_sessioni = "";
string g_spread   = "";
string g_file     = "";
int    g_scritti  = 0;     // file scritti
double g_byte     = 0;     // byte scritti
uint   g_inizio   = 0;     // GetTickCount() all'avvio

//--- testo ---------------------------------------------------------------------

// Solo lettere e cifre, in maiuscolo: "xauusd.r" -> "XAUUSDR".
string Pulito(const string s)
  {
   string su = s;
   StringToUpper(su);
   string out = "";
   int n = StringLen(su);
   for(int i = 0; i < n; i++)
     {
      ushort c = StringGetCharacter(su, i);
      if((c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9'))
         out += ShortToString(c);
     }
   return out;
  }

bool HaCifre(const string s)
  {
   int n = StringLen(s);
   for(int i = 0; i < n; i++)
     {
      ushort c = StringGetCharacter(s, i);
      if(c >= '0' && c <= '9')
         return true;
     }
   return false;
  }

// Codice di una valuta o di un metallo (USD, EUR, XAU...). Un nome di 6 lettere e' una coppia solo se lo sono
// tutte e due le meta': per esempio un indice di 6 lettere senza cifre non e' una coppia di valute.
bool CodiceValuta(const string c)
  {
   string codici = ",USD,EUR,JPY,GBP,AUD,NZD,CAD,CHF,NOK,SEK,DKK,PLN,HUF,CZK,RON,BGN,TRY,ZAR,MXN,SGD,HKD,CNH,CNY,"
                   "RUB,ILS,THB,KRW,INR,BRL,CLP,COP,ARS,IDR,MYR,PHP,TWD,SAR,AED,KWD,QAR,ISK,XAU,XAG,XPT,XPD,";
   return StringLen(c) == 3 && StringFind(codici, "," + c + ",") >= 0;
  }

bool FiniscePer(const string s, const string fine)
  {
   int a = StringLen(s);
   int b = StringLen(fine);
   if(b == 0 || b > a)
      return false;
   string x = StringSubstr(s, a - b);
   string y = fine;
   StringToUpper(x);
   StringToUpper(y);
   return x == y;
  }

// Un testo del broker senza virgole e a capo, per non rompere il CSV.
string Campo(const string s)
  {
   string t = s;
   StringReplace(t, ",", " ");
   StringReplace(t, ";", " ");
   StringReplace(t, "\r", " ");
   StringReplace(t, "\n", " ");
   return t;
  }

// Numero decimale senza zeri inutili: 0.0100000000 -> 0.01
string Dec(const double v)
  {
   string s = DoubleToString(v, 10);
   if(StringFind(s, ".") < 0)
      return s;
   int n = StringLen(s);
   while(n > 0 && StringGetCharacter(s, n - 1) == '0')
      n--;
   if(n > 0 && StringGetCharacter(s, n - 1) == '.')
      n--;
   return StringSubstr(s, 0, n);
  }

string Data(const datetime t)
  {
   return TimeToString(t, TIME_DATE | TIME_MINUTES);
  }

string OraDelGiorno(const datetime t)
  {
   long s = (long)t;
   return StringFormat("%02d:%02d", (int)(s / 3600), (int)((s % 3600) / 60));
  }

datetime InizioAnno(const int anno)
  {
   MqlDateTime s;
   s.year = anno;
   s.mon = 1;
   s.day = 1;
   s.hour = 0;
   s.min = 0;
   s.sec = 0;
   s.day_of_week = 0;
   s.day_of_year = 0;
   return StructToTime(s);
  }

//--- periodo delle barre -------------------------------------------------------

bool PeriodoValido()
  {
   return InpPeriodo == PERIOD_M1 || InpPeriodo == PERIOD_H1 || InpPeriodo == PERIOD_D1;
  }

string NomePeriodo()
  {
   if(InpPeriodo == PERIOD_D1)
      return "D1";
   if(InpPeriodo == PERIOD_H1)
      return "H1";
   return "M1";
  }

// File compresso: .m1z, .h1z o .d1z
string Estensione()
  {
   if(InpPeriodo == PERIOD_D1)
      return ".d1z";
   if(InpPeriodo == PERIOD_H1)
      return ".h1z";
   return ".m1z";
  }

// Barre in un anno, al massimo (per il controllo di 'Barre max nel grafico').
double BarreAnno()
  {
   if(InpPeriodo == PERIOD_D1)
      return 320;
   if(InpPeriodo == PERIOD_H1)
      return 6500;
   return 380000;
  }

void Avanzamento(const string testo)
  {
   uint minuti = (GetTickCount() - g_inizio) / 60000;
   Comment(StringFormat("EsportaDati (%d min): %s\nNon chiudere MT5. Alla fine compare un avviso.", (int)minuti, testo));
  }

//--- byte delle barre ----------------------------------------------------------

void Riserva(const int extra)
  {
   int serve = g_len + extra;
   int ora = ArraySize(g_buf);
   if(serve > ora)
      ArrayResize(g_buf, (serve > 2 * ora ? serve : 2 * ora));
  }

void MettiByte(const uchar c)
  {
   g_buf[g_len] = c;
   g_len++;
  }

// Scrive un intero; niente se vale 0 (campo vuoto = 0).
void MettiIntero(const long v)
  {
   if(v == 0)
      return;
   long x = v;
   if(x < 0)
     {
      MettiByte('-');
      x = -x;
     }
   uchar cifre[20];
   int k = 0;
   while(x > 0)
     {
      cifre[k] = (uchar)('0' + (int)(x % 10));
      k++;
      x /= 10;
     }
   while(k > 0)
     {
      k--;
      MettiByte(cifre[k]);
     }
  }

void MettiTesto(const string s)
  {
   int n = StringLen(s);
   Riserva(n);
   for(int i = 0; i < n; i++)
      MettiByte((uchar)StringGetCharacter(s, i));
  }

// Barre -> testo. Una riga per barra: dt,o,h,l,c,s (numeri interi, campo vuoto = 0)
//   dt = minuti dalla barra precedente meno 1 (vuoto se le barre sono consecutive)
//   o  = apertura - chiusura precedente    h = massimo - apertura
//   l  = apertura - minimo                 c = chiusura - apertura   (tutto in punti)
//   s  = spread - spread precedente (punti)
// Prima della prima riga si parte da zero (minuto -1): le somme cumulate ridanno i valori.
void Codifica(const string base, const string nm, const int anno, const MqlRates &r[], const int n,
              const double point, const int digits)
  {
   g_len = 0;
   MettiTesto(StringFormat("# %s %d broker=%s point=%s digits=%d ora=server periodo=%s formato=dt,o,h,l,c,s versione=%s\n",
                           base, anno, nm, Dec(point), digits, NomePeriodo(), VERSIONE));
   long pt = -1;
   long pc = 0;
   long ps = 0;
   for(int i = 0; i < n; i++)
     {
      Riserva(128);
      long t = (long)r[i].time / 60;
      long o = (long)MathRound(r[i].open / point);
      long h = (long)MathRound(r[i].high / point);
      long l = (long)MathRound(r[i].low / point);
      long c = (long)MathRound(r[i].close / point);
      long s = (long)r[i].spread;
      MettiIntero(t - pt - 1);
      MettiByte(',');
      MettiIntero(o - pc);
      MettiByte(',');
      MettiIntero(h - o);
      MettiByte(',');
      MettiIntero(o - l);
      MettiByte(',');
      MettiIntero(c - o);
      MettiByte(',');
      MettiIntero(s - ps);
      MettiByte('\n');
      pt = t;
      pc = c;
      ps = s;
     }
  }

// Comprime g_buf[0..g_len) e controlla che si decomprima uguale.
// Ritorna i byte compressi (in out), oppure 0 se la compressione non va usata.
int Comprimi(uchar &out[])
  {
   uchar src[];
   ArrayResize(src, g_len);
   ArrayCopy(src, g_buf, 0, 0, g_len);
   uchar key[];
   ArrayResize(key, 4);
   for(int prova = 0; prova < 2; prova++)
     {
      key[0] = (uchar)(prova == 0 ? 1 : 0);   // prima {1,0,0,0}, poi {0,0,0,0}
      key[1] = 0;
      key[2] = 0;
      key[3] = 0;
      ResetLastError();
      int n = CryptEncode(CRYPT_ARCH_ZIP, src, key, out);
      if(n <= 0)
         continue;
      uchar back[];
      int m = CryptDecode(CRYPT_ARCH_ZIP, out, key, back);
      if(m == g_len && ArrayCompare(back, src) == 0)
         return n;
     }
   return 0;
  }

bool ProvaCompressione()
  {
   g_len = 0;
   for(int i = 0; i < 3000; i++)
     {
      Riserva(64);
      MettiIntero(i % 7);
      MettiByte(',');
      MettiIntero(-(i % 13));
      MettiByte('\n');
     }
   uchar z[];
   return Comprimi(z) > 0;
  }

//--- file ----------------------------------------------------------------------

bool ScriviByte(const int h, const uchar &dati[], const int n)
  {
   if(n <= 0)
      return true;
   return FileWriteArray(h, dati, 0, (uint)n) == (uint)n;
  }

bool ScriviTesto(const int h, const string s)
  {
   uchar b[];
   int n = StringLen(s);
   StringToCharArray(s, b, 0, n);
   return ScriviByte(h, b, n);
  }

//--- simboli -------------------------------------------------------------------

// Nomi usati dai broker per lo stesso strumento (solo lettere e cifre maiuscole).
string Alias(const string base)
  {
   if(base == "XAUUSD")
      return "XAUUSD,GOLD";
   if(base == "XAGUSD")
      return "XAGUSD,SILVER";
   if(base == "USOIL")
      return "USOIL,WTI,XTIUSD,USOUSD,WTIUSD,CLOIL,USCRUDE,SPOTCRUDE,CRUDEOIL";
   if(base == "US500")
      return "US500,SP500,SPX500,USA500,SPX";
   if(base == "NAS100")
      return "NAS100,USTEC,US100,NDX100,USTECH,NQ100,NASDAQ100";
   if(base == "US30")
      return "US30,DJ30,WS30,DOW30,USA30,DJI30";
   if(base == "GER40")
      return "GER40,DE40,DAX40,GER30,DE30,DAX30";
   if(base == "UK100")
      return "UK100,FTSE100";
   if(base == "JPN225")
      return "JPN225,JP225,NIKKEI225,JAP225,NI225";
   return Pulito(base);
  }

string Correzione(const string base)
  {
   string coppie[];
   int n = StringSplit(InpCorrezioni, ',', coppie);
   for(int i = 0; i < n; i++)
     {
      string kv[];
      if(StringSplit(coppie[i], '=', kv) != 2)
         continue;
      string k = kv[0];
      string v = kv[1];
      StringTrimLeft(k);
      StringTrimRight(k);
      StringTrimLeft(v);
      StringTrimRight(v);
      StringToUpper(k);
      if(k == base)
         return v;
     }
   return "";
  }

void CaricaNomi()
  {
   int n = SymbolsTotal(false);
   ArrayResize(g_nomi, n);
   ArrayResize(g_puliti, n);
   for(int i = 0; i < n; i++)
     {
      g_nomi[i] = SymbolName(i, false);
      g_puliti[i] = Pulito(g_nomi[i]);
     }
  }

bool EsisteNome(const string nome)
  {
   int n = ArraySize(g_nomi);
   for(int i = 0; i < n; i++)
      if(g_nomi[i] == nome)
         return true;
   return false;
  }

// Nome del broker uguale a 'nome' senza badare a maiuscole e minuscole ("" se non c'e').
string NomeEsatto(const string nome)
  {
   string a = nome;
   StringToUpper(a);
   int tot = ArraySize(g_nomi);
   for(int i = 0; i < tot; i++)
     {
      string b = g_nomi[i];
      StringToUpper(b);
      if(a == b)
         return g_nomi[i];
     }
   return "";
  }

// Cerca il nome del broker per una voce dell'elenco.
//   - voce con caratteri diversi da lettere maiuscole e cifre (es. "S&P.fut"): e' il nome esatto del broker;
//   - altrimenti (es. US500) si cerca tra i nomi simili (US500Cash, US500.r...), preferendo i CFD sul
//     prezzo a pronti a quelli sui future.
string TrovaSimbolo(const string voce, const string base, string &nota)
  {
   string manuale = Correzione(base);
   if(manuale != "")
     {
      if(EsisteNome(manuale))
         return manuale;
      nota = "correzione non trovata: " + manuale;
      return "";
     }
   if(voce != base)
     {
      string esatto = NomeEsatto(voce);
      if(esatto == "")
         nota = "non trovato";
      return esatto;
     }
   string alias[];
   int na = StringSplit(Alias(base), ',', alias);
   bool valuta = (StringLen(base) == 6 && CodiceValuta(StringSubstr(base, 0, 3))
                  && CodiceValuta(StringSubstr(base, 3, 3)));   // coppie e metalli: EURUSD, XAUUSD...
   string quotata = (valuta ? StringSubstr(base, 3, 3) : "");
   string migliore = "";
   int punti_migliori = -1000000;
   int tot = ArraySize(g_nomi);
   for(int i = 0; i < tot; i++)
     {
      string nome = g_nomi[i];
      string p = g_puliti[i];
      for(int k = 0; k < na; k++)
        {
         string a = alias[k];
         if(StringLen(a) == 0 || StringFind(p, a) != 0)
            continue;
         string resto = StringSubstr(p, StringLen(a));
         if(StringLen(resto) > 4 || HaCifre(resto))
            continue;                                   // es. US500 non e' US5000 o US500Z5
         if(SymbolInfoInteger(nome, SYMBOL_CUSTOM) != 0)
            continue;
         if(SymbolInfoInteger(nome, SYMBOL_EXPIRATION_TIME) > 0)
            continue;                                   // future con scadenza
         if(valuta && SymbolInfoString(nome, SYMBOL_CURRENCY_PROFIT) != quotata)
            continue;                                   // es. GOLDEUR non e' XAUUSD
         int punti = 1000 - 50 * k - 10 * StringLen(resto);
         if(InpSuffisso != "" && FiniscePer(nome, InpSuffisso))
            punti += 200;
         string descr = SymbolInfoString(nome, SYMBOL_DESCRIPTION);
         StringToUpper(descr);
         if(StringFind(descr, "FUTURE") >= 0)
            punti -= 300;                               // meglio il CFD a pronti (es. US100 invece di NAS100.fut)
         if(SymbolInfoInteger(nome, SYMBOL_VISIBLE) != 0)
            punti += 20;
         long modo = SymbolInfoInteger(nome, SYMBOL_TRADE_MODE);
         if(modo == SYMBOL_TRADE_MODE_FULL)
            punti += 10;
         if(modo == SYMBOL_TRADE_MODE_DISABLED)
            punti -= 500;
         if(punti > punti_migliori)
           {
            punti_migliori = punti;
            migliore = nome;
           }
        }
     }
   if(migliore == "")
      nota = "non trovato";
   return migliore;
  }

//--- storico -------------------------------------------------------------------

// Fa scaricare dal server lo storico fino a 'da'. Ritorna la prima data disponibile.
datetime CaricaStoria(const string nm, const datetime da, string &nota)
  {
   long v = 0;
   datetime primo_server = 0;
   for(int k = 0; k < 100 && !IsStopped(); k++)
     {
      if(SeriesInfoInteger(nm, InpPeriodo, SERIES_SERVER_FIRSTDATE, v) && v > 0)
        {
         primo_server = (datetime)v;
         break;
        }
      Sleep(100);
     }
   // Se lo storico del server parte dopo 'da', la sua prima barra puo' arrivare qualche giorno dopo la data
   // del server (che e' alle 00:00): sessioni, fine settimana, feste. Altrimenti serve una barra fino a 'da'.
   datetime basta = (primo_server > da ? primo_server + 7 * 86400 : da);
   int maxbars = TerminalInfoInteger(TERMINAL_MAXBARS);
   datetime t[];
   int fermo = 0;
   int barre_prima = -1;
   int giri = 0;
   uint inizio = GetTickCount();
   while(!IsStopped())
     {
      datetime primo = 0;
      if(SeriesInfoInteger(nm, InpPeriodo, SERIES_FIRSTDATE, v) && v > 0)
         primo = (datetime)v;
      if(primo > 0 && primo <= basta)
         return primo;
      int barre = Bars(nm, InpPeriodo);
      if(maxbars > 0 && barre >= maxbars)
        {
         nota = "limite di Barre max nel grafico";
         return primo;
        }
      // chiedere le barre piu' vecchie di quelle presenti fa partire lo scaricamento
      if(CopyTime(nm, InpPeriodo, barre, 10000, t) > 0 && t[0] <= basta)
         return t[0];
      if(barre == barre_prima)
         fermo++;
      else
         fermo = 0;
      barre_prima = barre;
      if(fermo >= 1200)                                 // 2 minuti senza barre nuove
        {
         nota = "il server non ha dati piu' vecchi";
         return primo;
        }
      if(GetTickCount() - inizio > 1800000)
        {
         nota = "tempo scaduto (30 minuti)";
         return primo;
        }
      giri++;
      if(giri % 20 == 0)
         Avanzamento(StringFormat("%s: scarico lo storico, ci sono %d barre %s", nm, barre, NomePeriodo()));
      Sleep(fermo > 0 ? 100 : 10);
     }
   return 0;
  }

// Barre tra t0 e t1 (dalla piu' vecchia). Ripete finche' il numero non cambia piu'.
int CopiaBarre(const string nm, const datetime t0, const datetime t1, MqlRates &r[])
  {
   int ultimo = -2;
   int uguali = 0;
   int errori = 0;
   while(!IsStopped())
     {
      ResetLastError();
      int n = CopyRates(nm, InpPeriodo, t0, t1, r);
      if(n < 0)
        {
         errori++;
         if(errori >= 60)                               // 30 secondi senza dati
            return -1;
         Sleep(500);
         continue;
        }
      if(n == ultimo)
        {
         uguali++;
         if(uguali >= 2)
            return n;
        }
      else
         uguali = 0;
      ultimo = n;
      Sleep(100);
     }
   return -1;
  }

//--- costi ---------------------------------------------------------------------

int Percentile(const int ora, const long tot, const double q)
  {
   long soglia = (long)MathCeil(q * (double)tot);
   if(soglia < 1)
      soglia = 1;
   long somma = 0;
   for(int sp = 0; sp < MAX_SPREAD; sp++)
     {
      somma += g_hist[ora * MAX_SPREAD + sp];
      if(somma >= soglia)
         return sp;
     }
   return MAX_SPREAD - 1;
  }

// Spread vero dai tick degli ultimi giorni, ora per ora (ora del server), e spread delle barre.
void StatSpread(const string base, const string nm, const double point)
  {
   int giorni = InpGiorniTick;
   if(giorni <= 0)
      return;
   if(giorni > 30)
      giorni = 30;
   ArrayResize(g_hist, 24 * MAX_SPREAD);
   for(int i = 0; i < 24 * MAX_SPREAD; i++)
      g_hist[i] = 0;
   long ultimo = SymbolInfoInteger(nm, SYMBOL_TIME);
   if(ultimo <= 0)
      ultimo = (long)TimeTradeServer();
   long oggi = ultimo - ultimo % 86400;
   long primo_giorno = 0;
   int presi = 0;
   MqlTick tk[];
   for(int d = 0; d < giorni + 10 && presi < giorni && !IsStopped(); d++)
     {
      long g0 = oggi - (long)d * 86400;
      int n = -1;
      for(int k = 0; k < 5 && n < 0 && !IsStopped(); k++)
        {
         n = CopyTicksRange(nm, tk, COPY_TICKS_INFO, (ulong)g0 * 1000, (ulong)(g0 + 86400) * 1000 - 1);
         if(n < 0)
            Sleep(500);
        }
      if(n <= 0)
         continue;
      presi++;
      primo_giorno = g0;
      for(int i = 0; i < n; i++)
        {
         if(tk[i].bid <= 0 || tk[i].ask <= 0)
            continue;
         int sp = (int)MathRound((tk[i].ask - tk[i].bid) / point);
         if(sp < 0)
            continue;
         if(sp >= MAX_SPREAD)
            sp = MAX_SPREAD - 1;
         int ora = (int)(((long)tk[i].time % 86400) / 3600);
         g_hist[ora * MAX_SPREAD + sp]++;
        }
     }
   if(presi == 0)
     {
      Print(base, ": nessun tick negli ultimi giorni, salto lo spread dei tick");
      return;
     }
   double somma_barre[24];
   int n_barre[24];
   for(int ora = 0; ora < 24; ora++)
     {
      somma_barre[ora] = 0;
      n_barre[ora] = 0;
     }
   MqlRates r[];
   int nb = CopiaBarre(nm, (datetime)primo_giorno, (datetime)(oggi + 86399), r);
   for(int i = 0; i < nb; i++)
     {
      int ora = (int)(((long)r[i].time % 86400) / 3600);
      somma_barre[ora] += r[i].spread;
      n_barre[ora]++;
     }
   for(int ora = 0; ora < 24; ora++)
     {
      long cnt = 0;
      double somma = 0;
      int massimo = 0;
      for(int sp = 0; sp < MAX_SPREAD; sp++)
        {
         int c = g_hist[ora * MAX_SPREAD + sp];
         if(c > 0)
           {
            cnt += c;
            somma += (double)c * sp;
            massimo = sp;
           }
        }
      if(cnt == 0 && n_barre[ora] == 0)
         continue;
      string media = (cnt > 0 ? Dec(somma / (double)cnt) : "");
      string mediana = (cnt > 0 ? IntegerToString(Percentile(ora, cnt, 0.5)) : "");
      string p90 = (cnt > 0 ? IntegerToString(Percentile(ora, cnt, 0.9)) : "");
      string mx = (cnt > 0 ? IntegerToString(massimo) : "");
      string mb = (n_barre[ora] > 0 ? Dec(somma_barre[ora] / n_barre[ora]) : "");
      g_spread += base + "," + IntegerToString(ora) + "," + IntegerToString(cnt) + "," + media + "," + mediana + ","
                  + p90 + "," + mx + "," + IntegerToString(n_barre[ora]) + "," + mb + "\n";
     }
  }

void Sessioni(const string base, const string nm)
  {
   for(int d = 0; d < 7; d++)
     {
      for(uint k = 0; k < 10; k++)
        {
         datetime da = 0;
         datetime a = 0;
         if(!SymbolInfoSessionTrade(nm, (ENUM_DAY_OF_WEEK)d, k, da, a))
            break;
         g_sessioni += base + "," + IntegerToString(d) + "," + OraDelGiorno(da) + "," + OraDelGiorno(a) + "\n";
        }
     }
  }

// Commissioni pagate in passato su questo simbolo (valuta del conto), per avere il costo per lotto.
void Commissioni(const string nm, double &comm, double &lotti, int &deal)
  {
   comm = 0;
   lotti = 0;
   deal = 0;
   int tot = HistoryDealsTotal();
   for(int i = 0; i < tot; i++)
     {
      ulong tk = HistoryDealGetTicket(i);
      if(tk == 0 || HistoryDealGetString(tk, DEAL_SYMBOL) != nm)
         continue;
      long tipo = HistoryDealGetInteger(tk, DEAL_TYPE);
      if(tipo != DEAL_TYPE_BUY && tipo != DEAL_TYPE_SELL)
         continue;
      comm += MathAbs(HistoryDealGetDouble(tk, DEAL_COMMISSION)) + MathAbs(HistoryDealGetDouble(tk, DEAL_FEE));
      lotti += HistoryDealGetDouble(tk, DEAL_VOLUME);
      deal++;
     }
  }

void RigaSimbolo(const string base, const string nm, const datetime primo_server, const datetime prima,
                 const datetime ultima, const long barre, const string nota)
  {
   double comm = 0;
   double lotti = 0;
   int deal = 0;
   Commissioni(nm, comm, lotti, deal);
   double ask = SymbolInfoDouble(nm, SYMBOL_ASK);
   double margine = 0;
   if(ask <= 0 || !OrderCalcMargin(ORDER_TYPE_BUY, nm, 1.0, ask, margine))
      margine = 0;
   string variabile = (SymbolInfoInteger(nm, SYMBOL_SPREAD_FLOAT) != 0 ? "si" : "no");
   g_simboli += base + "," + nm + "," + Campo(SymbolInfoString(nm, SYMBOL_DESCRIPTION)) + ","
                + IntegerToString(SymbolInfoInteger(nm, SYMBOL_DIGITS)) + ","
                + Dec(SymbolInfoDouble(nm, SYMBOL_POINT)) + ","
                + Dec(SymbolInfoDouble(nm, SYMBOL_TRADE_TICK_SIZE)) + ","
                + Dec(SymbolInfoDouble(nm, SYMBOL_TRADE_TICK_VALUE)) + ","
                + Dec(SymbolInfoDouble(nm, SYMBOL_TRADE_CONTRACT_SIZE)) + ","
                + SymbolInfoString(nm, SYMBOL_CURRENCY_BASE) + ","
                + SymbolInfoString(nm, SYMBOL_CURRENCY_PROFIT) + ","
                + SymbolInfoString(nm, SYMBOL_CURRENCY_MARGIN) + ","
                + IntegerToString(SymbolInfoInteger(nm, SYMBOL_TRADE_CALC_MODE)) + ","
                + Dec(SymbolInfoDouble(nm, SYMBOL_VOLUME_MIN)) + ","
                + Dec(SymbolInfoDouble(nm, SYMBOL_VOLUME_STEP)) + ","
                + Dec(SymbolInfoDouble(nm, SYMBOL_VOLUME_MAX)) + ","
                + IntegerToString(SymbolInfoInteger(nm, SYMBOL_SWAP_MODE)) + ","
                + Dec(SymbolInfoDouble(nm, SYMBOL_SWAP_LONG)) + ","
                + Dec(SymbolInfoDouble(nm, SYMBOL_SWAP_SHORT)) + ","
                + IntegerToString(SymbolInfoInteger(nm, SYMBOL_SWAP_ROLLOVER3DAYS)) + ","
                + IntegerToString(SymbolInfoInteger(nm, SYMBOL_SPREAD)) + ","
                + variabile + ","
                + IntegerToString(SymbolInfoInteger(nm, SYMBOL_TRADE_STOPS_LEVEL)) + ","
                + Dec(margine) + ","
                + Dec(SymbolInfoDouble(nm, SYMBOL_BID)) + ","
                + Dec(ask) + ","
                + (primo_server > 0 ? Data(primo_server) : "") + ","
                + (prima > 0 ? Data(prima) : "") + ","
                + (ultima > 0 ? Data(ultima) : "") + ","
                + IntegerToString(barre) + ","
                + Dec(comm) + ","
                + Dec(lotti) + ","
                + IntegerToString(deal) + ","
                + Campo(nota) + "\n";
  }

//--- un simbolo ----------------------------------------------------------------

bool EsportaSimbolo(const string base, const string nm, const datetime da, const datetime fino,
                    const bool comprimi, const int indice, const int totale)
  {
   bool era_visibile = (SymbolInfoInteger(nm, SYMBOL_VISIBLE) != 0);
   SymbolSelect(nm, true);
   double point = SymbolInfoDouble(nm, SYMBOL_POINT);
   int digits = (int)SymbolInfoInteger(nm, SYMBOL_DIGITS);
   if(point <= 0)
     {
      Print(base, " (", nm, "): point non valido, salto il simbolo");
      return false;
     }
   string nota = "";
   Avanzamento(StringFormat("simbolo %d di %d: %s (%s), scarico lo storico", indice, totale, base, nm));
   datetime primo = CaricaStoria(nm, da, nota);
   long v = 0;
   datetime primo_server = 0;
   if(SeriesInfoInteger(nm, InpPeriodo, SERIES_SERVER_FIRSTDATE, v) && v > 0)
      primo_server = (datetime)v;
   MqlDateTime s0;
   MqlDateTime s1;
   TimeToStruct(da, s0);
   TimeToStruct(fino, s1);
   string file_z = base + Estensione();
   int h = INVALID_HANDLE;
   if(comprimi)
     {
      h = FileOpen(InpCartella + "\\" + file_z, FILE_WRITE | FILE_BIN);
      if(h == INVALID_HANDLE)
        {
         Print(base, ": non riesco a creare il file ", file_z, ", errore ", GetLastError());
         return false;
        }
     }
   long barre_tot = 0;
   datetime prima = 0;
   datetime ultima = 0;
   bool ok = true;
   for(int anno = s0.year; anno <= s1.year && !IsStopped(); anno++)
     {
      datetime t0 = InizioAnno(anno);
      datetime t1 = InizioAnno(anno + 1) - 1;
      if(t0 < da)
         t0 = da;
      if(t1 > fino)
         t1 = fino;
      if(primo > 0 && t1 < primo)
         continue;                                      // prima dell'inizio dello storico
      Avanzamento(StringFormat("simbolo %d di %d: %s (%s), anno %d", indice, totale, base, nm, anno));
      MqlRates r[];
      int n = CopiaBarre(nm, t0, t1, r);
      if(n <= 0)
        {
         g_file += base + "," + IntegerToString(anno) + ",0,,,0,0,-,\n";
         continue;
        }
      Codifica(base, nm, anno, r, n, point, digits);
      barre_tot += n;
      if(prima == 0)
         prima = r[0].time;
      ultima = r[n - 1].time;
      string modo = "CSV";
      string file = base + "_" + (InpPeriodo == PERIOD_M1 ? "" : NomePeriodo() + "_") + IntegerToString(anno) + ".csv";
      double scritti = 0;
      if(comprimi)
        {
         uchar z[];
         int nz = Comprimi(z);
         modo = (nz > 0 ? "Z" : "P");
         file = file_z;
         string testa = modo + " " + IntegerToString(anno) + " " + IntegerToString(g_len) + " "
                        + IntegerToString(nz > 0 ? nz : g_len) + "\n";
         bool w = ScriviTesto(h, testa);
         if(nz > 0)
            w = w && ScriviByte(h, z, nz);
         else
            w = w && ScriviByte(h, g_buf, g_len);
         if(!w)
           {
            ok = false;
            Print(base, " ", anno, ": errore di scrittura ", GetLastError());
           }
         scritti = StringLen(testa) + (nz > 0 ? nz : g_len);
        }
      else
        {
         int hc = FileOpen(InpCartella + "\\" + file, FILE_WRITE | FILE_BIN);
         if(hc == INVALID_HANDLE || !ScriviByte(hc, g_buf, g_len))
           {
            ok = false;
            Print(base, " ", anno, ": errore di scrittura ", GetLastError());
           }
         if(hc != INVALID_HANDLE)
           {
            FileClose(hc);
            g_scritti++;
           }
         scritti = g_len;
        }
      g_byte += scritti;
      g_file += base + "," + IntegerToString(anno) + "," + IntegerToString(n) + "," + Data(r[0].time) + ","
                + Data(r[n - 1].time) + "," + IntegerToString(g_len) + "," + DoubleToString(scritti, 0) + ","
                + modo + "," + file + "\n";
      Print(StringFormat("%s %d: %d barre, %.1f MB", base, anno, n, scritti / 1048576.0));
     }
   if(h != INVALID_HANDLE)
     {
      FileClose(h);
      g_scritti++;
     }
   if(barre_tot == 0 && nota == "")
      nota = "nessuna barra nel periodo";
   Avanzamento(StringFormat("simbolo %d di %d: %s (%s), spread dei tick", indice, totale, base, nm));
   StatSpread(base, nm, point);
   Sessioni(base, nm);
   RigaSimbolo(base, nm, primo_server, prima, ultima, barre_tot, nota);
   if(!era_visibile)
      SymbolSelect(nm, false);                          // toglie dal Market Watch quello che ha aggiunto
   return ok && barre_tot > 0;
  }

//--- info.txt ------------------------------------------------------------------

void ScriviInfo(const datetime da, const datetime fino, const bool comprimi, const string mancanti)
  {
   datetime adesso = TimeTradeServer();
   long gmt = (long)adesso - (long)TimeGMT();
   gmt = (long)MathRound((double)gmt / 900.0) * 900;
   long tm = AccountInfoInteger(ACCOUNT_TRADE_MODE);
   string conto = "reale";
   if(tm == ACCOUNT_TRADE_MODE_DEMO)
      conto = "demo";
   if(tm == ACCOUNT_TRADE_MODE_CONTEST)
      conto = "gara";
   string sn = (comprimi ? "si" : "no");
   string s = "[generale]\n";
   s += "versione=" + VERSIONE + "\n";
   s += "creato=" + Data(adesso) + "\n";
   s += "ora_server_meno_gmt_secondi=" + IntegerToString(gmt) + "\n";
   s += "valuta_conto=" + AccountInfoString(ACCOUNT_CURRENCY) + "\n";
   s += "leva=" + IntegerToString(AccountInfoInteger(ACCOUNT_LEVERAGE)) + "\n";
   s += "conto=" + conto + "\n";
   s += "build=" + IntegerToString(TerminalInfoInteger(TERMINAL_BUILD)) + "\n";
   s += "barre_max=" + IntegerToString(TerminalInfoInteger(TERMINAL_MAXBARS)) + "\n";
   s += "periodo=" + NomePeriodo() + "\n";
   s += "elenco=" + Campo(InpSimboli) + "\n";
   s += "da=" + Data(da) + "\n";
   s += "a=" + Data(fino) + "\n";
   s += "compressione=" + sn + "\n";
   s += "giorni_tick=" + IntegerToString(InpGiorniTick) + "\n";
   s += "non_trovati=" + mancanti + "\n";
   s += "\n[simboli]\n";
   s += "nostro,broker,descrizione,cifre,point,tick_size,tick_value,contratto,valuta_base,valuta_profitto,"
        "valuta_margine,calcolo,lotto_min,lotto_passo,lotto_max,swap_modo,swap_long,swap_short,swap_triplo,"
        "spread_ora,spread_variabile,stop_livello,margine_1_lotto,bid,ask,prima_data_server,prima_barra,"
        "ultima_barra,barre,commissioni,lotti_storico,deal_storico,nota\n";
   s += g_simboli;
   s += "\n[file]\nsimbolo,anno,barre,prima,ultima,byte_testo,byte_file,modo,file\n" + g_file;
   s += "\n[sessioni]\nsimbolo,giorno,da,a\n" + g_sessioni;
   s += "\n[spread_tick]\nsimbolo,ora,tick,media,mediana,p90,massimo,barre,media_barre\n" + g_spread;
   s += "\n[tutti_i_simboli]\nnome,descrizione\n";
   int n = ArraySize(g_nomi);
   for(int i = 0; i < n; i++)
      s += Campo(g_nomi[i]) + "," + Campo(SymbolInfoString(g_nomi[i], SYMBOL_DESCRIPTION)) + "\n";
   MqlDateTime t;
   TimeToStruct(adesso, t);
   string nome = StringFormat("info_%04d%02d%02d_%02d%02d.txt", t.year, t.mon, t.day, t.hour, t.min);
   int h = FileOpen(InpCartella + "\\" + nome, FILE_WRITE | FILE_BIN);
   if(h == INVALID_HANDLE)
     {
      Print("Non riesco a creare ", nome, ", errore ", GetLastError());
      return;
     }
   ScriviTesto(h, s);
   FileClose(h);
   g_scritti++;
   g_byte += StringLen(s);
  }

//--- avvio ---------------------------------------------------------------------

// Tutto il testo di un file, comunque l'abbia salvato il Blocco note: UTF-8 con o senza BOM,
// ANSI (i nomi dei simboli sono lettere semplici) oppure "Unicode" (UTF-16).
string LeggiTesto(const int h)
  {
   int n = (int)FileSize(h);
   if(n <= 0)
      return "";
   uchar b[];
   ArrayResize(b, n);
   if(FileReadArray(h, b, 0, n) != (uint)n)
      return "";
   if(n >= 2 && b[0] == 0xFF && b[1] == 0xFE)
     {
      int m = (n - 2) / 2;
      ushort w[];
      ArrayResize(w, m);
      for(int i = 0; i < m; i++)
         w[i] = (ushort)(b[2 + 2 * i] | (b[3 + 2 * i] << 8));
      return ShortArrayToString(w, 0, m);
     }
   int da = (n >= 3 && b[0] == 0xEF && b[1] == 0xBB && b[2] == 0xBF ? 3 : 0);
   return CharArrayToString(b, da, n - da, CP_UTF8);
  }

// Elenco dei simboli: il testo di InpSimboli (separati da virgola) oppure, se finisce con .txt,
// il file con quel nome nella cartella di lavoro (un nome per riga o separati da virgola; dopo
// un # e' una nota). Ritorna quanti sono.
int LeggiElenco(string &lista[], string &errore)
  {
   string testo = InpSimboli;
   if(FiniscePer(InpSimboli, ".txt"))
     {
      int h = FileOpen(InpCartella + "\\" + InpSimboli, FILE_READ | FILE_BIN);
      if(h == INVALID_HANDLE)
        {
         errore = "non trovo il file " + InpSimboli + " in MQL5\\Files\\" + InpCartella;
         return 0;
        }
      string tutto = LeggiTesto(h);
      FileClose(h);
      StringReplace(tutto, "\r", "\n");                // fine riga di Windows, Linux e vecchi Mac
      string righe[];
      int nr = StringSplit(tutto, '\n', righe);
      testo = "";
      for(int i = 0; i < nr; i++)
        {
         string riga = righe[i];
         int p = StringFind(riga, "#");
         if(p >= 0)
            riga = StringSubstr(riga, 0, p);
         StringTrimLeft(riga);
         StringTrimRight(riga);
         if(riga != "")
            testo += (testo == "" ? "" : ",") + riga;
        }
     }
   string parti[];
   int n = StringSplit(testo, ',', parti);
   int k = 0;
   ArrayResize(lista, 0);
   for(int i = 0; i < n; i++)
     {
      string x = parti[i];
      StringTrimLeft(x);
      StringTrimRight(x);
      if(x == "")
         continue;
      ArrayResize(lista, k + 1);
      lista[k] = x;
      k++;
     }
   if(k == 0)
      errore = "l'elenco dei simboli e' vuoto";
   return k;
  }

void OnStart()
  {
   g_inizio = GetTickCount();
   datetime da = InpDa;
   datetime fino = (InpA > 0 ? InpA : TimeTradeServer());
   if(fino <= da)
     {
      Alert("EsportaDati: la data finale deve essere dopo quella iniziale.");
      return;
     }
   if(!PeriodoValido())
     {
      Alert("EsportaDati: alla voce delle barre scegli M1, H1 oppure D1.");
      return;
     }
   int maxbars = TerminalInfoInteger(TERMINAL_MAXBARS);
   double servono = (double)(fino - da) / (365.25 * 86400.0) * BarreAnno();
   if(maxbars > 0 && maxbars < servono)
     {
      string msg = StringFormat("EsportaDati: in MT5 'Barre max nel grafico' vale %d, ne servono circa %.0f. "
                                "Vai su Strumenti > Opzioni > Grafici, metti 'Barre max nel grafico' = Unlimited, "
                                "riavvia MT5 e rilancia lo script.", maxbars, servono);
      Print(msg);
      Alert(msg);
      return;
     }
   string lista[];
   string errore = "";
   int ns = LeggiElenco(lista, errore);
   if(ns == 0)
     {
      string msg = "EsportaDati: " + errore + ". Scarica il file dall'archivio, copialo in File > Apri cartella dati "
                   "> MQL5 > Files > " + InpCartella + " e rilancia lo script.";
      Print(msg);
      Alert(msg);
      return;
     }
   Print(StringFormat("EsportaDati: inizio, %d simboli, barre %s. Puo' durare da 10 minuti a qualche ora: "
                      "non chiudere MT5.", ns, NomePeriodo()));
   FolderCreate(InpCartella);
   CaricaNomi();
   HistorySelect(0, TimeCurrent());
   bool comprimi = false;
   if(InpComprimi)
     {
      comprimi = ProvaCompressione();
      if(!comprimi)
         Print("EsportaDati: la compressione non funziona qui, salvo i file senza comprimerli.");
     }
   int fatti = 0;
   int chiesti = 0;
   string mancanti = "";
   for(int i = 0; i < ns && !IsStopped(); i++)
     {
      string voce = lista[i];
      string base = Pulito(voce);                     // nome dei file: solo lettere e cifre maiuscole
      if(base == "")
         continue;
      chiesti++;
      string nota = "";
      string nm = TrovaSimbolo(voce, base, nota);
      if(nm == "")
        {
         mancanti += base + " ";
         Print(voce, ": ", nota);
         continue;
        }
      Print(voce, " -> ", nm, " (file ", base, Estensione(), ")");
      if(EsportaSimbolo(base, nm, da, fino, comprimi, i + 1, ns))
         fatti++;
     }
   ScriviInfo(da, fino, comprimi, mancanti);
   Comment("");
   string fine = StringFormat("EsportaDati FINITO: %d simboli su %d, %d file, %.1f MB. "
                              "Li trovi in File > Apri cartella dati > MQL5 > Files > %s.",
                              fatti, chiesti, g_scritti, g_byte / 1048576.0, InpCartella);
   if(mancanti != "")
      fine += " Non trovati: " + mancanti + "(manda comunque i file: dentro c'e' l'elenco dei nomi del broker).";
   if(IsStopped())
      fine = "EsportaDati interrotto: " + fine;
   Print(fine);
   Alert(fine);
  }
//+------------------------------------------------------------------+
