# PaniereGrande: guida all'EA per MetaTrader 5

> **Prima in demo, poi con pochi soldi.** Il vantaggio di queste idee è piccolo e i cali
> sono grandi. Nessun EA serio fa +70-80% al giorno: questo nemmeno.

## Cosa fa

- Segue **le 35 idee del paniere grande** (punto 29 del [README](../README.md),
  [`results/paniere_grande.md`](../results/paniere_grande.md)) con le stesse regole degli
  studi:
  - **1-9:** idee di più giorni sulle valute (EURGBP, USDJPY, USDCAD, USDSEK, USDZAR,
    GBPUSD, USDCHF);
  - **10-11:** USDJPY dentro la giornata, rottura della notte asiatica;
  - **12-27:** dentro la giornata su USDJPY, GBPJPY, oro e Nikkei (rotture di una fascia
    oraria o del giorno prima, ingressi a un'ora fissa);
  - **28-35:** idee di più giorni su Brent, WTI, oro, IBEX 35 ed Euro Stoxx 50.
- **Un solo grafico per tutto.** L'EA controlla i 14 mercati ogni secondo.
- **Rischio di ogni operazione:** `InpRischio`% del saldo per il peso dell'idea (le idee
  simili si dividono il rischio). Il lotto viene dallo stop ed è arrotondato per difetto.
- **Stop e target stanno sul server.** Gli ordini delle rotture sono ordini stop sul server:
  quando ne parte uno, l'EA cancella l'altro.
- **Le uscite a tempo le fa l'EA:** fine giornata (23:00 o 23:30), dopo 4 ore, dopo N giorni
  alle 02:00. Per questo **MetaTrader deve restare acceso** (meglio su una VPS).
- Se un mercato chiude prima dell'uscita prevista (feste, mezze giornate), l'EA chiude 2
  minuti prima della chiusura.
- Gestisce solo le sue operazioni (numeri magici da 880001 a 880035): non tocca quelle di
  altri EA o quelle manuali.

## Cosa aspettarsi (onestamente)

Numeri degli studi dal 2007, con i costi doppi (uno spread in più a ogni operazione):

| Rischio a operazione | Anno tipico | Anno peggiore | Calo massimo |
|---|---|---|---|
| 0,5% (predefinito) | +58% | −12% | 38% |
| 1% | +126% | −31% | 64% |

- **100 € messi a inizio anno, dopo 5 anni, diventano circa 1.400 €** (nel caso peggiore
  261 €). Per prelevare 2.000 € al mese servono circa 12 anni con lo 0,5%.
- Circa 4.200 operazioni l'anno (circa 17 per giorno di borsa). In media +0,06 R a
  operazione con i costi doppi: **il vantaggio è piccolo e dipende dai costi.**
- **Il guadagno viene da pochi mercati**: USDJPY (34%), oro, Brent e WTI. Molte idee
  comprano soltanto: se questi mercati scendono a lungo, l'EA perde.
- **Con 100 € serve un conto cent** con tutti i 14 mercati. Su un conto standard il lotto
  minimo fa rischiare troppo: l'EA salta l'operazione quando il lotto minimo rischierebbe più
  del 2% del saldo (`InpRischioMaxLotto`).
- **Su un conto prop da 100.000** (due fasi, regole tipo FTMO) i numeri sono nella sezione
  [Conto prop](#conto-prop-100000-due-fasi) e in
  [`results/paniere_prop.md`](../results/paniere_prop.md).
- I risultati passati non garantiscono quelli futuri. Le regole sono state fissate prima di
  guardare gli anni di verifica, ma anche così una parte del guadagno può essere fortuna.

## Cosa serve

- **Un conto hedging.** Su un conto netting l'EA si ferma all'avvio.
- **Server con l'ora di New York + 7** (GMT+2 d'inverno, GMT+3 d'estate), come i dati degli
  studi. Se l'ora del server è diversa, l'EA non parte (`InpControllaOra`).
- **I 14 mercati sul conto.** Se un nome è diverso sul tuo broker, scrivilo nel parametro del
  mercato. Se tutti i nomi hanno un suffisso (per esempio sul conto cent), scrivilo in
  `InpSuffisso`. Le idee di un mercato che non c'è restano ferme (lo scrive nel log).

## Impostazioni

| Parametro | Predefinito | Cosa fa |
|---|---|---|
| `InpRischio` | 0,5 | Rischio a operazione, % del saldo (per il peso dell'idea). Massimo 10 |
| `InpFreno` | no | Metà rischio quando il saldo è più del 25% sotto il massimo |
| `InpRischioMaxLotto` | 2,0 | Se il lotto minimo rischia più di questo % del saldo, l'operazione si salta |
| `InpSuffisso` | vuoto | Suffisso aggiunto a tutti i nomi dei mercati |
| `InpEURGBP` … `InpStoxx` | nomi comuni | Nome di ogni mercato sul tuo broker (vuoto = non usarlo) |
| `InpPiuGiorni` | sì | Usa le idee di più giorni (1-9 e 28-35) |
| `InpDentroGiornata` | sì | Usa le idee dentro la giornata (10-27) |
| `InpEscludi` | vuoto | Numeri delle idee da non usare, separati da virgola (es. `13,20`) |
| `InpMagic` | 880000 | Numero magico di base: l'idea n usa 880000 + n |
| `InpScivolamento` | 30 | Scivolamento massimo (punti) |
| `InpControllaOra` | sì | Non parte se l'ora del server non è GMT+2 o GMT+3 |
| `InpPropSaldo` | 0 | Saldo iniziale del conto prop (es. 100000). 0 = difesa per le prop spenta |
| `InpPropPerditaGiorno` | 4 | Chiude tutto, fino al giorno dopo, se il conto perde questo % del saldo iniziale nel giorno |
| `InpPropPerditaMax` | 9,5 | Chiude tutto e si ferma quando il conto è questo % sotto il saldo iniziale |
| `InpPropObiettivo` | 0 | Chiude tutto e si ferma quando il conto guadagna questo % (0 = mai) |
| `InpPropCostanza` | 0 | All'obiettivo si ferma solo se il giorno migliore vale al massimo questo % del guadagno (0 = no; 48 per le prove a una fase, vedi sotto) |
| `InpPropOraGiorno` | 1 | Ora del server in cui riparte il giorno della prop (1 = mezzanotte in Europa centrale) |

## Conto prop (100.000, due fasi)

Per i conti delle prop l'EA ha una **difesa**, che si accende scrivendo il saldo iniziale in
`InpPropSaldo`:

- **Perdita del giorno** (`InpPropPerditaGiorno`, 4%): se il conto scende sotto il saldo di
  inizio giorno meno il 4% del saldo iniziale, l'EA chiude tutto e non apre più fino al giorno
  dopo. Il giorno riparte all'ora `InpPropOraGiorno` del server.
- **Perdita massima** (`InpPropPerditaMax`, 9,5%): se il conto scende del 9,5% sotto il saldo
  iniziale, l'EA chiude tutto e si ferma.
- **Obiettivo** (`InpPropObiettivo`): nelle fasi di valutazione, quando il conto arriva
  all'obiettivo (+10% nella fase 1, +5% nella fase 2, più un piccolo margine), l'EA chiude
  tutto e si ferma. Nel conto finanziato: 0.
- **Giorno migliore** (`InpPropCostanza`): serve solo nelle prove a una fase (vedi sotto).
  Nelle due fasi resta a 0.
- I limiti dell'EA vanno messi **appena sotto** quelli della prop (che di solito chiude il conto
  al 5% nel giorno e al 10% in tutto): servono contro i crolli veloci e gli slittamenti.
- L'obiettivo va messo **appena sopra** quello della prop (10,2 invece di 10): quando si ferma,
  l'EA chiude tutto e paga le commissioni d'uscita e qualche slittamento. Nei numeri cambia
  poco (circa 2 giorni in più).
- Lo stato della difesa è salvato per numero di conto: un conto nuovo (per esempio la fase 2)
  riparte da zero.
- **Per far ripartire l'EA dopo che si è fermato:** in MetaTrader premi F3 (variabili globali)
  e cancella `PG880000_<numero del conto>_propFine`. L'EA lo scrive nella scheda Esperti.

Impostazioni consigliate:

| Parametro | Fase 1 | Fase 2 | Conto finanziato |
|---|---|---|---|
| `InpPropSaldo` | 100000 | 100000 | 100000 |
| `InpPropObiettivo` | 10,2 | 5,2 | 0 |
| `InpRischio` | 0,25 | 0,25 | 0,1 |
| `InpPropPerditaGiorno` | 4 | 4 | 4 |
| `InpPropPerditaMax` | 9,5 | 9,5 | 9,5 |
| `InpPropOraGiorno` | 1 | 1 | 1 |

Cosa dicono gli studi dal 2010
([`results/paniere_prop.md`](../results/paniere_prop.md)):

- **Le due fasi con lo 0,25%:** si passano circa 3 volte su 4, in circa 3-4 mesi. In alcuni
  anni (partenze del 2014, 2015 e 2018) solo 1 volta su 3 o su 4.
- **Il conto finanziato con lo 0,1%:** in media si preleva circa il 14% del conto all'anno
  (circa 960 € al mese su 100.000 con l'80% al trader). In 12 mesi non si è mai perso, ma nel
  periodo peggiore (2018-2019) è sceso fino al −9,3%: **non alzare il rischio**.
- Più conti con lo stesso EA vanno su e giù insieme: se uno si perde, di solito si perdono
  tutti.

### Prova a una fase sola

Alcune prop hanno anche una prova a una fase sola: obiettivo +10%, ma la perdita del giorno è
del 3% e la perdita massima del 10% si conta dal saldo più alto di inizio giorno (sale con il
conto). In più il giorno migliore non può valere più di metà del guadagno totale, per passare
e per prelevare. Di solito al trader va una quota più alta (90%).

| Parametro | Prova a una fase | Conto finanziato |
|---|---|---|
| `InpPropSaldo` | 100000 | 100000 |
| `InpPropObiettivo` | 10,2 | 0 |
| `InpPropCostanza` | **48** | 0 |
| `InpRischio` | 0,2 | 0,1 |
| `InpPropPerditaGiorno` | **2,5** | **2,5** |
| `InpPropPerditaMax` | 9,5 | 9,5 |
| `InpPropOraGiorno` | 1 | 1 |

- **La perdita del giorno va messa al 2,5%:** con il 4% la prop chiuderebbe il conto prima
  dell'EA.
- La perdita massima dell'EA resta fissa dal saldo iniziale e non segue il limite della prop
  che sale: nei numeri cambia poco.
- Con lo 0,2% si passa circa 4 volte su 5, in circa 3 mesi (le due fasi con lo 0,25%: 3 volte
  su 4 in circa 3-4 mesi). Nel conto finanziato con lo 0,1% circa 1.010 € al mese su 100.000
  con il 90%. **Non alzare il rischio:** con lo 0,4% si passa meno di una volta su due.
- **Regola del giorno migliore** (`InpPropCostanza`): all'obiettivo l'EA guarda da solo
  quanto ha guadagnato ogni giorno (dalla storia del conto, con swap e commissioni; oggi anche
  le posizioni aperte). Se il giorno migliore vale più del 48% del guadagno, l'EA **non si
  ferma** e continua a operare come prima; si ferma appena la regola è rispettata. Lo scrive
  nella scheda Esperti e sul grafico ("obiettivo raggiunto, continuo per la regola del giorno
  migliore"). Con lo 0,2% succede circa 5 volte su 100 e la prova finisce più tardi. Il 48%
  invece del 50% della prop lascia un margine per le commissioni d'uscita.
- Quando l'EA si ferma, controlla nella pagina dei risultati della prop che obiettivo e regola
  risultino rispettati. Se la regola non lo è (per esempio per uno slittamento forte), cancella
  `PG880000_<numero del conto>_propFine` (F3) e rimetti l'EA con `InpPropCostanza` più basso
  (per esempio 45).

Prima di comprare una prova:

- **Il tipo di conto deve permettere** di tenere le posizioni nel fine settimana e durante le
  notizie: molte idee durano più giorni. Presso alcune prop questo vale solo per un tipo di
  conto (per esempio "swing"), da scegliere quando si compra la prova.
- **Prova l'EA sul conto di prova gratuito della prop:** controlla i nomi dei mercati (spesso
  diversi, scrivili nei parametri dei mercati), l'ora del server, lo spread e la leva.
- **Margine:** le prop danno una leva bassa. Nei giorni pieni le posizioni aperte valgono fino a
  circa 6 volte il conto con lo 0,1% a operazione, fino a circa 16 volte con lo 0,25%. Se il
  margine non basta, l'EA apre un lotto più piccolo o salta l'operazione (lo scrive nel log).
- L'EA usa il saldo del momento per il rischio di ogni operazione e il saldo scritto in
  `InpPropSaldo` per la difesa: scrivilo giusto.

## Installazione

1. In MetaTrader 5: **File → Apri cartella dati → MQL5 → Experts** (in inglese *File → Open
   Data Folder*). Copia lì `PaniereGrande.mq5`.
2. Aprilo in **MetaEditor** e compila (F7). Non devono esserci errori.
3. Aprilo su **un solo grafico** (per esempio USDJPY, qualunque timeframe). Attiva
   **Algo Trading**.
4. Nella scheda **Esperti** (*Experts*) controlla il messaggio di avvio: quante idee sono
   attive e quali mercati mancano.
5. Sul grafico vedi il rischio a operazione e quante posizioni sono aperte.

Se riavvii MetaTrader, l'EA ritrova il piano del giorno (salvato nelle variabili globali del
terminale, che iniziano con `PG8800` e contengono il numero del conto) e continua da dove era.
Una versione nuova dell'EA può non ritrovare il piano salvato da quella vecchia: aggiornala a
mercati chiusi (nel fine settimana).

## Cosa ho verificato

- **Sintassi:** controllata con un compilatore C++ (`mt5/tools/mql5_syntax_check.py`).
- **Le idee:** le 35 idee scritte nell'EA sono quelle scelte dagli studi, con gli stessi
  pesi.
- **Logica, operazione per operazione:** `mt5/tools/ea_paniere_test.py` traduce l'EA in C++
  e lo fa girare sulle barre da 1 ora vere dei 14 mercati dal 2021 (4 prezzi per barra,
  spread zero). Su 24.879 operazioni degli studi, **24.878 sono identiche** nell'EA: ingresso,
  direzione, prezzi, uscita ed esito; il lotto rischia la quota giusta del saldo.
  - 1 operazione esce in modo diverso ma spiegato: l'uscita a tempo cade su una barra che
    apre già oltre il target (lo studio esce all'apertura, il server al target).
  - 4 operazioni ci sono solo nell'EA: lo studio le salta perché il giorno d'uscita non c'è
    ancora nei dati o non ha la barra delle 02:00.
  - **Nessuna differenza senza spiegazione.**
- **Riavvii:** con 146 riavvii a metà barra le operazioni restano identiche.
- **Salti di prezzo:** con i prezzi veri un ordine stop non parte quasi mai da un salto.
  Ho rifatto la prova con prezzi che saltano spesso all'apertura: 138 ordini partiti da un
  salto, stop e target rifatti dal prezzo vero, e ancora nessuna differenza senza
  spiegazione.
- **Avvio bloccato:** su un conto netting e con un rischio sbagliato l'EA non parte.
- **Difesa per le prop:** nel simulatore, dal 2024, con limiti piccoli per farla scattare
  spesso (perdita del giorno 1%: 498 giorni bloccati; obiettivo 3%; perdita massima 0,5%):
  ogni volta l'EA scatta al livello giusto, chiude tutto, non apre più fino al giorno dopo (o
  si ferma) e fa le stesse cose anche con i riavvii.
- **Regola del giorno migliore:** nel simulatore, con l'obiettivo al 3% e la regola al 50%,
  l'EA tocca l'obiettivo il 3 gennaio 2024 (+4,07%), vede che il giorno migliore vale più di
  metà del guadagno e continua; si ferma il 5 gennaio a +7,04%, al primo momento in cui la
  regola è rispettata (controllata a parte sulle operazioni chiuse), anche con i riavvii. Su
  una storia del conto scritta a mano (giorni che ripartono all'1 di notte, swap e
  commissioni, un prelievo) l'EA dà sempre la risposta giusta.
- **Non verificato:** la compilazione finale in MetaEditor, lo spread e gli slittamenti del
  tuo broker. Prima di usarlo prova lo **Strategy Tester** di MT5 ("Ogni tick basato su
  tick reali", in inglese *Every tick based on real ticks*) e poi qualche settimana in demo.

## Limiti

- **Le uscite a tempo richiedono il terminale acceso.** Se MetaTrader è spento, stop e
  target lavorano lo stesso, ma le uscite a fine giornata o dopo N giorni aspettano che
  l'EA riparta.
- **Feste con chiusura anticipata:** l'EA esce 2 minuti prima della chiusura solo se gli
  orari del mercato in MT5 la indicano. Se il broker non li aggiorna per la festa,
  l'operazione resta aperta fino alla riapertura (di solito il giorno dopo) e lì si chiude.
- **Spread e slittamenti** del tuo broker possono essere più alti di quelli degli studi: il
  vantaggio è piccolo, quindi i costi contano molto.
- **Gap** del weekend e delle notizie: il prezzo può saltare oltre stop e target.
- **Molte posizioni insieme:** in un giorno tipico si arriva a circa 17 operazioni aperte
  insieme, nei giorni pieni a più di 20, spesso sugli stessi mercati (USDJPY, oro). Le
  perdite possono arrivare insieme.
- **Le regole non vanno cambiate** senza rifare gli studi e la prova: anche un piccolo
  ritocco può togliere il vantaggio.
