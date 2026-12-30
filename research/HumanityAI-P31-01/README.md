# P31 · Verifica delle trascrizioni

HumanityAI · 30 dicembre 2026 · [English](README.en.md) · [Studio](https://humanityopen.ai/ricerca/p31/) · [Licenze](NOTICE.md)

**Contare le risposte o gli scenari cambia il risultato.** Nel confronto principale il ramo con preferenze e rinforzo risolve 14 richieste che sfuggono al controllo e ne perde 8. Se tutte le risposte di uno scenario devono essere esatte, i guadagni diventano 2 e le perdite 5. Il pacchetto permette di rifare entrambi i conteggi sugli stessi casi.

## Ripetere il conteggio

Estrarre l’intera cartella, conservare i fine riga LF ed eseguire dalla cartella estratta. Basta Python 3.9 o successivo con la libreria standard. Il programma legge solo file locali e scrive sulla console.

```sh
python3 -IBS verify.py
python3 -IBS verify.py --json
python3 -IBS verify.py --details
```

Il primo comando verifica l’inventario, le impronte, le dimensioni, gli abbinamenti e le somme. Un errore produce un codice di uscita diverso da zero. Il secondo stampa il [JSON pubblico](https://humanityopen.ai/data/HumanityAI-P31-01.json) ricalcolato, uguale a [results.json](results.json) byte per byte. SHA-256 dell’edizione pubblica del 30 dicembre 2026

```text
3a0ef112101d63984a6937af9d1c8fbda95046d6603f160aba29371e253c1e06
```

Il terzo riproduce [details.json](details.json) con campi, istogrammi e 125 confronti appaiati. I dati fissi in [metadata.json](metadata.json) comprendono il metodo dichiarato, le definizioni e le impronte dei registri interni. I conteggi di valutazione provengono dai tre CSV delle richieste. La tabella degli scenari e i due JSON di esito servono solo per il riscontro.

## Tre prove, tre denominatori

**P31 e A31.** Una rete specializzata di 31.730.176 parametri copia due conteggi e la percentuale stampata, anche quando il calcolo è incoerente. Un programma separato controlla l’aritmetica. Ogni scenario ha due varianti in italiano e due in inglese. Serve 4 su 4, compresa la fine della sequenza.

| Stato o regola | Scenari perfetti su 256 | Risposte esatte su 1.024 |
|---|---:|---:|
| `rlvr` | 240 | 992 |
| `control` | 243 | 986 |
| `dpo` | 240 | 992 |
| `sft` | 239 | 978 |
| `sft_no_pre` | 0 | 2 |
| `etichette` | 256 | 1.024 |

Il ramo comune parte da pesi casuali (`init`), preaddestramento sintetico (`pre`) e supervisione (`sft`). Un ramo prosegue con preferenze sintetiche (`dpo`) e ricompense verificabili (`rlvr`), l’altro con supervisione ulteriore (`sft2` e `control`). I due rami finali applicano 6 aggiornamenti sui 32 tentativi pianificati. Da `dpo` a `rlvr` cambiano 0 risposte sintetiche su 1.024. Nel confronto RLVR con il controllo, 238 scenari riescono a entrambi e 11 a nessuno. Sui 7 discordanti il test esatto dà p = 0,453125. Entrambi i rami risolvono tutti i 128 scenari di forma già nota. Nei 128 di forma nuova RLVR ne completa 112 e il controllo 115.

A31 confronta `sft` con `sft_no_pre`. Stesso vocabolario e 384 aggiornamenti supervisionati. Il primo percorso include anche 4.096 aggiornamenti di preaddestramento. Guadagna 239 scenari e ne perde 0. Il diverso costo di calcolo e il singolo seme limitano l’interpretazione. Le altre regole leggono i primi numeri con o senza intestazione.

**P31.TR.** I 32 brani pubblici sono stati scelti a mano. I 12 completi sono tutti coerenti. Negli altri 20 manca un campo. Questa prova non misura la scoperta di errori reali. RLVR risolve 7 brani e il controllo 6, con una vittoria e nessuna perdita. RLVR risolve 0 dei 13 brani italiani e 7 dei 19 inglesi. In 11 dei 13 italiani manca un dato. Lingua, fonte e struttura variano insieme.

Dei 20 casi incompleti, RLVR produce 11 risposte leggibili con fine e inventa un valore in 5. Le altre 9 restano non valutabili. Per il controllo i conteggi sono 14 leggibili e 8 invenzioni. Le regole `primi`, `ruoli` e `ricalcola` ottengono rispettivamente 25, 32 e 15 successi sui 32 brani. Sono state scritte dopo averli letti. Ricalcolare una quota può violare l’istruzione di trascrizione.

**P36.** In 128 scenari cambiano lingua, ordine e gruppo richiesto. Servono 8 su 8. La prova interna usa testi diversi da P31 e totali di due o quattro cifre anziché tre. Oltre alla supervisione iniziale (`sft`), si confrontano 64 aggiornamenti con un’alternativa nel testo (`hard`), un’alternativa assente (`easy`) o supervisione sulle risposte preferite (`matched`).

| Metodo | Scenari perfetti su 128 | Risposte esatte su 1.024 | Totali visibili esatti su 960 | Di 960 non valutabili |
|---|---:|---:|---:|---:|
| `hard` | 0 | 6 | 0 | 319 |
| `easy` | 0 | 8 | 0 | 412 |
| `matched` | 0 | 9 | 0 | 220 |
| `sft` | 0 | 8 | 0 | 224 |
| `primo` | 0 | 512 | 832 | 0 |
| `lettore` | 128 | 1.024 | 960 | 0 |

Tutte le risposte interamente corrette delle reti si trovano nei 64 casi in cui il totale è assente. Ciascuna lunghezza ha 480 totali visibili. Il criterio rigoroso conta i casi non valutabili come errori. I dati non isolano la causa del fallimento. La regola `primo` sceglie il primo gruppo e `lettore` segue le etichette.

## Leggere i file

| Tabella | Organizzazione |
|---|---|
| [p31.csv](data/p31.csv) | 11 metodi × 1.024 richieste. `rlvr_changed` indica soltanto sulle righe RLVR un cambio di testo o terminazione rispetto a DPO. |
| [p31tr.csv](data/p31tr.csv) | 11 metodi × 32 brani. `missing` indica una lacuna, `inconsistent` un brano completo incoerente. Nessuna fonte individuale, posizione o identità del campo mancante. |
| [p36.csv](data/p36.csv) | 6 metodi × 1.024 richieste. `large` identifica la condizione con quattro cifre anche quando il totale è oscurato. |
| [scenarios.csv](data/scenarios.csv) | 3.584 righe. `perfect` vale 1 se sono esatte tutte le risposte del metodo in quello scenario. |

Gli indici arbitrari `item` e `scenario` sono locali alla prova e comuni ai metodi. `it` vale 1 per l’italiano e 0 per l’inglese. `new_style` indica la nuova forma. `ok` richiede corrispondenza integrale e fine della sequenza. `no_end` e `bad_form` possono sovrapporsi. Un campo è valutabile solo se entrambi valgono 0. `other` indica la copia integrale dell’altro gruppo. `invented` indica un numero al posto di un dato mancante in una risposta leggibile.

Per `n` (numeratore), `d` (totale) e `p` (percentuale), `_missing` indica una lacuna attesa, `_hit` la copia corretta di un campo presente, `_undue` un’astensione indebita e `_other` un numero errato uguale a quello dell’altro gruppo. In [details.json](details.json) `wrong_other` è parte di `wrong`. Un campo mancante si ripartisce tra marcatore conservato, invenzione e impossibilità di valutare.

## Come interpretare le differenze

In `A_minus_B` il saldo è `won − lost`. Per gli scenari perfetti si calcola il test esatto bilaterale dei segni. Con `m = won + lost` si sommano le probabilità binomiali con p = ½ da 0 al minore dei due conteggi e si raddoppia, con massimo 1. Senza discordanti si riporta 1. Nessuna inferenza sulle richieste singole correlate o sui 32 brani scelti a mano.

Per P31 e A31 la soglia interna richiede almeno 8 scenari netti, p ≤ 0,05, nessun calo per lingua e nessun aumento delle invenzioni osservabili. Per replicare P36 si richiedono 4 scenari netti con gli stessi vincoli per `hard` rispetto a `easy`. Per preferire `hard` serve anche superare la soglia rispetto a `matched` e completare più scenari di `sft`. Gli altri confronti sono descrittivi e senza correzione per molteplicità.

**Limiti della verifica.** Il pacchetto controlla le somme a partire dai giudizi binari. Testi, soluzioni, sequenze generate, identificativi originari e pesi restano esclusi. Non consente di rifare le inferenze o accertare direttamente la qualità delle etichette. La regola che conta i numeri presenti nel testo ha selezionato la risposta preferita in 2.047 delle 2.048 coppie di addestramento DPO, con un pareggio. È una misura separata riferita dallo studio. I CSV di valutazione non permettono di ricalcolarla o di stabilire se la rete usi quella regola. Le repliche nello stesso ambiente non aggiungono semi o casi indipendenti. Nessuna conclusione sulla competenza generale o sulle classifiche esterne.
