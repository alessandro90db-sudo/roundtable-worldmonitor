# L'EA TrendPortfolio su 38 mercati, dal 2008 a oggi, con i costi veri

Dati veri del broker: barre da 1 ora dal 2007 al 10/12/2026 (per quasi tutti i CFD, non le valute, una sola barra al giorno fino al 20/11/2018), salvate in MT5 con lo script `mt5/EsportaDati.mq5`. Costi veri di oggi: spread dei tick all'ora delle operazioni, swap (spostati con i tassi del passato), dividendi degli indici; per gli indici il CFD sui futures è simulato (costo dei futures e uno spread a ogni scadenza). Regole fissate prima di avere i dati, con tre modifiche decise prima di guardare i risultati: inizio di `research/largo.py`. Conto in dollari.

## In breve

- **L'EA non funziona secondo la regola decisa prima.** Rischio 8%, lotti ideali: +2,8% l'anno dal 2008 al 2017 e −3,1% l'anno dal 2018 a oggi. Probabilità che il guadagno 2018-2026 non sia fortuna: 13% (serve almeno 95%).
- **Dal 2018 la tendenza dei prezzi non rende quasi più:** prima dei costi +294 $ l'anno su 100.000 $ (fino al 2017: +6.300 $). Spread e swap, tolti i dividendi, costano 3.891 $ l'anno.
- **Quanto si soffre:** calo massimo 33% dal punto più alto, mese peggiore −7,9%, mesi in guadagno 54%.
- **10.000 $ dal 14/03/2008:** 9.830 $ con i lotti ideali, 12.258 $ con i lotti veri del broker.
- **Per gli indici il CFD sui futures conviene.** Solo con il CFD a pronti: +2,4% e −3,6% l'anno.
- **Conto minimo: 10.000 $, ma conta solo se l'EA funziona.** È il più piccolo dei conti provati che, con i lotti veri del broker, rende quasi come i lotti ideali (al massimo 1 punto l'anno in meno nel 2018-2026). Con 10.000 $ va meglio dei lotti ideali perché molti lotti minimi sono troppo grandi e l'EA sta fuori dal mercato più spesso: in posizione il 22% dei giorni, contro il 69%.

## Tutte le prove

Conto da 100.000 $ con lotti ideali. "Probabilità" = probabilità che il guadagno 2018-2026 non sia fortuna (PSR).

| Prova | 2008-2017 l'anno | Calo massimo | 2018-2026 l'anno | Calo massimo | Probabilità |
|---|---:|---:|---:|---:|---:|
| EA, 38 mercati, rischio 8% | +2,8% | −16% | −3,1% | −33% | 13% |
| Indici solo con il CFD a pronti | +2,4% | −16% | −3,6% | −35% | 10% |
| I mercati dello studio di prima (14) | +2,6% | −17% | +0,3% | −21% | 59% |
| EA + titoli di stato | +2,8% | −16% | −3,3% | −34% | 12% |
| EA, rischio 4% | +1,5% | −9% | −1,6% | −18% | 12% |
| EA, rischio 12% | +3,4% | −23% | −4,5% | −44% | 12% |
| EA, spread doppio | +1,4% | −18% | −4,7% | −42% | 4% |
| EA, swap di oggi senza spostarli | +2,3% | −17% | −3,5% | −36% | 10% |
| EA senza costi né swap | +6,3% | −12% | +1,1% | −15% | 71% |

Sharpe 2018-2026 dell'EA: −0,37; probabilità "sgonfiata" per le 12 prove (DSR): 0%.

## Con i lotti veri del broker

| Conto | 2008-2017 l'anno | 2018-2026 l'anno | Calo massimo | Giorni in posizione (media dei mercati) |
|---|---:|---:|---:|---:|
| 10.000 $ | +2,4% | −0,3% | −9% | 22% |
| 25.000 $ | +2,4% | −2,0% | −23% | 50% |
| 50.000 $ | +2,7% | −3,0% | −31% | 62% |
| 100.000 $ | +2,5% | −3,0% | −31% | 67% |
| Lotti ideali | +2,8% | −3,1% | −33% | 69% |

## Anno per anno

| Anno | EA, 38 mercati, rischio 8% | Indici solo con il CFD a pronti | I mercati dello studio di prima (14) | EA, rischio 12% |
|---|---:|---:|---:|---:|
| 2008 (dal 14/03/2008) | +10,1% | +10,1% | +5,8% | +15,3% |
| 2009 | −3,1% | −3,1% | −3,1% | −5,1% |
| 2010 | +10,5% | +10,5% | +8,7% | +13,9% |
| 2011 | −3,4% | −3,4% | +1,6% | −4,9% |
| 2012 | −6,1% | −6,3% | −9,7% | −9,5% |
| 2013 | +10,1% | +9,5% | +13,5% | +14,0% |
| 2014 | +0,3% | −0,1% | +6,0% | −0,0% |
| 2015 | +8,1% | +7,8% | +1,6% | +11,2% |
| 2016 | −4,0% | −4,2% | −4,2% | −6,2% |
| 2017 | +6,5% | +5,1% | +7,5% | +9,0% |
| 2018 | −6,4% | −6,8% | −2,3% | −10,4% |
| 2019 | −5,8% | −6,3% | −7,4% | −9,3% |
| 2020 | +1,1% | +0,8% | +9,7% | +2,6% |
| 2021 | −3,6% | −4,3% | −5,7% | −4,4% |
| 2022 | +0,2% | −0,0% | +6,0% | −3,1% |
| 2023 | −9,5% | −9,9% | −6,9% | −10,9% |
| 2024 | −1,1% | −1,8% | +4,5% | −2,1% |
| 2025 | +4,0% | +3,3% | +12,8% | +4,6% |
| 2026 (fino al 10/12/2026) | −5,9% | −6,4% | −5,6% | −6,4% |

## Mercato per mercato

Lotti ideali, conto da 100.000 $: guadagno o perdita di ogni mercato in $ l'anno, costi compresi. "Dati da" = primo giorno con i prezzi.

| Mercato | Dati da | Come i futures | Scadenze l'anno | Ora (server) | Fino al 2017, $ l'anno | Dal 2018, $ l'anno |
|---|---|---|---:|---:|---:|---:|
| S&P 500 | 08/03/2011 | dal 08/03/2011 | 4 | 17 | +355 | +362 |
| Dow Jones | 09/03/2011 | dal 09/03/2011 | 4 | 17 | +369 | −108 |
| Russell 2000 | 06/08/2012 | no | – | 17 | −17 | −112 |
| DAX | 10/01/2022 | dal 10/01/2022 | 4 | 17 | +0 | +72 |
| FTSE 100 | 01/06/2011 | dal 01/06/2011 | 4 | 10 | −25 | −399 |
| Nikkei 225 | 16/06/2011 | dal 04/05/2015 | 4 | 3 | +244 | +188 |
| CAC 40 | 01/06/2011 | dal 01/06/2011 | 12 | 10 | −6 | −444 |
| Euro Stoxx 50 | 01/06/2011 | dal 01/06/2011 | 4 | 3 | −66 | −279 |
| ASX 200 | 08/06/2011 | dal 08/06/2011 | 4 | 21 | −17 | −352 |
| Hang Seng | 01/06/2011 | dal 01/06/2011 | 12 | 4 | +159 | +30 |
| China A50 | 18/05/2012 | dal 18/05/2012 | 12 | 4 | +237 | −25 |
| FTSE MIB | 06/08/2012 | no | – | 10 | +23 | −104 |
| IBEX 35 | 01/03/2011 | no | – | 10 | +191 | −254 |
| SMI | 30/12/2010 | no | – | 22 | −238 | −279 |
| AEX | 13/12/2011 | no | – | 10 | −69 | −66 |
| Oro | 21/05/2007 | no | – | 3 | +340 | +454 |
| Argento | 17/05/2007 | no | – | 3 | +366 | −139 |
| Platino | 03/09/2012 | no | – | 17 | +34 | −625 |
| EURUSD | 01/01/2007 | no | – | 3 | +198 | +374 |
| GBPUSD | 02/01/2007 | no | – | 3 | −173 | +69 |
| USDJPY | 01/01/2007 | no | – | 3 | +509 | +290 |
| AUDUSD | 01/01/2007 | no | – | 3 | +294 | −133 |
| USDCAD | 01/01/2007 | no | – | 17 | −346 | −478 |
| USDCHF | 01/01/2007 | no | – | 16 | −513 | −317 |
| NZDUSD | 01/01/2007 | no | – | 15 | −87 | −261 |
| EURJPY | 01/01/2007 | no | – | 17 | +97 | −221 |
| EURGBP | 02/01/2007 | no | – | 17 | −127 | −611 |
| EURCHF | 01/01/2007 | no | – | 10 | +885 | −474 |
| GBPJPY | 01/01/2007 | no | – | 16 | +602 | −115 |
| AUDJPY | 01/01/2007 | no | – | 3 | +12 | +281 |
| EURAUD | 01/01/2007 | no | – | 16 | +333 | −78 |
| USDMXN | 23/07/2007 | no | – | 16 | −109 | −280 |
| USDZAR | 02/01/2007 | no | – | 2 | −327 | −381 |
| USDNOK | 01/01/2007 | no | – | 10 | −185 | −32 |
| USDSEK | 02/01/2007 | no | – | 9 | −103 | +334 |
| USDPLN | 23/07/2025 | no | – | 10 | +0 | +0 |
| USDSGD | 02/01/2007 | no | – | 16 | +74 | −22 |
| USDCNH | 17/11/2015 | no | – | 3 | +193 | +538 |
| Titoli USA 20+ (solo nella prova con i titoli) | 02/05/2024 | no | – | 16 | +0 | −228 |
| Titoli USA 10-20 (solo nella prova con i titoli) | 27/05/2025 | no | – | 17 | +0 | −59 |

Fuori: Nasdaq 100 (manca il CFD a pronti); Singapore (mancano i dati); WTI (il costo di tenerlo dipende dalla curva dei futures, che nel passato non si conosce); Brent (il costo di tenerlo dipende dalla curva dei futures, che nel passato non si conosce).

## Perché i CFD sui futures sono simulati

I cambi di contratto riconosciuti con la regola fissata prima (salti del CFD sui futures rispetto a quello a pronti) non tornano con le scadenze vere dei contratti: per questo il loro costo si simula (modifica b).

| Mercato | Scadenze vere l'anno | Cambi trovati l'anno, tutti i dati | Solo barre da 1 ora |
|---|---:|---:|---:|
| S&P 500 | 4 | 8,5 | 3,8 |
| Dow Jones | 4 | 9,0 | 3,4 |
| DAX | 4 | 3,9 | 3,9 |
| FTSE 100 | 4 | 13,7 | 8,3 |
| Nikkei 225 | 4 | 9,7 | 7,8 |
| CAC 40 | 12 | 12,0 | 11,9 |
| Euro Stoxx 50 | 4 | 9,9 | 9,2 |
| ASX 200 | 4 | 15,4 | 11,7 |
| Hang Seng | 12 | 13,0 | 12,1 |
| China A50 | 12 | 10,0 | 15,7 |
| WTI | 12 | 15,1 | 16,3 |
| Brent | 12 | 14,1 | 15,9 |

## Costi dell'EA

In media in un anno (conto da 100.000 $, lotti ideali):

| Voce | 2008-2017, $ l'anno | 2018-2026, $ l'anno |
|---|---:|---:|
| Movimenti dei prezzi | +6.300 | +294 |
| Spread delle operazioni | −1.378 | −1.726 |
| Spread alle scadenze dei futures | −105 | −126 |
| Swap e costo dei futures | −2.441 | −2.936 |
| Dividendi | +731 | +898 |
| **Totale** | **+3.107** | **−3.597** |

## Regole e limiti

- Regole fissate prima di avere i dati: vedi l'inizio di `research/largo.py`.
- Prezzi bid delle barre da 1 ora; ogni strumento opera una volta al giorno alla sua ora, all'apertura della barra.
- Spread e swap sono quelli di oggi (gli swap spostati con i tassi del passato): negli anni vecchi gli spread erano spesso più larghi. La prova con lo spread doppio mostra quanto conta.
- I dividendi degli indici a pronti sono una media di lungo periodo, non quelli veri di ogni anno.
- Fino al 20/11/2018 quasi tutti i CFD (non le valute) hanno una sola barra al giorno: in quegli anni si opera all'apertura del giorno.
- Il CFD sui futures degli indici è simulato: prezzi del CFD a pronti, tasso d'interesse + 0,5 punti, dividendi medi, uno spread a ogni scadenza. Il costo vero può essere un po' diverso.
- L'EA parte il 14/03/2008: servono 250 + 60 giorni di storia.
