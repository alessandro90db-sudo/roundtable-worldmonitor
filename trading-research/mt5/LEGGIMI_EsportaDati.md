# EsportaDati: guida allo script per MetaTrader 5

## A cosa serve

Lo script salva i **prezzi a 1 minuto** e i **costi veri** (spread, commissioni, swap) dei 16
simboli del broker. Servono per provare le piccole operazioni su tutti i simboli, non solo
sull'oro, e capire quali funzionano meglio e quali peggio.

Non fa operazioni. Legge e salva soltanto.

## Cosa salva (e cosa no)

- Salva i prezzi a 1 minuto dal 2021 a oggi, un file per simbolo.
- Salva le caratteristiche dei simboli: spread, swap, orari, lotti, nomi usati dal broker.
- Dal conto prende solo:
  - la valuta;
  - la leva;
  - se è demo o reale;
  - le commissioni medie per lotto.
- **Non salva** numero di conto, nome, saldo o le tue operazioni.

## Su quale conto avviarlo

Sul **conto normale** dove vuoi fare le piccole operazioni (non sulla prop). Va bene anche una
demo dello stesso tipo di conto: i prezzi sono gli stessi.

## Passo 1: permettere a MT5 di tenere tanti dati

1. In MT5 apri **Strumenti → Opzioni → Grafici**.
2. Alla voce **Barre max nel grafico** (in inglese *Max bars in chart*) scegli
   **Unlimited**.
3. Premi OK, **chiudi MT5 e riaprilo**.

Se salti questo passo, lo script si ferma e te lo ricorda.

## Passo 2: mettere lo script in MT5

1. In MT5: **File → Apri cartella dati**.
2. Apri **MQL5 → Scripts** e copia lì il file `EsportaDati.mq5`.
3. In MT5, nella finestra **Navigatore**, fai clic destro su **Script** → **Aggiorna**.
   - Se non compare, apri il file con MetaEditor e premi **Compila** (F7).

È come per l'EA, ma nella cartella **Scripts** invece di Experts.

## Passo 3: avviarlo

1. Trascina **EsportaDati** dal Navigatore su un grafico qualsiasi.
2. Si apre la finestra delle impostazioni: **lascia tutto com'è** e premi OK.
3. In alto a sinistra sul grafico vedi a che punto è.
4. Ci vuole **da 10 a 60 minuti**: MT5 deve scaricare circa 6 anni di dati dal broker.
   - Non chiudere MT5.
   - Servono 1 o 2 GB liberi sul disco.
5. Alla fine compare un avviso con la scritta **FINITO**.

Se l'avviso dice che qualche simbolo non è stato trovato, non importa: manda lo stesso i file.
Dentro c'è l'elenco dei nomi del broker, così ti dico come correggere.

## Passo 4: prendere i file

1. In MT5: **File → Apri cartella dati → MQL5 → Files → Esporta**.
2. Dentro trovi:
   - un file per simbolo, ad esempio `XAUUSD.m1z`;
   - un file `info_...txt` con le caratteristiche dei simboli.
3. In tutto pesano circa **150–250 MB**.

Questi sono i file da inviare.

## Dopo

Se MT5 diventa lento, rimetti **Barre max nel grafico** al valore di prima (per esempio
100000) e riavvia MT5.

## Se qualcosa va storto

- **L'avviso parla di "Barre max nel grafico"**: rifai il passo 1, poi riavvia MT5.
- **Lo script si è fermato a metà, o hai chiuso MT5**: avvialo di nuovo. Riscrive i file da
  capo.
- **Un simbolo ha un nome diverso** (per esempio il petrolio si chiama `WTI`): nella finestra
  delle impostazioni, alla voce **Nomi diversi**, scrivi `USOIL=WTI`. Per più simboli separali
  con una virgola, ad esempio `USOIL=WTI,NAS100=USTEC`.

## Per chi controlla il codice

- Formato dei file e lettore in Python: [`research/mt5data.py`](../research/mt5data.py).
- Lo script è provato in un finto terminale ([`tools/esporta_test.py`](tools/esporta_test.py)).
  Le barre rilette sono identiche a quelle del terminale e il testo di ogni anno è uguale byte
  per byte alla codifica Python. Sono provati anche i nomi dei broker con suffissi e alias e
  i simboli da scartare.
- Restano da verificare solo in MT5 lo scaricamento vero dello storico e il formato preciso
  della compressione di MT5 (`CryptEncode`).
  - Lo script controlla di saper decomprimere i suoi file. Se non ci riesce, li salva senza
    compressione.
  - Il lettore Python prova più formati.
