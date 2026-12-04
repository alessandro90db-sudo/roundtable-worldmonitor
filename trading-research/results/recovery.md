# Controbilanciare le operazioni mai chiuse

Con target fisso e nessuno stop ogni operazione chiusa e' in profitto, ma quelle che non si chiudono mai fanno perdere tutto. Si possono controbilanciare? Qui si provano i modi usati dagli EA in commercio, cercando i valori migliori su oltre sei anni di oro (28/08/2020 -> 30/11/2026), con le regole vere del broker (margine, leva 1:100, chiusura d'ufficio sotto il 50%). Si parte sempre da 0,01 lotti. Codice: `research/recovery.py`.

## I modi per controbilanciare

1. **Blocco** (copertura con lo stesso lotto): quando un buy perde, si apre un sell uguale. Esempio: buy a 4.429, il prezzo scende a 4.300, si apre il sell. Da quel momento la coppia vale -129 $ a qualunque prezzo: a 4.429 il buy vale 0 e il sell -129; a 3.626 il buy vale -803 e il sell +674: sempre -129, piu' lo swap su due posizioni. E' uno stop loss che non chiude: la perdita resta, congelata. Non serve simularlo.
2. **Chiusura di gruppo**: un'operazione ogni ora con target fisso; quando il guadagno delle chiuse piu' il valore delle aperte arriva a +G $, si chiude tutto. Le vincite pagano quelle rimaste aperte.
3. **Media (griglia)**: se il prezzo va contro di D pip si apre un'altra operazione nella stessa direzione (lotto uguale o moltiplicato); tutto il gruppo chiude a +T pip dal prezzo medio.
4. **Copertura a lotti crescenti** (zone recovery): se il prezzo va contro di Z pip si apre un'operazione opposta con il lotto che serve perche' il gruppo, all'uscita (T pip oltre la zona), chiuda in profitto; se il prezzo torna indietro si ricopre dall'altro lato con un lotto ancora piu' grande, e cosi' via.
5. **Chiusura sul ritracciamento**: se un'operazione va contro di A pip, la si chiude sul primo rimbalzo che recupera una parte della perdita massima (sezione dedicata piu' sotto).

## Il punto di partenza: target fisso di 12 pip, nessun contrappeso

Un'operazione ogni ora, direzione casuale, 0,01 lotti, tutto il periodo di fila:

| Chiuse in profitto | Chiuse in perdita | Mai chiuse | Valore delle mai chiuse | Risultato | Capitale necessario |
|---:|---:|---:|---:|---:|---:|
| 37.380 (+38.726 $) | 0 | 126 | -144.229 $ | **-105.503 $** | 354.607 $ |

Capitale necessario = soldi che servivano sul conto per non essere mai chiusi dal broker.

## I valori migliori, scelti guardando il passato

Ogni combinazione e' provata anno per anno, ripartendo da zero a gennaio (il 2020 parte a fine agosto, il 2026 finisce a novembre). Migliore = guadagno totale diviso il capitale necessario nell'anno peggiore (conti fino a 100.000 $).

| Metodo | Combinazioni provate | In guadagno su tutto il periodo | In guadagno ogni anno |
|---|---:|---:|---:|
| Chiusura di gruppo | 96 | 33 | 3 |
| Media (griglia) | 810 | 327 | 189 |
| Copertura a lotti crescenti | 150 | 27 | 16 |

| Metodo | Valori migliori | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Totale | Capitale anno peggiore |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Chiusura di gruppo | ogni ora, solo buy, target 100 pip, chiude tutto a +5 $, massimo 10 aperte | -453 | +1.269 | -53 | +2.639 | +8.591 | +7.508 | -1.277 | **+18.224** | 3.391 |
| Media (griglia) | solo buy, nuova operazione ogni 500 pip contro, lotto x2, massimo 5 operazioni, chiude a +50 pip dal prezzo medio | +436 | +2.483 | +1.381 | +950 | +2.206 | +4.526 | +5.283 | **+17.265** | 8.034 |
| Copertura a lotti crescenti | zona di 1000 pip, uscita a 500 pip oltre la zona, massimo 30 coperture | +25 | +1.077 | +932 | +152 | +1.119 | +4.774 | +12.162 | **+20.241** | 12.847 |

Capitale necessario anno per anno, stessi valori:

| Metodo | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Chiusura di gruppo | 2.091 | 2.032 | 2.275 | 1.014 | 60 | 83 | 3.391 |
| Media (griglia) | 446 | 6.725 | 1.129 | 1.692 | 89 | 5.974 | 8.034 |
| Copertura a lotti crescenti | 550 | 2.370 | 656 | 972 | 2.502 | 7.896 | 12.847 |

## Perche' hanno funzionato: l'oro e' piu' che raddoppiato

L'oro e' passato da 1.962 a un massimo di 5.520 $ (01/2026) ed e' finito a 3.626 $. I valori migliori della chiusura di gruppo e della media sono "solo buy". Stessi valori, cambia solo la direzione:

| Metodo | Direzione | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Totale | Capitale anno peggiore |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Chiusura di gruppo | solo buy | -453 | +1.269 | -53 | +2.639 | +8.591 | +7.508 | -1.277 | **+18.224** | 3.391 |
| Chiusura di gruppo | solo sell | +872 | +9.171 | +2.195 | -1.225 | -2.410 | -14.045 | +6.243 | **+800** | 16.499 |
| Chiusura di gruppo | buy e sell | +1.957 | +2.624 | +83 | +798 | -2.936 | -6.166 | -9.881 | **-13.522** | 11.767 |
| Media (griglia) | solo buy | +436 | +2.483 | +1.381 | +950 | +2.206 | +4.526 | +5.283 | **+17.265** | 8.034 |
| Media (griglia) | solo sell | +445 | +1.700 | +1.343 | +849 | -3.142 | -25.173 | +12.495 | **-11.483** | 32.782 |
| Media (griglia) | buy e sell | +882 | +4.183 | +2.724 | +1.799 | -936 | -20.647 | +17.778 | **+5.782** | 27.749 |

La copertura a lotti crescenti alterna buy e sell, ma guadagna solo quando il prezzo esce dalla zona e corre: il grosso del suo guadagno arriva dal 2025-2026, gli anni dei movimenti piu' violenti.

## Due prezzi quasi uguali, risultati diversi

Dal 15/12/2025 al 31/10/2026 ci sono due serie dell'oro: PAXG e XAUUSDT, che differiscono di pochi decimi di punto percentuale. Stessi valori, conto senza limiti:

| Metodo | Risultato con XAUUSDT | Capitale necessario | Risultato con PAXG | Capitale necessario |
|---|---:|---:|---:|---:|
| Chiusura di gruppo | +1.865 | 2.835 | -6.816 | 7.026 |
| Media (griglia) | +15.311 | 7.654 | +12.832 | 24.994 |
| Copertura a lotti crescenti | +11.584 | 12.547 | +11.091 | 59.107 |

Il capitale necessario dipende da pochi momenti estremi: basta una differenza minima nel percorso del prezzo per cambiarlo di molte volte.

## Il test onesto: valori scelti prima, usati dopo

Chi usa un EA deve scegliere i valori prima. Ogni anno si prendono i valori migliori dei due anni precedenti e si usano nell'anno dopo, con un deposito pari al capitale che sarebbe bastato nei due anni precedenti piu' il 50% (almeno 1.000 $), e il broker che chiude davvero sotto il 50% di margine. Molti conti prima crescono, anche di molte volte, e poi si azzerano in pochi giorni:

**Chiusura di gruppo**

| Anno | Valori scelti (migliori nei due anni prima) | Deposito | Valore massimo | Valore finale | Esito |
|---|---|---:|---:|---:|---|
| 2022 | ogni ora, buy e sell, target 30 pip, senza chiusura di gruppo, senza limite di aperte | 2.465 | 5.684 (10/02) | 9 | **azzerato il 24/02** |
| 2023 | ogni ora, buy e sell, target 30 pip, chiude tutto a +50 $, massimo 10 aperte | 1.000 | 4.340 (31/12) | 4.340 | +334% |
| 2024 | ogni ora, buy e sell, target 30 pip, chiude tutto a +50 $, massimo 10 aperte | 1.376 | 3.342 (01/03) | 12 | **azzerato il 24/09** |
| 2025 | ogni ora, solo buy, target 100 pip, chiude tutto a +5 $, massimo 10 aperte | 1.521 | 10.208 (28/12) | 9.029 | +494% |
| 2026 | ogni ora, solo buy, target 100 pip, chiude tutto a +50 $, senza limite di aperte | 1.848 | 5.113 (29/01) | 21 | **azzerato il 19/03** |

Conti azzerati: 3 su 5. Versati in tutto 8.210 $ (un conto nuovo ogni anno), rimasti 13.412 $: +5.202 $.

**Media (griglia)**

| Anno | Valori scelti (migliori nei due anni prima) | Deposito | Valore massimo | Valore finale | Esito |
|---|---|---:|---:|---:|---|
| 2022 | solo sell, nuova operazione ogni 20 pip contro, lotto x1,5, massimo 10 operazioni, chiude a +12 pip dal prezzo medio | 3.735 | 7.663 (04/02) | 0 | **azzerato il 14/02** |
| 2023 | solo buy, nuova operazione ogni 50 pip contro, lotto x2, massimo 10 operazioni, chiude a +50 pip dal prezzo medio | 22.747 | 29.571 (12/02) | 0 | **azzerato il 13/02** |
| 2024 | buy e sell, nuova operazione ogni 50 pip contro, lotto x1,5, massimo 10 operazioni, chiude a +12 pip dal prezzo medio | 3.625 | 42.262 (11/09) | 38.098 | +951% |
| 2025 | buy e sell, nuova operazione ogni 50 pip contro, lotto x1,5, massimo 10 operazioni, chiude a +12 pip dal prezzo medio | 3.625 | 7.002 (31/01) | 12 | **azzerato il 25/02** |
| 2026 | solo buy, nuova operazione ogni 20 pip contro, lotto x1,5, massimo 10 operazioni, chiude a +50 pip dal prezzo medio | 5.390 | 66.381 (28/01) | 0 | **azzerato il 30/01** |

Conti azzerati: 4 su 5. Versati in tutto 39.123 $ (un conto nuovo ogni anno), rimasti 38.110 $: -1.013 $.

**Copertura a lotti crescenti**

| Anno | Valori scelti (migliori nei due anni prima) | Deposito | Valore massimo | Valore finale | Esito |
|---|---|---:|---:|---:|---|
| 2022 | zona di 500 pip, uscita a 500 pip oltre la zona, massimo 5 coperture | 3.909 | 5.360 (30/12) | 5.360 | +37% |
| 2023 | zona di 1000 pip, uscita a 50 pip oltre la zona, massimo 3 coperture | 2.872 | 2.898 (10/02) | 0 | **azzerato il 13/02** |
| 2024 | zona di 500 pip, uscita a 200 pip oltre la zona, massimo 3 coperture | 1.508 | 1.931 (10/04) | 0 | **azzerato il 14/04** |
| 2025 | zona di 500 pip, uscita a 500 pip oltre la zona, massimo 5 coperture | 3.389 | 9.361 (28/10) | 5.347 | +58% |
| 2026 | zona di 1000 pip, uscita a 500 pip oltre la zona, massimo 3 coperture | 3.912 | 4.339 (20/01) | 22 | **azzerato il 29/01** |

Conti azzerati: 3 su 5. Versati in tutto 15.590 $ (un conto nuovo ogni anno), rimasti 10.728 $: -4.862 $.

Valore finale contato fino a zero. Nei crolli piu' veloci il saldo simulato scende sotto zero (fino a -17.161 $): il broker chiude d'ufficio, ma il prezzo corre piu' veloce delle chiusure (la simulazione usa 4 prezzi al minuto, quindi esagera un po' questa parte). Con la protezione dal saldo negativo, obbligatoria per i clienti privati nell'Unione Europea, la perdita si ferma al deposito.

![2026](recovery_2026.png)

## Swap

I risultati non contano lo swap. Le posizioni restano aperte per giorni o settimane: sommando ogni oncia per ogni notte, con i valori migliori (tutto il periodo di fila) e uno swap di esempio di 0,30 $ per oncia a notte (il valore vero e' nelle specifiche di XAUUSD in MT5):

| Metodo | Once x notti | Costo dello swap | Risultato senza swap |
|---|---:|---:|---:|
| Chiusura di gruppo | 15.880 | -4.764 $ | +19.714 $ |
| Media (griglia) | 10.553 | -3.166 $ | +18.728 $ |
| Copertura a lotti crescenti | 10.782 | -3.235 $ | +21.150 $ |

## Chiudere le perdite sul ritracciamento

Invece di aspettare che un'operazione in perdita torni al target, si aspetta che vada contro di A pip e poi la si chiude sul primo rimbalzo che recupera una parte R della perdita massima. Esempio con A = 200 pip e R = 50%: buy a 4.400, il prezzo scende a 4.380 e poi fino a 4.360 (-40 $); si chiude quando risale a 4.380, perdendo 20 $ invece di 40. R = 0 e' un normale stop a A pip; R = 100% chiude quando il prezzo torna a quello di entrata (si pagano solo i costi).

Il sistema di partenza (un'operazione ogni ora, direzione casuale, target 12 pip, 0,01 lotti), con A = 100 pip (10 $) e diversi R, tutto il periodo di fila:

| Uscita dalle perdite | Chiuse in profitto | Chiuse in perdita | Perdita media | Mai chiuse | Risultato | Capitale necessario |
|---|---:|---:|---:|---:|---:|---:|
| nessuna (com'e' ora) | 37.380 | 0 | - | 126 | **-105.503 $** | 354.607 $ |
| chiude quando torna al prezzo di entrata | 34.504 | 2.898 | -0,2 $ | 104 | **-78.598 $** | 281.490 $ |
| chiude quando recupera il 75% della perdita | 33.612 | 3.864 | -9,3 $ | 30 | **-40.070 $** | 100.931 $ |
| chiude quando recupera il 50% della perdita | 33.516 | 3.990 | -9,8 $ | 0 | **-4.774 $** | 4.822 $ |
| chiude quando recupera il 25% della perdita | 33.492 | 4.014 | -10,4 $ | 0 | **-7.731 $** | 7.757 $ |
| stop a 100 pip | 33.485 | 4.021 | -10,3 $ | 0 | **-7.422 $** | 7.447 $ |

Chiudere sul rimbalzo toglie le operazioni mai chiuse e taglia perdita e capitale necessario, ma solo se non si aspetta troppo: aspettando un rimbalzo grande, o il ritorno al prezzo di entrata, restano aperte proprio le operazioni che non tornano mai. E la perdita media e' quasi quella dello stop (-9,8 $ contro -10,3 $): prima di rimbalzare del 50% il prezzo e' sceso in media di circa 19 $.

Tutte le combinazioni di soglia e recupero per lo stesso sistema (risultato in $ su tutto il periodo; tra parentesi il capitale necessario):

| Soglia | stop | recupera il 25% | recupera il 50% | recupera il 75% | prezzo di entrata |
|---|---:|---:|---:|---:|---:|
| 20 pip | -8.678 (8.698) | -20.430 (20.449) | -12.780 (12.804) | -27.133 (53.359) | -49.298 (186.511) |
| 50 pip | -10.969 (10.996) | -15.101 (15.126) | -7.873 (7.903) | -30.390 (72.609) | -65.948 (244.388) |
| 100 pip | -7.422 (7.447) | -7.731 (7.757) | -4.774 (4.822) | -40.070 (100.931) | -78.598 (281.490) |
| 200 pip | -5.050 (5.107) | -4.182 (4.242) | -7.339 (7.675) | -55.870 (143.161) | -98.222 (333.310) |
| 500 pip | -8.524 (8.572) | -7.688 (7.760) | -14.265 (17.486) | -69.498 (185.517) | -101.061 (342.329) |
| 1000 pip | -15.162 (15.337) | -16.008 (16.184) | -24.028 (32.090) | -79.004 (215.646) | -102.465 (345.794) |

Tutte in perdita. Prima dei costi, con soglia fino a 200 pip e recupero fino al 50%, il risultato va da -12.929 a +3.319 $, mentre i costi pagati sono circa 7.500 $ (37.506 operazioni per 0,20 $): nemmeno la migliore li copre. Anno per anno, con soglia 100 pip:

| Uscita dalle perdite | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Totale |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| stop a 100 pip | -554 | +1.362 | -1.866 | -1.540 | -206 | -2.920 | -1.968 | **-7.422** |
| chiude quando recupera il 50% della perdita | +156 | +2.248 | -1.176 | -812 | +1.017 | -4.741 | -2.409 | **-4.774** |

Il rimbalzo fa un po' meglio dello stop negli anni in cui l'oro oscilla (e prima del 2024 i dati PAXG, meno precisi, esagerano i rimbalzi) e peggio nel 2025-2026, anni di tendenze forti: quando il prezzo corre, le operazioni contro rimbalzano poco e chiudono piu' lontano.

Guardando il passato su tutte le 360 combinazioni (target 12, 30, 100 pip; quattro direzioni; soglia 20, 50, 100, 200, 500, 1000 pip; recupero 0, 25, 50, 75, 100%): nessuna e' in guadagno ogni anno; in guadagno su tutto il periodo 79: casuale 10 su 90, solo buy 60 su 90, solo sell 0 su 90, buy e sell 9 su 90. Con direzione casuale, negli ultimi due anni (2025 e 2026) perdono 90 combinazioni su 90. La migliore: ogni ora, solo buy, target 100 pip, se va contro di 200 pip chiude quando recupera il 25% della perdita massima, +46.999 $ con 6.843 $ di capitale nell'anno peggiore. Stessi valori, cambia solo la direzione:

| Direzione | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Totale | Capitale anno peggiore |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| casuale | +3.939 | +7.787 | +738 | +654 | +1.768 | -5.351 | -2.559 | **+6.976** | 5.964 |
| solo buy | +5.637 | +14.327 | +1.172 | +5.135 | +16.577 | +10.786 | -6.634 | **+46.999** | 6.843 |
| solo sell | +1.399 | +2.140 | +715 | -7.023 | -11.089 | -17.862 | +1.383 | **-30.337** | 18.325 |
| buy e sell | +7.035 | +16.467 | +1.887 | -1.888 | +5.488 | -7.076 | -5.251 | **+16.661** | 7.910 |

Valori scelti prima (migliori dei due anni precedenti), conto vero come sopra:

| Anno | Valori scelti (migliori nei due anni prima) | Deposito | Valore massimo | Valore finale | Esito |
|---|---|---:|---:|---:|---|
| 2022 | ogni ora, buy e sell, target 30 pip, se va contro di 200 pip chiude quando torna al prezzo di entrata | 1.367 | 4.649 (10/02) | 5 | **azzerato il 24/02** |
| 2023 | ogni ora, buy e sell, target 100 pip, se va contro di 200 pip chiude quando recupera il 25% della perdita massima | 1.575 | 1.741 (29/01) | 33 | **azzerato il 03/03** |
| 2024 | ogni ora, buy e sell, target 30 pip, se va contro di 50 pip chiude quando torna al prezzo di entrata | 5.345 | 12.520 (07/08) | 12 | **azzerato il 26/09** |
| 2025 | ogni ora, solo buy, target 100 pip, se va contro di 200 pip chiude quando recupera il 25% della perdita massima | 5.533 | 16.537 (26/12) | 16.319 | +195% |
| 2026 | ogni ora, solo buy, target 100 pip, se va contro di 50 pip chiude quando torna al prezzo di entrata | 1.000 | 2.763 (29/01) | 0 | **azzerato il 02/02** |

Conti azzerati: 4 su 5. Versati in tutto 14.820 $ (un conto nuovo ogni anno), rimasti 16.370 $: +1.550 $.

Il test sceglie spesso proprio le varianti che aspettano il ritorno al prezzo di entrata (3 anni su 5): nei due anni prima sembravano le migliori, perche' quasi tutte le operazioni tornavano; poi arriva il movimento che non torna.

![ritracciamento](recovery_ritracciamento.png)

## Conclusione

- Le operazioni mai chiuse si possono far sparire solo pagandole con qualcos'altro: con le vincite (chiusura di gruppo), con altre operazioni nella stessa direzione (media) o con lotti sempre piu' grandi (copertura). Il blocco con lo stesso lotto non le paga: congela la perdita.
- Cosi' quasi tutti i gruppi chiudono in profitto, ma il rischio non sparisce: si concentra in pochi momenti, quando il prezzo corre senza tornare indietro, e in quei momenti il conto si azzera.
- I valori che hanno funzionato si conoscono solo dopo. Per la chiusura di gruppo e la media sono "solo buy", in anni in cui l'oro e' piu' che raddoppiato: con la direzione opposta perdono o chiedono molto piu' capitale. La copertura guadagna quando il prezzo corre, e il grosso del suo guadagno arriva dal 2025-2026.
- Scegliendo i valori prima, come deve fare chi usa un EA, il conto si e' azzerato in 3 anni su 5 (chiusura di gruppo), 4 anni su 5 (media (griglia)), 3 anni su 5 (copertura a lotti crescenti). In dollari, con un conto nuovo ogni anno: chiusura di gruppo +5.202 $, media (griglia) -1.013 $, copertura a lotti crescenti -4.862 $. Dove il totale e' positivo lo e' perche' uno o due anni ottimi hanno pagato i conti azzerati: e' una scommessa sull'anno, non un metodo stabile.
- Prima di azzerarsi i conti crescono: nel 2026 un conto e' passato da 5.390 a 66.381 $ (28/01) e si e' azzerato il 30/01. Per questo questi EA convincono nei primi mesi: il conto sale quasi ogni giorno, finche' arriva il movimento che non torna indietro.
- Chiudere le perdite sul ritracciamento fa perdere molto meno che tenerle aperte: con direzione casuale e target 12 pip, da -105.503 a -4.774 $ (recupero del 50% dopo 100 pip), con 4.822 $ di capitale invece di 354.607. Ma tutte le 30 combinazioni di quel sistema perdono: funziona come uno stop, e si perde circa quanto si paga di costi.
- Il guadagno di questi metodi non viene dai valori ma da cosa fa il mercato (sale, scende con rimbalzi, corre). Per guadagnare in modo stabile serve un ingresso che indovini la direzione piu' spesso di una moneta, abbastanza da coprire i costi; nessuna regola di uscita o di copertura lo crea.

## Dettagli

- Dati: candele da 1 minuto. Fino al 14/12/2025 PAXG (token coperto da oro fisico, prezzi riscalati per raccordarsi), poi XAUUSDT perpetual di Binance. 2.250.330 candele negli orari del CFD; 6.695 ritoccate perche' contenevano picchi isolati di Binance (stampe fuori mercato) che sul CFD dell'oro non esistono. Prima del 2024 PAXG scambiava poco: i dati di quegli anni sono meno precisi.
- Ogni candela diventa 4 prezzi (apertura, estremo piu' vicino, altro estremo, chiusura). Target, livelli della media e uscite eseguiti al loro prezzo; coperture (ordini stop) e chiusure d'ufficio al prezzo vero; chiusura di gruppo al prezzo esatto in cui il totale tocca +G; nei gap di riapertura al primo prezzo.
- Broker: costo 0,20 $/oncia andata e ritorno, leva 1:100, margine delle posizioni coperte = lato piu' grande, chiusura d'ufficio sotto il 50% di equity/margine cominciando dalla posizione che perde di piu', lotto massimo 100 lotti per operazione. Nessuna protezione dal saldo negativo nel calcolo.
- Valori provati. Chiusura di gruppo: target 12, 30, 100 pip; direzione casuale, solo buy, solo sell, buy e sell; chiusura del gruppo a 0, 5, 50 $ o mai; aperte senza limite o al massimo 10. Media: solo buy, solo sell, buy e sell; distanza 20, 50, 100, 200, 500, 1000 pip; lotto uguale, x1,5, x2; massimo 3, 5, 10, 20, 50 operazioni; chiusura a +12, +50, +200 pip dal prezzo medio. Copertura: zona 20, 50, 100, 200, 500, 1000 pip; uscita 20, 50, 100, 200, 500 pip oltre la zona; massimo 3, 5, 8, 12, 30 coperture. Ritracciamento: target 12, 30, 100 pip; direzione casuale, solo buy, solo sell, buy e sell; soglia 20, 50, 100, 200, 500, 1000 pip; recupero 0 (stop), 25, 50, 75, 100% (prezzo di entrata). Le uscite sul rimbalzo sono eseguite al prezzo di soglia, nei gap al primo prezzo.

    python -m research.recovery
