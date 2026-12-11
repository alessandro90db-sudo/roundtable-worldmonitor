# Il paniere grande su un conto prop da 100.000 (due fasi)

Il paniere grande (punto 29 del README, con i costi doppi) su un conto di una prop a due fasi con regole tipo FTMO: obiettivo +10% e poi +5%, perdita del giorno 5%, perdita massima 10%, almeno 4 giorni. Le regole dello studio sono in `research/paniere_prop.py`. Il conto è valutato ora per ora con le operazioni vere nel loro ordine, e le perdite aperte al prezzo peggiore di ogni ora. L'EA è `mt5/PaniereGrande.mq5` con la difesa per le prop: chiude tutto a −4,0% nel giorno (e riparte il giorno dopo) e a −9,5% in tutto.

Operazioni del paniere: 61.194. Partenze: ogni giorno dal 03/01/2010. Prezzi fino al 10/12/2026.

## In breve

- **Le due fasi, con lo 0,25% a operazione:** si passano 74 volte su 100 (con le partenze dal 2023: 100 su 100). Dalla partenza al conto finanziato servono in mediana 109 giorni (9 volte su 10 meno di 187).
- **In alcuni anni passare è difficile:** con le partenze del 2014, 2015 e 2018 si passa solo da 24 a 37 volte su 100.
- **Il conto finanziato, con lo 0,1% a operazione:** in 12 mesi non si è mai perso, ma con le partenze del 2018 e 2019 il conto è sceso fino al −9,3%, vicino al limite del 10%: il rischio non va alzato. Si preleva in media il 14,4% del conto in 12 mesi (dal 2023: 19,1%): con 100.000 e l'80% al trader sono circa **960 € al mese** (dal 2023: 1.270 €).
- **Per 2.000-3.000 € al mese servono 2-3 conti da 100.000.** Con lo stesso EA i conti vanno su e giù insieme: se uno si perde, di solito si perdono tutti.
- **Più rischio nel conto finanziato rende di più, ma il conto si perde più spesso:** con lo 0,15% si preleva il 21,2% in 12 mesi, ma il conto si perde 14 volte su 100.
- **La difesa dell'EA nei numeri cambia poco:** le perdite del paniere sono lente, non crolli di un giorno. Serve contro i crolli veloci e gli slittamenti, che le barre da 1 ora non vedono. Va messa appena sotto i limiti della prop: con la perdita massima al 9% invece del 9,5% l'EA si sarebbe fermato nel 2,3% dei conti finanziati.
- I risultati passati non garantiscono quelli futuri, e le regole delle prop cambiano. Prima di comprare una prova: l'EA su un conto di prova gratuito della prop, per vedere nomi dei mercati, leva, costi e margine.

## Le due fasi

Su 100 partenze, quante passano le due fasi (contando solo quelle finite: le altre sono ancora in corso alla fine dei prezzi). *Rotte*: il conto si rompe per la perdita del giorno o la perdita massima. *Ferme*: l'EA si ferma da solo a −9,5%. Giorni di calendario dalla partenza al conto finanziato.

| Rischio a operazione | Passa la fase 1 | Passa le due fasi | Rotte | Ferme | Giorni (mediana) | 9 volte su 10 meno di | Dal 2023: passa | Dal 2023: giorni | Difesa al 9%: passa | Senza difesa: passa |
|---|---|---|---|---|---|---|---|---|---|---|
| 0,15% | 95% | **91%** | 0% | 9,5% | 208 | 530 | 100% | 184 | 89% | 92% |
| 0,2% | 87% | **81%** | 0,8% | 19% | 148 | 331 | 100% | 137 | 79% | 83% |
| 0,25% | 80% | **74%** | 0,9% | 25% | 109 | 187 | 100% | 102 | 72% | 75% |
| 0,3% | 77% | **72%** | 3,1% | 25% | 86 | 167 | 86% | 75 | 67% | 74% |
| 0,4% | 73% | **62%** | 6,7% | 31% | 58 | 108 | 65% | 48 | 60% | 64% |
| 0,5% | 65% | **50%** | 15% | 35% | 43 | 82 | 54% | 36 | 47% | 53% |

Partenze: 4.689 (dal 2023: 626). Da pessimisti le chiusure della difesa avvengono al prezzo peggiore dell'ora: nei numeri la difesa non salva mai un conto nell'ora stessa del crollo.

## Il conto finanziato (12 mesi)

Da ogni giorno, un conto finanziato da 100.000 per 12 mesi, con la difesa dell'EA. Ogni 14 giorni si preleva il guadagno chiuso (con il cuscinetto: solo quello oltre il +5%). *Perso*: conto rotto o EA fermo. *Calo peggiore*: il punto più basso del conto rispetto al saldo iniziale, tra tutte le partenze. *Prelevato*: % del conto in 12 mesi, prima della quota della prop (si riceve l'80%).

| Rischio a operazione | Cuscinetto | Perso in 12 mesi | Calo peggiore | Prelevato (media) | Mediana | 1 volta su 10 meno di | € al mese (80%, conto da 100.000) | Dal 2023: perso | Dal 2023: prelevato | Difesa al 9%: perso | Senza difesa: perso |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0,1% | 0% | **0%** | −9,3% | 14,4% | 15,3% | 4,7% | 960 € | 0% | 19,1% | 2,3% | 0% |
| 0,1% | 5% | **0%** | −9,3% | 9,6% | 10,3% | 0,0% | 640 € | 0% | 14,1% | 0,2% | 0% |
| 0,15% | 0% | **14%** | −10,0% | 21,2% | 22,9% | 5,5% | 1.420 € | 0% | 28,6% | 17% | 11% |
| 0,15% | 5% | **4,9%** | −10,0% | 16,6% | 17,9% | 1,4% | 1.110 € | 0% | 23,6% | 5,9% | 4,1% |
| 0,2% | 0% | **29%** | −10,1% | 27,2% | 30,5% | 2,4% | 1.810 € | 0% | 38,2% | 31% | 26% |
| 0,2% | 5% | **14%** | −10,3% | 23,2% | 25,5% | 0,0% | 1.550 € | 0% | 33,2% | 16% | 12% |

Partenze: 4.984 (dal 2023: 921).

## Anno per anno

Le due fasi con lo 0,25% e il conto finanziato con lo 0,1%, per anno di partenza (con la difesa).

| Anno di partenza | Passa le due fasi | Giorni (mediana) | Conto finanziato perso in 12 mesi | Calo peggiore | Prelevato in 12 mesi (media) |
|---|---|---|---|---|---|
| 2010 | 88% | 148 | 0% | −7,2% | 10,6% |
| 2011 | 67% | 92 | 0% | −7,4% | 11,4% |
| 2012 | 96% | 102 | 0% | −4,1% | 21,4% |
| 2013 | 93% | 93 | 0% | −5,9% | 14,2% |
| 2014 | 37% | 109 | 0% | −5,9% | 10,1% |
| 2015 | 30% | 118 | 0% | −6,9% | 5,9% |
| 2016 | 60% | 123 | 0% | −8,8% | 6,7% |
| 2017 | 56% | 156 | 0% | −6,8% | 9,3% |
| 2018 | 24% | 226 | 0% | −9,3% | 4,7% |
| 2019 | 59% | 128 | 0% | −9,3% | 14,1% |
| 2020 | 100% | 72 | 0% | −3,6% | 27,0% |
| 2021 | 100% | 124 | 0% | −3,7% | 18,5% |
| 2022 | 100% | 90 | 0% | −4,1% | 18,7% |
| 2023 | 100% | 102 | 0% | −4,1% | 18,8% |
| 2024 | 100% | 100 | 0% | −3,9% | 17,6% |
| 2025 | – | – | 0% | −3,0% | 21,0% |
| 2026 | – | – | – | – | – |

## Margine

Valore delle posizioni aperte insieme, in volte il conto, con lo 0,1% a operazione (operazioni dal 2019). Con un rischio doppio il valore è doppio.

| Mercati | Massimo | 99 volte su 100 meno di |
|---|---|---|
| valute | 5,8 | 3,0 |
| oro | 1,1 | 0,7 |
| indici | 0,4 | 0,3 |
| petrolio | 1,0 | 0,7 |
| tutti | 6,4 | 3,5 |

Margine usato (in % del conto) con alcune leve di esempio. La leva vera va controllata sul conto: cambia da prop a prop, da conto a conto e nel tempo.

| Leve | Rischio 0,1%: massimo | Rischio 0,25%: massimo | Rischio 0,3%: massimo |
|---|---|---|---|
| 1:30 per tutto | 21% | 53% | 64% |
| valute 1:30, oro 1:9, indici 1:15, petrolio 1:9 | 33% | 83% | 99% |
| valute 1:100, oro 1:50, indici 1:50, petrolio 1:20 | 10% | 24% | 29% |

Se il margine non basta, l'EA apre un lotto più piccolo o salta l'operazione (lo scrive nel log): lo studio invece le conta tutte.

## Limiti

- **Barre da 1 ora.** Dentro l'ora non si sa l'ordine dei prezzi: le perdite aperte sono contate al prezzo peggiore dell'ora di ogni operazione, tutte insieme (da pessimisti).
- **Costi:** quelli doppi del paniere (uno spread in più a ogni operazione). La commissione della prop e lo spread del suo server possono essere diversi.
- **Regole della prop:** quelle di oggi delle prop più note, semplificate (per esempio i giorni minimi sono giorni di calendario con i prezzi). Le regole su notizie e posizioni tenute nel fine settimana cambiano da conto a conto: per un EA che tiene le posizioni più giorni serve un conto che lo permetta.
- **Il conto finanziato non cresce:** niente aumenti del conto e niente quote più alte nel tempo.
- **Molti conti con lo stesso EA** non dividono il rischio: perdono negli stessi giorni.
- I risultati passati non garantiscono quelli futuri. Una parte del guadagno del paniere può essere fortuna, anche se le regole delle idee sono state fissate prima degli anni di verifica.
