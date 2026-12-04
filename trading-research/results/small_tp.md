# Target piccolo con +1 $ netto per operazione: test tick per tick con costi reali (oro)

Regole complete nel docstring di `research/small_tp.py`. Dati: XAUUSDT perpetual di Binance, 41.942.628 scambi dal 1 settembre al 30 novembre 2026. Nel periodo l'oro e' passato da 4.457 a 3.626 $ (minimo 3.434, massimo 4.515).

Costo del broker 0,20 $/oz andata e ritorno. Target = costo + 1 $ netto: 1,20 $/oz con 0,01 lotti, 0,30 $/oz con 0,10 lotti, 0,21 $/oz con 1 lotto. Importi in dollari per operazione, alla dimensione indicata.

**Lordo medio** = risultato medio prima dei costi del broker (dentro c'e' solo lo slittamento degli stop). **Vincite teoriche** = la percentuale che darebbe il lancio di una moneta: stop / (stop + target).

## Il metodo con target fisso: 1,20 $ di prezzo, guadagno che cresce con i lotti

Target = costi di 0,01 lotti (0,20 $) + 1 $ = 1,20 $ dal prezzo d'ingresso, uguale per ogni lotto: +1 $ con 0,01 lotti, +2 $ con 0,02, +10 $ con 0,10. Un'operazione ogni ora, direzione casuale, nessuno stop. Con lotti diversi tutti gli importi si moltiplicano, guadagni e perdite insieme.

| Lotti | Operazioni chiuse | Di cui in perdita | Guadagno delle chiuse | Operazioni mai chiuse | Valore delle mai chiuse al 30 novembre | Equity finale | Momento peggiore |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0,01 lotti | 1.479 | 0 | +1.479 $ | 15 | -6.381 $ | -4.902 $ | -8.251 $ |
| 0,02 lotti | 1.479 | 0 | +2.958 $ | 15 | -12.762 $ | -9.804 $ | -16.502 $ |
| 0,10 lotti | 1.479 | 0 | +14.790 $ | 15 | -63.811 $ | -49.021 $ | -82.509 $ |

![Saldo ed equity con il target fisso](small_tp_metodo.png)

Le operazioni mai chiuse (prezzi di Binance: quelli di un broker CFD possono differire di qualche dollaro, ma il movimento e' lo stesso). Il **prezzo migliore** e' il piu' alto toccato dopo l'ingresso fino al 30 novembre (per i sell il piu' basso); l'ultimo prezzo e' 3.626,34 $.

| Aperta (ora italiana) | Tipo | Ingresso | Target | Prezzo migliore dopo l'ingresso | Risultato al 30 novembre (0,01 lotti) |
|---|---|---:|---:|---:|---:|
| 10/09/2026 09:00 | buy | 4.429,07 | 4.430,27 | 4.429,24 | -803 $ |
| 18/09/2026 20:00 | buy | 4.398,26 | 4.399,46 | 4.398,87 | -772 $ |
| 28/09/2026 00:00 | buy | 4.283,93 | 4.285,13 | 4.284,49 | -658 $ |
| 12/10/2026 06:00 | buy | 4.207,80 | 4.209,00 | 4.208,66 | -582 $ |
| 19/10/2026 16:00 | buy | 4.162,01 | 4.163,21 | 4.162,64 | -536 $ |
| 10/11/2026 11:00 | buy | 4.095,35 | 4.096,55 | 4.096,35 | -469 $ |
| 11/11/2026 10:00 | buy | 4.065,99 | 4.067,19 | 4.066,51 | -440 $ |
| 11/11/2026 15:00 | buy | 4.044,71 | 4.045,91 | 4.044,91 | -419 $ |
| 12/11/2026 05:00 | buy | 3.990,51 | 3.991,71 | 3.990,80 | -364 $ |
| 16/11/2026 01:00 | buy | 3.904,01 | 3.905,21 | 3.904,01 | -278 $ |
| 17/11/2026 17:00 | buy | 3.881,82 | 3.883,02 | 3.881,81 | -256 $ |
| 17/11/2026 19:00 | buy | 3.869,69 | 3.870,89 | 3.870,39 | -244 $ |
| 18/11/2026 00:00 | buy | 3.862,35 | 3.863,55 | 3.863,51 | -236 $ |
| 18/11/2026 03:00 | buy | 3.816,36 | 3.817,56 | 3.816,89 | -190 $ |
| 19/11/2026 03:00 | buy | 3.761,36 | 3.762,56 | 3.761,23 | -135 $ |

## Risultati delle operazioni (guadagno fisso di 1 $ per operazione)

Qui il guadagno netto resta 1 $ per ogni lotto, quindi il target in prezzo cambia con i lotti. Le righe "0,01 lotti" sono il metodo con target fisso a 1,20 $ (sopra): con lotti piu' grandi basta moltiplicare i loro importi.

| Ingressi | Lotti | Stop | Operazioni | Al target (+1 $) | Vincite teoriche | Allo stop | Ancora aperte | Lordo medio | Netto medio | Netto totale | Peggiore operazione | Minimo del conto |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ogni ora | 0,01 lotti | nessuno | 1.494 | 99,0% | - | 0,0% | 1,0% | -3,08 $ | -3,28 $ | -4.902 $ | -803 $ | -8.251 $ |
| ogni ora | 0,01 lotti | 1 $/oz | 1.494 | 48,9% | 45,5% | 51,1% | 0,0% | +0,07 $ | -0,13 $ | -191 $ | -2 $ | -191 $ |
| ogni ora | 0,01 lotti | 5 $/oz | 1.494 | 79,2% | 80,6% | 20,8% | 0,0% | -0,09 $ | -0,29 $ | -437 $ | -7 $ | -445 $ |
| ogni ora | 0,01 lotti | 20 $/oz | 1.494 | 93,4% | 94,3% | 6,6% | 0,0% | -0,21 $ | -0,41 $ | -608 $ | -23 $ | -643 $ |
| ogni ora | 0,10 lotti | nessuno | 1.494 | 99,6% | - | 0,0% | 0,4% | -12,10 $ | -14,10 $ | -21.058 $ | -8.029 $ | -33.417 $ |
| ogni ora | 0,10 lotti | 1 $/oz | 1.494 | 72,3% | 76,9% | 27,7% | 0,0% | -0,62 $ | -2,62 $ | -3.914 $ | -16 $ | -3.914 $ |
| ogni ora | 0,10 lotti | 5 $/oz | 1.494 | 92,1% | 94,3% | 7,9% | 0,0% | -1,19 $ | -3,19 $ | -4.764 $ | -52 $ | -4.804 $ |
| ogni ora | 0,10 lotti | 20 $/oz | 1.494 | 97,5% | 98,5% | 2,5% | 0,0% | -2,03 $ | -4,03 $ | -6.018 $ | -202 $ | -6.118 $ |
| ogni ora | 1 lotto | nessuno | 1.494 | 99,7% | - | 0,0% | 0,3% | -105,53 $ | -125,53 $ | -187.538 $ | -80.293 $ | -281.554 $ |
| ogni ora | 1 lotto | 1 $/oz | 1.494 | 75,6% | 82,6% | 24,4% | 0,0% | -8,72 $ | -28,72 $ | -42.912 $ | -160 $ | -42.912 $ |
| ogni ora | 1 lotto | 5 $/oz | 1.494 | 93,6% | 96,0% | 6,4% | 0,0% | -12,50 $ | -32,50 $ | -48.549 $ | -524 $ | -49.062 $ |
| ogni ora | 1 lotto | 20 $/oz | 1.494 | 98,1% | 99,0% | 1,9% | 0,0% | -18,24 $ | -38,24 $ | -57.125 $ | -2.023 $ | -57.638 $ |
| buy + sell ogni ora | 0,01 lotti | nessuno | 2.988 | 99,0% | - | 0,0% | 1,0% | -3,75 $ | -3,95 $ | -11.792 $ | -856 $ | -17.606 $ |
| buy + sell ogni ora | 0,01 lotti | 1 $/oz | 2.988 | 46,4% | 45,5% | 53,6% | 0,0% | +0,02 $ | -0,18 $ | -547 $ | -2 $ | -547 $ |
| buy + sell ogni ora | 0,01 lotti | 5 $/oz | 2.988 | 77,6% | 80,6% | 22,4% | 0,0% | -0,19 $ | -0,39 $ | -1.171 $ | -7 $ | -1.181 $ |
| buy + sell ogni ora | 0,01 lotti | 20 $/oz | 2.988 | 92,9% | 94,3% | 7,1% | 0,0% | -0,30 $ | -0,50 $ | -1.491 $ | -23 $ | -1.537 $ |
| buy + sell ogni ora | 0,10 lotti | nessuno | 2.988 | 99,7% | - | 0,0% | 0,3% | -10,11 $ | -12,11 $ | -36.180 $ | -8.029 $ | -53.609 $ |
| buy + sell ogni ora | 0,10 lotti | 1 $/oz | 2.988 | 70,6% | 76,9% | 29,4% | 0,0% | -0,84 $ | -2,84 $ | -8.484 $ | -16 $ | -8.484 $ |
| buy + sell ogni ora | 0,10 lotti | 5 $/oz | 2.988 | 91,2% | 94,3% | 8,8% | 0,0% | -1,69 $ | -3,69 $ | -11.013 $ | -53 $ | -11.077 $ |
| buy + sell ogni ora | 0,10 lotti | 20 $/oz | 2.988 | 97,5% | 98,5% | 2,5% | 0,0% | -2,03 $ | -4,03 $ | -12.036 $ | -202 $ | -12.177 $ |
| buy + sell ogni ora | 1 lotto | nessuno | 2.988 | 99,7% | - | 0,0% | 0,3% | -72,55 $ | -92,55 $ | -276.547 $ | -80.293 $ | -401.795 $ |
| buy + sell ogni ora | 1 lotto | 1 $/oz | 2.988 | 73,9% | 82,6% | 26,1% | 0,0% | -10,69 $ | -30,69 $ | -91.690 $ | -160 $ | -91.690 $ |
| buy + sell ogni ora | 1 lotto | 5 $/oz | 2.988 | 92,5% | 96,0% | 7,5% | 0,0% | -18,26 $ | -38,26 $ | -114.317 $ | -525 $ | -114.855 $ |
| buy + sell ogni ora | 1 lotto | 20 $/oz | 2.988 | 98,0% | 99,0% | 2,0% | 0,0% | -19,59 $ | -39,59 $ | -118.287 $ | -2.023 $ | -119.169 $ |
| una dopo l'altra | 0,01 lotti | nessuno | 37 | 97,3% | - | 0,0% | 2,7% | -21,23 $ | -21,43 $ | -793 $ | -829 $ | -981 $ |
| una dopo l'altra | 0,01 lotti | 1 $/oz | 132.119 | 46,2% | 45,5% | 53,8% | 0,0% | -0,03 $ | -0,23 $ | -29.768 $ | -37 $ | -29.780 $ |
| una dopo l'altra | 0,01 lotti | 5 $/oz | 30.286 | 78,6% | 80,6% | 21,4% | 0,0% | -0,16 $ | -0,36 $ | -10.924 $ | -48 $ | -10.925 $ |
| una dopo l'altra | 0,01 lotti | 20 $/oz | 7.494 | 93,1% | 94,3% | 6,9% | 0,0% | -0,29 $ | -0,49 $ | -3.650 $ | -43 $ | -3.680 $ |
| una dopo l'altra | 0,10 lotti | nessuno | 567 | 99,8% | - | 0,0% | 0,2% | -11,12 $ | -13,12 $ | -7.439 $ | -8.005 $ | -9.318 $ |
| una dopo l'altra | 0,10 lotti | 1 $/oz | 375.526 | 70,5% | 76,9% | 29,5% | 0,0% | -1,00 $ | -3,00 $ | -1.127.157 $ | -433 $ | -1.127.157 $ |
| una dopo l'altra | 0,10 lotti | 5 $/oz | 84.812 | 91,3% | 94,3% | 8,7% | 0,0% | -1,75 $ | -3,75 $ | -317.969 $ | -433 $ | -317.976 $ |
| una dopo l'altra | 0,10 lotti | 20 $/oz | 20.707 | 97,5% | 98,5% | 2,5% | 0,0% | -2,13 $ | -4,13 $ | -85.605 $ | -452 $ | -85.608 $ |
| una dopo l'altra | 1 lotto | nessuno | 93 | 98,9% | - | 0,0% | 1,1% | -868,89 $ | -888,89 $ | -82.667 $ | -82.759 $ | -101.455 $ |
| una dopo l'altra | 1 lotto | 1 $/oz | 461.604 | 74,7% | 82,6% | 25,3% | 0,0% | -10,96 $ | -30,96 $ | -14.290.067 $ | -3.795 $ | -14.290.067 $ |
| una dopo l'altra | 1 lotto | 5 $/oz | 102.865 | 92,7% | 96,0% | 7,3% | 0,0% | -18,06 $ | -38,06 $ | -3.914.736 $ | -4.327 $ | -3.914.736 $ |
| una dopo l'altra | 1 lotto | 20 $/oz | 25.658 | 97,7% | 99,0% | 2,3% | 0,0% | -25,79 $ | -45,79 $ | -1.174.853 $ | -4.756 $ | -1.174.853 $ |

## Conto personale, mese per mese

Valori cumulati dal 1 settembre. **Saldo** = solo le operazioni chiuse (quello che mostra lo storico). **Equity** = saldo piu' le operazioni ancora aperte ai prezzi del momento (quello che vale davvero il conto). **Equity minima**: il capitale che serve per non azzerare il conto (prima ancora delle chiamate di margine).

| Ingressi | Lotti | Stop | Mese | Operazioni chiuse | Di cui in profitto | Saldo | Equity | Equity minima nel mese | Aperte a fine mese |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| ogni ora | 0,01 lotti | nessuno | settembre | 502 | 502 | +502 $ | -144 $ | -314 $ | 4 |
| ogni ora | 0,01 lotti | nessuno | ottobre | 496 | 496 | +998 $ | -2.257 $ | -2.313 $ | 12 |
| ogni ora | 0,01 lotti | nessuno | novembre | 481 | 481 | +1.479 $ | -4.902 $ | -8.251 $ | 15 |
| ogni ora | 0,10 lotti | nessuno | settembre | 505 | 505 | +505 $ | -2.180 $ | -2.659 $ | 1 |
| ogni ora | 0,10 lotti | nessuno | ottobre | 502 | 502 | +1.007 $ | -7.058 $ | -7.166 $ | 3 |
| ogni ora | 0,10 lotti | nessuno | novembre | 481 | 481 | +1.488 $ | -21.058 $ | -33.417 $ | 6 |
| ogni ora | 1 lotto | nessuno | settembre | 505 | 505 | +505 $ | -26.345 $ | -30.661 $ | 1 |
| ogni ora | 1 lotto | nessuno | ottobre | 503 | 503 | +1.008 $ | -65.039 $ | -65.750 $ | 2 |
| ogni ora | 1 lotto | nessuno | novembre | 481 | 481 | +1.489 $ | -187.538 $ | -281.554 $ | 5 |
| ogni ora | 0,01 lotti | 5 $/oz | settembre | 506 | 407 | -108 $ | -108 $ | -116 $ | 0 |
| ogni ora | 0,01 lotti | 5 $/oz | ottobre | 504 | 383 | -354 $ | -354 $ | -359 $ | 0 |
| ogni ora | 0,01 lotti | 5 $/oz | novembre | 484 | 393 | -437 $ | -437 $ | -445 $ | 0 |
| ogni ora | 0,10 lotti | 5 $/oz | settembre | 506 | 475 | -1.139 $ | -1.139 $ | -1.181 $ | 0 |
| ogni ora | 0,10 lotti | 5 $/oz | ottobre | 504 | 462 | -2.861 $ | -2.861 $ | -2.893 $ | 0 |
| ogni ora | 0,10 lotti | 5 $/oz | novembre | 484 | 439 | -4.764 $ | -4.764 $ | -4.804 $ | 0 |
| ogni ora | 1 lotto | 5 $/oz | settembre | 506 | 481 | -12.530 $ | -12.530 $ | -12.797 $ | 0 |
| ogni ora | 1 lotto | 5 $/oz | ottobre | 504 | 469 | -30.265 $ | -30.265 $ | -30.564 $ | 0 |
| ogni ora | 1 lotto | 5 $/oz | novembre | 484 | 448 | -48.549 $ | -48.549 $ | -49.062 $ | 0 |
| una dopo l'altra | 0,01 lotti | 5 $/oz | settembre | 10.583 | 8.295 | -4.289 $ | -4.290 $ | -4.317 $ | 1 |
| una dopo l'altra | 0,01 lotti | 5 $/oz | ottobre | 7.011 | 5.495 | -6.769 $ | -6.771 $ | -6.779 $ | 1 |
| una dopo l'altra | 0,01 lotti | 5 $/oz | novembre | 12.691 | 10.017 | -10.923 $ | -10.924 $ | -10.925 $ | 1 |
| una dopo l'altra | 0,10 lotti | 5 $/oz | settembre | 29.752 | 27.143 | -114.320 $ | -114.324 $ | -114.367 $ | 1 |
| una dopo l'altra | 0,10 lotti | 5 $/oz | ottobre | 19.779 | 18.052 | -186.996 $ | -187.017 $ | -187.039 $ | 1 |
| una dopo l'altra | 0,10 lotti | 5 $/oz | novembre | 35.280 | 32.202 | -317.962 $ | -317.966 $ | -317.976 $ | 1 |
| una dopo l'altra | 1 lotto | 5 $/oz | settembre | 35.813 | 33.143 | -1.409.900 $ | -1.409.960 $ | -1.410.358 $ | 1 |
| una dopo l'altra | 1 lotto | 5 $/oz | ottobre | 23.725 | 21.974 | -2.305.564 $ | -2.305.736 $ | -2.305.940 $ | 1 |
| una dopo l'altra | 1 lotto | 5 $/oz | novembre | 43.326 | 40.213 | -3.914.280 $ | -3.914.736 $ | -3.914.736 $ | 1 |

## Per chi usa una prop (regole tipo FTMO: -5.000 al giorno, -10.000 in totale, target +10.000 su 100.000)

Una challenge per ogni giorno feriale dal 1 settembre al 31 ottobre (43 partenze).

| Ingressi | Lotti | Stop | Passate | Bocciate (limite giornaliero) | Bocciate (limite totale) | Nessun esito a fine dati | Giorni mediani alla bocciatura |
|---|---|---|---:|---:|---:|---:|---:|
| ogni ora | 0,01 lotti | nessuno | 0,0% | 100,0% | 0,0% | 0,0% | 50,2 |
| ogni ora | 0,01 lotti | 1 $/oz | 0,0% | 0,0% | 0,0% | 100,0% | - |
| ogni ora | 0,01 lotti | 5 $/oz | 0,0% | 0,0% | 0,0% | 100,0% | - |
| ogni ora | 0,01 lotti | 20 $/oz | 0,0% | 0,0% | 0,0% | 100,0% | - |
| ogni ora | 0,10 lotti | nessuno | 0,0% | 100,0% | 0,0% | 0,0% | 44,2 |
| ogni ora | 0,10 lotti | 1 $/oz | 0,0% | 0,0% | 0,0% | 100,0% | - |
| ogni ora | 0,10 lotti | 5 $/oz | 0,0% | 0,0% | 0,0% | 100,0% | - |
| ogni ora | 0,10 lotti | 20 $/oz | 0,0% | 0,0% | 0,0% | 100,0% | - |
| ogni ora | 1 lotto | nessuno | 0,0% | 100,0% | 0,0% | 0,0% | 7,3 |
| ogni ora | 1 lotto | 1 $/oz | 0,0% | 0,0% | 100,0% | 0,0% | 21,5 |
| ogni ora | 1 lotto | 5 $/oz | 0,0% | 0,0% | 100,0% | 0,0% | 17,2 |
| ogni ora | 1 lotto | 20 $/oz | 0,0% | 0,0% | 100,0% | 0,0% | 14,2 |
| buy + sell ogni ora | 0,01 lotti | nessuno | 0,0% | 100,0% | 0,0% | 0,0% | 43,7 |
| buy + sell ogni ora | 0,01 lotti | 1 $/oz | 0,0% | 0,0% | 0,0% | 100,0% | - |
| buy + sell ogni ora | 0,01 lotti | 5 $/oz | 0,0% | 0,0% | 0,0% | 100,0% | - |
| buy + sell ogni ora | 0,01 lotti | 20 $/oz | 0,0% | 0,0% | 0,0% | 100,0% | - |
| buy + sell ogni ora | 0,10 lotti | nessuno | 0,0% | 100,0% | 0,0% | 0,0% | 23,6 |
| buy + sell ogni ora | 0,10 lotti | 1 $/oz | 0,0% | 0,0% | 0,0% | 100,0% | - |
| buy + sell ogni ora | 0,10 lotti | 5 $/oz | 0,0% | 0,0% | 20,9% | 79,1% | 77,3 |
| buy + sell ogni ora | 0,10 lotti | 20 $/oz | 0,0% | 0,0% | 27,9% | 72,1% | 72,6 |
| buy + sell ogni ora | 1 lotto | nessuno | 0,0% | 100,0% | 0,0% | 0,0% | 3,1 |
| buy + sell ogni ora | 1 lotto | 1 $/oz | 0,0% | 0,0% | 100,0% | 0,0% | 9,7 |
| buy + sell ogni ora | 1 lotto | 5 $/oz | 0,0% | 0,0% | 100,0% | 0,0% | 7,5 |
| buy + sell ogni ora | 1 lotto | 20 $/oz | 0,0% | 27,9% | 72,1% | 0,0% | 7,4 |
| una dopo l'altra | 0,01 lotti | nessuno | 0,0% | 0,0% | 0,0% | 100,0% | - |
| una dopo l'altra | 0,01 lotti | 1 $/oz | 0,0% | 0,0% | 100,0% | 0,0% | 37,6 |
| una dopo l'altra | 0,01 lotti | 5 $/oz | 0,0% | 0,0% | 7,0% | 93,0% | 81,6 |
| una dopo l'altra | 0,01 lotti | 20 $/oz | 0,0% | 0,0% | 0,0% | 100,0% | - |
| una dopo l'altra | 0,10 lotti | nessuno | 0,0% | 100,0% | 0,0% | 0,0% | 50,0 |
| una dopo l'altra | 0,10 lotti | 1 $/oz | 0,0% | 97,7% | 2,3% | 0,0% | 0,5 |
| una dopo l'altra | 0,10 lotti | 5 $/oz | 0,0% | 37,2% | 62,8% | 0,0% | 2,8 |
| una dopo l'altra | 0,10 lotti | 20 $/oz | 0,0% | 7,0% | 93,0% | 0,0% | 13,8 |
| una dopo l'altra | 1 lotto | nessuno | 0,0% | 100,0% | 0,0% | 0,0% | 1,1 |
| una dopo l'altra | 1 lotto | 1 $/oz | 0,0% | 97,7% | 2,3% | 0,0% | 0,1 |
| una dopo l'altra | 1 lotto | 5 $/oz | 0,0% | 100,0% | 0,0% | 0,0% | 0,1 |
| una dopo l'altra | 1 lotto | 20 $/oz | 0,0% | 97,7% | 2,3% | 0,0% | 0,4 |

## Se i costi sono diversi (ogni ora, 0,10 lotti)

| Costo del broker | Target | Stop | Al target | Netto medio | Netto totale |
|---:|---:|---|---:|---:|---:|
| 0,10 $/oz (1 $ a operazione) | 0,20 $/oz | nessuno | 99,7% | -8,85 $ | -13.223 $ |
| 0,10 $/oz (1 $ a operazione) | 0,20 $/oz | 5 $/oz | 93,8% | -2,24 $ | -3.345 $ |
| 0,20 $/oz (2 $ a operazione) | 0,30 $/oz | nessuno | 99,6% | -14,10 $ | -21.058 $ |
| 0,20 $/oz (2 $ a operazione) | 0,30 $/oz | 5 $/oz | 92,1% | -3,19 $ | -4.764 $ |
| 0,30 $/oz (3 $ a operazione) | 0,40 $/oz | nessuno | 99,6% | -14,10 $ | -21.064 $ |
| 0,30 $/oz (3 $ a operazione) | 0,40 $/oz | 5 $/oz | 90,5% | -4,14 $ | -6.179 $ |

## Anno intero senza stop (dicembre 2025 -> ottobre 2026, candele da 1 minuto)

Un'operazione ogni ora a mercato aperto, direzione casuale, nessuno stop. L'oro e' passato da 4.235 a 3.889 $ (minimo 3.881, massimo 5.625).

| Lotti | Target | Operazioni | Al target (+1 $) | Ancora aperte | Netto medio | Netto totale | Peggiore operazione |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0,01 lotti | 1,20 $/oz | 5.326 | 99,7% | 0,3% | -1,17 $ | -6.240 $ | -1.501 $ |
| 0,10 lotti | 0,30 $/oz | 5.326 | 99,8% | 0,2% | -10,32 $ | -54.959 $ | -11.641 $ |
| 1 lotto | 0,21 $/oz | 5.326 | 99,9% | 0,1% | -88,79 $ | -472.920 $ | -116.407 $ |
