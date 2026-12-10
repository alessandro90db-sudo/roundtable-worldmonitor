# EsportaSecondi: guida allo script per MetaTrader 5

## A cosa serve

Lo script salva i prezzi di un simbolo **secondo per secondo**. Li ricava dai tick, cioè da
ogni cambio di prezzo che manda il broker.

Servono per studiare lo scalping che dura pochi secondi o pochi minuti. Le barre da 1 minuto
non bastano: dentro un minuto il prezzo sale e scende più volte.

Di solito salva:

- l'oro (**XAUUSD**);
- **dal 1° settembre 2026 a oggi**.

Non fa operazioni. Legge e salva soltanto. **Non salva** numero di conto, nome o saldo.

## Su quale MT5 avviarlo

Su un MT5 dove **non gira nessun EA**, per esempio quello usato per EsportaDati. Va bene anche
un conto demo: i prezzi sono gli stessi del broker.

## I nomi dei menu

Qui sotto trovi i nomi di MT5 in inglese. Tra parentesi c'è il nome in italiano.

## Passo 1: mettere lo script in MT5

1. In MT5: **File → Open Data Folder** (Apri cartella dati).
2. Apri **MQL5 → Scripts** e copia lì il file `EsportaSecondi.mq5`.
3. Nella finestra **Navigator** (Navigatore), fai clic destro su **Scripts** → **Refresh**
   (Aggiorna).
   - Se non compare, apri il file con MetaEditor e premi **Compile** (F7).

## Passo 2: avviarlo

1. Trascina **EsportaSecondi** dal Navigator su un grafico qualsiasi.
2. Si apre la finestra delle impostazioni: **lascia tutto com'è** e premi OK.
3. In alto a sinistra sul grafico vedi a che giorno è arrivato.
4. Ci vuole **da 10 minuti a qualche ora**: MT5 deve scaricare dal broker tutti i tick.
   - Non chiudere MT5.
   - Servono almeno **5 GB liberi** sul disco.
5. Alla fine compare un avviso con la scritta **FINITO**.

## Passo 3: prendere il file

1. Apri **File → Open Data Folder → MQL5 → Files → Esporta**.
2. Dentro trovi il file **`XAUUSD.s1z`**. Pesa circa **20-60 MB**.

Questo è il file da inviare.

## Se qualcosa va storto

- **Lo script si è fermato a metà, o hai chiuso MT5**: avvialo di nuovo. Riscrive il file da
  capo. La seconda volta è più veloce, perché MT5 ha già scaricato una parte dei tick.
- **L'avviso dice "simbolo non trovato"**: nella prima voce delle impostazioni scrivi il nome
  dell'oro come lo vedi in Market Watch (per esempio `GOLD` o `XAUUSD.r`).
- **L'avviso dice "0 giorni con prezzi"**: il broker non dà i tick di quel periodo. Prova con
  una data più vicina, per esempio `2026.11.01`.

## Le impostazioni

| Voce | Di solito | A cosa serve |
|---|---|---|
| Simbolo | XAUUSD | il simbolo; va bene anche il nome del broker |
| Dal giorno | 2026.09.01 | primo giorno da salvare |
| Al giorno | 1970.01.01 | ultimo giorno; 1970.01.01 vuol dire oggi |
| Comprimi | true | file più piccolo da inviare |
| Cartella | Esporta | la cartella dentro **MQL5 → Files** |

## Per chi controlla il codice

- Per ogni secondo con almeno un tick lo script salva il bid (apertura, massimo, minimo,
  chiusura) e lo spread dell'ultimo tick del secondo.
- Il formato è quello delle barre di EsportaDati (`dt,o,h,l,c,s`), con `periodo=S1` e `dt`
  in secondi. C'è un blocco per giorno, e al posto dell'anno c'è il giorno (AAAAMMGG).
- Lettore in Python: `mt5data.leggi_simbolo(cartella, "XAUUSD", "S1")` in
  [`research/mt5data.py`](../research/mt5data.py).
