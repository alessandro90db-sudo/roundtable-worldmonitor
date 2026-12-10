# Fabbrica di strategie: tante idee, gestione aggressiva

Domanda: provando **molte** idee diverse, con la leva alta e tanto rischio per operazione, si trova un metodo che fa crescere 100 € fino a poter prelevare 2.000-3.000 € al mese?

Dati veri del broker: barre da 1 minuto di 16 mercati (oro, argento, petrolio, 6 indici, 7 valute) dal 4/1/2021 al 9/12/2026, con lo spread di oggi ora per ora; per il passato, barre da 1 ora dal 2007. Regole fissate prima di vedere i risultati (in testa a `research/fabbrica.py`); i controlli del punto 4 sono stati aggiunti dopo, e possono solo togliere idee.

## In breve

- **Provate 4.500 idee diverse (312.810 varianti con le uscite)** su 16 mercati: entrate a orario fisso, rotture e finte rotture di 14 fasce orarie, movimenti forti. Gestione aggressiva: fino al 75% del conto a operazione, leva 1:1000.
- **Sulla carta si diventa miliardari.** L'idea più bella del 2021-2023 (XAUUSD: alle 01:00 contro del movimento dalla chiusura di ieri) con il 20% di rischio a operazione: 100 € diventano 256,0 miliardi € in tre anni. Le 61 idee che passano la verifica del 2024-2026, tutte insieme con il 5%: più di 1.000 miliardi € in tre anni.
- **Ma quasi tutto è falso o non si può dimostrare.** Delle 61 idee che passano (solo per fortuna ne passerebbero circa 20): 7 dipendono dal primo prezzo (entrando 1-5 minuti dopo il guadagno sparisce; alle 01:00 è lo spread largo della riapertura), 7 sono solo la spinta del mercato (comprano un mercato che saliva e perdono negli anni in cui scende), 14 sono smentite dal passato (2007-2020), 26 non si possono controllare nel passato. Restano 5 idee deboli e 2 confermate.
- **Confermata in 20 anni: USDJPY, comprare quando il prezzo supera il massimo della fascia «notte asiatica 01-10»**; stop a 0,5 volte l'ampiezza della fascia, target a 5 volte lo stop, chiusura alle 23:30 (l'altra confermata è una variante della stessa idea: rottura: notte asiatica 01-09, solo buy). Guadagna in tutti e tre i periodi (fino al 2020, 2021-2023, 2024-2026), anche negli anni in cui USDJPY è andato contro (6 su 9 in guadagno): in media +0,17 R a operazione, circa 93 operazioni l'anno.
- **Con la gestione aggressiva**: con il 5% di rischio a operazione (la scelta che fa crescere di più senza azzerare il conto) l'anno tipico fa +59%, il peggiore -44%, il calo massimo è del 78%; 100 € messi nel 2007 oggi sarebbero 1,3 milioni €. Per arrivare a guadagnare 2.000 € al mese servono circa 13 anni. Con il 20% di rischio il conto si azzera nel 95% dei casi.
- **L'idea confermata e le 5 deboli tutte insieme** (circa 869 operazioni l'anno): con l'1% a operazione l'anno tipico fa +107%, i 2.000 € al mese arrivano in circa 8 anni, ma il conto passa per un calo del 71% (anno peggiore -28%); con il 2% a operazione l'anno tipico fa +241%, i 2.000 € al mese arrivano in circa 5 anni, ma il conto passa per un calo del 93% (anno peggiore -60%). Le idee deboli però potrebbero essere fortuna.
- **Una crescita del 70-80% al giorno non esce da nessuna delle 4.500 idee.** Con il 20% o più di rischio a operazione anche l'idea vera azzera il conto.

## 1. Cosa ho provato

| Famiglia | Idee | t media 2021-2023 (scelta) | t media 2024-2026 | Guadagnano nel 2024-2026 | Passano | Contrario netto |
|---|---:|---:|---:|---:|---:|---:|
| Entrata a orario fisso | 2.376 | -0,5 | -1,1 | 26% | 28 | 605 |
| Rottura di una fascia | 672 | +0,7 | -0,4 | 42% | 19 | 82 |
| Finta rottura | 672 | +0,1 | -1,0 | 22% | 5 | 124 |
| Movimento forte | 780 | +0,4 | -0,6 | 32% | 9 | 94 |

Per ogni idea si sceglie l'uscita migliore del 2021-2023 (stop, target, durata). "t" misura quanto il guadagno è chiaro: sopra 2 è difficile che sia fortuna, se si prova una cosa sola. "Contrario netto" = idee che nel 2024-2026 perdono con t sotto -2: sono 905, quasi tutte per i costi.

## 2. Le idee più belle del 2021-2023, nel 2024-2026

| t nel 2021-2023 | Idee | t media nel 2024-2026 | Guadagnano nel 2024-2026 | Passano |
|---|---:|---:|---:|---:|
| meno di 1 | 3.376 | -1,2 | 23% | 23 |
| da 1 a 2 | 907 | -0,2 | 45% | 23 |
| da 2 a 3 | 193 | +0,2 | 59% | 10 |
| da 3 a 4 | 20 | +0,5 | 65% | 3 |
| 4 o più | 4 | +5,0 | 100% | 2 |

Le 24 idee con t di almeno 3 nel 2021-2023 (per un'idea sola vorrebbe dire meno di 1 caso su 700 di essere fortuna) nel 2024-2026 fanno in media t = +1,2. Le più belle in assoluto sono quelle delle 01:00, che però dipendono dal primo prezzo (punto 4).

Le 10 più belle del 2021-2023:

| Mercato | Idea | Uscita | Operazioni | t 2021-2023 | t 2024-2026 | Media 2024-2026 (R) | t prima del 2021 (barre da 1 ora) |
|---|---|---|---:|---:|---:|---:|---:|
| XAUUSD | alle 01:00 contro del movimento dalla chiusura di ieri | stop 0,10 escursioni, target 1 volte lo stop, chiusura dopo 1 ora | 747 + 754 | +8,3 | +3,8 | +0,10 | +1,9 |
| AUDUSD | alle 01:00 sempre buy | stop 0,10 escursioni, target 1 volte lo stop, chiusura dopo 1 ora | 759 + 763 | +7,1 | +5,7 | +0,14 | -4,5 |
| XAUUSD | alle 01:00 sempre buy | stop 0,10 escursioni, target 1 volte lo stop, chiusura dopo 1 ora | 753 + 760 | +7,1 | +6,3 | +0,17 | -0,3 |
| NZDUSD | alle 01:00 sempre buy | stop 0,10 escursioni, target 1 volte lo stop, chiusura dopo 1 ora | 758 + 747 | +5,3 | +4,3 | +0,11 | -6,6 |
| USDJPY | rottura: giorno prima, solo buy | stop 0,35 escursioni, target 3 volte lo stop, chiusura alle 23:30 | 409 + 397 | +3,8 | +2,5 | +0,17 | +2,0 |
| US30 | alle 11:00 contro del movimento dall'apertura di oggi | stop 0,35 escursioni, target 1 volte lo stop, chiusura alle 23:30 | 753 + 759 | +3,8 | -1,2 | -0,04 | +0,0 |
| USDJPY | rottura: prima di Wall Street 15-16:30, solo buy | stop 0,50 escursioni, target 2 volte lo stop, chiusura alle 23:30 | 378 + 399 | +3,5 | +2,2 | +0,06 | - |
| USDJPY | rottura: giorno prima | stop 0,10 escursioni, nessun target, chiusura alle 23:30 | 640 + 632 | +3,4 | +1,8 | +0,25 | +3,8 |
| US30 | rottura: prima di Wall Street 15-16:30, solo buy | stop 0,10 escursioni, target 1 volte lo stop, chiusura dopo 1 ora | 524 + 552 | +3,4 | +0,7 | +0,03 | - |
| JPN225 | alle 01:00 sempre buy | stop 0,20 escursioni, target 2 volte lo stop, chiusura dopo 1 ora | 725 + 760 | +3,4 | +2,4 | +0,06 | -2,1 |

R = guadagno o perdita in multipli del rischio (1 R = quanto si perde se si prende lo stop), costi compresi.

## 3. Le idee che passano la verifica del 2024-2026

Passano 61 idee su 4.500: nel 2024-2026 almeno 30 operazioni, t di almeno 2, guadagno in ognuno dei tre anni e anche con costi doppi. Solo per fortuna ne passerebbero circa 20.

| Mercato | Idea | Uscita | Operazioni 2024-2026 | Media (R) | t 2021-2023 | t 2024-2026 | t prima del 2021 | Giudizio (punto 4) |
|---|---|---|---:|---:|---:|---:|---:|---|
| GBPUSD | alle 01:00 sempre buy | stop 0,20 escursioni, target 1 volte lo stop, chiusura dopo 1 ora | 763 | +0,10 | +2,7 | +7,0 | -7,0 | dipende dal primo prezzo |
| XAUUSD | alle 01:00 sempre buy | stop 0,10 escursioni, target 1 volte lo stop, chiusura dopo 1 ora | 760 | +0,17 | +7,1 | +6,3 | -0,3 | dipende dal primo prezzo |
| XAUUSD | alle 01:00 contro del movimento dalla chiusura di ieri | stop 0,10 escursioni, target 1 volte lo stop, chiusura dopo 1 ora | 754 | +0,10 | +8,3 | +3,8 | +1,9 | dipende dal primo prezzo |
| USDCHF | alle 01:00 sempre buy | stop 0,50 escursioni, target 1 volte lo stop, chiusura alle 23:30 | 763 | +0,11 | +2,3 | +3,5 | -2,3 | dipende dal primo prezzo |
| USDJPY | alle 17:00 sempre buy | stop 0,50 escursioni, target 2 volte lo stop, chiusura alle 23:30 | 761 | +0,07 | +1,7 | +3,3 | -0,6 | spinta del mercato |
| GBPUSD | alle 01:00 contro del movimento dalla chiusura di ieri | stop 0,35 escursioni, target 1 volte lo stop, chiusura dopo 4 ore | 756 | +0,06 | +0,8 | +3,3 | -3,7 | dipende dal primo prezzo |
| USDJPY | alle 18:00 sempre buy | stop 0,50 escursioni, nessun target, chiusura alle 23:30 | 762 | +0,06 | +2,2 | +3,2 | -0,6 | spinta del mercato |
| USDJPY | alle 01:00 sempre buy | stop 0,35 escursioni, target 5 volte lo stop, chiusura alle 23:30 | 763 | +0,17 | +3,1 | +3,2 | -2,2 | spinta del mercato |
| XAUUSD | rottura: giorno prima, solo buy | stop 0,10 escursioni, nessun target, chiusura dopo 1 ora | 401 | +0,25 | +2,1 | +3,0 | +4,0 | spinta del mercato |
| XAUUSD | alle 15:30 a favore del movimento dalla chiusura di ieri | stop 0,35 escursioni, target 5 volte lo stop, chiusura alle 23:30 | 759 | +0,12 | +0,0 | +2,9 | - | non verificabile |
| NAS100 | alle 14:00 contro del movimento degli ultimi 15 minuti | stop 0,50 escursioni, target 2 volte lo stop, chiusura alle 23:30 | 753 | +0,10 | +0,6 | +2,9 | - | dipende dal primo prezzo |
| USDJPY | rottura: Wall Street primi 30 min, solo buy | stop 0,50 escursioni, target 2 volte lo stop, chiusura alle 23:30 | 540 | +0,06 | +3,0 | +2,8 | - | non verificabile |
| XAUUSD | alle 18:00 a favore del movimento dall'apertura di oggi | stop 0,50 escursioni, target 1 volte lo stop, chiusura alle 23:30 | 759 | +0,05 | -0,3 | +2,8 | +0,5 | smentita dal passato |
| XAUUSD | rottura: notte asiatica 01-09 | stop 0,50 escursioni, nessun target, chiusura alle 23:30 | 551 | +0,12 | +0,5 | +2,8 | -0,1 | smentita dal passato |
| US30 | finta rottura: Europa primi 30 min | stop 0,10 escursioni, target 3 volte lo stop, chiusura alle 23:30 | 748 | +0,18 | +1,4 | +2,7 | - | non verificabile |
| USDJPY | rottura: notte asiatica 01-10, solo buy | stop 0,5 fasce, target 5 volte lo stop, chiusura alle 23:30 | 304 | +0,26 | +2,2 | +2,7 | +2,8 | confermata |
| US30 | movimento di 0,20 escursioni in 15 min (15:30-20:00), contro | stop 0,50 escursioni, nessun target, chiusura alle 23:30 | 666 | +0,11 | +0,8 | +2,7 | - | non verificabile |
| USDJPY | rottura: Europa primi 30 min, solo buy | stop 0,20 escursioni, target 3 volte lo stop, chiusura alle 23:30 | 542 | +0,18 | +2,7 | +2,7 | - | non verificabile |
| USDJPY | rottura: dati USA 15:30 (1 min), solo buy | stop 0,35 escursioni, nessun target, chiusura alle 23:30 | 636 | +0,10 | +1,8 | +2,6 | - | non verificabile |
| XAUUSD | alle 03:00 sempre buy | stop 0,35 escursioni, target 1 volte lo stop, chiusura alle 23:30 | 760 | +0,09 | +0,1 | +2,6 | +0,6 | smentita dal passato |
| GER40 | movimento di 0,20 escursioni in 5 min (10:00-15:00), a favore | stop 0,10 escursioni, target 5 volte lo stop, chiusura alle 23:30 | 223 | +0,43 | -0,0 | +2,5 | - | non verificabile |
| USDJPY | rottura: giorno prima, solo buy | stop 0,35 escursioni, target 3 volte lo stop, chiusura alle 23:30 | 397 | +0,17 | +3,8 | +2,5 | +2,0 | spinta del mercato |
| JPN225 | movimento di 0,20 escursioni in 60 min (10:00-15:00), a favore | stop 0,50 escursioni, target 2 volte lo stop, chiusura alle 23:30 | 427 | +0,10 | -0,5 | +2,5 | +0,3 | smentita dal passato |
| USDJPY | alle 09:00 a favore del movimento dall'apertura di oggi | stop 0,35 escursioni, target 2 volte lo stop, chiusura alle 23:30 | 763 | +0,10 | +1,8 | +2,5 | +1,9 | debole |
| XAUUSD | rottura: giorno prima | stop 0,10 escursioni, target 3 volte lo stop, chiusura dopo 4 ore | 646 | +0,17 | +1,5 | +2,5 | +3,7 | debole |
| USDJPY | alle 16:30 sempre buy | stop 0,50 escursioni, target 3 volte lo stop, chiusura alle 23:30 | 762 | +0,06 | +1,0 | +2,5 | - | non verificabile |
| USDCHF | rottura: notte asiatica 01-10, solo sell | stop 0,10 escursioni, nessun target, chiusura alle 23:30 | 327 | +0,57 | -0,8 | +2,5 | +1,8 | debole |
| XAUUSD | alle 09:00 a favore del movimento dalla chiusura di ieri | stop 0,35 escursioni, nessun target, chiusura alle 23:30 | 760 | +0,11 | -0,5 | +2,4 | -0,5 | smentita dal passato |
| US30 | alle 18:00 a favore del movimento dall'apertura di oggi | stop 0,20 escursioni, target 3 volte lo stop, chiusura alle 23:30 | 758 | +0,12 | -0,7 | +2,4 | +1,4 | debole |
| US30 | movimento di 0,10 escursioni in 60 min (10:00-15:00), a favore | stop 0,50 escursioni, target 3 volte lo stop, chiusura alle 23:30 | 718 | +0,10 | +0,9 | +2,4 | +1,1 | debole |
| XAUUSD | alle 14:00 a favore del movimento dall'apertura di oggi | stop 0,50 escursioni, nessun target, chiusura alle 23:30 | 759 | +0,08 | +1,6 | +2,4 | -0,1 | smentita dal passato |
| USDJPY | rottura: Wall Street primi 5 min, solo buy | stop 0,50 escursioni, target 2 volte lo stop, chiusura alle 23:30 | 650 | +0,06 | +1,4 | +2,4 | - | non verificabile |
| USDCAD | movimento di 0,10 escursioni in 5 min (10:00-15:00), contro | stop 0,50 escursioni, target 2 volte lo stop, chiusura alle 23:30 | 410 | +0,12 | +1,1 | +2,3 | - | non verificabile |
| USDJPY | rottura: Europa prima ora, solo buy | stop 0,20 escursioni, target 3 volte lo stop, chiusura alle 23:30 | 482 | +0,16 | +2,9 | +2,3 | +1,4 | spinta del mercato |
| GER40 | alle 17:00 a favore del movimento dall'apertura di oggi | stop 0,20 escursioni, nessun target, chiusura alle 23:30 | 746 | +0,12 | +0,9 | +2,3 | - | non verificabile |
| XAUUSD | alle 14:00 a favore del movimento dalla chiusura di ieri | stop 0,50 escursioni, nessun target, chiusura alle 23:30 | 759 | +0,08 | +1,4 | +2,3 | +0,1 | smentita dal passato |
| XAUUSD | alle 09:00 a favore del movimento degli ultimi 240 minuti | stop 0,50 escursioni, target 5 volte lo stop, chiusura alle 23:30 | 760 | +0,08 | +1,6 | +2,3 | -0,2 | smentita dal passato |
| JPN225 | alle 03:00 a favore del movimento degli ultimi 15 minuti | stop 0,10 escursioni, nessun target, chiusura alle 23:30 | 754 | +0,30 | +1,9 | +2,3 | - | non verificabile |
| GER40 | rottura: Europa prima ora | stop 0,5 fasce, nessun target, chiusura alle 23:30 | 690 | +0,22 | +2,3 | +2,3 | - | non verificabile |
| GER40 | movimento di 0,20 escursioni in 15 min (10:00-15:00), a favore | stop 0,10 escursioni, target 5 volte lo stop, chiusura alle 23:30 | 526 | +0,24 | +0,2 | +2,3 | - | non verificabile |
| XAUUSD | finta rottura: Europa primi 5 min | stop 0,35 escursioni, nessun target, chiusura alle 23:30 | 759 | +0,11 | +0,1 | +2,3 | - | non verificabile |
| GER40 | rottura: Wall Street primi 15 min | stop 1,0 fasce, target 5 volte lo stop, chiusura alle 23:30 | 742 | +0,14 | +1,3 | +2,2 | - | non verificabile |
| USDJPY | finta rottura: Wall Street primi 5 min, solo buy | stop 0,50 escursioni, target 2 volte lo stop, chiusura alle 23:30 | 631 | +0,05 | +1,4 | +2,2 | - | non verificabile |
| JPN225 | movimento di 0,20 escursioni in 15 min (01:00-23:00), a favore | stop 0,10 escursioni, nessun target, chiusura dopo 4 ore | 655 | +0,22 | +0,5 | +2,2 | - | non verificabile |
| GER40 | alle 17:00 a favore del movimento dalla chiusura di ieri | stop 0,20 escursioni, nessun target, chiusura alle 23:30 | 746 | +0,11 | +1,0 | +2,2 | - | non verificabile |
| USDJPY | finta rottura: Wall Street primi 30 min, solo buy | stop 0,35 escursioni, nessun target, chiusura alle 23:30 | 474 | +0,08 | +0,4 | +2,2 | - | non verificabile |
| JPN225 | alle 03:00 a favore del movimento degli ultimi 60 minuti | stop 0,10 escursioni, nessun target, chiusura alle 23:30 | 755 | +0,28 | +1,2 | +2,2 | +0,0 | smentita dal passato |
| USDJPY | alle 10:00 contro del movimento degli ultimi 15 minuti | stop 0,20 escursioni, nessun target, chiusura alle 23:30 | 753 | +0,18 | +0,5 | +2,2 | - | dipende dal primo prezzo |
| US30 | movimento di 0,35 escursioni in 15 min (15:30-20:00), contro | stop 0,35 escursioni, nessun target, chiusura alle 23:30 | 322 | +0,17 | +1,8 | +2,1 | - | non verificabile |
| USDJPY | rottura: notte asiatica 01-09, solo buy | stop 0,50 escursioni, target 2 volte lo stop, chiusura alle 23:30 | 345 | +0,10 | +3,0 | +2,1 | +2,8 | confermata |
| GER40 | rottura: Europa prima ora, solo sell | stop 0,5 fasce, nessun target, chiusura alle 23:30 | 395 | +0,31 | +1,5 | +2,1 | - | non verificabile |
| JPN225 | alle 03:00 a favore del movimento dall'apertura di oggi | stop 0,10 escursioni, nessun target, chiusura dopo 1 ora | 759 | +0,13 | +0,1 | +2,1 | -1,2 | smentita dal passato |
| US30 | rottura: Europa primi 5 min | stop 0,50 escursioni, target 3 volte lo stop, chiusura alle 23:30 | 759 | +0,08 | +0,3 | +2,1 | - | non verificabile |
| XAUUSD | alle 03:00 contro del movimento dalla chiusura di ieri | stop 0,35 escursioni, nessun target, chiusura alle 23:30 | 759 | +0,12 | +0,9 | +2,1 | +0,7 | smentita dal passato |
| USDJPY | movimento di 0,35 escursioni in 15 min (01:00-23:00), a favore | stop 0,50 escursioni, nessun target, chiusura dopo 4 ore | 243 | +0,18 | +2,1 | +2,1 | - | non verificabile |
| JPN225 | rottura: notte asiatica 01-10 | stop 0,20 escursioni, target 5 volte lo stop, chiusura alle 23:30 | 363 | +0,19 | +1,5 | +2,0 | +0,6 | smentita dal passato |
| GER40 | rottura: Wall Street prima ora | stop 1,0 fasce, target 1 volte lo stop, chiusura dopo 1 ora | 668 | +0,04 | +1,6 | +2,0 | - | non verificabile |
| USDJPY | alle 11:00 a favore del movimento degli ultimi 240 minuti | stop 0,20 escursioni, target 5 volte lo stop, chiusura alle 23:30 | 760 | +0,13 | +1,3 | +2,0 | -1,5 | smentita dal passato |
| XAUUSD | alle 11:00 a favore del movimento dalla chiusura di ieri | stop 0,20 escursioni, nessun target, chiusura alle 23:30 | 759 | +0,14 | +1,6 | +2,0 | +0,7 | smentita dal passato |
| UK100 | finta rottura: giorno prima, solo buy | stop 0,5 fasce, target 1 volte lo stop, chiusura alle 23:30 | 312 | +0,10 | +0,4 | +2,0 | -1,7 | spinta del mercato |
| GER40 | rottura: Europa primi 30 min, solo buy | stop 0,50 escursioni, target 2 volte lo stop, chiusura alle 23:30 | 464 | +0,09 | +2,0 | +2,0 | - | non verificabile |

t prima del 2021: la stessa regola con le barre da 1 ora, fino al 2020 (dati che la scelta non ha mai visto). Si può fare solo per le idee con orari sull'ora piena.

## 4. Vere o false? I controlli

**Il primo prezzo.** Le idee a orario fisso rifatte entrando qualche minuto dopo. Alle 01:00 del server il mercato riapre dopo la pausa e per qualche minuto lo spread è largo. I dati hanno solo il prezzo bid, che in quei minuti è basso; un acquisto vero paga l'ask, che è alto. Comprare al primo prezzo delle 01:00 sembra un affare, ma è un errore dei dati. Negli altri casi il guadagno c'è solo nel primo minuto: troppo fragile per un EA.

| Mercato | Idea | t 2024-2026 entrando subito | +1 min | +2 min | +5 min | +10 min | +15 min | +30 min | Giudizio |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| GBPUSD | alle 01:00 sempre buy | +7,0 | -3,9 | -5,4 | -5,6 | -6,9 | -6,1 | -6,9 | dipende dal primo prezzo |
| XAUUSD | alle 01:00 sempre buy | +6,3 | +1,1 | +2,1 | -0,3 | +0,3 | +0,8 | -0,1 | dipende dal primo prezzo |
| XAUUSD | alle 01:00 contro del movimento dalla chiusura di ieri | +3,8 | +1,8 | +1,0 | -1,0 | -1,3 | -1,6 | +0,7 | dipende dal primo prezzo |
| USDCHF | alle 01:00 sempre buy | +3,5 | +1,1 | +0,6 | +0,0 | -0,5 | -0,6 | -0,9 | dipende dal primo prezzo |
| GBPUSD | alle 01:00 contro del movimento dalla chiusura di ieri | +3,3 | -1,8 | -1,0 | -2,2 | -1,8 | -1,3 | -1,2 | dipende dal primo prezzo |
| USDJPY | alle 01:00 sempre buy | +3,2 | +2,2 | +2,0 | +2,2 | +2,0 | +1,9 | +1,8 | spinta del mercato |
| NAS100 | alle 14:00 contro del movimento degli ultimi 15 minuti | +2,9 | +1,6 | +1,8 | +0,5 | +2,0 | +1,2 | -0,7 | dipende dal primo prezzo |
| USDJPY | alle 10:00 contro del movimento degli ultimi 15 minuti | +2,2 | +0,6 | +0,4 | +0,8 | +0,3 | -0,8 | -0,2 | dipende dal primo prezzo |

**La spinta del mercato.** Un'idea che compra sempre guadagna anche solo perché il mercato sale. Deve guadagnare anche negli anni in cui il mercato è andato contro di lei (fino al 2020).

| Mercato | Idea | Anni in cui il mercato è andato contro | In guadagno | Somma in quegli anni (R) | Giudizio |
|---|---|---:|---:|---:|---|
| USDJPY | alle 17:00 sempre buy | 9 | 1 | -54 | spinta del mercato |
| USDJPY | alle 18:00 sempre buy | 9 | 3 | -40 | spinta del mercato |
| USDJPY | alle 01:00 sempre buy | 9 | 1 | -241 | spinta del mercato |
| XAUUSD | rottura: giorno prima, solo buy | 1 | 0 | -5 | spinta del mercato |
| USDJPY | rottura: notte asiatica 01-10, solo buy | 9 | 6 | +53 | confermata |
| XAUUSD | alle 03:00 sempre buy | 1 | 1 | +8 | smentita dal passato |
| USDJPY | rottura: giorno prima, solo buy | 9 | 3 | -46 | spinta del mercato |
| USDCHF | rottura: notte asiatica 01-10, solo sell | 5 | 4 | +195 | debole |
| USDJPY | rottura: Europa prima ora, solo buy | 9 | 5 | -36 | spinta del mercato |
| USDJPY | rottura: notte asiatica 01-09, solo buy | 9 | 4 | +5 | confermata |
| UK100 | finta rottura: giorno prima, solo buy | 2 | 0 | -18 | spinta del mercato |

**Il passato con barre da 1 ora.** Prima si controlla che le barre da 1 ora diano gli stessi numeri delle barre da 1 minuto nel 2021-2026; se no, il passato non vale (le barre da 1 ora vedono male gli stop stretti).

| Mercato | Idea | t 2021-2023: 1 min / 1 ora | t 2024-2026: 1 min / 1 ora | Prima del 2021 | Giudizio |
|---|---|---:|---:|---|---|
| XAUUSD | alle 18:00 a favore del movimento dall'apertura di oggi | -0,3 / -0,3 | +2,8 / +2,8 | 545 operazioni in 3 anni (2018-2020), media +0,01 R, t +0,5, in guadagno 2 anni su 3 | smentita dal passato |
| XAUUSD | rottura: notte asiatica 01-09 | +0,5 / +0,6 | +2,8 / +2,8 | 438 operazioni in 3 anni (2018-2020), media -0,01 R, t -0,1, in guadagno 1 anni su 3 | smentita dal passato |
| USDJPY | rottura: notte asiatica 01-10, solo buy | +2,2 / +2,3 | +2,7 / +2,7 | 1.243 operazioni in 14 anni (2007-2020), media +0,13 R, t +2,8, in guadagno 11 anni su 14 | confermata |
| XAUUSD | alle 03:00 sempre buy | +0,1 / +0,0 | +2,6 / +2,5 | 598 operazioni in 4 anni (2007-2020), media +0,02 R, t +0,6, in guadagno 2 anni su 4 | smentita dal passato |
| JPN225 | movimento di 0,20 escursioni in 60 min (10:00-15:00), a favore | -0,5 / -1,3 | +2,5 / +1,7 | 198 operazioni in 3 anni (2018-2020), media +0,02 R, t +0,3, in guadagno 2 anni su 3 | smentita dal passato |
| USDJPY | alle 09:00 a favore del movimento dall'apertura di oggi | +1,8 / +1,9 | +2,5 / +2,4 | 3.597 operazioni in 14 anni (2007-2020), media +0,04 R, t +1,9, in guadagno 10 anni su 14 | debole |
| XAUUSD | rottura: giorno prima | +1,5 / +3,1 | +2,5 / +5,5 | 495 operazioni in 4 anni (2007-2020), media +0,29 R, t +3,7, in guadagno 4 anni su 4 | debole |
| USDCHF | rottura: notte asiatica 01-10, solo sell | -0,8 / +0,1 | +2,5 / +2,8 | 1.785 operazioni in 14 anni (2007-2020), media +0,21 R, t +1,8, in guadagno 12 anni su 14 | debole |
| XAUUSD | alle 09:00 a favore del movimento dalla chiusura di ieri | -0,5 / -0,4 | +2,4 / +2,5 | 544 operazioni in 3 anni (2018-2020), media -0,03 R, t -0,5, in guadagno 1 anni su 3 | smentita dal passato |
| US30 | alle 18:00 a favore del movimento dall'apertura di oggi | -0,7 / -0,8 | +2,4 / +2,4 | 543 operazioni in 3 anni (2018-2020), media +0,08 R, t +1,4, in guadagno 2 anni su 3 | debole |
| US30 | movimento di 0,10 escursioni in 60 min (10:00-15:00), a favore | +0,9 / +1,0 | +2,4 / +1,4 | 401 operazioni in 3 anni (2018-2020), media +0,06 R, t +1,1, in guadagno 2 anni su 3 | debole |
| XAUUSD | alle 14:00 a favore del movimento dall'apertura di oggi | +1,6 / +1,6 | +2,4 / +2,4 | 544 operazioni in 3 anni (2018-2020), media -0,01 R, t -0,1, in guadagno 2 anni su 3 | smentita dal passato |
| XAUUSD | alle 14:00 a favore del movimento dalla chiusura di ieri | +1,4 / +1,5 | +2,3 / +2,4 | 544 operazioni in 3 anni (2018-2020), media +0,00 R, t +0,1, in guadagno 1 anni su 3 | smentita dal passato |
| XAUUSD | alle 09:00 a favore del movimento degli ultimi 240 minuti | +1,6 / +1,5 | +2,3 / +2,5 | 544 operazioni in 3 anni (2018-2020), media -0,01 R, t -0,2, in guadagno 1 anni su 3 | smentita dal passato |
| JPN225 | alle 03:00 a favore del movimento degli ultimi 60 minuti | +1,2 / +1,0 | +2,2 / +2,2 | 548 operazioni in 3 anni (2018-2020), media +0,01 R, t +0,0, in guadagno 2 anni su 3 | smentita dal passato |
| USDJPY | rottura: notte asiatica 01-09, solo buy | +3,0 / +3,0 | +2,1 / +1,9 | 1.375 operazioni in 14 anni (2007-2020), media +0,07 R, t +2,8, in guadagno 9 anni su 14 | confermata |
| JPN225 | alle 03:00 a favore del movimento dall'apertura di oggi | +0,1 / +0,2 | +2,1 / +2,1 | 545 operazioni in 3 anni (2018-2020), media -0,07 R, t -1,2, in guadagno 1 anni su 3 | smentita dal passato |
| XAUUSD | alle 03:00 contro del movimento dalla chiusura di ieri | +0,9 / +1,0 | +2,1 / +2,1 | 596 operazioni in 4 anni (2007-2020), media +0,05 R, t +0,7, in guadagno 2 anni su 4 | smentita dal passato |
| JPN225 | rottura: notte asiatica 01-10 | +1,5 / +1,5 | +2,0 / +2,0 | 117 operazioni in 3 anni (2018-2020), media +0,10 R, t +0,6, in guadagno 1 anni su 3 | smentita dal passato |
| USDJPY | alle 11:00 a favore del movimento degli ultimi 240 minuti | +1,3 / +1,4 | +2,0 / +2,2 | 3.586 operazioni in 14 anni (2007-2020), media -0,04 R, t -1,5, in guadagno 4 anni su 14 | smentita dal passato |
| XAUUSD | alle 11:00 a favore del movimento dalla chiusura di ieri | +1,6 / +1,6 | +2,0 / +2,0 | 543 operazioni in 3 anni (2018-2020), media +0,06 R, t +0,7, in guadagno 2 anni su 3 | smentita dal passato |

**Riassunto.**

| Giudizio | Idee |
|---|---:|
| confermata | 2 |
| debole | 5 |
| smentita dal passato | 14 |
| spinta del mercato | 7 |
| dipende dal primo prezzo | 7 |
| non verificabile | 26 |

## 5. Gestione aggressiva

Rischio fisso: a ogni operazione si rischia la stessa quota del conto (il lotto si calcola dallo stop); il conto cresce con l'interesse composto. Leva massima 1:1000, partenza 100 €.

**Sulla carta.** "Un anno simulato": operazioni del 2024-2026 estratte a caso.

XAUUSD: alle 01:00 contro del movimento dalla chiusura di ieri (la più bella del 2021-2023):

| Rischio per operazione | 100 € dal 2021 a fine 2023 | 100 € dal 2024 a oggi | Un anno simulato: a metà dei casi | Conti azzerati |
|---|---:|---:|---:|---:|
| 5% | 69.335 € | 2.995 € | 322 € | 0% |
| 20% | 256,0 miliardi € | 132.142 € | 1.256 € | 1% |
| 50% | più di 1.000 miliardi € | 0 € (conto azzerato) | 0 € (conto azzerato) | 78% |

tutte le 61 idee che passano insieme:

| Rischio per operazione | 100 € dal 2021 a fine 2023 | 100 € dal 2024 a oggi | Un anno simulato: a metà dei casi | Conti azzerati |
|---|---:|---:|---:|---:|
| 5% | più di 1.000 miliardi € | più di 1.000 miliardi € | più di 1.000 miliardi € | 0% |
| 20% | 0 € (conto azzerato) | 0 € (conto azzerato) | 0 € (conto azzerato) | 100% |
| 50% | 0 € (conto azzerato) | 0 € (conto azzerato) | 0 € (conto azzerato) | 100% |

**L'idea confermata, dal 2007** (USDJPY: rottura: notte asiatica 01-10, solo buy: 1.850 operazioni, media +0,17 R, t +4,3; il rischio che fa crescere di più è 7,0%).

| Rischio per operazione | 100 € dal 2007 a oggi | Calo massimo | Anno peggiore | Anno tipico | Anni in perdita | Dopo 5 anni (a metà dei casi) | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € | Conti azzerati in 15 anni |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1% | 1.668 € | 22% | -7% | +15% | 3 su 20 | 204 € | 172.891 € | più di 15 | 0% |
| 2% | 17.158 € | 41% | -16% | +29% | 4 su 20 | 368 € | 94.473 € | più di 15 (ci arriva meno dell'1% dei percorsi) | 0% |
| 5% | 1,3 milioni € | 78% | -44% | +59% | 4 su 20 | 1.112 € | 50.891 € | 13 (ci arriva il 64% dei percorsi) | 0% |
| 10% | 531.289 € | 99% | -80% | +49% | 7 su 20 | 910 € | 59.611 € | 13 (ci arriva il 58% dei percorsi) | 11% |
| 20% | 0 € (conto azzerato) | 100% | -99% | -67% | 14 su 20 | 0 € (conto azzerato) | - | - | 95% |
| 35% | 0 € (conto azzerato) | 100% | -100% | -100% | 18 su 20 | 0 € (conto azzerato) | - | - | 100% |

**L'idea confermata e le deboli insieme, dal 2007** (le 7 idee confermate o deboli insieme: 17.260 operazioni, media +0,10 R, t +6,4; il rischio che fa crescere di più è 3,8%).

| Rischio per operazione | 100 € dal 2007 a oggi | Calo massimo | Anno peggiore | Anno tipico | Anni in perdita | Dopo 5 anni (a metà dei casi) | Conto che rende 2.000 € al mese | Anni per arrivarci da 100 € | Conti azzerati in 15 anni |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1% | 294,9 milioni € | 71% | -28% | +107% | 2 su 20 | 4.025 € | 32.053 € | 8 (ci arriva il 100% dei percorsi) | 0% |
| 2% | più di 1.000 miliardi € | 93% | -60% | +241% | 3 su 20 | 45.607 € | 18.586 € | 5 (ci arriva il 100% dei percorsi) | 0% |
| 5% | più di 1.000 miliardi € | 100% | -98% | +328% | 9 su 20 | 114.172 € | 15.515 € | 4 (ci arriva il 92% dei percorsi) | 8% |
| 10% | 0 € (conto azzerato) | 100% | -100% | -90% | 13 su 20 | 0 € (conto azzerato) | - | - | 98% |
| 20% | 0 € (conto azzerato) | 100% | -100% | -100% | 20 su 20 | 0 € (conto azzerato) | - | - | 100% |
| 35% | 0 € (conto azzerato) | 100% | -100% | -100% | 20 su 20 | 0 € (conto azzerato) | - | - | 100% |

Barre da 1 ora fino al 2020, da 1 minuto dopo. Anno tipico: a metà dei 2.000 anni simulati (operazioni di tutta la storia estratte a caso) il conto cresce almeno così. Conto che rende 2.000 € al mese: quello che, con la crescita dell'anno tipico, guadagna 2.000 € al mese. Anni per arrivarci: partendo da 100 €, a metà dei 2.000 percorsi simulati di 15 anni. Le operazioni di idee diverse aperte insieme si contano una dopo l'altra.

## 6. Idee dai lavori pubblicati

Regole prese dai lavori, senza scegliere niente sui dati.

| Strategia | Mercato | Operazioni 2021-2023 | Media | t | Operazioni 2024-2026 | Media | t |
|---|---|---:|---:|---:|---:|---:|---:|
| apertura 5 min | US500 | 750 | +0,18 R | +1,8 | 755 | -0,02 R | -0,2 |
| apertura 5 min, senza target | US500 | 750 | +0,21 R | +1,7 | 755 | -0,11 R | -1,3 |
| ultima mezz'ora | US500 | 706 | -0,03 R | -1,9 | 700 | -0,01 R | -0,6 |
| zona di rumore | US500 | 412 | +4,74 pb | +1,5 | 394 | -1,52 pb | -0,6 |
| apertura 5 min | NAS100 | 752 | +0,05 R | +0,6 | 753 | +0,04 R | +0,4 |
| apertura 5 min, senza target | NAS100 | 752 | +0,04 R | +0,4 | 753 | +0,12 R | +1,1 |
| ultima mezz'ora | NAS100 | 707 | -0,05 R | -4,8 | 692 | -0,01 R | -1,0 |
| zona di rumore | NAS100 | 394 | +7,69 pb | +2,0 | 311 | +3,73 pb | +0,8 |
| apertura 5 min | US30 | 768 | -0,06 R | -0,8 | 755 | +0,05 R | +0,6 |
| apertura 5 min, senza target | US30 | 768 | -0,05 R | -0,6 | 755 | +0,04 R | +0,4 |
| ultima mezz'ora | US30 | 707 | -0,01 R | -1,1 | 699 | -0,02 R | -1,8 |
| zona di rumore | US30 | 409 | -1,65 pb | -0,6 | 397 | -2,95 pb | -1,2 |
| apertura 5 min | GER40 | 498 | +0,07 R | +0,5 | 741 | +0,00 R | +0,1 |
| apertura 5 min, senza target | GER40 | 498 | +0,30 R | +1,5 | 741 | -0,08 R | -0,9 |
| apertura 5 min | UK100 | 736 | -0,10 R | -1,2 | 730 | -0,00 R | -0,0 |
| apertura 5 min, senza target | UK100 | 736 | -0,07 R | -0,8 | 730 | +0,09 R | +0,8 |

pb = punti base del prezzo per giorno (1 pb = 0,01%), costi compresi.
