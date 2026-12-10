//+------------------------------------------------------------------+
//|                                               EsportaSecondi.mq5 |
//|  Dai tick del broker fa barre da 1 secondo (bid: apertura,        |
//|  massimo, minimo, chiusura; spread dell'ultimo tick) e le salva,  |
//|  un blocco per giorno, in MQL5\Files\Esporta\<NOME>.s1z.          |
//|  Serve a studiare lo scalping di pochi secondi, che le barre da   |
//|  1 minuto non mostrano. Non salva numero di conto, nome o saldo.  |
//+------------------------------------------------------------------+
#property copyright   "trading-research"
#property version     "1.00"
#property description "Salva i prezzi secondo per secondo (dai tick) in MQL5\\Files\\Esporta."
#property description "Non salva numero di conto, nome o saldo."
#property script_show_inputs

input string   InpSimbolo  = "XAUUSD";        // Simbolo (es. XAUUSD; va bene anche il nome del broker)
input datetime InpDa       = D'2026.09.01';   // Dal giorno
input datetime InpA        = 0;               // Al giorno (0 = oggi)
input bool     InpComprimi = true;            // Comprimi il file (meno MB da inviare)
input string   InpCartella = "Esporta";       // Cartella dentro MQL5\Files

const string VERSIONE = "2";                  // stesso formato delle barre di EsportaDati, periodo S1

string g_nomi[];           // tutti i simboli del server
string g_puliti[];         // gli stessi nomi, solo lettere e cifre maiuscole
uchar  g_buf[];            // testo di un giorno, in byte
int    g_len    = 0;       // byte usati in g_buf
uint   g_inizio = 0;       // GetTickCount() all'avvio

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

void Avanzamento(const string testo)
  {
   uint minuti = (GetTickCount() - g_inizio) / 60000;
   Comment(StringFormat("EsportaSecondi (%d min): %s\nNon chiudere MT5. Alla fine compare un avviso.", (int)minuti, testo));
  }

//--- simbolo -------------------------------------------------------------------

string Alias(const string base)
  {
   if(base == "XAUUSD")
      return "XAUUSD,GOLD";
   if(base == "XAGUSD")
      return "XAGUSD,SILVER";
   if(base == "US500")
      return "US500,SP500,SPX500,USA500,SPX";
   if(base == "NAS100")
      return "NAS100,USTEC,US100,NDX100,USTECH,NQ100,NASDAQ100";
   if(base == "US30")
      return "US30,DJ30,WS30,DOW30,USA30,DJI30";
   if(base == "GER40")
      return "GER40,DE40,DAX40,GER30,DE30,DAX30";
   return base;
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

// Nome del broker: prima quello scritto esatto (senza badare a maiuscole), poi i nomi simili
// (XAUUSD.r, XAUUSDm, GOLD...), preferendo quelli visibili e scambiabili e scartando i future.
string TrovaSimbolo(const string voce, const string base)
  {
   string a = voce;
   StringToUpper(a);
   int tot = ArraySize(g_nomi);
   for(int i = 0; i < tot; i++)
     {
      string b = g_nomi[i];
      StringToUpper(b);
      if(a == b)
         return g_nomi[i];
     }
   string alias[];
   int na = StringSplit(Alias(base), ',', alias);
   string migliore = "";
   int punti_migliori = -1000000;
   for(int i = 0; i < tot; i++)
     {
      string nome = g_nomi[i];
      string p = g_puliti[i];
      for(int k = 0; k < na; k++)
        {
         string al = alias[k];
         if(StringLen(al) == 0 || StringFind(p, al) != 0)
            continue;
         string resto = StringSubstr(p, StringLen(al));
         if(StringLen(resto) > 4 || HaCifre(resto))
            continue;
         if(SymbolInfoInteger(nome, SYMBOL_CUSTOM) != 0)
            continue;
         if(SymbolInfoInteger(nome, SYMBOL_EXPIRATION_TIME) > 0)
            continue;
         int punti = 1000 - 50 * k - 10 * StringLen(resto);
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
   return migliore;
  }

//--- byte del testo ------------------------------------------------------------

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

// Una barra da 1 secondo -> una riga: dt,o,h,l,c,s (numeri interi, campo vuoto = 0), come le barre di
// EsportaDati ma in secondi:
//   dt = secondi dalla barra precedente meno 1 (vuoto se consecutive)
//   o  = apertura - chiusura precedente    h = massimo - apertura
//   l  = apertura - minimo                 c = chiusura - apertura   (bid, in punti)
//   s  = spread dell'ultimo tick - spread precedente (punti)
// Ogni giorno parte da zero (secondo -1 dal 1970, prezzo 0, spread 0): le somme cumulate ridanno i valori.
long g_pt = -1;
long g_pc = 0;
long g_ps = 0;

void MettiBarra(const long sec, const long o, const long h, const long l, const long c, const long s)
  {
   Riserva(128);
   MettiIntero(sec - g_pt - 1);
   MettiByte(',');
   MettiIntero(o - g_pc);
   MettiByte(',');
   MettiIntero(h - o);
   MettiByte(',');
   MettiIntero(o - l);
   MettiByte(',');
   MettiIntero(c - o);
   MettiByte(',');
   MettiIntero(s - g_ps);
   MettiByte('\n');
   g_pt = sec;
   g_pc = c;
   g_ps = s;
  }

// Tick di un giorno -> barre da 1 secondo, nel testo. Ritorna le barre scritte (salta i tick senza bid o ask).
int CodificaGiorno(const string base, const string nm, const int giorno, const MqlTick &t[], const int n,
                   const double point, const int digits)
  {
   g_len = 0;
   MettiTesto(StringFormat("# %s %d broker=%s point=%s digits=%d ora=server periodo=S1 formato=dt,o,h,l,c,s versione=%s\n",
                           base, giorno, nm, Dec(point), digits, VERSIONE));
   g_pt = -1;
   g_pc = 0;
   g_ps = 0;
   int barre = 0;
   long sec = -1;
   long o = 0, h = 0, l = 0, c = 0, s = 0;
   for(int i = 0; i < n; i++)
     {
      if(t[i].bid <= 0 || t[i].ask <= 0)
         continue;
      long ts = t[i].time_msc / 1000;
      long b = (long)MathRound(t[i].bid / point);
      long sp = (long)MathRound(t[i].ask / point) - b;
      if(ts != sec)
        {
         if(sec >= 0)
           {
            MettiBarra(sec, o, h, l, c, s);
            barre++;
           }
         sec = ts;
         o = b;
         h = b;
         l = b;
        }
      if(b > h)
         h = b;
      if(b < l)
         l = b;
      c = b;
      s = sp;
     }
   if(sec >= 0)
     {
      MettiBarra(sec, o, h, l, c, s);
      barre++;
     }
   return barre;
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

//--- avvio ---------------------------------------------------------------------

void OnStart()
  {
   g_inizio = GetTickCount();
   datetime da = InpDa;
   datetime fino = (InpA > 0 ? InpA : TimeTradeServer());
   if(fino <= da)
     {
      Alert("EsportaSecondi: la data finale deve essere dopo quella iniziale.");
      return;
     }
   CaricaNomi();
   string base = Pulito(InpSimbolo);
   string nm = TrovaSimbolo(InpSimbolo, base);
   if(base == "" || nm == "")
     {
      Alert("EsportaSecondi: simbolo " + InpSimbolo + " non trovato. Scrivi il nome come appare in Market Watch.");
      return;
     }
   SymbolSelect(nm, true);
   double point = SymbolInfoDouble(nm, SYMBOL_POINT);
   int digits = (int)SymbolInfoInteger(nm, SYMBOL_DIGITS);
   if(point <= 0)
     {
      Alert("EsportaSecondi: " + nm + " ha un point non valido.");
      return;
     }
   FolderCreate(InpCartella);
   bool comprimi = false;
   if(InpComprimi)
     {
      comprimi = ProvaCompressione();
      if(!comprimi)
         Print("EsportaSecondi: la compressione non funziona qui, salvo il file senza comprimerlo.");
     }
   string file = base + ".s1z";
   int h = FileOpen(InpCartella + "\\" + file, FILE_WRITE | FILE_BIN);
   if(h == INVALID_HANDLE)
     {
      Alert("EsportaSecondi: non riesco a creare il file " + file + ", errore " + IntegerToString(GetLastError()));
      return;
     }
   Print(StringFormat("EsportaSecondi: %s -> %s, dal %s al %s. Puo' durare da 10 minuti a qualche ora: non chiudere MT5.",
                      InpSimbolo, nm, TimeToString(da, TIME_DATE), TimeToString(fino, TIME_DATE)));
   long g0 = (long)da - (long)da % 86400;
   long g1 = (long)fino;
   int giorni = 0;
   int vuoti = 0;
   long tot = 0;
   double nbyte = 0;
   bool ok = true;
   MqlTick tk[];
   for(long g = g0; g <= g1 && !IsStopped(); g += 86400)
     {
      MqlDateTime s;
      TimeToStruct((datetime)g, s);
      if(s.day_of_week == 0 || s.day_of_week == 6)
         continue;                                      // sabato e domenica: niente prezzi
      Avanzamento(StringFormat("%s, giorno %s (%d giorni salvati, %.1f milioni di secondi)", nm,
                               TimeToString((datetime)g, TIME_DATE), giorni, tot / 1000000.0));
      int n = -1;
      for(int k = 0; k < 10 && n < 0 && !IsStopped(); k++)
        {
         ResetLastError();
         n = CopyTicksRange(nm, tk, COPY_TICKS_INFO, (ulong)g * 1000, (ulong)(g + 86400) * 1000 - 1);
         if(n < 0)
            Sleep(1000);                                // lo storico si sta ancora scaricando
        }
      if(n <= 0)
        {
         vuoti++;
         continue;
        }
      int giorno = s.year * 10000 + s.mon * 100 + s.day;
      int scritti = CodificaGiorno(base, nm, giorno, tk, n, point, digits);
      if(scritti == 0)
        {
         vuoti++;
         continue;
        }
      uchar z[];
      int nz = (comprimi ? Comprimi(z) : 0);
      string modo = (nz > 0 ? "Z" : "P");
      string testa = modo + " " + IntegerToString(giorno) + " " + IntegerToString(g_len) + " "
                     + IntegerToString(nz > 0 ? nz : g_len) + "\n";
      bool w = ScriviTesto(h, testa);
      if(nz > 0)
         w = w && ScriviByte(h, z, nz);
      else
         w = w && ScriviByte(h, g_buf, g_len);
      if(!w)
        {
         ok = false;
         Print(nm, " ", giorno, ": errore di scrittura ", GetLastError());
         break;
        }
      giorni++;
      tot += scritti;
      nbyte += StringLen(testa) + (nz > 0 ? nz : g_len);
     }
   FileClose(h);
   Comment("");
   string fine = StringFormat("EsportaSecondi FINITO: %s, %d giorni con prezzi, %.1f milioni di secondi, %.1f MB "
                              "(%d giorni senza tick). File %s in File > Apri cartella dati > MQL5 > Files > %s.",
                              nm, giorni, tot / 1000000.0, nbyte / 1048576.0, vuoti, file, InpCartella);
   if(!ok)
      fine = "EsportaSecondi: ERRORE di scrittura (disco pieno?). " + fine;
   if(IsStopped())
      fine = "EsportaSecondi interrotto: " + fine;
   Print(fine);
   Alert(fine);
  }
//+------------------------------------------------------------------+
