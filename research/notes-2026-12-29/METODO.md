# Metodi, dati e limiti della replica

HumanityAI · 29 dicembre 2026 · [Indice](README.md) · [English index](README.en.md)

## Quattro domande per ogni risultato

1. **Qual è l’unità?** Un avviso può ripetersi nello stesso articolo, un file contiene molti segmenti e un singolo problema può produrre più risposte. Numeratore e denominatore devono riferirsi alla stessa popolazione.
2. **Quale parte è stata rifatta?** Si distingue fra ricalcolo di una tabella, nuova implementazione di un controllo, riesecuzione dello stesso programma e misura su dati nuovi.
3. **Quale risultato smentirebbe l’interpretazione?** Una serie lineare che sembra esponenziale nella stessa finestra o un controllo vuoto che ottiene esito positivo sono prove utili anche se il valore precedente è riproducibile.
4. **Che cosa manca?** I punti che dipendono da documenti inediti, raccolte esterne, hardware o nuove misure sono indicati in ciascuna nota.

Le verifiche sono interne al progetto. Un’implementazione separata riduce il rischio di ripetere lo stesso errore di programmazione. Rimangono possibili assunzioni condivise, scelte retrospettive e riuso degli stessi dati. Non è stata condotta una revisione scientifica esterna.

## Portata esatta del codice aperto

| Programma | Input | Cosa produce | Cosa non misura |
|---|---|---|---|
| [verifica.py](repliche/verifica.py) | Tre CSV e costanti esplicite | Contabilità, test esatti, correzione di otto valori p, integrazione ideale e due controlli di deriva | Nuove risposte, accuratezza prospettica, prestazioni di dispositivi reali |
| [tempi.py](repliche/tempi.py) | 2.880 turni misurati | Confronti appaiati, bilanciamento e mediane su sei casi | Una nuova misura sul processore |
| [rumore.py](repliche/rumore.py) | Due semi, parametri espliciti e tabella attesa | Rigenerazione di 16.000 traiettorie sintetiche, allarmi appaiati e area ROC | Sensibilità rispetto a collassi reali |

I controlli di riferimento sono interni agli script. Una modifica alle costanti trasforma la prova in un altro esperimento. Gli script usano percorsi relativi alla propria posizione, leggono i dati e producono testo sullo schermo. Non aprono connessioni e non scaricano modelli. I valori riportati in una tabella possono sopravvivere a un’interpretazione sbagliata, come mostra il [confronto F6](schede/12.md).

### Esecuzione locale

Dalla cartella di questo archivio, in un ambiente con Python 3.13, eseguire le prime due righe. Le opzioni isolano la libreria standard e impediscono la scrittura della cache. L’ultima riga è facoltativa e usa NumPy disponibile nell’ambiente. La configurazione provata è Python 3.13.15 con NumPy 2.5.4.

```sh
python3 -B -I -S repliche/verifica.py
python3 -B -I -S repliche/tempi.py
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python3 -B repliche/rumore.py
```

Gli [esiti generali](esiti/verifica.txt), i [tempi](esiti/tempi.txt) e gli [esiti della simulazione](esiti/rumore.txt) provengono dalle esecuzioni di riferimento. Le ripetizioni ordinarie e con ottimizzazione Python hanno prodotto gli stessi testi nell’ambiente provato. In caso di errore sugli ingressi, verificare prima il [manifesto](SHA256SUMS.txt). Le riduzioni numeriche, la libreria di algebra lineare e l’ordine dei calcoli possono cambiare le ultime cifre su altre piattaforme. Nessuna garanzia di identità fra hardware diversi.

## Dizionario dei dati

Tutti i file sono UTF-8, separati da virgola, con punto come separatore decimale. Le righe di intestazione non sono conteggiate. I dati sono produzioni del progetto. Le fonti esterne sono citate in [bibliografia](FONTI.md).

### [catalogo.csv](dati/catalogo.csv) · 20 righe

Gli identificativi sono preceduti da H per conservare gli zeri iniziali. `review` indica la nota locale, `site` un eventuale riferimento pubblico e `historical_pdf` la presenza di un PDF associato alla specifica edizione. Il campo `scope` descrive il tipo di evidenza. Le voci `inventory-only` sono prive di contenuto. I campi di risultato sono brevi sintesi in italiano e inglese.

### [edizioni.csv](dati/edizioni.csv) · 14 righe

Per ogni copia redazionale si registrano posizione, impronta SHA-256, tipo di edizione, scheda sul sito e URL del PDF. L’impronta è calcolata sui byte dell’edizione indicata. Non identifica ogni versione precedente. In particolare il numero 13 del sito corrisponde alla revisione 11 del telefono.

### [matrice.csv](dati/matrice.csv) · 4 righe

Le righe sono le classi reali, le colonne le predizioni. I primi tre gruppi mantengono l’ordine della matrice. La categoria denominata *call* è la quarta. Per classe, F1 è il doppio dei corretti diviso la somma di numerosità vera e predetta. Il valore macro è la media non pesata degli F1. Gli audio non sono inclusi.

### [composito.csv](dati/composito.csv) · 11 righe

Ogni riga conserva un gruppo di spesa con numero di elementi contabilizzati, numeratore, denominatore e peso in punti. I costi in USD si riferiscono rispettivamente alla ricerca storica, alla corsa singola e alla proiezione retrospettiva. I pesi delle 11 righe sommano 95. All’indicatore Omniscience si aggiungono cinque punti massimi senza duplicare la spesa. La [scheda 08](schede/08.md) esplicita entrambe le frazioni considerate. Non sono incluse domande, soluzioni di riferimento o risposte individuali.

### [segnali.csv](dati/segnali.csv) · 8 righe

Il file conserva i valori p del lavoro 09 e i valori q di confronto. Ordinando gli otto test per p crescente si calcola il minimo progressivo dei termini 8p/i, partendo dal rango più alto e limitando il massimo a uno. La replica verifica la trasformazione da p a q. Per rifare gli otto test originali servono gli eventi raggruppati per articolo.

### [tempi.csv](dati/tempi.csv) · 2.880 righe

Ciascuno dei due gruppi contiene due prove, quattro serie per prova, sei casi per serie e 30 turni per caso, numerati da 0 a 29. I casi da 1 a 6 riprendono lo stesso ordine in tutte le serie. I codici 5, 8 e 6 in `ordine` corrispondono rispettivamente a K5, C8 e K6. Un ordine 586 indica K5 seguito da C8 e K6. Ognuna delle sei permutazioni compare cinque volte per caso e serie.

Le colonne finali riportano nanosecondi interi ricavati per conversione esatta dalle durate registrate in millisecondi. L’unità di archiviazione non è una stima della precisione dello strumento. Per ogni turno si sottrae il tempo di K6 da quello del riferimento. Le mediane per caso sono invece calcolate separatamente per ciascun kernel, prima del confronto. Le righe degli esiti indicate con `1+2` riuniscono i due insiemi di turni e ricalcolano le mediane.

### [rumore.csv](dati/rumore.csv) · 10 righe

Per ogni combinazione di due semi e cinque esponenti spettrali il file contiene tre conteggi di allarmi su 1.000 simulazioni. La tabella interviene come riferimento per il confronto, dopo la generazione dei punteggi. Per ogni seme si aggiungono 1.000 serie di calibrazione e 2.000 rampe. Il totale è 2 × (5.000 + 1.000 + 2.000).

Negli esiti, `discordanti` contiene due coppie. La prima confronta varianza e correttivo, la seconda AR(1) e correttivo. In ogni coppia il primo conteggio indica allarmi esclusivi del metodo di riferimento, il secondo allarmi esclusivi del correttivo. L’area ROC usa le rampe lente come classe positiva e attribuisce mezzo punto alle parità. `eventi` conta le traiettorie scese sotto 2,8 nei tempi campionati.

## Licenze e citazione

HumanityAI, *Verifiche di ricerca e repliche numeriche*, edizione del 29 dicembre 2026. Per riferirsi a un singolo risultato indicare anche il numero di scheda e il file di riferimento. Testi e dati originali sono disponibili con [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Il codice è disponibile con [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0). I materiali esterni restano soggetti ai propri termini.

[Indice](README.md) · [English index](README.en.md) · [Fonti](FONTI.md)
