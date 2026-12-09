# TrendPortfolio_PropGuard: guida all'EA per MetaTrader 5

> In questa cartella c'è anche `TargetPiccolo_Ritracciamento.mq5` (target piccolo con chiusura
> delle perdenti sul rimbalzo, solo per prove in demo): guida in
> [`LEGGIMI_TargetPiccolo.md`](LEGGIMI_TargetPiccolo.md).

## Cos'è, in breve

- È un EA che gestisce un **portafoglio di 12–20 strumenti**: oro, argento, petrolio, indici e
  valute. Segue il **trend di medio periodo** (20, 60, 120 e 250 giorni) e ribilancia **una
  volta al giorno**.
- È la versione MT5 dell'unica strategia che nei nostri test ha mostrato un vantaggio
  statisticamente solido: il trend following diversificato.
- Dalla versione 1.10 aggiunge al trend il **carry** letto dagli swap del broker, solo sulle
  coppie di valute (vedi sotto).
- Contiene la **protezione per le prop**:
  - chiude tutto prima del limite di perdita giornaliera e di quello totale (statico o
    trailing);
  - se lo imposti, si ferma al target della challenge.
- Non usa martingala, griglie, medie di carico né hedging.

## Il carry (dalla versione 1.10; solo valute dalla 1.11)

Oltre al trend, l'EA può usare il **carry**: quanto si incassa o si paga ogni notte per tenere
una posizione. Lo legge dagli **swap** del broker, che riflettono la differenza dei tassi
d'interesse sulle valute.

- Il carry annuo di ogni strumento si calcola come (swap long − swap short) / 2. Il ricarico
  del broker, che è uguale sui due lati, si annulla.
- Il segnale carry è il carry diviso per la volatilità, moltiplicato per `InpCarryScale` (3)
  e limitato tra −1 e +1.
- Sulle valute il segnale finale è 70% trend + 30% carry (`InpCarryWeight` = 0.3; con 0
  resta solo il trend).
- **Solo sulle coppie di valute** (`InpCarryForexOnly` = true): gli strumenti senza carry
  restano a trend pieno. Sugli swap FTMO di indici e materie prime ci sono incoerenze: ad
  esempio su US500 lo short paga più del long, mentre su US30 il long paga 30 volte lo short.
  Lì gli swap mescolano ricarichi e dividendi e il carry stimato sarebbe rumore. Sulle valute
  invece i valori corrispondono ai tassi reali: USDJPY +2,9%, USDCHF +3,9%, EURUSD −1,6%.

**Cosa scrive l'EA nella scheda Esperti:**

- **All'avvio**, il carry stimato di ogni strumento. Se uno strumento non ha ancora
  quotazioni scrive "in attesa delle quotazioni" e lo calcola al ribilanciamento.
- **A ogni ribilanciamento**, una riga "Segnali …" per ogni strumento con trend, carry e peso
  finale: così si vede perché tiene ogni posizione.

**Limite importante:** MT5 conosce solo gli swap di **oggi**, non quelli storici. Per questo
nel tester il carry è **spento** (`InpCarryInTester` = false): un backtest con gli swap di
oggi applicati al 2015 sarebbe falso. Il carry si valuta quindi solo in demo e dal vivo.

**Cosa dicono i dati:**

- Nella letteratura (Koijen, Moskowitz, Pedersen e Vrugt, "Carry", 2018) il carry rende
  soprattutto sulle valute ed è poco correlato al trend: unirli rende il risultato più
  regolare.
- Nel nostro test sulle cripto (con il funding come carry) **non ha migliorato** il
  risultato: Sharpe 0,99 contro 1,06 del solo trend. Sulle cripto però carry e trend vanno
  quasi sempre nella stessa direzione.
- Se preferisci usare solo ciò che abbiamo testato, metti `InpCarryWeight` = 0.

## Cosa aspettarsi (onestamente)

- **Rendimento realistico: 4–10% l'anno con volatilità 8%.** La letteratura sul trend
  following multi-strumento indica uno Sharpe di 0,5–1,0 al netto dei costi. Nei nostri test
  su cripto + oro è stato 1,2, ma quel periodo è stato eccezionale.
- **Circa 4 mesi su 10 sono in perdita** e qualche anno può chiudere negativo. Il drawdown
  può arrivare al 10–15% con volatilità 8%.
- Rende quando ci sono grandi tendenze (crisi, rally delle materie prime) e soffre nei
  mercati laterali.
- **Non serve a passare una prop in pochi giorni.** Applicando le regole di una 2-step alla
  sequenza reale dei rendimenti, con un vantaggio realistico si passa nel 25–45% dei casi
  (la pura fortuna dà circa il 27%), in 2–8 mesi. Il vantaggio aiuta, ma poco: il box del 10%
  è stretto (vedi `results/prop_portfolio.md` e `results/hybrid_risk.md`).

## Versione pronta per FTMO

`TrendPortfolio_FTMO.mq5` è lo stesso EA con le impostazioni già messe per la prova gratuita
o la fase 1 di FTMO:

- simboli con i nomi FTMO;
- target 10%;
- perdita giornaliera 5% e totale 10%;
- azzeramento della giornata alla mezzanotte italiana (`InpDayResetHour` = 1).

Se l'ora del server è uguale a quella italiana, metti `InpDayResetHour` a 0. Per la fase 2
imposta il target a 5; sul conto finanziato a 0.

## Installazione (5 minuti)

1. In MT5 apri **File → Apri cartella dati → MQL5 → Experts** e copia lì il file
   `TrendPortfolio_PropGuard.mq5`.
2. Apri **MetaEditor** (tasto F4), apri il file e premi **Compila** (F7). In basso deve
   comparire "0 errors". Se ci sono errori, copia il testo e mandamelo.
3. Torna in MT5: nel **Navigatore**, tasto destro su *Expert Advisors* → **Aggiorna**.
4. Apri il grafico dell'**oro (XAUUSD)**, su qualsiasi timeframe, e trascinaci sopra l'EA.
   Il grafico fa da "calendario". Va bene l'oro o un indice; **non usare una cripto**, perché
   quota anche nel weekend.
5. Attiva **"Consenti trading algoritmico"** e il pulsante **Algo Trading** in alto.

## Nomi dei simboli

Ogni broker usa nomi diversi. Ad esempio l'oro può chiamarsi `XAUUSD`, `XAUUSD.pro` o `GOLD`, e
l'S&P 500 `US500`, `US500.cash` o `SPX500`.

1. Apri la **Finestra Quotazioni**, poi tasto destro → **Simboli**, e cerca i nomi esatti.
2. Scrivili in `InpSymbols` separati da virgola. Se hanno tutti lo stesso suffisso (es.
   `.pro`), scrivi il nome senza suffisso e metti il suffisso in `InpSuffix`.
3. All'avvio l'EA scrive nel **Diario** gli strumenti che non trova.

**Elenco consigliato**, da strumenti di classi diverse:

- materie prime: oro, argento, petrolio WTI e Brent, gas naturale, rame;
- indici: S&P 500, Nasdaq 100, Dow Jones, DAX 40, FTSE 100, Nikkei 225;
- valute: EUR/USD, GBP/USD, USD/JPY, AUD/USD, USD/CAD, USD/CHF, NZD/USD.

Più le classi sono diverse, meglio funziona.

## Impostazioni consigliate

| Parametro | Conto tuo | Challenge fase 1 | Challenge fase 2 | Conto finanziato |
|---|---|---|---|---|
| `InpTargetVolPct` (volatilità %) | 8 | 8 | 8 | 6–8 |
| `InpUseGuard` | true | true | true | true |
| `InpInitialBalance` | saldo iniziale | saldo della challenge (es. 100000) | uguale | uguale |
| `InpDailyLossPct` | a scelta (es. 3) | limite della prop (es. 5) | uguale | uguale |
| `InpMaxLossPct` | a scelta (es. 15) | limite della prop (es. 10) | uguale | uguale |
| `InpTrailingMaxLoss` | false | true solo se la prop ha il drawdown trailing | uguale | uguale |
| `InpGuardFraction` | 0.8 | 0.8 | 0.8 | 0.8 |
| `InpProfitTargetPct` | 0 | 10 | 5 | 0 |
| `InpDayResetHour` | 0 | ora del server in cui la prop azzera il giorno | uguale | uguale |

Note sulle impostazioni:

- **`InpGuardFraction` = 0.8** significa che l'EA chiude tutto all'80% del limite, così
  resta un margine per slittamenti e gap. Esempio: limite giornaliero 5% → chiude a −4%.
- Quando cambi fase o conto, metti **`InpResetState` = true** per un solo avvio, poi
  rimettilo a false. Lo stato (blocchi e saldo iniziale) resta salvato anche se riavvii MT5.
- **Non ottimizzare** gli orizzonti 20/60/120/250 né i 60 giorni di volatilità: sono valori
  standard. Nei nostri test, scegliere il parametro "migliore" ha reso **meno** della media
  semplice.

## Backtest nello Strategy Tester

1. Premi **Ctrl+R** e imposta:
   - **Expert**: TrendPortfolio_PropGuard;
   - **Simbolo**: XAUUSD;
   - **Date**: le più lunghe disponibili (es. dal 2015 a oggi).
2. **Modellazione**: "1 minuto OHLC". Per una strategia giornaliera basta ed è molto più
   veloce.
3. **Deposito** 100000 e la **leva** del tuo conto, poi avvia.
4. **Il primo anno è di rodaggio**: servono 250 giorni di storico prima che i segnali siano
   completi.
5. Guarda tre cose: profitto netto, **drawdown massimo** e il grafico dell'equity anno per
   anno.
6. **Swap:** le posizioni restano aperte per settimane, quindi i costi overnight pesano.
   Controlla che il tester li includa: il tester usa le specifiche del simbolo del broker.

## Demo, poi live

1. Fai girare l'EA in **demo per almeno 3 mesi**.
2. L'EA salva ogni giorno il P&L in un file CSV. Per trovarlo: **File → Apri cartella dati**,
   sali di un livello, poi **Common → Files → `TrendPortfolio_<conto>_<magic>.csv`**.
3. Con lo strumento `validation/oos_monitor.py` confronti la demo col backtest e vedi quando
   è il momento di promuovere o fermare il sistema:
   ```
   python -m validation.oos_monitor --dev backtest.csv --oos demo.csv
   ```

## Regole prop da controllare PRIMA di comprare la challenge

- **Weekend e notte:** l'EA tiene le posizioni anche durante la notte e il weekend. Alcune
  prop lo vietano sui conti standard e lo permettono solo sui conti "swing".
- **Notizie:** alcune prop vietano posizioni aperte durante le notizie importanti.
- **Strumenti e leva:** verifica quali strumenti sono consentiti e con quale leva per classe
  (es. indici 1:20, valute 1:100).
- **Più conti:** non usare lo stesso EA su più conti della stessa prop se il regolamento lo
  vieta.

## Limiti

- Con i **gap** del weekend o delle notizie lo stop può scattare oltre la soglia.
- **Conti piccoli:** con 10.000 molti strumenti si arrotondano a 0 lotti (il lotto minimo è
  0,01). Meglio almeno 50.000, oppure meno strumenti.
- **Cosa ho verificato e cosa no:**
  - la logica coincide con la versione Python (test automatico in `mt5/tools/ea_logic_test.py`,
    in modalità hedging e netting);
  - la protezione si ferma ai limiti e al target;
  - la sintassi è controllata con un compilatore C++;
  - la compilazione finale si fa comunque in **MetaEditor**: lì non l'ho potuta provare.
