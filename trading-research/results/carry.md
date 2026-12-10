# Il carry: l'EA tiene le valute dal lato in cui lo swap si incassa (19 coppie, dal 2008 a oggi)

Stessi dati e costi dello studio largo ([`largo.md`](largo.md)): barre da 1 ora del broker fino al 10/12/2026, spread dei tick all'ora delle operazioni, swap di oggi spostati mese per mese con i tassi del passato. L'EA compra o vende una coppia solo se lo swap di quel lato si incassa, con più peso dove si incassa di più rispetto alla volatilità. Regole fissate prima di guardare i risultati: inizio di `research/carry.py`. Conto in dollari.

## In breve

- **Il carry non funziona secondo la regola decisa prima.** Rischio 8%, lotti ideali: −4,5% l'anno dal 2008 al 2017 e +3,1% l'anno dal 2018 a oggi. Probabilità che il guadagno 2018-2026 non sia fortuna: 91% (serve almeno 95%).
- **Da dove vengono i soldi (2018-2026, su 100.000 $ l'anno):** swap incassati +2.536 $, movimenti dei prezzi −276 $, spread −15 $. Fino al 2017: swap +2.078 $, prezzi −5.772 $, spread −19 $.
- **Quanto si soffre:** calo massimo 43% dal punto più alto, mese peggiore −12,9%, mesi in guadagno 58%.
- **10.000 $ dal 14/03/2008:** 8.367 $ con i lotti ideali, 8.467 $ con i lotti veri del broker.
- **L'EA come gira dal vivo (trend 70% + carry 30% sulle valute):** +1,1% e −2,4% l'anno, contro +2,8% e −3,1% senza carry: il carry non aiuta l'EA.
- **Conto minimo: 25.000 $, ma conta solo se il carry funziona.** È il più piccolo dei conti provati che, con i lotti veri del broker, rende quasi come i lotti ideali (al massimo 1 punto l'anno in meno nel 2018-2026).

## Tutte le prove

Conto da 100.000 $ con lotti ideali. "Probabilità" = probabilità che il guadagno 2018-2026 non sia fortuna (PSR).

| Prova | 2008-2017 l'anno | Calo massimo | 2018-2026 l'anno | Calo massimo | Probabilità |
|---|---:|---:|---:|---:|---:|
| Carry, 19 coppie, rischio 8% | −4,5% | −43% | +3,1% | −15% | 91% |
| Carry, rischio 4% | −2,9% | −29% | +1,6% | −8% | 90% |
| Carry, rischio 12% | −5,9% | −53% | +3,9% | −20% | 91% |
| Carry, spread doppio | −4,6% | −44% | +3,1% | −15% | 91% |
| Carry senza swap né spread (solo i prezzi) | −6,8% | −53% | −0,4% | −17% | 48% |
| EA come dal vivo: trend 70% + carry 30% sulle valute | +1,1% | −18% | −2,4% | −31% | 20% |
| EA senza carry (studio largo) | +2,8% | −16% | −3,1% | −33% | 13% |

Sharpe 2018-2026 del carry: 0,45; probabilità "sgonfiata" per le 16 prove (DSR): 33%.

## Con i lotti veri del broker

| Conto | 2008-2017 l'anno | 2018-2026 l'anno | Calo massimo | Giorni in posizione (media delle coppie) |
|---|---:|---:|---:|---:|
| 10.000 $ | −3,0% | +1,5% | −34% | 27% |
| 25.000 $ | −3,6% | +2,5% | −37% | 40% |
| 50.000 $ | −3,8% | +2,8% | −39% | 45% |
| 100.000 $ | −4,4% | +2,9% | −42% | 49% |
| Lotti ideali | −4,5% | +3,1% | −43% | 52% |

## Anno per anno

| Anno | Carry, 19 coppie, rischio 8% | Carry senza swap né spread (solo i prezzi) | EA come dal vivo: trend 70% + carry 30% sulle valute | EA senza carry (studio largo) |
|---|---:|---:|---:|---:|
| 2008 (dal 14/03/2008) | −21,8% | −23,8% | +4,3% | +10,1% |
| 2009 | +12,7% | +10,8% | −3,6% | −3,1% |
| 2010 | +9,8% | +6,6% | +8,9% | +10,5% |
| 2011 | −7,3% | −9,9% | −5,0% | −3,4% |
| 2012 | +4,8% | +2,5% | −4,7% | −6,1% |
| 2013 | −7,1% | −9,2% | +10,7% | +10,1% |
| 2014 | −7,0% | −9,6% | −0,9% | +0,3% |
| 2015 | −23,5% | −24,7% | −1,9% | +8,1% |
| 2016 | −1,4% | −3,0% | −4,0% | −4,0% |
| 2017 | +3,8% | +0,5% | +8,5% | +6,5% |
| 2018 | +0,6% | −3,0% | −8,0% | −6,4% |
| 2019 | +6,2% | +1,6% | −3,0% | −5,8% |
| 2020 | +0,6% | −1,4% | +2,0% | +1,1% |
| 2021 | +0,3% | −1,8% | −2,0% | −3,6% |
| 2022 | −4,9% | −7,6% | −1,7% | +0,2% |
| 2023 | +9,1% | +4,1% | −7,8% | −9,5% |
| 2024 | +11,0% | +6,6% | +1,0% | −1,1% |
| 2025 | −0,6% | −4,2% | +3,0% | +4,0% |
| 2026 (fino al 10/12/2026) | +6,6% | +2,7% | −4,2% | −5,9% |

## Coppia per coppia

Lotti ideali, conto da 100.000 $: guadagno o perdita di ogni coppia in $ l'anno, costi compresi, e quanti giorni l'EA l'ha tenuta comprata o venduta.

| Coppia | Fino al 2017, $ l'anno | Dal 2018, $ l'anno | Di cui swap dal 2018 | Comprata | Venduta |
|---|---:|---:|---:|---:|---:|
| EURUSD | −187 | +465 | +190 | 10% | 57% |
| GBPUSD | −346 | +205 | +34 | 6% | 24% |
| USDJPY | +9 | +148 | +241 | 42% | 0% |
| AUDUSD | −373 | +3 | −0 | 42% | 1% |
| USDCAD | −37 | +19 | +9 | 10% | 19% |
| USDCHF | −78 | −214 | +196 | 39% | 0% |
| NZDUSD | −415 | +115 | +13 | 43% | 21% |
| EURJPY | −145 | +365 | +120 | 38% | 0% |
| EURGBP | −18 | +59 | +96 | 0% | 43% |
| EURCHF | −964 | −8 | +71 | 26% | 0% |
| GBPJPY | −226 | +618 | +207 | 29% | 0% |
| AUDJPY | +301 | +17 | +179 | 88% | 0% |
| EURAUD | +270 | −154 | +50 | 0% | 80% |
| USDMXN | −1.016 | +394 | +581 | 0% | 98% |
| USDZAR | −254 | −379 | +104 | 0% | 100% |
| USDNOK | −282 | +147 | +19 | 25% | 39% |
| USDSEK | −165 | +307 | +81 | 46% | 16% |
| USDPLN | +0 | +0 | +0 | 0% | 0% |
| USDCNH | +215 | +138 | +346 | 21% | 26% |

Fuori: USDSGD (manca il tasso del passato di una delle due valute).

Mai in posizione: USDPLN (il broker ha i prezzi di soli 151 giorni, dal 23/07/2025): non arriva ai 250 giorni di storia che servono per entrare.

## Soldi del carry

In media in un anno (conto da 100.000 $, lotti ideali):

| Voce | 2008-2017, $ l'anno | 2018-2026, $ l'anno |
|---|---:|---:|
| Movimenti dei prezzi | −5.772 | −276 |
| Swap | +2.078 | +2.536 |
| Spread delle operazioni | −19 | −15 |
| **Totale** | **−3.713** | **+2.244** |

## Regole e limiti

- Regole fissate prima di guardare i risultati: vedi l'inizio di `research/carry.py`.
- Gli swap del passato sono quelli di oggi spostati con la differenza dei tassi a 3 mesi di ogni mese: il ricarico del broker si suppone uguale a quello di oggi.
- Il segnale usa gli swap del mese prima; dal vivo l'EA legge quelli del giorno.
- Spread di oggi per tutti gli anni (negli anni vecchi erano spesso più larghi): la prova con lo spread doppio mostra quanto conta.
- L'EA parte il 14/03/2008: servono 250 + 60 giorni di storia.
