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
terminale, che iniziano con `PG880000`) e continua da dove era.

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
