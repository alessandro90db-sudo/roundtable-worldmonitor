# trading-research

Strumenti ed esperimenti per una domanda precisa: **come fanno alcuni a "passare prop firm a
raffica" o a mostrare bot che guadagnano, mentre test dopo test non si trova un sistema
automatico che produca guadagni stabili?**

Tutto è riproducibile: simulatore Monte Carlo delle challenge, verifica statistica dei
backtest ed esperimenti su dati reali (oro e cripto, archivio pubblico di Binance; prezzi a
1 minuto di 16 simboli salvati da un conto MT5, che non sono nel repository).

## Cosa abbiamo trovato

1. **Passare una challenge non dimostra di avere un vantaggio.** Con aspettativa zero (una
   moneta), una 2-step 10%/5% con perdita massima del 10% si passa **nel 33% dei casi con
   qualunque dimensionamento**. È il teorema dell'arresto opzionale: nessun money management
   crea vantaggio. Cambia solo il *quando*. Rischiando tutto lo spazio disponibile si passano
   entrambe le fasi in circa 8 giorni (il minimo consentito), e **su 10 conti la probabilità di almeno un payout è del 92%**. Così nascono i
   contenuti "passo una prop dopo l'altra": molta varianza, tanti tentativi, e si mostrano solo
   quelli andati bene.
2. **Il vero "gioco" sono le regole della prop, non il mercato.** Su una 2-step senza regole
   di consistenza, uno stile a varianza massima e costi bassi ha nel modello un valore atteso
   positivo per tentativo **anche senza vantaggio**: +1,5k…2,2k $ su un 100k. Le regole di
   consistenza, i giorni vincenti minimi e il drawdown trailing intraday lo annullano o lo
   rendono negativo. È per questo che le prop cambiano continuamente le regole. In più si
   riservano di negare i payout per "gambling".
3. **Il trader medio ha un vantaggio negativo.** Con −0,10R per trade passa solo il 4% e un
   payout arriva all'1,8%, in linea con le statistiche pubblicate dalle prop (9–36% di
   valutazioni passate, circa il 7% degli acquirenti arriva a un payout).
4. **Con un vantaggio vero le prop sarebbero un affare.** Con +0,05R per trade passa l'80%,
   con un payout medio di circa 16k $ l'anno su un 100k. Corollario: se con rischio prudente
   (0,25–0,5%) non passi quasi mai, il vantaggio non c'è (ancora).
5. **Win rate alta e profit factor > 1,5 si ottengono anche a caso.** Con ingressi casuali
   sull'oro, TP piccolo e SL largo, la win rate è circa 80% per pura geometria. Nel rally di
   dicembre 2025 – gennaio 2026, il **36% dei sistemi casuali solo-long ha PF > 1,5**. Nel
   ribasso successivo gli stessi sistemi perdono nel 97% dei casi. Aumentare il lotto dopo le
   perdite non cambia il PF e aumenta il drawdown.
6. **Un vantaggio documentato esiste, ma non dà stabilità mensile.** Trend following
   giornaliero su 13 cripto più l'oro, costi inclusi e senza leva: Sharpe circa 1,3, CAGR
   circa 26%, drawdown massimo −25%, solo il 55% dei mesi positivo, un anno a −14%.
   Ottimizzare il parametro anno per anno (walk-forward) ha reso **meno** della media semplice
   dei parametri.
7. **Dati sporchi creano vantaggi finti.** Sui dati a 1 minuto illiquidi (PAXG prima del
   2025), gli ingressi casuali sembravano profittevoli (PF 1,4) per il rimbalzo bid/ask. Sul
   contratto liquido il vantaggio sparisce. Lo stesso vale per i backtest MT5 "solo prezzi di
   apertura" o con spread irrealistici.

8. **Sulle prop un vantaggio vero aiuta, ma poco.** Applicando le regole di una 2-step 100k
   (con l'EA che chiude all'80% dei limiti) alla sequenza **reale** dei rendimenti, cioè
   facendo partire una challenge in ogni giorno dello storico, con un vantaggio realistico
   (Sharpe 0,6) si passa nel **25–45%** dei casi, a seconda di dati e rischio, in 2–8 mesi.
   La pura fortuna dà circa il 27%. Il box del 10% è stretto rispetto alle oscillazioni
   normali di una strategia con un vantaggio piccolo. La simulazione a blocchi indicava 54%
   ed era **ottimista**, perché mescola i periodi buoni e cattivi del trend following, che
   invece guadagna a ondate.
9. **L'oro intraday non offre vantaggi semplici.** Ho testato tre ipotesi fissate in anticipo,
   dentro (2021–2025) e fuori campione (dicembre 2025 – ottobre 2026), con i costi.
   - **H1, sessione asiatica long e New York short:** stesso segno nei due periodi, ma non
     significativo.
   - **H2, breakout del range di apertura COMEX:** perde in modo sistematico (t −3,7 dentro,
     −2,8 fuori campione).
   - **H3, momentum intraday:** nessun effetto.

10. **Carry: utile in teoria, non dimostrato sui nostri dati.** L'EA (v1.10) può aggiungere al
    trend un segnale di carry letto dagli swap del broker. Nel test sulle cripto, con il
    funding dei perpetual come carry, la combinazione 70/30 ha reso **meno** del solo trend
    (Sharpe 0,99 contro 1,06). Sulle cripto però carry e trend sono molto legati; la
    letteratura lo trova utile su valute, materie prime e indici. Il funding carry puro
    (long spot + short perpetual) rendeva il 13–27% l'anno nel 2020–2021, ma solo l'1–2%
    nel 2025–2026.

11. **Target piccolo con +1 $ netto: quasi tutte le operazioni vincono, ma il conto perde.**
    Test tick per tick sull'oro (41,9 milioni di scambi, settembre–novembre 2026). Il target
    è pari ai costi reali (0,20 $/oz) più 1 $ netto. Combinazioni provate: 0,01, 0,10 e 1
    lotto; stop da nessuno a 20 $/oz; tre modi d'ingresso (ogni ora, buy + sell insieme, una
    dopo l'altra).
    - **Target fisso a 12 pip (1,20 $ di prezzo).** Con 0,01 lotti sono 0,20 $ di costi e 1 $
      netto; con 0,10 lotti 2 $ di costi e 10 $ netti. Un'operazione ogni ora, nessuno stop:
      1.479 operazioni chiuse, tutte in profitto (+1.479 $ con 0,01 lotti). Altre 15 non si
      sono mai chiuse e al 30 novembre valgono −6.381 $. Equity finale −4.902 $, momento
      peggiore −8.251 $; con 0,10 lotti tutto per 10. Un conto da 1.000 $ con 0,01 lotti (o
      da 10.000 $ con 0,10) si azzera il 23 ottobre
      ([grafico](results/small_tp_metodo.png)).
    - **Senza stop** il 99–99,7% delle operazioni chiude a +1 $ e lo storico mostra solo
      vincite. Con 0,10 lotti: 1.488 operazioni chiuse, tutte in profitto, saldo +1.488 $.
      Intanto le 6 operazioni rimaste aperte valgono −22.546 $, quindi l'equity è a
      −21.058 $ (minimo −33.417 $). Sull'anno intero una sola operazione da 0,10 lotti
      arriva a −11.641 $.
    - **Con lo stop** la percentuale di vincite scende a quella di una moneta,
      stop / (stop + target), e il conto perde ogni mese circa i costi pagati. Con 0,10
      lotti e stop a 5 $: −1.139, −1.722 e −1.903 $ al mese.
    - **Target vicino e stop lontano perdono anche prima dei costi.** Quando l'oro parte in
      una direzione, le operazioni contro restano aperte fino allo stop.
    - **Più operazioni fai, più perdi.** Lo scalping continuo con 0,10 lotti e stop a 5 $
      fa 84.812 operazioni in 3 mesi e perde 317.969 $.
    - Con le regole di una prop, nessuna delle 1.548 challenge simulate passa.

12. **Controbilanciare le operazioni mai chiuse non toglie il rischio: lo sposta.** Sei anni
    di oro a 1 minuto (agosto 2020–novembre 2026), 1.056 combinazioni di valori per i metodi
    usati dagli EA in commercio, con le regole del broker (leva 1:100, chiusura d'ufficio
    sotto il 50% di margine, partenza da 0,01 lotti).
    - **Metodi:** chiusura di gruppo (le vincite pagano le operazioni rimaste aperte), media
      o griglia (altre operazioni contro, tutto chiude dal prezzo medio) e copertura a lotti
      crescenti (zone recovery). Il blocco con lotto uguale congela la perdita, come uno stop.
    - **Senza contrappeso** (target fisso a 12 pip, un'operazione ogni ora): 37.380
      operazioni chiuse, tutte in profitto, ma le 126 mai chiuse valgono −144.229 $.
      Risultato −105.503 $.
    - **Guardando il passato** si trovano valori che guadagnano: i migliori fanno da +17.265 a
      +20.241 $ in sei anni, con 3.391–12.847 $ sul conto nell'anno peggiore. Ma chiusura di
      gruppo e media sono "solo buy" mentre l'oro è più che raddoppiato: con la direzione
      opposta perdono o chiedono molto più capitale.
    - **Scegliendo i valori prima** (i migliori dei due anni precedenti, usati nell'anno
      dopo) il conto si azzera in 3, 4 e 3 anni su 5. Prima di azzerarsi i conti crescono:
      nel 2026 la media passa da 5.390 a 66.381 $ in quattro settimane e si azzera in due
      giorni ([grafico](results/recovery_2026.png)).
    - **Chiudere le perdite sul rimbalzo** (dopo A pip contro, chiudere quando il prezzo
      recupera una parte della perdita massima) fa perdere molto meno: con soglia 100 pip e
      recupero del 50%, −4.774 $ invece di −105.503 $, con 4.822 $ di capitale invece di
      354.607 $. Ma con direzione casuale e target 12 pip tutte le 30 combinazioni di soglia e
      recupero perdono: funziona come uno stop e si perde circa quanto si paga di costi
      (7.500 $). Aspettare il ritorno al prezzo di entrata non serve: restano aperte le
      operazioni che non tornano ([grafico](results/recovery_ritracciamento.png)).

13. **Nessun modo di entrare salva il target piccolo.** Stesso metodo (un'operazione ogni
    ora, target 12 pip, chiusura sul rimbalzo dopo 100 pip contro al 50% di recupero), 18
    regole di ingresso fissate prima dei test più un modello statistico. Le regole sono
    scelte sul 2020-2023 e verificate sul 2024-2026.
    - **Nel 2024-2026 perdono tutte**, e perdono tutte anche sul periodo XAUUSDT, quello con
      i dati più realistici. La migliore del 2020-2023 ("contrarian 1 ora", +4.517 $) fa
      −2.367 $ negli anni dopo.
    - **La quota di vincenti la decidono target e soglia, non l'ingresso:** circa
      100/(100+12) = 89%. Per coprire i costi servirebbe il 90,5%.
    - **I vantaggi del 2020-2023 venivano dai dati.** PAXG era poco scambiato e il prezzo
      rimbalzava avanti e indietro (autocorrelazione negativa), cosa che sul CFD dell'oro non
      succede. Per lo stesso motivo anche i risultati con target piccolo degli studi
      precedenti, sugli anni di PAXG, sono ottimisti.
    - Con 100 pip di target, seguire il trend delle ultime 480 ore batte la direzione casuale
      in tutti i periodi. Sul periodo realistico però fa circa zero (+101 $).
    - L'EA `mt5/TargetPiccolo_Ritracciamento.mq5` usa questa uscita e coincide operazione per
      operazione con la simulazione. Va usato solo in demo
      ([grafico](results/ingressi.png)).

14. **Il trend come allarme riduce le perdite grandi, ma non salva il target piccolo.**
    Stesso metodo; il segnale dell'EA TrendPortfolio (trend a 20-250 giorni) chiude le
    operazioni in perdita quando il trend va contro, oppure si entra solo a favore del trend.
    - **Le 8 varianti fissate prima dei test perdono tutte**, in tutti i periodi.
    - Solo a favore del trend, nel 2024-2026 la peggiore operazione passa da −572 $ a −223 $
      e il calo massimo del conto si dimezza. Sul periodo XAUUSDT però si perde lo stesso:
      −1.238 $ invece di −2.612 $ (0,01 lotti, un anno).
    - L'allarme che chiude appena l'operazione va in perdita sembra il migliore solo per un
      effetto della simulazione: con lo spread vero chiuderebbe subito ogni operazione contro
      il trend pagando il costo ([grafico](results/allerta.png)).

15. **Corretto passo per passo, il target piccolo perde molto meno ma non guadagna sempre.**
    Correzioni fissate prima dei test, una sopra l'altra: solo a favore del trend, niente
    target con uno stop a 100 pip che segue il prezzo, un'operazione alla volta.
    - Risultato: −1.597 $ nel 2021-2023, +1.140 $ nel 2024-2026, +421 $ su XAUUSDT (EA
      attuale: −545, −5.102 e −2.612 $). **Nessuna versione guadagna in tutti e tre i
      periodi:** con l'oro senza direzione (2021-2023) perdono tutte.
    - Si vince il 37% delle operazioni invece dell'89%: il metodo corretto è diventato un
      sistema che segue il trend.
    - **Tenere sempre la posizione nella direzione del trend fa meglio in tutti e tre i
      periodi** (−141, +2.662 e +584 $): è il principio dell'EA TrendPortfolio
      ([grafico](results/correzioni.png)).

16. **Un blocco giornaliero salva il conto, ma il target piccolo continua a perdere.**
    Target 12 pip senza stop; quando le operazioni insieme perdono X $ (perdita aperta oppure
    perdita del giorno) si chiude tutto e si riparte il giorno dopo. X = 10, 25, 50 o 100 $,
    direzione casuale o solo a favore del trend; regole fissate prima dei test.
    - **Il blocco evita il disastro:** senza blocco il conto scende fino a −311.459 $ con
      0,01 lotti; con il blocco scelto non scende mai sotto −3.618 $.
    - **Nessuna delle 18 regole guadagna in tutti e tre i periodi.** Il blocco scelto sul
      2021-2023 (−10 $ di perdita aperta) perde anche dopo: −2.162 $ nel 2024-2026 e −751 $
      su XAUUSDT (direzione casuale).
    - Perché: di 100 operazioni arrivate a −10 $, 98 tornano poi al target, e il blocco
      chiude anche quelle. Si vince 84 volte su 100, ma per stare in pari servirebbe
      vincerne 88 ([grafico](results/blocco.png)).

17. **La copertura doppia non ripara le perdite: le sposta.** Quando un'operazione del
    target piccolo perde D pip si apre un'operazione opposta con il doppio del lotto; le due
    si chiudono insieme in pareggio (A) oppure la copertura ha uno stop a D/2 (B).
    D = 100, 250, 500 o 1000 pip; regole fissate prima dei test.
    - Buy 0,01 + sell 0,02 = sell 0,01: per tornare in pareggio il prezzo deve fare di
      nuovo tutta la strada della perdita, e se torna indietro la perdita raddoppia.
    - **Nessuna delle 16 coperture guadagna in tutti e tre i periodi.** A non chiude mai in
      perdita, ma le coppie restano aperte: solo trend, copertura a 100 pip, il conto scende
      fino a −448.584 $ (senza copertura −156.991 $). Era la migliore sul 2021-2023
      (−1.631 $), poi −116.432 $ nel 2024-2026: i buy coperti erano diventati sell mentre
      l'oro saliva.
    - B perde meno ma perde sempre, e non fa meglio di uno stop semplice
      ([grafico](results/copertura.png)).

18. **Una pausa oraria non salva il target piccolo.** Nella fascia oraria scelta (ora
    italiana) il sistema non apre niente e chiude tutto quello che è aperto. 144 fasce
    (inizio a ogni ora, lunghe da 1 a 8 ore), direzione casuale o solo a favore del trend;
    regole fissate prima dei test.
    - Le operazioni che restano incastrate nascono a tutte le ore: dal 4% delle operazioni
      aperte alle 21 all'8% di quelle aperte alle 16 (notizie e apertura americana).
    - **Nessuna delle 144 fasce guadagna in tutti e tre i periodi.** La migliore sul
      2021-2023 solo a favore del trend (pausa dalle 9 alle 17) perde −281, −252 e −1.078 $.
    - La pausa toglie il disastro (giorno peggiore −289 $ invece di −12.586 $), ma si vince
      il 93,1% delle volte e per stare in pari servirebbe il 93,3%
      ([grafico](results/fasce.png)).

19. **Piccole senza stop insieme al trend: il conto salta.** Conto nuovo da 10.000 $ in ogni
    periodo, leva 1:100; piccole senza stop più una posizione nella direzione del trend con
    un lotto 2, 5 o 10 volte più grande; lotti fissi oppure 0,01 ogni 10.000 $ di conto.
    - **Nessuna delle 24 combinazioni** finisce sopra i 10.000 $ in tutti e tre i periodi
      senza conti saltati. Le scelte sul 2021-2023 saltano dopo: con la direzione casuale
      20 conti su 20 nel 2024-2026, solo a favore del trend su XAUUSDT (novembre 2026).
    - Le piccole senza stop con la direzione casuale guadagnavano l'85% nel 2021-2023 (l'oro
      è rimasto tra 1.602 e 2.088 $); nel 2024-2026, con l'oro in salita, saltano tutti i 20
      conti.
    - **I lotti che crescono ingrandiscono anche le discese:** solo trend x10, il conto va da
      10.000 a 130.492 $ (29/01/2026, oro al massimo) e poi scende fino a 22.389 $; con le
      piccole arriva a 324.046 $ e salta il 23/03/2026. Con i lotti fissi il trend x10 finisce
      a 36.761 $ ([grafico](results/combinata.png)).
    - Il trend da solo sull'oro (x10, lotti fissi): −14% nel 2021-2023, +268% nel 2024-2026.

20. **I prelievi salvano i soldi già presi, ma non rendono buono il metodo.** Le prove del
    punto 19 con un prelievo il primo di ogni mese: tutto il guadagno sopra i 10.000 $
    versati, oppure metà del guadagno nuovo. Conta il totale: soldi prelevati + soldi
    rimasti nel conto; se il conto salta, i prelievi restano.
    - Con i prelievi non si perde tutto: la linea nera del punto 19 (piccole + trend x10,
      lotti che crescono) nel 2024-2026 finisce a 38.819 $ prelevando tutto, invece di 1.239 $.
    - Ma nel 2021-2023 perde uguale (9.155 $: il conto non salta, prelevare sposta solo i
      soldi in tasca) e dal 15/12/2025 il conto salta a marzo 2026: totale 6.140 $.
    - Con meno soldi nel conto si salta prima: il trend x10 da solo, prelevando tutto il
      guadagno, salta il 24/03/2026; senza prelievi non salta mai.
    - **Nessuna delle 48 prove** (24 combinazioni, 2 regole di prelievo) ha il totale sopra i
      10.000 $ in tutti e tre i periodi ([grafico](results/prelievi.png)).

21. **Su 16 simboli il target piccolo non funziona da nessuna parte; il trend, dopo gli
    swap, fa circa zero.** Prezzi veri del broker a 1 minuto dal 2021 al 2026 (oro, argento,
    petrolio, 6 indici e 7 valute), salvati con lo script `EsportaDati.mq5`, con lo spread e
    gli swap veri del conto di oggi; regole fissate prima dei test.
    - **Target piccolo (6 volte lo spread, stop 8 volte il target, un'operazione ogni ora):
      0 simboli su 16** guadagnano in tutti e due i periodi, né con la direzione casuale né a
      favore del trend, né con il target a 3 o 12 volte lo spread. Si vince dall'86,5% al
      90,4% delle operazioni; per pareggiare servirebbe dal 90,6% al 95,1%.
    - Prima dei costi il guadagno medio per operazione va dal −45% al +35% dello spread: il
      prezzo non torna indietro abbastanza da pagarlo.
    - **L'EA TrendPortfolio sugli stessi simboli** (15: il Nasdaq esportato è un future),
      conto da 10.000 $ dal 16/03/2022 al 09/12/2026: 12.515 $ prima dei costi, 9.724 $ con
      lo spread e gli swap di oggi (calo massimo −20%). Gli swap costano circa 476 $ l'anno.
    - **Con 10.000 $ molti lotti minimi sono troppo grandi:** con i lotti veri l'EA tiene
      l'oro in posizione solo il 5% dei giorni e US30 mai, e finisce a 10.184 $. Con conti da
      25.000 a 250.000 $ apre le posizioni giuste e finisce tra −3% e −5%.
    - Tenere solo i 7 simboli in guadagno nel 2022-2023 non aiuta: −4,3% nel 2024-2026,
      contro +0,2% di tutti insieme ([grafico](results/simboli.png)).

22. **Su 38 mercati, con i costi veri, l'EA di tendenza dal 2018 perde.** L'EA TrendPortfolio,
    senza cambiare niente, su 15 indici, oro, argento, platino e 20 coppie di valute del
    broker, con barre da 1 ora dal 2007 (per quasi tutti i CFD, non le valute, una sola barra
    al giorno fino al 20/11/2018). Regole fissate prima di avere i dati, con tre modifiche
    decise prima di guardare i risultati.
    - **+2,8% l'anno dal 2008 al 2017, −3,1% l'anno dal 2018 a oggi** (rischio 8%, conto da
      100.000 $). Probabilità che il guadagno 2018-2026 non sia fortuna: 13% (serve il 95%).
      Calo massimo 33%.
    - **Dal 2018 la tendenza dei prezzi non rende quasi più:** prima dei costi +294 $ l'anno su
      100.000 $ (fino al 2017: +6.300 $). Spread e swap, tolti i dividendi, costano 3.891 $
      l'anno. Anche senza nessun costo il 2018-2026 fa solo +1,1% l'anno.
    - Nessuna delle 9 prove supera la regola: né con rischio 4% o 12%, né con i titoli di
      stato, né con i 14 mercati dello studio di prima (+2,6% e +0,3% l'anno).
    - Per gli indici il CFD sui futures costa meno di quello a pronti (solo a pronti: +2,4% e
      −3,6% l'anno). Il suo costo è simulato (tasso + 0,5 punti, dividendi, uno spread a ogni
      scadenza), perché i cambi di contratto trovati nei dati non tornano con le scadenze vere.
    - Fuori: petrolio WTI e Brent (il costo di tenerli dipende dalla curva dei futures, che nel
      passato non si conosce), Nasdaq 100 e Singapore (un errore dello script di esportazione,
      ora corretto).
    - Regole all'inizio di [`research/largo.py`](research/largo.py)
      ([grafico](results/largo.png)).

23. **Il carry delle valute non passa la regola.** L'EA tiene ogni coppia solo dal lato in
    cui lo swap si incassa, con più peso dove si incassa di più rispetto a quanto si muove il
    prezzo. 19 coppie del broker, stessi dati e costi del punto 22, regole fissate prima di
    simulare.
    - **−4,5% l'anno dal 2008 al 2017, +3,1% l'anno dal 2018 a oggi** (rischio 8%, conto da
      100.000 $). Probabilità che il guadagno 2018-2026 non sia fortuna: 91% (serve il 95%).
      Calo massimo 43%, soprattutto nel 2008 (−21,8%) e nel 2015 (−23,5%).
    - Gli swap incassati valgono circa 2.000-2.500 $ l'anno su 100.000 $. Fino al 2017 però le
      valute tenute hanno perso di più nel prezzo (−5.772 $ l'anno); dal 2018 quasi niente
      (−276 $ l'anno).
    - Con rischio 4% o 12% e con lo spread doppio il risultato non cambia: 90-91%.
    - L'EA come gira dal vivo (tendenza 70% + carry 30% sulle valute) fa +1,1% e −2,4% l'anno,
      contro +2,8% e −3,1% senza carry: il carry non lo aiuta.
    - Regole all'inizio di [`research/carry.py`](research/carry.py)
      ([grafico](results/carry.png)).

24. **Tante idee con gestione aggressiva: sulla carta miliardi, nella realtà una sola idea
    regge.** 4.500 idee (312.810 varianti) sulle barre da 1 minuto dei 16 simboli: entrate a
    orario fisso, rotture e finte rotture di 14 fasce orarie, movimenti forti; fino al 75% del
    conto a operazione con leva 1:1000. Scelta sul 2021-2023, verifica sul 2024-2026, controllo
    sul passato con le barre da 1 ora dal 2007.
    - **Sulla carta 100 € diventano miliardi in tre anni**, ma sono errori dei dati o fortuna:
      delle 61 idee che passano la verifica (per fortuna ne passerebbero circa 20), 7 dipendono
      dal primo prezzo (entrando 1-5 minuti dopo il guadagno sparisce), 7 sono solo la spinta
      del mercato, 14 sono smentite dal passato, 26 non si possono controllare.
    - **Una sola idea è confermata in 20 anni**: su USDJPY comprare quando il prezzo supera il
      massimo della notte asiatica (01-10 del server), stop a metà dell'ampiezza, target 5
      volte lo stop, chiusura alle 23:30. In media +0,17 R a operazione, circa 93 operazioni
      l'anno, in guadagno anche negli anni in cui USDJPY scendeva.
    - **Con il 5% di rischio a operazione** l'anno tipico fa +59%, il peggiore −44%, calo
      massimo 78%; per guadagnare 2.000 € al mese servono circa 13 anni. **Con il 20% il conto
      si azzera nel 95% dei casi.**
    - Aggiungendo 5 idee deboli i 2.000 € al mese arrivano in 5-8 anni, ma con cali del
      71-93%, e le idee deboli potrebbero essere fortuna.
    - **Una crescita del 70-80% al giorno non esce da nessuna delle 4.500 idee.**
    - Regole all'inizio di [`research/fabbrica.py`](research/fabbrica.py)
      ([grafico](results/fabbrica.png)).

25. **Operazioni di più giorni: una decina di idee reggono, insieme fanno circa +60-80%
    l'anno con il 2% a operazione.** 874 idee (76.590 varianti) da 1 a 10 giorni: RSI a 2
    giorni, IBS, serie di chiusure, rotture dei massimi e minimi, giorni forti, giorni della
    settimana, fine mese. Barre da 1 ora dal 2007 (per indici, oro e petrolio il broker ha una
    sola barra al giorno fino al 2018, quindi restano valute e argento). Scelta sul
    2007-2017, verifica sul 2018-2026.
    - Passano 22 idee (per fortuna circa 12): 9 sono solo la spinta del mercato, 3 erano
      deboli prima, **10 reggono**: 9 comprano USDJPY, USDSEK, USDCAD, USDZAR o GBPUSD dopo
      un calo, o vendono EURGBP dopo un rialzo; una segue i giorni forti di USDCHF.
    - Insieme fanno circa 280 operazioni l'anno: **con il 2% a operazione anno tipico +82%,
      anno peggiore −27%, calo massimo 67%, 2.000 € al mese in circa 11 anni**.
    - Con gli swap del passato (tassi di allora) ne reggono 9: anno tipico +63%, calo massimo
      65%, 2.000 € al mese in circa 14 anni.
    - Regole all'inizio di [`research/giorni.py`](research/giorni.py).

26. **Il paniere: tutte le idee che reggono sullo stesso conto.** Le 9 idee di più giorni e
    l'idea USDJPY dentro la giornata (2 varianti) insieme, dal 2007: circa 450 operazioni
    l'anno, in media +0,12 R, t = 10,3. Le idee simili tra loro si dividono il rischio.
    - **Con il 2% a operazione: anno tipico +97%, anno peggiore −35%, calo massimo 60%**;
      100 € messi a inizio anno dopo 5 anni diventano circa 3.400 € (nel caso peggiore 274 €);
      2.000 € al mese in circa 10 anni. Con il 3%: anno tipico +155%, calo massimo 77%, 7 anni.
    - Il freno (metà rischio quando il conto è più del 25% sotto il massimo) toglie i danni
      peggiori: con il 4% e il freno anno tipico +117%, anno peggiore −25%, 7 anni. Un tetto
      di 3 operazioni aperte invece frena troppo (+22% l'anno con il 2%).
    - Negli anni di verifica (2018-2026) con il 2% nessun anno in perdita (il peggiore +14%).
    - **Se metà del guadagno fosse fortuna**, con il 2% l'anno tipico scende a +37% con un calo
      del 79%.
    - **Con 100 € serve un conto cent**: su un conto standard il lotto minimo di un'operazione di
      più giorni rischia fino a 18 € e il conto si azzera in 9 partenze su 16; per il 2% su un
      conto standard servono circa 1.400 €.
    - Regole all'inizio di [`research/portafoglio.py`](research/portafoglio.py)
      ([grafico](results/portafoglio.png)).

27. **Le idee dentro la giornata con 20 anni di storia: 16 reggono.** Le famiglie della
    fabbrica (orari fissi, rotture e finte rotture di fasce orarie, movimenti forti) sulle
    barre da 1 ora: 9.178 idee (604.830 varianti) su 38 mercati. Valute e argento: scelta
    sul 2007-2017, verifica sul 2018-2026; indici, oro, petrolio e platino (barre da 1 ora
    solo dal 2019): scelta sul 2019-2022, verifica sul 2023-2026.
    - **La prima prova aveva un errore**: 76 idee "reggevano", quasi tutte vendite chiuse
      alle 23:59. A quell'ora il broker allarga lo spread per il cambio di giornata e il
      prezzo delle barre scende per finta (in media 1,2 spread, in 18 mercati su 19), poi
      risale dopo la mezzanotte. Corretto (uscita alle 23:00, chi vende paga lo spread
      dell'uscita, niente ingressi prima delle 03:00) e rifatto tutto. Le idee del paniere
      (punto 26) con il costo corretto cambiano pochissimo.
    - Passano 92 idee (per fortuna circa 15): 18 sono la spinta del mercato, 22 erano deboli
      nella scelta, 36 dipendono da cosa succede dentro la barra da 1 ora, **16 reggono**:
      8 su USDJPY e GBPJPY (comprare la rottura del mattino asiatico o europeo, seguire il
      movimento del mattino), 4 sull'oro e 4 sul Nikkei (verificate solo sul 2023-2026).
    - Insieme, con le idee simili che si dividono il rischio (9 gruppi), circa 2.400
      operazioni l'anno: **con l'1% a operazione anno tipico +92%, anno peggiore −29%, calo
      massimo 55%**; con il 2% anno tipico +199% ma calo massimo 81%.
    - Regole all'inizio di [`research/ore.py`](research/ore.py) ([grafico](results/ore.png)).

28. **Le idee di più giorni su indici, oro e petrolio: 8 reggono.** Le idee del punto 25 sui
    18 mercati che fino al 2018 hanno una sola barra al giorno (si entra e si esce al primo
    prezzo del giorno): 811 idee, scelta fino al 2017, verifica sul 2018-2026, sempre da
    pessimisti dentro le barre, swap del passato.
    - Passano 23 idee (per fortuna circa 6): 6 sono la spinta del mercato, 8 erano deboli
      nella scelta, 1 vive dello swap del petrolio di oggi (che è a favore di chi compra, ma
      nel passato è cambiato), **8 reggono**: 5 comprano petrolio (rotture dei massimi di 20 e
      55 giorni, il mercoledì), 2 comprano un indice europeo dopo il minimo di 20 giorni, 1
      compra oro il venerdì.
    - Insieme (7 gruppi), circa 250 operazioni l'anno: **con l'1% a operazione anno tipico
      +37%, anno peggiore −12%, calo massimo 43%**; con il 2% +62% e calo massimo 68%.
    - Regole all'inizio di [`research/giorni_b.py`](research/giorni_b.py)
      ([grafico](results/giorni_b.png)).

29. **Il paniere grande: 35 idee sullo stesso conto.** Le 11 idee del punto 26, le 16 del
    punto 27 e le 8 del punto 28 insieme, con le operazioni dei loro studi: 61.194
    operazioni dal 2007, oggi circa 4.200 l'anno (circa 17 per giorno di borsa), in media
    +0,083 R, t = 16,9. Nessuna idea nuova e nessuna scelta nuova; regole fissate prima.
    - Come negli studi cresce moltissimo (0,5% a operazione: anno tipico +88%, calo massimo
      31%), **ma il vantaggio è piccolo e dipende dai costi**: con i costi doppi (uno spread
      in più a ogni operazione) la media scende a +0,059 R; rifacendo anche le uscite da
      pessimisti (dentro ogni barra da 1 ora prima lo stop) a +0,045 R.
    - **Le barre da 1 minuto danno ragione allo studio**: dal 2021, sulle 15 idee delle ore
      dove ci sono (USDJPY, oro, Nikkei), +0,084 R con le barre da 1 minuto, +0,086 R con le
      barre da 1 ora come nello studio, +0,071 R da pessimisti. Per le conclusioni uso i
      costi doppi.
    - **Con i costi doppi e lo 0,5% a operazione: anno tipico +58%, anno peggiore −12%,
      calo massimo 38%**; 100 € messi a inizio anno dopo 5 anni diventano circa 1.400 €
      (nel caso peggiore 261 €); 2.000 € al mese in circa 12 anni. Con l'1%: anno tipico
      +126%, calo massimo 64%, 6 anni.
    - Solo negli anni di verifica (dal 2018), costi doppi: con lo 0,5% anno tipico +108% e
      calo massimo 33%; con l'1% +264% e calo massimo 57%. Se metà del guadagno fosse
      fortuna, con lo 0,5%: +55% negli anni di verifica, +24% su tutti gli anni (calo 63%).
    - **Il guadagno viene da pochi mercati**: USDJPY 34% (quasi tutto negli anni in cui è
      salito), oro 15%, Brent 14%, WTI 12%. Molte idee comprano soltanto.
    - **Con 100 € serve un conto cent con tutti questi mercati**: con lo 0,5% su un conto
      standard il lotto minimo fa rischiare all'operazione tipica lo 0,8% del conto invece
      dello 0,2% del conto cent, e 7 partenze su 16 si azzerano.
    - Una crescita del 70-80% al giorno non c'è nemmeno qui: con il 3% a operazione e i
      costi doppi l'anno tipico è +299% con un calo massimo del 99%.
    - Regole all'inizio di [`research/portafoglio.py`](research/portafoglio.py) (punti F, G
      e G5) ([grafico](results/paniere_grande.png)).
    - **L'EA `PaniereGrande` fa le stesse operazioni degli studi** (guida in
      [`mt5/LEGGIMI_PaniereGrande.md`](mt5/LEGGIMI_PaniereGrande.md)): un solo grafico per
      le 35 idee, stop e target sul server, uscite a tempo dall'EA. In un simulatore sulle
      barre da 1 ora vere dal 2021, 24.878 operazioni degli studi su 24.879 sono identiche
      nell'EA (ingresso, prezzi, uscita, lotto); le poche altre hanno una spiegazione. Prima
      dei soldi veri vanno fatti lo Strategy Tester di MT5 e qualche settimana in demo.
30. **Il paniere grande su un conto prop da 100.000 a due fasi.** Le operazioni del punto 29
    con i costi doppi, nel loro ordine vero, su un conto con regole tipo FTMO (obiettivo +10%
    e poi +5%, perdita del giorno 5%, perdita massima 10%), valutato ora per ora con le
    perdite aperte al prezzo peggiore di ogni ora. Rischio fisso sul saldo iniziale; una
    partenza per ogni giorno dal 2010.
    - **Le due fasi con lo 0,25% a operazione si passano 74 volte su 100**, in mediana in 109
      giorni (9 volte su 10 in meno di 187). Con le partenze dal 2023, gli anni di verifica di
      tutte le idee, 100 volte su 100. In alcuni anni è difficile: con le partenze del 2014,
      2015 e 2018 solo da 24 a 37 volte su 100.
    - **Il conto finanziato con lo 0,1% a operazione non si è mai perso in 12 mesi**, ma con le
      partenze del 2018 e 2019 è sceso fino al −9,3% (il limite è −10%). Si preleva in media il
      14,4% del conto all'anno (dal 2023 il 19,1%): con l'80% al trader circa 960 € al mese
      per 100.000 (dal 2023 circa 1.270 €). Per 2.000-3.000 € al mese servono 2-3 conti, che
      però vanno su e giù insieme. Con lo 0,15% si preleva il 21%, ma il conto si perde 14
      volte su 100.
    - **L'EA ha una difesa per le prop** (`InpPropSaldo`): chiude tutto a −4% nel giorno e
      riparte il giorno dopo; chiude tutto e si ferma a −9,5% e all'obiettivo. Nei numeri
      cambia poco, perché le perdite del paniere sono lente; serve contro i crolli veloci e
      gli slittamenti. Nel simulatore dell'EA scatta sempre al momento giusto, anche con i
      riavvii.
    - **Margine:** nei giorni pieni le posizioni aperte valgono fino a 6,4 volte il conto con
      lo 0,1% a operazione. Con la leva bassa delle prop va controllato sul conto vero.
    - **Prova a una fase sola** (aggiunta dopo, su domanda: perdita del giorno 3%, perdita
      massima che sale con il saldo più alto, regola del 50% sul giorno migliore, il 90% al
      trader): con lo 0,2% a operazione si passa 80 volte su 100, come con le due fasi, ma in
      88 giorni invece di 148. Con rischi più alti va peggio delle due fasi (con lo 0,4%: 47
      volte su 100 invece di 62). Nel conto finanziato con lo 0,1% non si è mai perso: circa
      1.010 € al mese per 100.000. L'EA va impostato con la difesa del giorno al 2,5%.
    - **L'EA controlla da solo la regola del giorno migliore** (`InpPropCostanza`, aggiunto
      dopo): all'obiettivo legge la storia del conto e, se un giorno vale troppo, continua a
      operare; si ferma appena la regola è rispettata. Nel simulatore dell'EA si ferma sempre al
      primo momento giusto, anche con i riavvii. Nella guida obiettivo e regola hanno un piccolo
      margine per le commissioni d'uscita (+10,2% e 48%): con lo 0,2% si passa 80 volte su 100
      in 90 giorni.
    - Regole all'inizio di [`research/paniere_prop.py`](research/paniere_prop.py), scritte
      dopo prove veloci con le stesse misure; il −9,5% dell'EA è stato scelto dopo aver visto
      che il −9% fermava conti che non si sarebbero rotti
      ([grafico](results/paniere_prop.png)).

Dettagli e tabelle: [`results/propsim_results.md`](results/propsim_results.md),
[`results/trend_carry.md`](results/trend_carry.md),
[`results/funding_carry.md`](results/funding_carry.md),
[`results/prop_portfolio.md`](results/prop_portfolio.md),
[`results/gold_intraday.md`](results/gold_intraday.md),
[`results/trend_portfolio_ea_logic.md`](results/trend_portfolio_ea_logic.md),
[`results/gold_experiments.md`](results/gold_experiments.md),
[`results/trend_following.md`](results/trend_following.md),
[`results/hybrid_risk.md`](results/hybrid_risk.md),
[`results/news_straddle.md`](results/news_straddle.md),
[`results/small_tp.md`](results/small_tp.md),
[`results/recovery.md`](results/recovery.md),
[`results/ingressi.md`](results/ingressi.md),
[`results/allerta.md`](results/allerta.md),
[`results/correzioni.md`](results/correzioni.md),
[`results/blocco.md`](results/blocco.md),
[`results/copertura.md`](results/copertura.md),
[`results/fasce.md`](results/fasce.md),
[`results/combinata.md`](results/combinata.md),
[`results/prelievi.md`](results/prelievi.md),
[`results/simboli.md`](results/simboli.md),
[`results/largo.md`](results/largo.md),
[`results/carry.md`](results/carry.md),
[`results/fabbrica.md`](results/fabbrica.md),
[`results/giorni.md`](results/giorni.md),
[`results/portafoglio.md`](results/portafoglio.md),
[`results/ore.md`](results/ore.md),
[`results/giorni_b.md`](results/giorni_b.md),
[`results/paniere_grande.md`](results/paniere_grande.md),
[`results/paniere_prop.md`](results/paniere_prop.md).

![passaggio vs edge](results/propsim_pass_vs_edge.png)

## Contenuto

| Cartella | Cosa fa |
|---|---|
| `propsim/` | Simulatore Monte Carlo di challenge e conti finanziati, a singoli trade o con i rendimenti giornalieri di una strategia (`portfolio.py`). Gestisce floor statico, trailing di fine giornata o intraday (con MFE dei trade), perdita giornaliera, giorni minimi, consistenza, payout, split, fee, abbonamenti e attivazione. È verificato contro i risultati teorici. |
| `validation/` | Dice se un backtest prova qualcosa: PSR, **Deflated Sharpe** (corregge per il numero di varianti provate), track record minimo, PBO/CSCV, bootstrap a blocchi e drawdown Monte Carlo. Include un lettore di CSV e degli export "Deals/Affari" di MT5. `oos_monitor` traccia le rette PROMUOVI/FERMA del test sequenziale (SPRT) per il periodo dopo il sigillo. |
| `research/` | Esperimenti sull'oro (ingressi casuali, regimi, progressione dei lotti, ipotesi intraday), trend following giornaliero, straddle sulle notizie, target piccolo tick per tick (`small_tp.py`), modi per controbilanciare le operazioni mai chiuse (`recovery.py`), regole di ingresso per il target piccolo (`ingressi.py`), il trend come allarme per il target piccolo (`allerta.py`), le correzioni passo per passo del target piccolo (`correzioni.py`), il blocco giornaliero sul target piccolo (`blocco.py`), la copertura con lotto doppio delle operazioni in perdita (`copertura.py`), la pausa oraria sul target piccolo (`fasce.py`), piccole senza stop e trend sullo stesso conto con lotti che crescono (`combinata.py`), i prelievi ogni mese sulle stesse prove (`prelievi.py`), il target piccolo e il trend sui 16 simboli del broker con spread e swap veri (`simboli.py`), l'EA su 38 mercati con barre da 1 ora dal 2007 e regole fissate prima dei dati (`largo.py`), il carry delle valute con gli stessi dati (`carry.py`), 4.500 idee sui 16 simboli con gestione aggressiva e i controlli sul primo prezzo e sul passato (`fabbrica.py`), 874 idee di più giorni sulle valute dal 2007 (`giorni.py`), tutte le idee che reggono sullo stesso conto con modi diversi di gestire il rischio, e il paniere grande con le 35 idee, i costi doppi e la prova sulle barre da 1 minuto (`portafoglio.py`), il paniere grande su un conto prop a due fasi valutato ora per ora (`paniere_prop.py`), 9.178 idee dentro la giornata sulle barre da 1 ora dal 2007 (`ore.py`), 811 idee di più giorni su indici, oro e petrolio (`giorni_b.py`), le aperture forti dei 16 titoli americani di un video (`aperture.py`: regole fissate, si aspettano i dati), la versione Python di riferimento della logica dell'EA (`trend_portfolio.py`) e il lettore dei file salvati in MT5 dallo script di esportazione (`mt5data.py`). |
| `mt5/` | **EA per MetaTrader 5** `TrendPortfolio_PropGuard.mq5`: portafoglio trend following multi-strumento con volatilità obiettivo e protezione delle regole prop. Guida in italiano in [`mt5/LEGGIMI.md`](mt5/LEGGIMI.md). C'è anche `TargetPiccolo_Ritracciamento.mq5` (target piccolo con chiusura delle perdenti sul rimbalzo, solo per prove in demo; guida in [`mt5/LEGGIMI_TargetPiccolo.md`](mt5/LEGGIMI_TargetPiccolo.md)) e lo script `EsportaDati.mq5`, che salva i prezzi (barre da 1 minuto, 1 ora o 1 giorno) e i costi veri dei simboli scritti in un elenco; la prima esportazione (16 simboli, barre da 1 minuto) è usata nel punto 21, la seconda (barre da 1 ora dal 2007) servirà al punto 22 (guida in [`mt5/LEGGIMI_EsportaDati.md`](mt5/LEGGIMI_EsportaDati.md)). Lo script `EsportaSecondi.mq5` ricava dai tick le barre da 1 secondo di un simbolo, per studiare lo scalping di pochi secondi (guida in [`mt5/LEGGIMI_EsportaSecondi.md`](mt5/LEGGIMI_EsportaSecondi.md)). `PaniereGrande.mq5` segue le 35 idee del paniere grande (punto 29) sullo stesso conto, con una difesa per i conti prop (punto 30) (guida in [`mt5/LEGGIMI_PaniereGrande.md`](mt5/LEGGIMI_PaniereGrande.md)). In `mt5/tools/` ci sono il controllo di sintassi con g++, tre mini-simulatori che eseguono la logica degli EA e la confrontano con Python (quello del paniere grande con le funzioni degli studi, operazione per operazione) e un finto terminale che controlla i file scritti dallo script di esportazione. |
| `data/` | Downloader dell'archivio pubblico Binance (`data.binance.vision`): candele, funding e tick (scambi aggregati). `fred.py` scarica i tassi d'interesse storici dall'archivio pubblico FRED e scrive `tassi.csv`, l'unico file di dati nel repository (serve al punto 22). Gli altri dati scaricati non vengono versionati. |
| `results/` | Tabelle e grafici generati. |
| `tests/` | 257 test: le simulazioni coincidono con la teoria, ad esempio D/(D+T) ed e^(−T/D); gli EA hanno la stessa logica della versione Python (quelli del target piccolo e del paniere grande operazione per operazione) e le protezioni funzionano. |

## Uso

```bash
cd trading-research
pip install -r requirements.txt
python -m pytest                                   # 257 test

# dati (oro: PAXG e XAUUSDT perpetual; cripto giornaliere)
python -m data.binance --market um   --symbol XAUUSDT  --interval 1m --start 2025-12 --end 2026-11
python -m data.binance --market spot --symbol PAXGUSDT --interval 1m --start 2020-08 --end 2026-10
python -m data.binance --market spot --symbol BTCUSDT  --interval 1d --start 2017-08 --end 2026-10

python -m propsim.run_scenarios                    # tabelle prop  -> results/propsim_results.md
python -m research.gold_experiments                # oro           -> results/gold_experiments.md
python -m research.trend_following                 # trend         -> results/trend_following.md
python -m research.trend_portfolio                 # logica EA     -> results/trend_portfolio_ea_logic.md
python -m research.gold_intraday                   # oro intraday  -> results/gold_intraday.md
python -m propsim.portfolio                        # prop + trend  -> results/prop_portfolio.md
python mt5/tools/ea_logic_test.py                  # EA vs Python (con e senza carry) e protezioni
python mt5/tools/make_ftmo_variant.py              # rigenera la versione FTMO dall'EA principale
python -m research.funding_carry                   # funding carry cripto -> results/funding_carry.md
python -m research.recovery                         # controbilanciare -> results/recovery.md
python -m research.ingressi                         # regole di ingresso -> results/ingressi.md
python -m research.allerta                          # trend come allarme -> results/allerta.md
python -m research.correzioni                       # correzioni passo per passo -> results/correzioni.md
python -m research.blocco                           # blocco giornaliero -> results/blocco.md
python -m research.copertura                        # copertura con lotto doppio -> results/copertura.md
python -m research.fasce                            # pausa oraria -> results/fasce.md
python -m research.combinata                        # piccole + trend sullo stesso conto -> results/combinata.md
python -m research.prelievi                         # prelievi ogni mese -> results/prelievi.md
MT5_DATI=/cartella/dei/file python -m research.simboli   # 16 simboli dai file di EsportaDati -> results/simboli.md
python -m data.fred                                 # tassi d'interesse storici -> data/tassi.csv
MT5_H1=/cartella/dei/file python -m research.largo  # EA su 38 mercati, barre da 1 ora -> results/largo.md
MT5_H1=/cartella/dei/file python -m research.carry  # carry delle valute, stessi dati -> results/carry.md
MT5_DATI=/cartella/1m FABBRICA_CACHE=/cartella/lavoro MT5_H1=/cartella/1h python -m research.fabbrica  # 4.500 idee -> results/fabbrica.md
FABBRICA_CACHE=/cartella/lavoro MT5_H1=/cartella/1h python -m research.giorni  # 874 idee di più giorni -> results/giorni.md
MT5_DATI=/cartella/1m FABBRICA_CACHE=/cartella/lavoro MT5_H1=/cartella/1h python -m research.portafoglio  # il paniere -> results/portafoglio.md
MT5_DATI=/cartella/1m FABBRICA_CACHE=/cartella/lavoro MT5_H1=/cartella/1h python -m research.portafoglio grande  # il paniere grande (35 idee) -> results/paniere_grande.md
FABBRICA_CACHE=/cartella/lavoro MT5_H1=/cartella/1h python -m research.paniere_prop  # il paniere grande su un conto prop -> results/paniere_prop.md
FABBRICA_CACHE=/cartella/lavoro MT5_H1=/cartella/1h python -m research.ore      # 9.178 idee dentro la giornata sulle barre da 1 ora -> results/ore.md
FABBRICA_CACHE=/cartella/lavoro MT5_H1=/cartella/1h python -m research.giorni_b # 811 idee di più giorni su indici, oro e petrolio -> results/giorni_b.md
MT5_AZIONI=/cartella/dei/file python -m research.aperture  # aperture forti dei 16 titoli -> results/aperture.md
python mt5/tools/ea_ritracciamento_test.py         # EA target piccolo vs Python, operazione per operazione
python mt5/tools/esporta_test.py                   # script EsportaDati nel finto terminale: file identici ai dati
FABBRICA_CACHE=/cartella/lavoro MT5_H1=/cartella/1h python mt5/tools/ea_paniere_test.py  # EA del paniere grande vs studi, operazione per operazione

# verdetto su un TUO backtest (CSV con colonna profitto + data di chiusura)
python -m validation.analyze --csv i_miei_trade.csv --trials 200 --cost-per-trade 0.3

# dopo aver sigillato una strategia: rette PROMUOVI/FERMA decise prima (test sequenziale)
python -m validation.oos_monitor --dev pnl_giornaliero_sviluppo.csv --oos pnl_giornaliero_nuovo.csv
```

### Simulare la propria prop e la propria strategia

```python
from propsim.rules import PhaseRules, FundedRules, FirmRules, Strategy, with_expectancy
from propsim.engine import simulate_firm

mia_prop = FirmRules(
    name="La mia prop 50k", account_size=50_000, fee=300,
    phases=(PhaseRules(profit_target=0.08, max_loss=0.08, daily_loss=0.04, min_trading_days=3),),
    funded=FundedRules(max_loss=0.08, daily_loss=0.04, profit_split=0.8, payout_every_days=14),
)
# aspettativa per trade in R (netta), rischio per trade, trade al giorno
strategia = with_expectancy("mio sistema", 0.03, reward_risk=1.5, risk_per_trade=0.005, trades_per_day=4)
print(simulate_firm(mia_prop, strategia, n=20_000).summary())

# oppure ricampionando gli R reali dei propri trade
strategia_reale = Strategy(name="R reali", r_samples=[1.2, -1, -1, 2.5, 0.4, -1], risk_per_trade=0.005)  # i tuoi R
```

## Protocollo per non ingannarsi

1. **Ipotesi prima dei dati.** Scrivi perché la strategia dovrebbe guadagnare e contro chi.
   Se non lo sai spiegare, probabilmente stai adattando il rumore.
2. **Conta i tentativi.** Ogni parametro, filtro, modello o versione provata (anche quelle
   scartate) entra nel `--trials` del Deflated Sharpe.
3. **Costi realistici o peggiori.** Spread reale, commissioni, slippage e latenza, e un test
   con costi raddoppiati. Se il vantaggio per trade è dello stesso ordine dei costi, è fragile.
4. **Dati di qualità.** Tick reali o 1 minuto liquido; mai "solo prezzi di apertura" con stop
   e target intrabar.
5. **Confronta col caso.** Lo stesso sistema con ingressi casuali, stesse uscite e stesso
   dimensionamento: deve fare nettamente meglio.
6. **Sigilla e aspetta.** Fissa le regole, poi lascia girare sui dati nuovi senza toccare
   nulla. Decidi prima le soglie di promozione e di stop con `validation.oos_monitor`; per
   una stima della durata usa `min_track_record_length`.
7. **Niente martingala, griglie o medie di carico.** Non cambiano l'aspettativa: spostano il
   rischio nella coda, dove il backtest non lo vede.

## Limiti

I preset delle prop sono **approssimazioni** di regolamenti tipici e vanno verificati sul
sito ufficiale. Il modello presume che i payout vengano pagati, che lo stile non venga
contestato e che la prop resti solvibile. PAXG è un proxy dell'oro (24/7, liquidità
diversa). I risultati cripto 2020–2021 riflettono un mercato eccezionale. Lo studio sui 16
simboli usa gli spread e gli swap di oggi per tutti gli anni. Anche lo studio largo usa gli
spread di oggi (con una prova a spread doppio) e dividendi medi degli indici, e simula il costo
del CFD sui futures degli indici. Nulla qui è un
consiglio finanziario.
