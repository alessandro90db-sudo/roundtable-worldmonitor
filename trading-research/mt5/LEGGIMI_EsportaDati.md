# EsportaDati: guida allo script per MetaTrader 5

## A cosa serve

Lo script salva i **prezzi** e i **costi veri** (spread, commissioni, swap) dei simboli che
scegli. Servono per provare un metodo su tanti mercati e su tanti anni, con i costi del tuo
broker.

Di solito salva:

- le **barre da 1 ora**;
- **dal 2007 a oggi**;
- i simboli scritti nel file **`lista.txt`**.

Non fa operazioni. Legge e salva soltanto.

## Cosa salva (e cosa no)

- Salva i prezzi, un file per simbolo.
- Salva le caratteristiche dei simboli: spread, swap, orari, lotti, nomi usati dal broker.
- Dal conto prende solo:
  - la valuta;
  - la leva;
  - se è demo o reale;
  - le commissioni medie per lotto.
- **Non salva** numero di conto, nome o saldo.

## Su quale conto avviarlo

Sul **conto normale** dove vuoi usare l'EA (non sulla prop). Va bene anche una demo dello
stesso tipo di conto: i prezzi sono gli stessi.

Meglio un MT5 dove **non gira nessun EA**.

## I nomi dei menu

Qui sotto trovi i nomi di MT5 in inglese. Tra parentesi c'è il nome in italiano.

## Passo 1: permettere a MT5 di tenere tanti dati

1. In MT5 apri **Tools → Options → Charts** (Strumenti → Opzioni → Grafici).
2. Alla voce **Max bars in chart** (Barre max nel grafico) scegli **Unlimited**.
3. Premi OK, **chiudi MT5 e riaprilo**.

Se salti questo passo, lo script si ferma e te lo ricorda.

## Passo 2: mettere lo script in MT5

1. In MT5: **File → Open Data Folder** (Apri cartella dati).
2. Apri **MQL5 → Scripts** e copia lì il file `EsportaDati.mq5`.
3. Nella finestra **Navigator** (Navigatore), fai clic destro su **Scripts** → **Refresh**
   (Aggiorna).
   - Se non compare, apri il file con MetaEditor e premi **Compile** (F7).

## Passo 3: preparare la cartella Esporta

1. Apri **File → Open Data Folder → MQL5 → Files → Esporta**.
   - Se la cartella **Esporta** non c'è, creala.
2. Se dentro ci sono file di un'esportazione vecchia, cancellali. Così alla fine trovi solo
   quelli nuovi.
3. Copia nella cartella il file **`lista.txt`**.

### Com'è fatto `lista.txt`

È un file di testo con **un simbolo per riga**, scritto come nel tuo MT5:

```
# quello che viene dopo un # è una nota
XAUUSD
EURUSD
US500
```

Se `lista.txt` manca, lo script si ferma e te lo dice.

Per pochi simboli puoi anche scriverli direttamente nella prima voce delle impostazioni,
separati da una virgola, per esempio `XAUUSD,EURUSD`.

## Passo 4: avviarlo

1. Trascina **EsportaDati** dal Navigator su un grafico qualsiasi.
2. Si apre la finestra delle impostazioni: **lascia tutto com'è** e premi OK.
3. In alto a sinistra sul grafico vedi a che punto è.
4. Ci vuole **da 1 a 3 ore**. MT5 deve scaricare dal broker tutti gli anni di ogni simbolo.
   - Non chiudere MT5.
   - Servono almeno **10 GB liberi** sul disco.
5. Alla fine compare un avviso con la scritta **FINITO**.

Se l'avviso dice che qualche simbolo non è stato trovato, non importa: manda lo stesso i file.
Dentro c'è l'elenco dei nomi del broker, così ti dico come correggere.

## Passo 5: prendere i file

1. Apri di nuovo **File → Open Data Folder → MQL5 → Files → Esporta**.
2. Dentro trovi:
   - un file per simbolo, ad esempio `XAUUSD.h1z`;
   - un file `info_...txt` con le caratteristiche dei simboli.
3. In tutto pesano **meno di 100 MB**.

Questi sono i file da inviare.

## Dopo

Se MT5 diventa lento, rimetti **Max bars in chart** al valore di prima (per esempio 100000) e
riavvia MT5.

## Se qualcosa va storto

- **L'avviso parla di "Barre max nel grafico"**: rifai il passo 1, poi riavvia MT5.
- **Lo script si è fermato a metà, o hai chiuso MT5**: avvialo di nuovo. Riscrive i file da
  capo. La seconda volta è più veloce, perché MT5 ha già scaricato una parte dei dati.
- **Un simbolo ha un nome diverso**: correggi il nome in `lista.txt` e riavvia lo script.

## Le impostazioni

| Voce | Di solito | A cosa serve |
|---|---|---|
| Simboli | `lista.txt` | il file con l'elenco, oppure i nomi separati da virgola |
| Barre | 1 Hour (H1) | M1 = 1 minuto, H1 = 1 ora, D1 = 1 giorno |
| Suffisso | vuoto | un pezzo che il broker aggiunge a tutti i nomi, per esempio `.r` |
| Nomi diversi | vuoto | per esempio `USOIL=WTI`: cerca `WTI` e chiama il file `USOIL` |
| Dal giorno | 2007.01.01 | prima data da salvare |
| Al giorno | 1970.01.01 | ultima data; 1970.01.01 vuol dire oggi |
| Giorni di tick | 5 | giorni di prezzi tick per misurare lo spread |
| Comprimi | true | file più piccoli da inviare |
| Cartella | Esporta | la cartella dentro **MQL5 → Files** |

Con le barre da 1 minuto i file finiscono in `.m1z`, con quelle da 1 ora in `.h1z`, con quelle
da 1 giorno in `.d1z`.

## Per chi controlla il codice

- Formato dei file e lettore in Python: [`research/mt5data.py`](../research/mt5data.py).
  - I file della versione 1 non hanno la voce `periodo`: sono barre da 1 minuto.
  - Il lettore rifiuta un file con un periodo diverso da quello chiesto.
- Lo script è provato in un finto terminale ([`tools/esporta_test.py`](tools/esporta_test.py)):
  - le barre rilette sono identiche a quelle del terminale;
  - il testo di ogni anno è uguale byte per byte alla codifica Python;
  - sono provati i nomi con suffissi e alias, i simboli da scartare e `lista.txt`:
    - note, righe vuote, virgole, maiuscole e minuscole, nomi che non esistono;
    - file salvato in UTF-8 con o senza BOM, in "Unicode" (UTF-16), con fine riga di Windows,
      di Linux o dei vecchi Mac;
  - con le barre da 1 ora è provato un simbolo il cui storico parte qualche ora dopo la data
    del server: lo script non deve aspettare all'infinito;
  - è provato che lo script rimette nascosti i simboli che erano nascosti.
- Restano da verificare solo in MT5:
  - lo scaricamento vero dello storico (tempo e spazio su disco);
  - il formato preciso della compressione di MT5 (`CryptEncode`).
    - Lo script controlla di saper decomprimere i suoi file. Se non ci riesce, li salva senza
      compressione.
    - Il lettore Python prova più formati.
