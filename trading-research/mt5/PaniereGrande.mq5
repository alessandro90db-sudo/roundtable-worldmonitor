//+------------------------------------------------------------------+
//|                                              PaniereGrande.mq5   |
//|          Le 35 idee del paniere grande sullo stesso conto        |
//+------------------------------------------------------------------+
//| COSA FA                                                          |
//| - Segue le 35 idee che reggono negli studi, con le loro regole   |
//|   (research/portafoglio.py, punto F; results/paniere_grande.md): |
//|   1-9   piu' giorni sulle valute (research/giorni.py);           |
//|   10-11 USDJPY dentro la giornata (research/fabbrica.py);        |
//|   12-27 dentro la giornata su USDJPY, GBPJPY, oro e Nikkei       |
//|         (research/ore.py);                                       |
//|   28-35 piu' giorni su petrolio, oro e indici europei            |
//|         (research/giorni_b.py).                                  |
//| - Rischio di ogni operazione: InpRischio% del saldo per il peso  |
//|   dell'idea (le idee simili si dividono il rischio). Il lotto    |
//|   viene dallo stop, arrotondato per difetto (almeno il minimo).  |
//| - Stop e target sul server. Le uscite a tempo (fine giornata,    |
//|   dopo 4 ore, dopo N giorni) le fa l'EA.                         |
//| - Un solo grafico: l'EA controlla tutti i mercati ogni secondo.  |
//| - Ore del server come negli studi: mezzanotte del server = 17:00 |
//|   di New York (GMT+2 d'inverno, GMT+3 d'estate).                 |
//|                                                                  |
//| CONTI PROP (InpPropSaldo > 0)                                    |
//| - Perdita del giorno: se il conto (con le perdite aperte) scende |
//|   di InpPropPerditaGiorno% del saldo iniziale sotto il saldo di  |
//|   inizio giorno, chiude tutto e non apre piu' fino al giorno     |
//|   dopo (il giorno riparte all'ora InpPropOraGiorno del server).  |
//| - Perdita massima: sotto il saldo iniziale meno InpPropPerdita-  |
//|   Max%, chiude tutto e si ferma.                                 |
//| - Obiettivo (fasi di valutazione): sopra il saldo iniziale piu'  |
//|   InpPropObiettivo%, chiude tutto e si ferma.                    |
//| - Giorno migliore (prove a una fase): con InpPropCostanza > 0,   |
//|   all'obiettivo si ferma solo se nessun giorno della prop ha     |
//|   guadagnato piu' di InpPropCostanza% del guadagno totale (oggi  |
//|   con i risultati aperti). Se no continua a operare.             |
//| - I limiti dell'EA vanno messi appena SOTTO quelli della prop    |
//|   (es. 4% e 9,5% se la prop chiude il conto al 5% e al 10%);     |
//|   obiettivo e giorno migliore con un piccolo margine (es. 10,2%  |
//|   e 48%): quando chiude tutto l'EA paga le commissioni d'uscita. |
//|                                                                  |
//| PREZZI                                                           |
//| - Gli studi usano il bid. Chi compra entra all'ask: l'ordine     |
//|   buy stop sta uno spread sopra il livello, cosi' parte quando   |
//|   il bid tocca il livello. Il server controlla stop e target     |
//|   delle vendite sull'ask: stanno uno spread sopra i livelli.     |
//|                                                                  |
//| COSA NON FA                                                      |
//| - Nessuna martingala, griglia o media di carico.                 |
//| - Non garantisce profitti: il vantaggio e' piccolo e i cali      |
//|   sono grandi. Prima in demo, poi con pochi soldi (conto cent).  |
//+------------------------------------------------------------------+
#property copyright "trading-research"
#property version   "1.00"
#property description "Le 35 idee del paniere grande (research/portafoglio.py, punto F) sullo stesso conto."
#property description "Rischio dal saldo per il peso dell'idea, stop e target sul server, uscite a tempo dall'EA."

#include <Trade/Trade.mqh>

//====================================================================
// PARAMETRI
//====================================================================
input group "RISCHIO"
input double InpRischio = 0.5;            // Rischio a operazione (% del saldo, per il peso dell'idea)
input bool   InpFreno = false;            // Freno: meta' rischio quando il saldo e' oltre il 25% sotto il massimo
input double InpRischioMaxLotto = 2.0;    // Se il lotto minimo rischia piu' di questo % del saldo, si salta

input group "MERCATI: nome sul tuo broker (vuoto = non usare)"
input string InpSuffisso = "";            // Suffisso aggiunto a tutti i nomi (es. "c" sul conto cent)
input string InpEURGBP = "EURGBP";        // EURGBP
input string InpUSDJPY = "USDJPY";        // USDJPY
input string InpUSDCAD = "USDCAD";        // USDCAD
input string InpUSDSEK = "USDSEK";        // USDSEK
input string InpUSDZAR = "USDZAR";        // USDZAR
input string InpGBPUSD = "GBPUSD";        // GBPUSD
input string InpUSDCHF = "USDCHF";        // USDCHF
input string InpGBPJPY = "GBPJPY";        // GBPJPY
input string InpNikkei = "JPN225";        // Nikkei 225
input string InpOro = "XAUUSD";           // Oro
input string InpBrent = "UKOIL";          // Petrolio Brent
input string InpWTI = "USOIL";            // Petrolio WTI
input string InpIbex = "SPA35";           // IBEX 35
input string InpStoxx = "EU50";           // Euro Stoxx 50

input group "IDEE"
input bool   InpPiuGiorni = true;         // Idee di piu' giorni (1-9 e 28-35)
input bool   InpDentroGiornata = true;    // Idee dentro la giornata (10-27)
input string InpEscludi = "";             // Numeri delle idee da non usare, separati da virgola (es. "13,20")

input group "ESECUZIONE"
input long   InpMagic = 880000;           // Numero magico di base (idea n = base + n)
input int    InpScivolamento = 30;        // Scivolamento massimo (punti)
input bool   InpControllaOra = true;      // Non parte se l'ora del server non e' GMT+2 o GMT+3

input group "CONTO PROP (saldo iniziale 0 = difesa spenta)"
input double InpPropSaldo = 0.0;          // Saldo iniziale del conto prop (es. 100000; 0 = nessuna difesa)
input double InpPropPerditaGiorno = 4.0;  // Chiude tutto se perde questo % del saldo iniziale da inizio giorno
input double InpPropPerditaMax = 9.5;     // Chiude tutto e si ferma questo % sotto il saldo iniziale
input double InpPropObiettivo = 0.0;      // Chiude tutto e si ferma a questo % di guadagno (0 = mai)
input double InpPropCostanza = 0.0;       // All'obiettivo: giorno migliore al massimo questo % del guadagno (0 = no)
input int    InpPropOraGiorno = 1;        // Ora del server in cui la prop fa ripartire il giorno (0-23)

//====================================================================
// LE IDEE
//====================================================================
#define N_IDEE 35
#define N_MERCATI 14

#define M_EURGBP 0
#define M_USDJPY 1
#define M_USDCAD 2
#define M_USDSEK 3
#define M_USDZAR 4
#define M_GBPUSD 5
#define M_USDCHF 6
#define M_GBPJPY 7
#define M_NIKKEI 8
#define M_ORO 9
#define M_BRENT 10
#define M_WTI 11
#define M_IBEX 12
#define M_STOXX 13

#define T_GIORNI 0                // piu' giorni: ingresso e uscita alla prima barra dalle 02:00
#define T_ORARIO 1                // a un'ora fissa, a mercato
#define T_FASCIA 2                // ordini stop al massimo e al minimo di una fascia oraria
#define T_IERI 3                  // ordini stop al massimo e al minimo di ieri

#define R_ROTTURA 1               // chiusura al massimo (o al minimo) di N giorni
#define R_RSI2 2                  // RSI a 2 giorni: sotto 10 buy, sopra 90 sell
#define R_SERIE3 3                // 3 chiusure di fila in discesa: buy; in salita: sell
#define R_RSI2_MEDIA 4            // RSI2 sotto 10 e chiusura sopra la media di 200 giorni: buy
#define R_FORTE 5                 // giorno forte (chiusura - apertura oltre 1 escursione media)
#define R_SETTIMANA 6             // giorno della settimana

#define RIF_SEMPRE 0              // sempre buy
#define RIF_APERTURA 1            // a favore del movimento dall'apertura di oggi
#define RIF_IERI 2                // a favore del movimento dalla chiusura di ieri
#define RIF_240 3                 // a favore del movimento delle ultime 4 ore

#define S_V 0                     // stop in escursioni medie giornaliere (20 giorni prima)
#define S_F 1                     // stop in ampiezze della fascia

#define TOLLERANZA 15             // minuti: la barra dell'ora voluta deve arrivare entro 15 minuti

struct Idea
{
   int    mercato;
   int    tipo;
   int    regola;                 // piu' giorni
   int    N;
   int    verso;                  // +1 a favore, -1 contro
   int    lato;                   // +1 solo buy, -1 solo sell, 0 entrambi
   int    giorno;                 // giorno della settimana (1 = lunedi')
   int    tenuta;                 // giorni di borsa
   int    ora;                    // orario: minuti del server
   int    rif;
   int    inizio;                 // fascia: [inizio, fine) in minuti; ordini fino a fineOrdini
   int    fine;
   int    fineOrdini;
   int    fineGiorno;             // uscita d'ufficio (minuti)
   int    durata;                 // minuti dopo l'ora dell'ingresso (0 = no)
   int    stopTipo;
   double stop;
   double target;                 // volte lo stop (0 = nessuno)
   double peso;
   string nome;
};

Idea g_idee[N_IDEE];

void Base(int i, int mercato, int tipo, double stop, double target, double peso, string nome)
{
   g_idee[i].mercato = mercato;
   g_idee[i].tipo = tipo;
   g_idee[i].regola = 0;
   g_idee[i].N = 0;
   g_idee[i].verso = 1;
   g_idee[i].lato = 0;
   g_idee[i].giorno = -1;
   g_idee[i].tenuta = 0;
   g_idee[i].ora = 0;
   g_idee[i].rif = RIF_SEMPRE;
   g_idee[i].inizio = 0;
   g_idee[i].fine = 0;
   g_idee[i].fineOrdini = 0;
   g_idee[i].fineGiorno = 0;
   g_idee[i].durata = 0;
   g_idee[i].stopTipo = S_V;
   g_idee[i].stop = stop;
   g_idee[i].target = target;
   g_idee[i].peso = peso;
   g_idee[i].nome = nome;
}

void PiuGiorni(int i, int mercato, int regola, int N, int verso, int lato, int giorno, int tenuta, double stop,
               double target, double peso, string nome)
{
   Base(i, mercato, T_GIORNI, stop, target, peso, nome);
   g_idee[i].regola = regola;
   g_idee[i].N = N;
   g_idee[i].verso = verso;
   g_idee[i].lato = lato;
   g_idee[i].giorno = giorno;
   g_idee[i].tenuta = tenuta;
}

void Orario(int i, int mercato, int ora, int rif, double stop, double target, int durata, int fineGiorno,
            double peso, string nome)
{
   Base(i, mercato, T_ORARIO, stop, target, peso, nome);
   g_idee[i].ora = ora;
   g_idee[i].rif = rif;
   g_idee[i].durata = durata;
   g_idee[i].fineGiorno = fineGiorno;
}

void Fascia(int i, int mercato, int tipo, int inizio, int fine, int fineOrdini, int lato, int stopTipo,
            double stop, double target, int durata, int fineGiorno, double peso, string nome)
{
   Base(i, mercato, tipo, stop, target, peso, nome);
   g_idee[i].inizio = inizio;
   g_idee[i].fine = fine;
   g_idee[i].fineOrdini = fineOrdini;
   g_idee[i].lato = lato;
   g_idee[i].stopTipo = stopTipo;
   g_idee[i].durata = durata;
   g_idee[i].fineGiorno = fineGiorno;
}

// Le regole sono quelle scelte e verificate negli studi: non vanno cambiate senza rifare la prova.
void Definisci()
{
   double t3 = 1.0 / 3.0;
   // piu' giorni sulle valute (research/giorni.py): stop in escursioni, target in volte lo stop, tenuta in giorni
   PiuGiorni(0, M_EURGBP, R_ROTTURA, 10, -1, -1, 0, 5, 2.0, 1, 1.0, "EURGBP: chiusura al massimo di 10 giorni, sell");
   PiuGiorni(1, M_USDJPY, R_ROTTURA, 20, -1, 1, 0, 5, 2.0, 2, 0.5, "USDJPY: chiusura al minimo di 20 giorni, buy");
   PiuGiorni(2, M_USDJPY, R_RSI2, 0, 1, 1, 0, 10, 1.0, 1, 1.0, "USDJPY: RSI a 2 giorni sotto 10, buy");
   PiuGiorni(3, M_USDCAD, R_SERIE3, 0, 1, 1, 0, 1, 2.0, 1, 1.0, "USDCAD: dopo 3 chiusure in discesa, buy");
   PiuGiorni(4, M_USDSEK, R_RSI2, 0, 1, 1, 0, 10, 2.0, 2, 1.0, "USDSEK: RSI a 2 giorni sotto 10, buy");
   PiuGiorni(5, M_USDJPY, R_ROTTURA, 10, -1, 1, 0, 5, 2.0, 0, 0.5, "USDJPY: chiusura al minimo di 10 giorni, buy");
   PiuGiorni(6, M_USDZAR, R_RSI2_MEDIA, 0, 1, 1, 0, 3, 0.5, 1, 1.0, "USDZAR: RSI2 sotto 10 sopra la media di 200 giorni, buy");
   PiuGiorni(7, M_GBPUSD, R_RSI2_MEDIA, 0, 1, 1, 0, 1, 1.0, 2, 1.0, "GBPUSD: RSI2 sotto 10 sopra la media di 200 giorni, buy");
   PiuGiorni(8, M_USDCHF, R_FORTE, 0, 1, 0, 0, 3, 0.5, 2, 1.0, "USDCHF: dopo un giorno forte, a favore");
   // USDJPY dentro la giornata, barre da 1 minuto (research/fabbrica.py): uscita alle 23:30
   Fascia(9, M_USDJPY, T_FASCIA, 60, 600, 840, 1, S_F, 0.5, 5, 0, 1410, 0.5, "USDJPY: rottura della notte asiatica 01-10, buy");
   Fascia(10, M_USDJPY, T_FASCIA, 60, 540, 780, 1, S_V, 0.5, 2, 0, 1410, 0.5, "USDJPY: rottura della notte asiatica 01-09, buy");
   // dentro la giornata, barre da 1 ora (research/ore.py): uscita alle 23:00
   Fascia(11, M_USDJPY, T_FASCIA, 600, 720, 960, 1, S_F, 1.0, 0, 240, 1380, 1.0, "USDJPY: rottura di Europa 10-12, buy");
   Fascia(12, M_NIKKEI, T_IERI, 180, 0, 1320, 1, S_V, 0.5, 5, 0, 1380, 0.25, "Nikkei: rottura del giorno prima, buy");
   Orario(13, M_USDJPY, 540, RIF_APERTURA, 0.35, 5, 0, 1380, t3, "USDJPY: alle 09:00 a favore dall'apertura");
   Orario(14, M_ORO, 480, RIF_240, 0.5, 3, 0, 1380, 1.0, "Oro: alle 08:00 a favore delle ultime 4 ore");
   Fascia(15, M_USDJPY, T_FASCIA, 120, 300, 600, 1, S_F, 1.0, 2, 240, 1380, 0.5, "USDJPY: rottura di Tokyo 02-05, buy");
   Orario(16, M_NIKKEI, 240, RIF_SEMPRE, 0.2, 0, 0, 1380, 0.25, "Nikkei: alle 04:00 buy");
   Fascia(17, M_USDJPY, T_FASCIA, 120, 300, 600, 0, S_F, 1.0, 2, 240, 1380, 0.5, "USDJPY: rottura di Tokyo 02-05, buy e sell");
   Orario(18, M_NIKKEI, 420, RIF_SEMPRE, 0.5, 5, 0, 1380, 0.25, "Nikkei: alle 07:00 buy");
   Orario(19, M_USDJPY, 660, RIF_APERTURA, 0.35, 0, 0, 1380, t3, "USDJPY: alle 11:00 a favore dall'apertura");
   Fascia(20, M_ORO, T_IERI, 180, 0, 1320, 0, S_F, 0.5, 5, 0, 1380, 0.5, "Oro: rottura del giorno prima, buy e sell");
   Fascia(21, M_ORO, T_FASCIA, 120, 300, 600, 1, S_V, 1.0, 1, 0, 1380, 1.0, "Oro: rottura di Tokyo 02-05, buy");
   Orario(22, M_USDJPY, 780, RIF_APERTURA, 0.5, 0, 240, 1380, 1.0, "USDJPY: alle 13:00 a favore dall'apertura");
   Fascia(23, M_GBPJPY, T_FASCIA, 60, 540, 780, 1, S_V, 0.35, 5, 0, 1380, 1.0, "GBPJPY: rottura della notte asiatica 01-09, buy");
   Orario(24, M_NIKKEI, 300, RIF_SEMPRE, 0.35, 0, 0, 1380, 0.25, "Nikkei: alle 05:00 buy");
   Orario(25, M_USDJPY, 540, RIF_IERI, 0.35, 5, 0, 1380, t3, "USDJPY: alle 09:00 a favore dalla chiusura di ieri");
   Orario(26, M_ORO, 660, RIF_IERI, 0.2, 0, 0, 1380, 0.5, "Oro: alle 11:00 a favore dalla chiusura di ieri");
   // piu' giorni su petrolio, oro e indici (research/giorni_b.py)
   PiuGiorni(27, M_BRENT, R_ROTTURA, 55, 1, 1, 0, 5, 2.0, 1, 1.0, "Brent: chiusura al massimo di 55 giorni, buy");
   PiuGiorni(28, M_WTI, R_ROTTURA, 55, 1, 1, 0, 10, 1.0, 1, 1.0, "WTI: chiusura al massimo di 55 giorni, buy");
   PiuGiorni(29, M_IBEX, R_ROTTURA, 20, -1, 1, 0, 10, 2.0, 2, 0.5, "IBEX 35: chiusura al minimo di 20 giorni, buy");
   PiuGiorni(30, M_BRENT, R_SETTIMANA, 0, 1, 1, 3, 3, 0.5, 0, 1.0, "Brent: buy il mercoledi'");
   PiuGiorni(31, M_WTI, R_SETTIMANA, 0, 1, 1, 3, 10, 0.5, 0, 1.0, "WTI: buy il mercoledi'");
   PiuGiorni(32, M_BRENT, R_ROTTURA, 20, 1, 1, 0, 5, 0.5, 2, 1.0, "Brent: chiusura al massimo di 20 giorni, buy");
   PiuGiorni(33, M_ORO, R_SETTIMANA, 0, 1, 1, 5, 1, 1.0, 0, 1.0, "Oro: buy il venerdi'");
   PiuGiorni(34, M_STOXX, R_ROTTURA, 20, -1, 1, 0, 10, 2.0, 2, 0.5, "Euro Stoxx 50: chiusura al minimo di 20 giorni, buy");
}

//====================================================================
// STATO
//====================================================================
CTrade g_trade;
string g_simbolo[N_MERCATI];
bool   g_attiva[N_IDEE];
// piano del giorno di ogni idea
long   g_pGiorno[N_IDEE];         // giorno del server del piano (-1 = nessuno)
int    g_pFatto[N_IDEE];          // 1 = oggi l'idea ha gia' deciso (ingresso, ordini o niente)
int    g_pVirtuale[N_IDEE];       // 1 = ordini tenuti dall'EA (il server non li ha accettati)
int    g_pOrdini[N_IDEE];         // ordini stop dell'idea ancora sul server (per il primo che cancella l'altro)
double g_pSu[N_IDEE];             // livelli (bid) e distanze dello stop e del target
double g_pGiu[N_IDEE];
double g_pSl[N_IDEE];
double g_pTp[N_IDEE];
double g_pSpread[N_IDEE];         // spread quando l'idea ha messo gli ordini
ulong  g_aggiustata[N_IDEE];      // posizione di cui stop e target sono gia' stati rifatti dal prezzo vero
datetime g_attesa[N_IDEE];        // dopo una chiusura non riuscita si riprova dopo qualche secondo
int    g_falliti[N_IDEE];         // chiusure non riuscite di fila (l'attesa raddoppia: poche richieste al server)
bool   g_frenato = false;
double g_picco = 0.0;
datetime g_ultimoCommento = 0;
// conto prop
long   g_propGiorno = -1;         // giorno della prop in corso
double g_propInizio = 0.0;        // saldo all'inizio del giorno della prop
long   g_propBlocco = -1;         // giorno fermato dalla perdita del giorno
string g_propFine = "";           // perche' l'EA si e' fermato (perdita massima, obiettivo); vuoto = attivo
// regola del giorno migliore (dalla storia del conto, ricalcolata al piu' una volta al minuto e a ogni giorno nuovo)
double g_propMeglio = 0.0;        // il giorno migliore prima di oggi (risultati chiusi)
double g_propBaseOggi = 0.0;      // saldo all'inizio di oggi: il risultato di oggi e' il conto meno questo
long   g_propStoria = -1;         // giorno della prop dell'ultimo calcolo
datetime g_propControllo = 0;     // ora dell'ultimo calcolo
long   g_propAvviso = -1;         // giorno in cui l'EA ha gia' scritto nel log che aspetta la regola

//====================================================================
// UTILITA'
//====================================================================
long Giorno(datetime t) { return (long)t / 86400; }
int Minuto(datetime t) { return (int)(((long)t % 86400) / 60); }
datetime InizioGiorno(datetime t) { return (datetime)(Giorno(t) * 86400); }
datetime OraPiena(datetime t) { return (datetime)(((long)t / 3600) * 3600); }

int GiornoSettimana(datetime t)
{
   MqlDateTime s;
   TimeToStruct(t, s);
   return s.day_of_week;
}

long Magia(int i) { return InpMagic + i + 1; }

// Le variabili globali del terminale portano il numero del conto: un conto nuovo (es. la seconda fase della prop)
// non eredita il piano o i blocchi di un altro conto.
string Conto() { return IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)); }

string GV(int i, string chiave) { return "PG" + IntegerToString(Magia(i)) + "_" + Conto() + "_" + chiave; }

string GVBase(string chiave) { return "PG" + IntegerToString(InpMagic) + "_" + Conto() + "_" + chiave; }

double GVLeggi(string nome, double altrimenti)
{
   if (!GlobalVariableCheck(nome))
      return altrimenti;
   return GlobalVariableGet(nome);
}

string NomeInput(int m)
{
   switch (m)
   {
      case M_EURGBP: return InpEURGBP;
      case M_USDJPY: return InpUSDJPY;
      case M_USDCAD: return InpUSDCAD;
      case M_USDSEK: return InpUSDSEK;
      case M_USDZAR: return InpUSDZAR;
      case M_GBPUSD: return InpGBPUSD;
      case M_USDCHF: return InpUSDCHF;
      case M_GBPJPY: return InpGBPJPY;
      case M_NIKKEI: return InpNikkei;
      case M_ORO: return InpOro;
      case M_BRENT: return InpBrent;
      case M_WTI: return InpWTI;
      case M_IBEX: return InpIbex;
      case M_STOXX: return InpStoxx;
   }
   return "";
}

bool Escluso(int numero)
{
   string parti[];
   int k = StringSplit(InpEscludi, ',', parti);
   for (int j = 0; j < k; j++)
   {
      string s = parti[j];
      StringTrimLeft(s);
      StringTrimRight(s);
      if (StringLen(s) > 0 && StringToInteger(s) == numero)
         return true;
   }
   return false;
}

double Allinea(string sym, double prezzo)
{
   double ts = SymbolInfoDouble(sym, SYMBOL_TRADE_TICK_SIZE);
   int cifre = (int)SymbolInfoInteger(sym, SYMBOL_DIGITS);
   if (ts > 0)
      prezzo = MathRound(prezzo / ts) * ts;
   return NormalizeDouble(prezzo, cifre);
}

int CifreLotto(double passo)
{
   int c = 0;
   while (c < 8 && MathAbs(passo - MathRound(passo)) > 1e-9)
   {
      passo *= 10.0;
      c++;
   }
   return c;
}

//====================================================================
// DATI GIORNALIERI E ORARI
//====================================================================
// Le barre giornaliere complete prima di oggi, dalla piu' vecchia (l'ultima e' ieri).
int GiorniPrima(string sym, datetime oggi, int n, MqlRates &r[])
{
   ArraySetAsSeries(r, false);
   return CopyRates(sym, PERIOD_D1, (datetime)(oggi - 1), n, r);
}

// Media di massimo - minimo delle barre [fine - quanti, fine): l'escursione media giornaliera.
double MediaEscursione(MqlRates &r[], int fine, int quanti)
{
   if (fine - quanti < 0)
      return 0.0;
   double s = 0.0;
   for (int j = fine - quanti; j < fine; j++)
      s += r[j].high - r[j].low;
   return s / quanti;
}

// RSI di Wilder a 2 giorni sulle chiusure (come research/giorni.py rsi); -1 se mancano i dati.
double Rsi2(MqlRates &r[], int n)
{
   if (n < 3)
      return -1.0;
   double su = 0.0;
   double giu = 0.0;
   for (int j = 1; j < n; j++)
   {
      double d = r[j].close - r[j - 1].close;
      su = 0.5 * su + 0.5 * (d > 0.0 ? d : 0.0);
      giu = 0.5 * giu + 0.5 * (d < 0.0 ? -d : 0.0);
   }
   if (giu == 0.0)
      return 100.0;
   return 100.0 - 100.0 / (1.0 + su / giu);
}

// Escursione media dei 20 giorni prima di oggi (0 se mancano).
double EscursioneOggi(string sym, datetime oggi)
{
   MqlRates r[];
   int n = GiorniPrima(sym, oggi, 20, r);
   if (n < 20)
      return 0.0;
   return MediaEscursione(r, n, 20);
}

bool AperturaOggi(string sym, datetime oggi, double &prezzo)
{
   MqlRates r[];
   ArraySetAsSeries(r, false);
   if (CopyRates(sym, PERIOD_D1, oggi, 1, r) != 1 || r[0].time != oggi)
      return false;
   prezzo = r[0].open;
   return true;
}

bool ChiusuraIeri(string sym, datetime oggi, double &prezzo)
{
   MqlRates r[];
   if (GiorniPrima(sym, oggi, 1, r) != 1)
      return false;
   prezzo = r[0].close;
   return true;
}

// Apertura della barra da 1 ora che inizia entro TOLLERANZA minuti dall'ora voluta.
bool AperturaOra(string sym, datetime quando, double &prezzo)
{
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int n = CopyRates(sym, PERIOD_H1, quando, (datetime)(quando + TOLLERANZA * 60 - 1), r);
   if (n < 1)
      return false;
   prezzo = r[0].open;
   return true;
}

// Fine delle sedute di oggi secondo gli orari del broker (secondi dalla mezzanotte; 0 = non si sa).
int FineSeduta(string sym, datetime t)
{
   int fine = 0;
   ENUM_DAY_OF_WEEK g = (ENUM_DAY_OF_WEEK)GiornoSettimana(t);
   for (uint k = 0; k < 10; k++)
   {
      datetime da = 0;
      datetime a = 0;
      if (!SymbolInfoSessionTrade(sym, g, k, da, a))
         break;
      if ((int)a > fine)
         fine = (int)a;
   }
   return fine;
}

//====================================================================
// SEGNALI DI PIU' GIORNI (research/giorni.py segnali e direzione)
//====================================================================
int SegnaleGiorni(int i, MqlRates &r[], int n, int giornoSettimana)
{
   int regola = g_idee[i].regola;
   if (regola == R_SETTIMANA)
      return giornoSettimana == g_idee[i].giorno ? g_idee[i].lato : 0;
   if (n < 2)
      return 0;
   double c = r[n - 1].close;
   int x = 0;
   if (regola == R_ROTTURA)
   {
      int N = g_idee[i].N;
      if (n < N)
         return 0;
      double mx = c;
      double mn = c;
      for (int j = n - N; j < n; j++)
      {
         mx = MathMax(mx, r[j].close);
         mn = MathMin(mn, r[j].close);
      }
      int alto = c >= mx ? 1 : 0;
      int basso = c <= mn ? 1 : 0;
      x = (alto - basso) * g_idee[i].verso;
   }
   else if (regola == R_RSI2)
   {
      double v = Rsi2(r, n);
      if (v < 0.0)
         return 0;
      x = v < 10.0 ? 1 : (v > 90.0 ? -1 : 0);
   }
   else if (regola == R_RSI2_MEDIA)
   {
      double v = Rsi2(r, n);
      if (v < 0.0 || n < 200)
         return 0;
      double s = 0.0;
      for (int j = n - 200; j < n; j++)
         s += r[j].close;
      x = (v < 10.0 && c > s / 200.0) ? 1 : 0;
   }
   else if (regola == R_SERIE3)
   {
      if (n < 4)
         return 0;
      double c1 = r[n - 2].close;
      double c2 = r[n - 3].close;
      double c3 = r[n - 4].close;
      if (c < c1 && c1 < c2 && c2 < c3)
         x = 1;
      else if (c > c1 && c1 > c2 && c2 > c3)
         x = -1;
   }
   else if (regola == R_FORTE)
   {
      double V = MediaEscursione(r, n - 1, 20);       // escursione media dei 20 giorni prima di ieri
      if (!(V > 0.0))
         return 0;
      double corpo = (c - r[n - 1].open) / V;
      x = corpo > 1.0 ? 1 : (corpo < -1.0 ? -1 : 0);
      x *= g_idee[i].verso;
   }
   int lato = g_idee[i].lato;
   if (lato != 0 && x != lato)
      x = 0;
   return x;
}

//====================================================================
// RISCHIO E LOTTI
//====================================================================
void AggiornaFreno()
{
   if (!InpFreno)
      return;
   double b = AccountInfoDouble(ACCOUNT_BALANCE);
   if (b >= g_picco)
   {
      g_picco = b;
      g_frenato = false;
   }
   else if (b < g_picco * 0.75)
      g_frenato = true;
   GlobalVariableSet(GVBase("picco"), g_picco);
   GlobalVariableSet(GVBase("frenato"), g_frenato ? 1.0 : 0.0);
}

// Euro (valuta del conto) persi allo stop con 1 lotto.
double PerditaLotto(string sym, int dir, double prezzo, double sl)
{
   double p = 0.0;
   ENUM_ORDER_TYPE tipo = dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   double uscita = dir > 0 ? prezzo - sl : prezzo + sl;
   if (OrderCalcProfit(tipo, sym, 1.0, prezzo, uscita, p) && p < 0.0)
      return -p;
   double tv = SymbolInfoDouble(sym, SYMBOL_TRADE_TICK_VALUE_LOSS);
   if (tv <= 0.0)
      tv = SymbolInfoDouble(sym, SYMBOL_TRADE_TICK_VALUE);
   double ts = SymbolInfoDouble(sym, SYMBOL_TRADE_TICK_SIZE);
   if (tv <= 0.0 || ts <= 0.0)
      return 0.0;
   return sl / ts * tv;
}

// Lotto per rischiare InpRischio% del saldo per il peso dell'idea (0 = non entrare).
double Lotti(int i, string sym, int dir, double prezzo, double sl)
{
   double saldo = AccountInfoDouble(ACCOUNT_BALANCE);
   double f = InpRischio / 100.0 * g_idee[i].peso * (g_frenato ? 0.5 : 1.0);
   double rischio = f * saldo;
   double perdita = PerditaLotto(sym, dir, prezzo, sl);
   if (!(perdita > 0.0) || !(rischio > 0.0))
      return 0.0;
   double vmin = SymbolInfoDouble(sym, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(sym, SYMBOL_VOLUME_MAX);
   double passo = SymbolInfoDouble(sym, SYMBOL_VOLUME_STEP);
   if (passo <= 0.0)
      passo = vmin;
   if (passo <= 0.0)
      return 0.0;
   double lotto = MathFloor(rischio / perdita / passo + 1e-9) * passo;
   if (lotto < vmin)
   {
      if (vmin * perdita > InpRischioMaxLotto / 100.0 * saldo)
      {
         PrintFormat("PaniereGrande: idea %d saltata, il lotto minimo rischia %.2f (piu' del %.1f%% del saldo)",
                     i + 1, vmin * perdita, InpRischioMaxLotto);
         return 0.0;
      }
      lotto = vmin;
   }
   if (vmax > 0.0 && lotto > vmax)
      lotto = vmax;
   double margine = 0.0;
   ENUM_ORDER_TYPE tipo = dir > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   if (OrderCalcMargin(tipo, sym, lotto, prezzo, margine) && margine > 0.0)
   {
      double libero = AccountInfoDouble(ACCOUNT_MARGIN_FREE);
      if (margine > libero)
      {
         lotto = MathFloor(lotto * libero / margine / passo) * passo;
         if (lotto < vmin)
         {
            PrintFormat("PaniereGrande: idea %d saltata, margine insufficiente", i + 1);
            return 0.0;
         }
      }
   }
   return NormalizeDouble(lotto, CifreLotto(passo));
}

//====================================================================
// ORDINI
//====================================================================
string Commento(int i) { return "PG" + IntegerToString(i + 1); }

bool Riuscito()
{
   uint rc = g_trade.ResultRetcode();
   return rc == TRADE_RETCODE_DONE || rc == TRADE_RETCODE_PLACED || rc == TRADE_RETCODE_DONE_PARTIAL;
}

void Prepara(int i, string sym)
{
   g_trade.SetExpertMagicNumber((ulong)Magia(i));
   g_trade.SetTypeFillingBySymbol(sym);
}

// A mercato. I livelli sono sul bid, come negli studi: stop e target delle vendite uno spread sopra.
void Entra(int i, string sym, int dir, double sl, double tp, MqlTick &tk)
{
   double E = tk.bid;
   double spread = tk.ask - tk.bid;
   double SL = dir > 0 ? E - sl : E + sl + spread;
   double TP = 0.0;
   if (tp > 0.0)
      TP = dir > 0 ? E + tp : E - tp + spread;
   double lotto = Lotti(i, sym, dir, dir > 0 ? tk.ask : tk.bid, sl);
   if (lotto <= 0.0)
      return;
   Prepara(i, sym);
   bool ok;
   if (dir > 0)
      ok = g_trade.Buy(lotto, sym, 0.0, Allinea(sym, SL), tp > 0.0 ? Allinea(sym, TP) : 0.0, Commento(i));
   else
      ok = g_trade.Sell(lotto, sym, 0.0, Allinea(sym, SL), tp > 0.0 ? Allinea(sym, TP) : 0.0, Commento(i));
   if (ok && Riuscito())
      PrintFormat("PaniereGrande: idea %d %s %s %.2f lotti (%s)", i + 1, dir > 0 ? "buy" : "sell", sym, lotto,
                  g_idee[i].nome);
   else
      PrintFormat("PaniereGrande: idea %d, ordine non eseguito: %s", i + 1, g_trade.ResultRetcodeDescription());
}

// Ordine stop sul server: buy uno spread sopra il livello (parte quando il bid lo tocca), sell al livello.
// 1 = messo, 0 = lotto nullo (si salta), -1 = non accettato.
int Pendente(int i, string sym, int dir, double livello, double sl, double tp, double spread, datetime scadenza)
{
   double lotto = Lotti(i, sym, dir, dir > 0 ? livello + spread : livello, sl);
   if (lotto <= 0.0)
      return 0;
   double prezzo = dir > 0 ? livello + spread : livello;
   double SL = dir > 0 ? livello - sl : livello + sl + spread;
   double TP = 0.0;
   if (tp > 0.0)
      TP = dir > 0 ? livello + tp : livello - tp + spread;
   ENUM_ORDER_TYPE_TIME tempo = ORDER_TIME_GTC;
   datetime scad = 0;
   if ((SymbolInfoInteger(sym, SYMBOL_EXPIRATION_MODE) & SYMBOL_EXPIRATION_SPECIFIED) != 0)
   {
      tempo = ORDER_TIME_SPECIFIED;
      scad = scadenza;
   }
   Prepara(i, sym);
   bool ok;
   if (dir > 0)
      ok = g_trade.BuyStop(lotto, Allinea(sym, prezzo), sym, Allinea(sym, SL), tp > 0.0 ? Allinea(sym, TP) : 0.0,
                           tempo, scad, Commento(i));
   else
      ok = g_trade.SellStop(lotto, Allinea(sym, prezzo), sym, Allinea(sym, SL), tp > 0.0 ? Allinea(sym, TP) : 0.0,
                            tempo, scad, Commento(i));
   if (ok && Riuscito())
      return 1;
   PrintFormat("PaniereGrande: idea %d, ordine stop non accettato (%s): lo tiene l'EA", i + 1,
               g_trade.ResultRetcodeDescription());
   return -1;
}

void Chiudi(ulong ticket, int i, string perche)
{
   if (TimeCurrent() < g_attesa[i])
      return;
   Prepara(i, PositionGetString(POSITION_SYMBOL));
   if (g_trade.PositionClose(ticket, (ulong)InpScivolamento) && Riuscito())
   {
      g_falliti[i] = 0;
      PrintFormat("PaniereGrande: idea %d chiusa (%s)", i + 1, perche);
   }
   else
   {
      // 5, 10, 20, ... secondi, al massimo 15 minuti: con il mercato chiuso non si tempesta il server di richieste
      int volte = g_falliti[i] < 8 ? g_falliti[i] : 8;
      int attesa = 5 * (1 << volte);
      if (attesa > 900)
         attesa = 900;
      g_falliti[i]++;
      g_attesa[i] = TimeCurrent() + attesa;
      PrintFormat("PaniereGrande: idea %d, chiusura non riuscita (%s): riprovo tra %d secondi", i + 1,
                  g_trade.ResultRetcodeDescription(), attesa);
   }
}

void CancellaOrdini(int i)
{
   for (int k = OrdersTotal() - 1; k >= 0; k--)
   {
      ulong o = OrderGetTicket(k);
      if (o == 0 || OrderGetInteger(ORDER_MAGIC) != Magia(i))
         continue;
      g_trade.OrderDelete(o);
   }
}

//====================================================================
// DIFESA PER I CONTI PROP
//====================================================================
// Il mercato e' aperto adesso secondo gli orari del broker (senza orari: si prova lo stesso).
bool MercatoAperto(string sym)
{
   datetime ora = TimeCurrent();
   ENUM_DAY_OF_WEEK g = (ENUM_DAY_OF_WEEK)GiornoSettimana(ora);
   int sec = (int)((long)ora % 86400);
   bool orari = false;
   for (uint k = 0; k < 10; k++)
   {
      datetime da = 0;
      datetime a = 0;
      if (!SymbolInfoSessionTrade(sym, g, k, da, a))
         break;
      orari = true;
      if (sec >= (int)da && sec < (int)a)
         return true;
   }
   return !orari;
}

// Chiude le posizioni dell'EA (sui mercati aperti; le altre appena aprono) e cancella i suoi ordini.
void ChiudiTutto(string perche)
{
   for (int k = PositionsTotal() - 1; k >= 0; k--)
   {
      ulong ticket = PositionGetTicket(k);
      if (ticket == 0)
         continue;
      long m = PositionGetInteger(POSITION_MAGIC);
      if (m <= InpMagic || m > InpMagic + N_IDEE)
         continue;
      if (MercatoAperto(PositionGetString(POSITION_SYMBOL)))
         Chiudi(ticket, (int)(m - InpMagic - 1), perche);
   }
   for (int i = 0; i < N_IDEE; i++)
   {
      CancellaOrdini(i);
      g_pVirtuale[i] = 0;                                  // anche gli ordini tenuti dall'EA
   }
}

long GiornoProp(datetime t) { return ((long)t - (long)InpPropOraGiorno * 3600) / 86400; }

string FineProp(int codice) { return codice == 1 ? "perdita massima" : "obiettivo raggiunto"; }

// Dalla storia del conto: il risultato chiuso (profitto, swap, commissioni) di ogni giorno della prop dopo l'ultima
// operazione sul saldo (deposito, prelievo). Tiene il giorno migliore prima di oggi e il saldo all'inizio di oggi.
bool StoriaProp(long oggi)
{
   if (!HistorySelect(0, TimeCurrent() + 86400))
      return false;
   int n = HistoryDealsTotal();
   datetime da = 0;                                        // ultima operazione sul saldo
   long primo = oggi;                                      // primo giorno con un'operazione
   for (int k = 0; k < n; k++)
   {
      ulong t = HistoryDealGetTicket(k);
      if (t == 0)
         continue;
      long tipo = HistoryDealGetInteger(t, DEAL_TYPE);
      datetime q = (datetime)HistoryDealGetInteger(t, DEAL_TIME);
      if (tipo == DEAL_TYPE_BALANCE && q > da)
         da = q;
      if ((tipo == DEAL_TYPE_BUY || tipo == DEAL_TYPE_SELL) && GiornoProp(q) < primo)
         primo = GiornoProp(q);
   }
   int giorni = (int)(oggi - primo + 1);
   double somme[];
   ArrayResize(somme, giorni);
   ArrayInitialize(somme, 0.0);
   for (int k = 0; k < n; k++)
   {
      ulong t = HistoryDealGetTicket(k);
      if (t == 0)
         continue;
      long tipo = HistoryDealGetInteger(t, DEAL_TYPE);
      datetime q = (datetime)HistoryDealGetInteger(t, DEAL_TIME);
      long g = GiornoProp(q);
      if ((tipo != DEAL_TYPE_BUY && tipo != DEAL_TYPE_SELL) || q < da || g > oggi)
         continue;
      somme[(int)(g - primo)] += HistoryDealGetDouble(t, DEAL_PROFIT) + HistoryDealGetDouble(t, DEAL_SWAP) +
                                 HistoryDealGetDouble(t, DEAL_COMMISSION) + HistoryDealGetDouble(t, DEAL_FEE);
   }
   g_propMeglio = 0.0;
   for (int k = 0; k < giorni - 1; k++)
      g_propMeglio = MathMax(g_propMeglio, somme[k]);
   g_propBaseOggi = AccountInfoDouble(ACCOUNT_BALANCE) - somme[giorni - 1];
   g_propStoria = oggi;
   g_propControllo = TimeCurrent();
   return true;
}

// Regola del giorno migliore (prove a una fase): all'obiettivo l'EA si ferma solo se nessun giorno della prop (oggi
// con i risultati aperti, che l'EA chiuderebbe) supera InpPropCostanza% del guadagno totale. Se no continua.
bool GiornoMiglioreOk(long g, double conto)
{
   if (!(InpPropCostanza > 0.0))
      return true;
   if ((g != g_propStoria || TimeCurrent() - g_propControllo >= 60) && !StoriaProp(g))
      return false;
   double guadagno = conto - InpPropSaldo;
   double meglio = MathMax(g_propMeglio, conto - g_propBaseOggi);
   if (meglio <= guadagno * InpPropCostanza / 100.0)
      return true;
   if (g_propAvviso != g)
   {
      g_propAvviso = g;
      PrintFormat("PaniereGrande: conto prop %.2f, obiettivo raggiunto ma il giorno migliore (%.2f) supera il %.0f%% "
                  "del guadagno (%.2f): continuo", conto, meglio, InpPropCostanza, guadagno);
   }
   return false;
}

// true = adesso l'EA non deve aprire niente (giorno fermato o EA fermo).
bool DifesaProp()
{
   if (!(InpPropSaldo > 0.0))
      return false;
   long g = GiornoProp(TimeCurrent());
   if (g != g_propGiorno)
   {
      g_propGiorno = g;
      g_propInizio = AccountInfoDouble(ACCOUNT_BALANCE);
      GlobalVariableSet(GVBase("propGiorno"), (double)g_propGiorno);
      GlobalVariableSet(GVBase("propInizio"), g_propInizio);
   }
   double conto = AccountInfoDouble(ACCOUNT_EQUITY);
   if (StringLen(g_propFine) == 0)
   {
      double minimo = InpPropSaldo * (1.0 - InpPropPerditaMax / 100.0);
      double obiettivo = InpPropSaldo * (1.0 + InpPropObiettivo / 100.0);
      int codice = 0;
      if (conto <= minimo)
         codice = 1;
      else if (InpPropObiettivo > 0.0 && conto >= obiettivo && GiornoMiglioreOk(g, conto))
         codice = 2;
      if (codice > 0)
      {
         g_propFine = FineProp(codice);
         GlobalVariableSet(GVBase("propFine"), (double)codice);   // resta fermo anche dopo un riavvio
         PrintFormat("PaniereGrande: conto prop %.2f, %s: chiudo tutto e mi fermo", conto, g_propFine);
      }
   }
   if (StringLen(g_propFine) > 0)
   {
      ChiudiTutto("prop: " + g_propFine);
      return true;
   }
   if (g_propBlocco != g && conto <= g_propInizio - InpPropSaldo * InpPropPerditaGiorno / 100.0)
   {
      g_propBlocco = g;
      GlobalVariableSet(GVBase("propBlocco"), (double)g_propBlocco);
      PrintFormat("PaniereGrande: conto prop %.2f, perdita del giorno oltre il %.1f%%: chiudo tutto fino a domani",
                  conto, InpPropPerditaGiorno);
   }
   if (g_propBlocco == g)
   {
      ChiudiTutto("prop: perdita del giorno");
      return true;
   }
   return false;
}

//====================================================================
// IL PIANO DEL GIORNO
//====================================================================
void NuovoGiorno(int i, long g)
{
   g_pGiorno[i] = g;
   g_pFatto[i] = 0;
   g_pVirtuale[i] = 0;
   g_pOrdini[i] = 0;
   g_pSu[i] = 0.0;
   g_pGiu[i] = 0.0;
   g_pSl[i] = 0.0;
   g_pTp[i] = 0.0;
   g_pSpread[i] = 0.0;
   if ((long)GVLeggi(GV(i, "g"), -1.0) == g)        // dopo un riavvio: il piano di oggi
   {
      g_pFatto[i] = 1;
      g_pVirtuale[i] = (int)GVLeggi(GV(i, "v"), 0.0);
      g_pOrdini[i] = (int)GVLeggi(GV(i, "o"), 0.0);
      g_pSu[i] = GVLeggi(GV(i, "su"), 0.0);
      g_pGiu[i] = GVLeggi(GV(i, "giu"), 0.0);
      g_pSl[i] = GVLeggi(GV(i, "sl"), 0.0);
      g_pTp[i] = GVLeggi(GV(i, "tp"), 0.0);
      g_pSpread[i] = GVLeggi(GV(i, "sp"), 0.0);
   }
}

void SegnaFatto(int i)
{
   g_pFatto[i] = 1;
   GlobalVariableSet(GV(i, "g"), (double)g_pGiorno[i]);
   GlobalVariableSet(GV(i, "v"), (double)g_pVirtuale[i]);
   GlobalVariableSet(GV(i, "o"), (double)g_pOrdini[i]);
   GlobalVariableSet(GV(i, "su"), g_pSu[i]);
   GlobalVariableSet(GV(i, "giu"), g_pGiu[i]);
   GlobalVariableSet(GV(i, "sl"), g_pSl[i]);
   GlobalVariableSet(GV(i, "tp"), g_pTp[i]);
   GlobalVariableSet(GV(i, "sp"), g_pSpread[i]);
}

// Rottura: se il prezzo e' gia' oltre un livello si entra a mercato, altrimenti ordini stop fino a fineOrdini.
void Ordini(int i, string sym, double su, double giu, double sl, double tp, MqlTick &tk, datetime scadenza)
{
   int lato = g_idee[i].lato;
   g_pSu[i] = su;
   g_pGiu[i] = giu;
   g_pSl[i] = sl;
   g_pTp[i] = tp;
   g_pSpread[i] = tk.ask - tk.bid;
   g_pVirtuale[i] = 0;
   g_pOrdini[i] = 0;
   if (lato >= 0 && tk.bid >= su)
      Entra(i, sym, 1, sl, tp, tk);
   else if (lato <= 0 && tk.bid <= giu)
      Entra(i, sym, -1, sl, tp, tk);
   else
   {
      int esito = 0;
      if (lato >= 0)
      {
         esito = Pendente(i, sym, 1, su, sl, tp, g_pSpread[i], scadenza);
         if (esito > 0)
            g_pOrdini[i]++;
      }
      if (esito >= 0 && lato <= 0)
      {
         esito = Pendente(i, sym, -1, giu, sl, tp, g_pSpread[i], scadenza);
         if (esito > 0)
            g_pOrdini[i]++;
      }
      if (esito < 0)
      {
         CancellaOrdini(i);
         g_pOrdini[i] = 0;
         g_pVirtuale[i] = 1;
      }
   }
   SegnaFatto(i);
}

// Ordini tenuti dall'EA (quando il server non accetta gli ordini stop): a mercato quando il bid tocca un livello.
void Virtuale(int i, string sym, MqlTick &tk)
{
   int lato = g_idee[i].lato;
   int dir = 0;
   if (lato >= 0 && tk.bid >= g_pSu[i])
      dir = 1;
   else if (lato <= 0 && tk.bid <= g_pGiu[i])
      dir = -1;
   if (dir == 0)
      return;
   g_pVirtuale[i] = 0;
   g_pSpread[i] = tk.ask - tk.bid;
   SegnaFatto(i);
   Entra(i, sym, dir, g_pSl[i], g_pTp[i], tk);
}

// Dopo un ingresso da un ordine stop a un prezzo diverso (salto): stop e target dal prezzo vero, come negli studi.
void AggiustaStop(int i, string sym, ulong ticket)
{
   if (!(g_pSl[i] > 0.0) || g_aggiustata[i] == ticket)
      return;
   bool buy = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY;
   double aperta = PositionGetDouble(POSITION_PRICE_OPEN);
   double sl0 = PositionGetDouble(POSITION_SL);
   double tp0 = PositionGetDouble(POSITION_TP);
   double sp = g_pSpread[i];
   double E = buy ? aperta - sp : aperta;
   double SL = Allinea(sym, buy ? E - g_pSl[i] : E + g_pSl[i] + sp);
   double TP = 0.0;
   if (g_pTp[i] > 0.0)
      TP = Allinea(sym, buy ? E + g_pTp[i] : E - g_pTp[i] + sp);
   double mezzo = SymbolInfoDouble(sym, SYMBOL_TRADE_TICK_SIZE) * 0.5;
   g_aggiustata[i] = ticket;                               // una prova sola
   if (MathAbs(SL - sl0) <= mezzo && MathAbs(TP - tp0) <= mezzo)
      return;
   Prepara(i, sym);
   if (g_trade.PositionModify(ticket, SL, TP) && Riuscito())
      PrintFormat("PaniereGrande: idea %d, stop e target dal prezzo d'ingresso vero", i + 1);
   else
      PrintFormat("PaniereGrande: idea %d, stop e target non cambiati (%s)", i + 1,
                  g_trade.ResultRetcodeDescription());
}

//====================================================================
// LE IDEE DI PIU' GIORNI
//====================================================================
void ProcessaGiorni(int i, string sym, MqlTick &tk)
{
   datetime t = tk.time;
   datetime oggi = InizioGiorno(t);
   int mi = Minuto(t);
   // uscita alla prima barra dalle 02:00, `tenuta` giorni di borsa dopo l'ingresso
   for (int k = PositionsTotal() - 1; k >= 0; k--)
   {
      ulong ticket = PositionGetTicket(k);
      if (ticket == 0 || PositionGetInteger(POSITION_MAGIC) != Magia(i))
         continue;
      datetime gIn = InizioGiorno((datetime)PositionGetInteger(POSITION_TIME));
      if (gIn >= oggi)
         continue;
      int dopo = Bars(sym, PERIOD_D1, (datetime)(gIn + 1), t);
      if (dopo > g_idee[i].tenuta || (dopo == g_idee[i].tenuta && mi >= 120))
         Chiudi(ticket, i, "giorni");
   }
   long g = Giorno(t);
   if (g_pGiorno[i] != g)
      NuovoGiorno(i, g);
   if (g_pFatto[i] == 1 || mi < 120)
      return;
   SegnaFatto(i);                                         // una sola prova al giorno
   // solo nella prima barra da 1 ora dalle 02:00 (all'apertura del mercato, se apre dopo)
   MqlRates h[];
   if (CopyRates(sym, PERIOD_H1, (datetime)(oggi + 7200), t, h) != 1)
      return;
   MqlRates r[];
   int n = GiorniPrima(sym, oggi, 300, r);
   if (n < 20)
      return;
   int dir = SegnaleGiorni(i, r, n, GiornoSettimana(t));
   if (dir == 0)
      return;
   double sl = g_idee[i].stop * MediaEscursione(r, n, 20);
   if (!(sl > 0.0) || sl < 3.0 * (tk.ask - tk.bid))
      return;
   Entra(i, sym, dir, sl, g_idee[i].target * sl, tk);
}

//====================================================================
// LE IDEE DENTRO LA GIORNATA
//====================================================================
void ProcessaGiornata(int i, string sym, MqlTick &tk)
{
   datetime t = tk.time;
   datetime oggi = InizioGiorno(t);
   int mi = Minuto(t);
   long g = Giorno(t);
   if (g_pGiorno[i] != g)
      NuovoGiorno(i, g);
   int fineGiorno = g_idee[i].fineGiorno;
   // il mercato chiude prima dell'uscita d'ufficio (orari del broker): si esce 2 minuti prima della chiusura
   datetime adesso = TimeTradeServer();
   int seduta = FineSeduta(sym, t);
   bool chiude = seduta > 0 && seduta <= fineGiorno * 60 && InizioGiorno(adesso) == oggi &&
                 adesso >= oggi + seduta - 120;
   bool aperta = false;
   for (int k = PositionsTotal() - 1; k >= 0; k--)
   {
      ulong ticket = PositionGetTicket(k);
      if (ticket == 0 || PositionGetInteger(POSITION_MAGIC) != Magia(i))
         continue;
      datetime quando = (datetime)PositionGetInteger(POSITION_TIME);
      bool fuori = InizioGiorno(quando) < oggi || mi >= fineGiorno || chiude;
      if (!fuori && g_idee[i].durata > 0 && t >= OraPiena(quando) + g_idee[i].durata * 60)
         fuori = true;
      if (fuori)
      {
         Chiudi(ticket, i, "tempo");
         continue;
      }
      aperta = true;
      if (g_idee[i].tipo != T_ORARIO)
         AggiustaStop(i, sym, ticket);
   }
   // ordini stop: via a fine fascia, a fine giornata, o appena uno e' partito (il primo cancella l'altro)
   int restanti = 0;
   for (int k = OrdersTotal() - 1; k >= 0; k--)
   {
      ulong o = OrderGetTicket(k);
      if (o != 0 && OrderGetInteger(ORDER_MAGIC) == Magia(i))
         restanti++;
   }
   bool via = aperta || (g_pOrdini[i] > 0 && restanti < g_pOrdini[i]) || mi >= g_idee[i].fineOrdini ||
              mi >= fineGiorno || chiude;
   for (int k = OrdersTotal() - 1; k >= 0 && restanti > 0; k--)
   {
      ulong o = OrderGetTicket(k);
      if (o == 0 || OrderGetInteger(ORDER_MAGIC) != Magia(i))
         continue;
      datetime messo = (datetime)OrderGetInteger(ORDER_TIME_SETUP);
      if ((via || InizioGiorno(messo) < oggi) && g_trade.OrderDelete(o))
         restanti--;
   }
   if (g_pOrdini[i] != restanti)
   {
      g_pOrdini[i] = restanti;
      GlobalVariableSet(GV(i, "o"), (double)restanti);
   }
   if (g_pVirtuale[i] == 1)
   {
      if (aperta || mi >= g_idee[i].fineOrdini || mi >= fineGiorno || chiude)
      {
         g_pVirtuale[i] = 0;
         SegnaFatto(i);
      }
      else
         Virtuale(i, sym, tk);
   }
   if (g_pFatto[i] == 1)
      return;
   int tipo = g_idee[i].tipo;
   if (tipo == T_ORARIO)
   {
      int ora = g_idee[i].ora;
      if (mi < ora)
         return;
      SegnaFatto(i);
      if (mi >= ora + TOLLERANZA || chiude)
         return;
      int dir = 1;
      if (g_idee[i].rif != RIF_SEMPRE)
      {
         double ref = 0.0;
         bool ok = false;
         if (g_idee[i].rif == RIF_APERTURA)
            ok = AperturaOggi(sym, oggi, ref);
         else if (g_idee[i].rif == RIF_IERI)
            ok = ChiusuraIeri(sym, oggi, ref);
         else if (g_idee[i].rif == RIF_240 && ora >= 240)
            ok = AperturaOra(sym, oggi + (ora - 240) * 60, ref);
         if (!ok)
            return;
         dir = tk.bid > ref ? 1 : (tk.bid < ref ? -1 : 0);
      }
      if (dir == 0)
         return;
      double sl = g_idee[i].stop * EscursioneOggi(sym, oggi);
      if (!(sl > 0.0) || sl < 3.0 * (tk.ask - tk.bid))
         return;
      g_pSl[i] = sl;
      g_pTp[i] = g_idee[i].target * sl;
      g_pSpread[i] = tk.ask - tk.bid;
      SegnaFatto(i);
      Entra(i, sym, dir, sl, g_pTp[i], tk);
      return;
   }
   // rotture
   int da = tipo == T_FASCIA ? g_idee[i].fine : g_idee[i].inizio;
   if (mi < da)
      return;
   SegnaFatto(i);
   if (mi >= g_idee[i].fineOrdini || mi >= fineGiorno || chiude)
      return;
   double su = 0.0;
   double giu = 0.0;
   if (tipo == T_FASCIA)
   {
      if (mi >= da + TOLLERANZA)
         return;
      MqlRates h[];
      ArraySetAsSeries(h, false);
      int nh = CopyRates(sym, PERIOD_H1, (datetime)(oggi + g_idee[i].inizio * 60), (datetime)(oggi + da * 60 - 1), h);
      if (nh < 1 || h[0].time >= oggi + (g_idee[i].inizio + TOLLERANZA) * 60)
         return;
      su = h[0].high;
      giu = h[0].low;
      for (int j = 1; j < nh; j++)
      {
         su = MathMax(su, h[j].high);
         giu = MathMin(giu, h[j].low);
      }
   }
   else
   {
      MqlRates r[];
      if (GiorniPrima(sym, oggi, 1, r) != 1)
         return;
      su = r[0].high;
      giu = r[0].low;
   }
   if (!(su > giu))
      return;
   double V = EscursioneOggi(sym, oggi);
   if (!(V > 0.0))
      return;
   double sl = g_idee[i].stop * (g_idee[i].stopTipo == S_V ? V : su - giu);
   if (!(sl > 0.0) || sl < 3.0 * (tk.ask - tk.bid))
      return;
   Ordini(i, sym, su, giu, sl, g_idee[i].target * sl, tk, oggi + g_idee[i].fineOrdini * 60);
}

//====================================================================
// CICLO PRINCIPALE
//====================================================================
void Processa()
{
   AggiornaFreno();
   bool fermo = DifesaProp();
   int posizioni = 0;
   for (int i = 0; i < N_IDEE && !fermo; i++)
   {
      if (!g_attiva[i])
         continue;
      string sym = g_simbolo[g_idee[i].mercato];
      MqlTick tk;
      if (!SymbolInfoTick(sym, tk) || tk.bid <= 0.0 || tk.ask <= 0.0)
         continue;
      if (g_idee[i].tipo == T_GIORNI)
         ProcessaGiorni(i, sym, tk);
      else
         ProcessaGiornata(i, sym, tk);
   }
   if (MQLInfoInteger(MQL_TESTER) == 0 && TimeCurrent() != g_ultimoCommento)
   {
      g_ultimoCommento = TimeCurrent();
      for (int k = PositionsTotal() - 1; k >= 0; k--)
      {
         if (PositionGetTicket(k) == 0)
            continue;
         long m = PositionGetInteger(POSITION_MAGIC);
         if (m > InpMagic && m <= InpMagic + N_IDEE)
            posizioni++;
      }
      string prop = "";
      if (InpPropSaldo > 0.0)
      {
         if (StringLen(g_propFine) > 0)
            prop = ", PROP: FERMO (" + g_propFine + ")";
         else if (g_propBlocco == g_propGiorno)
            prop = ", PROP: fermo fino a domani (perdita del giorno)";
         else if (InpPropObiettivo > 0.0 &&
                  AccountInfoDouble(ACCOUNT_EQUITY) >= InpPropSaldo * (1.0 + InpPropObiettivo / 100.0))
            prop = ", prop: obiettivo raggiunto, continuo per la regola del giorno migliore";
         else
            prop = ", prop: attiva";
      }
      Comment(StringFormat("PaniereGrande: rischio %.2f%% a operazione%s, posizioni aperte %d%s",
                           InpRischio, g_frenato ? " (freno: meta')" : "", posizioni, prop));
   }
}

int OnInit()
{
   if (!(InpRischio > 0.0) || InpRischio > 10.0 || !(InpRischioMaxLotto > 0.0))
   {
      Print("PaniereGrande: rischio non valido (tra 0 e 10%)");
      return INIT_PARAMETERS_INCORRECT;
   }
   if (InpPropSaldo < 0.0 || (InpPropSaldo > 0.0 && (!(InpPropPerditaGiorno > 0.0) || !(InpPropPerditaMax > 0.0) ||
       InpPropPerditaMax >= 100.0 || InpPropObiettivo < 0.0 || InpPropCostanza < 0.0 || InpPropCostanza > 100.0 ||
       InpPropOraGiorno < 0 || InpPropOraGiorno > 23)))
   {
      Print("PaniereGrande: impostazioni del conto prop non valide");
      return INIT_PARAMETERS_INCORRECT;
   }
   if (AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
   {
      Print("PaniereGrande: serve un conto hedging (piu' posizioni sullo stesso mercato)");
      return INIT_FAILED;
   }
   if (InpControllaOra && MQLInfoInteger(MQL_TESTER) == 0)
   {
      int ore = (int)MathRound((double)(TimeTradeServer() - TimeGMT()) / 3600.0);
      if (ore != 2 && ore != 3)
      {
         PrintFormat("PaniereGrande: l'ora del server e' GMT%+d, gli studi usano GMT+2/GMT+3: l'EA non parte", ore);
         return INIT_FAILED;
      }
   }
   Definisci();
   for (int m = 0; m < N_MERCATI; m++)
   {
      string nome = NomeInput(m);
      g_simbolo[m] = "";
      if (StringLen(nome) == 0)
         continue;
      nome = nome + InpSuffisso;
      if (!SymbolSelect(nome, true) || SymbolInfoInteger(nome, SYMBOL_TRADE_MODE) == SYMBOL_TRADE_MODE_DISABLED)
      {
         PrintFormat("PaniereGrande: il mercato %s non c'e' su questo conto: le sue idee restano ferme", nome);
         continue;
      }
      g_simbolo[m] = nome;
   }
   int attive = 0;
   for (int i = 0; i < N_IDEE; i++)
   {
      bool tipoOk = g_idee[i].tipo == T_GIORNI ? InpPiuGiorni : InpDentroGiornata;
      g_attiva[i] = StringLen(g_simbolo[g_idee[i].mercato]) > 0 && tipoOk && !Escluso(i + 1);
      g_pGiorno[i] = -1;
      g_aggiustata[i] = 0;
      g_attesa[i] = 0;
      g_falliti[i] = 0;
      if (g_attiva[i])
         attive++;
   }
   g_picco = GVLeggi(GVBase("picco"), 0.0);
   g_frenato = GVLeggi(GVBase("frenato"), 0.0) > 0.5;
   g_propGiorno = (long)GVLeggi(GVBase("propGiorno"), -1.0);
   g_propInizio = GVLeggi(GVBase("propInizio"), 0.0);
   g_propBlocco = (long)GVLeggi(GVBase("propBlocco"), -1.0);
   int codice = (int)GVLeggi(GVBase("propFine"), 0.0);
   g_propFine = InpPropSaldo > 0.0 && codice > 0 ? FineProp(codice) : "";
   g_propStoria = -1;                                      // la regola del giorno migliore si ricalcola dalla storia
   g_propAvviso = -1;
   if (StringLen(g_propFine) > 0)
      PrintFormat("PaniereGrande: conto prop fermo (%s). Per ripartire cancella la variabile globale %s (tasto F3)",
                  g_propFine, GVBase("propFine"));
   g_trade.SetDeviationInPoints((ulong)InpScivolamento);
   EventSetTimer(1);
   PrintFormat("PaniereGrande: %d idee su %d attive, rischio %.2f%% a operazione", attive, N_IDEE, InpRischio);
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason)
{
   EventKillTimer();
   Comment("");
}

void OnTimer()
{
   Processa();
}

void OnTick()
{
   Processa();
}
//+------------------------------------------------------------------+
