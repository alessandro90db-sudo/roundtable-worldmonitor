# TargetPiccolo_Ritracciamento: guida all'EA per MetaTrader 5

> **Nei test questo EA perde.** Serve a provare in demo il metodo del target piccolo con la
> chiusura delle perdenti sul rimbalzo, non a guadagnare. L'unico EA di questa cartella con
> prove di un vantaggio vero è `TrendPortfolio_PropGuard` (guida in [`LEGGIMI.md`](LEGGIMI.md)).

## Cosa fa

- All'inizio di ogni ora apre un'operazione sull'oro con un **target di 12 pip** messo sul
  server. Non usa stop loss.
- Se l'operazione va contro di **100 pip** (10 $ di prezzo), l'EA segue il prezzo peggiore
  raggiunto. La chiude quando il prezzo **recupera il 50%** della perdita massima.
  - Esempio: buy a 2.000, il prezzo scende fino a 1.980 (−200 pip), l'EA chiude a 1.990
    (−100 pip).
- In questo modo non restano operazioni aperte per mesi in attesa di tornare in pari, e il
  capitale che serve sul conto resta piccolo.
- Con 0,01 lotti (1 oncia) 1 pip vale 0,10 $. Il target porta +1,20 $, cioè circa +1,00 $
  al netto dei costi.
- **Direzione**, a scelta:
  - casuale (predefinita);
  - solo buy;
  - solo sell;
  - buy e sell insieme;
  - trend: buy se l'apertura dell'ora è sopra la media delle ultime 480 ore, sell se è
    sotto.

## Cosa aspettarsi (onestamente)

- **Vince circa l'89% delle operazioni, ma nel complesso perde.** Per pareggiare
  servirebbe il 90,5%.
  - Con 12 pip di target e 100 di soglia la quota di vincenti la decidono target e soglia,
    non l'ingresso.
  - Il risultato lo decidono i costi: circa 6.000 operazioni l'anno da 0,20 $.
- **Perdita attesa con direzione casuale e 0,01 lotti:**
  - 2024-2026: −0,29 $ per operazione, circa −1.700 $ l'anno;
  - periodo con i dati più realistici (XAUUSDT, dicembre 2025 – novembre 2026): −0,45 $ per
    operazione, circa −2.700 $ l'anno.
- **Nessun modo di entrare lo rende profittevole sui dati recenti.** Ho provato 18 regole
  di ingresso fissate prima dei test (trend, momentum, contrarian, sessioni, filtri di orario
  e di volatilità) e un modello statistico: nel 2024-2026 perdono tutte (vedi
  [`results/ingressi.md`](../results/ingressi.md)).
- **Nemmeno il trend del TrendPortfolio lo salva.** Usato come allarme che chiude le
  operazioni in perdita contro il trend, o per entrare solo a favore del trend, riduce le
  perdite più grandi ma il risultato resta negativo in tutti i periodi (vedi
  [`results/allerta.md`](../results/allerta.md)).
- **Corretto passo per passo** (solo a favore del trend, niente target con uno stop che segue
  il prezzo, un'operazione alla volta) perde molto meno, ma vince solo il 37% delle operazioni
  e nel 2021-2023 perde comunque. Tenere la posizione nella direzione del trend, come fa
  `TrendPortfolio_PropGuard`, fa meglio (vedi [`results/correzioni.md`](../results/correzioni.md)).
- **Un blocco giornaliero non basta.** Chiudere tutto quando le operazioni insieme perdono X $
  e ripartire il giorno dopo evita il disastro, ma il risultato resta negativo con tutte le
  soglie provate (10, 25, 50 e 100 $): il blocco chiude anche le operazioni che sarebbero
  tornate in guadagno (vedi [`results/blocco.md`](../results/blocco.md)).
- **Il saldo sale quasi ogni giorno, ma non è un guadagno.** Le vincenti si chiudono subito.
  Le perdenti restano aperte finché non rimbalzano e intanto pesano sull'equity. Guarda
  sempre l'equity, non il saldo.
- **Capitale:** nel test di sei anni servivano circa 4.800 $ per 0,01 lotti per non essere
  mai chiusi dal broker (vedi [`results/recovery.md`](../results/recovery.md)).

## Impostazioni

| Parametro | Predefinito | Cosa fa |
|---|---|---|
| `InpLots` | 0,01 | Lotti per operazione |
| `InpDirezione` | Casuale | Casuale, solo buy, solo sell, buy e sell insieme, trend |
| `InpTrendOre` | 480 | Ore della media per il trend (circa 20 giorni di mercato) |
| `InpMaxAperte` | 0 | Massimo di operazioni aperte insieme (0 = nessun limite) |
| `InpMaxSpreadPips` | 5 | Non entra se lo spread supera 5 pip (0,50 $) |
| `InpFinestraMin` | 5 | Entra solo nei primi 5 minuti dell'ora |
| `InpPipSize` | 0,10 | Valore di 1 pip nel prezzo (per l'oro lascia 0,10) |
| `InpTargetPips` | 12 | Target |
| `InpSogliaPips` | 100 | Da quanti pip contro inizia la chiusura sul rimbalzo |
| `InpRecuperoPct` | 50 | Quanta parte della perdita massima deve recuperare prima di chiudere |
| `InpMagic` | 26120401 | Numero magico: l'EA gestisce solo le sue operazioni |
| `InpSlippage` | 30 | Slittamento massimo (punti) |

Con `InpRecuperoPct` a 0 la soglia diventa uno stop loss di 100 pip. Con 100 chiude solo
quando torna al prezzo di entrata, ma restano aperte proprio le operazioni che non tornano.

## Installazione

1. In MetaTrader 5: **File → Apri cartella dati → MQL5 → Experts**. Copia lì
   `TargetPiccolo_Ritracciamento.mq5`.
2. Aprilo in **MetaEditor** e compila (F7). Non devono esserci errori.
3. Aprilo su un grafico dell'oro (XAUUSD o il nome che usa il broker), con qualunque timeframe.
   Attiva **Algo Trading**.
4. **Serve un conto hedging.** Su un conto netting l'EA si ferma all'avvio con un messaggio.
5. Quando parte aspetta l'inizio dell'ora successiva.

## Come funziona nei dettagli

- **Ingresso:** al primo tick di ogni nuova ora, entro 5 minuti e con lo spread sotto il
  massimo. Se lo spread resta alto per tutti i 5 minuti, salta l'ora e lo scrive nel log.
- **Target:** è un ordine sul server. Funziona anche se il computer è spento.
- **Chiusura sul rimbalzo:** la fa l'EA, quindi **MetaTrader deve restare acceso** (meglio
  su una VPS). Se riavvii il terminale, l'EA ricostruisce il prezzo peggiore di ogni
  operazione dalle candele da 1 minuto e riprende da dove era.
- Sul grafico mostra quante operazioni sono aperte e quante sono oltre la soglia in attesa
  del rimbalzo. Nel log scrive ogni chiusura sul rimbalzo.

## Cosa ho verificato

- **Sintassi:** controllata con un compilatore C++ (`mt5/tools/mql5_syntax_check.py`).
- **Logica:** `mt5/tools/ea_ritracciamento_test.py` traduce l'EA in C++ e lo fa girare su
  1.385.520 prezzi dell'oro (XAUUSDT, 15/12/2025 – 30/11/2026). Ogni operazione coincide con
  una versione Python delle stesse regole: entrata, uscita al target, uscita sul rimbalzo,
  prezzo e momento. Vale in tutte le modalità (solo buy, solo sell, buy e sell, trend,
  casuale, massimo di operazioni aperte).
- **Riavvii:** con 1.154 riavvii a metà ora le operazioni restano identiche.
- **Avvio bloccato:** su un conto netting e con parametri sbagliati l'EA non parte.
- **Stesso metodo dello studio.** Chiudendo sul rimbalzo al livello esatto, il risultato è
  identico a quello dello studio: −2.388 $ solo buy, −2.832 $ solo sell. Nel simulatore
  l'EA fa un po' meno peggio (−1.548 $ e −1.967 $). Il motivo: i prezzi sono 4 al minuto e
  spesso superano il livello di molti pip. Con i tick veri chiude vicino al livello, come
  nello studio, e in più paga lo spread.
- **Non verificato:** la compilazione finale in MetaEditor. Lì non l'ho potuta provare.

## Limiti

- **La chiusura sul rimbalzo non è uno stop.** Se il prezzo continua ad andare contro senza
  rimbalzare, la perdita continua a crescere. Ad agosto 2025 un sell è andato contro di
  11.444 pip (1.144 $ di prezzo) ed è stato chiuso dopo 60 giorni a −572 $ per 0,01 lotti.
  Nel novembre 2026 un buy è andato contro di 6.107 pip ed era ancora aperto a fine dati
  (−419 $).
- **Le perdite arrivano insieme.** Quando l'oro corre in una direzione, tutte le operazioni
  nell'altra direzione vanno contro una dopo l'altra.
- **Non ha la protezione per le prop.** Non controlla la perdita giornaliera né quella
  totale. Su una challenge una giornata di trend forte può superare i limiti.
- **Gap** del weekend e delle notizie: il prezzo può saltare oltre target e soglie.
- **Spread e slittamento** del tuo broker possono essere più alti dei 0,20 $ usati nei test.
