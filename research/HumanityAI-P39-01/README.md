# P39.L · Che cosa ha imparato il decoder di HumanityAI?

[English](README.en.md) · HumanityAI-P39-01 · 30 dicembre 2026 · Autore collettivo HumanityAI

**Il decoder addestrato da zero ha superato il riferimento scelto all'inizio. Un secondo contatore, KN12, ha poi previsto meglio il testo in entrambe le lingue.** Il risultato mostra apprendimento su prosa istituzionale breve. Una spiegazione basata su schemi locali resta sufficiente a spiegare il vantaggio iniziale.

| Su frasi autentiche | Italiano | Inglese |
|---|---:|---:|
| WB4, riferimento iniziale | 2,8535 | 2,6154 |
| Decoder P39.L, media dei tre semi | 2,4425 | 2,2779 |
| WB12, controllo successivo | 3,6240 | 3,2468 |
| KN12, controllo successivo | **2,3177** | **2,1729** |
| Risparmio del decoder rispetto a WB4 | **+14,40%** | **+12,90%** |
| Risparmio del decoder rispetto a KN12 | **−5,38%** | **−4,83%** |

Le prime quattro righe esprimono **bit per byte**. Si misura quanta informazione serve in media per specificare il byte successivo del testo, date le probabilità assegnate dal metodo. Meno è meglio. Una percentuale negativa significa che il decoder richiede più bit del riferimento. Il costo qui è informativo. Non misura denaro, energia o tempo di calcolo.

## Verifica in meno di un minuto

Apri un terminale nella cartella che contiene [verify.py](verify.py). Servono Python 3.9 o successivo e i file del pacchetto. Il programma funziona senza rete, account, GPU o librerie aggiuntive e scrive solo sul terminale.

```sh
python3 -IBS verify.py
python3 -IBS verify.py --json
python3 -IBS test_verify.py
```

Il primo comando controlla le impronte di [SHA256SUMS](SHA256SUMS), legge i due CSV, ricalcola le statistiche e le confronta byte per byte con [results.json](results.json). Il secondo mostra tutti i risultati. Il terzo esegue otto test con numeri artificiali, compreso un caso in cui la conclusione si inverte togliendo un gruppo. Un errore del programma restituisce un codice diverso da zero. `OK` indica che il ricalcolo coincide, anche quando il decoder perde.

## Quanto regge il risultato

Ogni gruppo riunisce i documenti di una famiglia di fonti tenuta fuori dall'addestramento. Sono sei gruppi italiani e cinque inglesi, ciascuno con almeno sei documenti. Le tre inizializzazioni casuali, chiamate semi, sono 3811, 4057 e 6923. Si confrontano i costi sullo stesso materiale e si dà uguale peso ai gruppi nella rispettiva lingua.

- **Criteri fissati in origine.** Le sei condizioni numeriche risultano soddisfatte in entrambe le lingue. Sono richiesti almeno quattro gruppi, un costo per ogni seme inferiore alla propria inizializzazione e inferiore a WB4, una riduzione media di almeno il 2% rispetto a WB4, un vantaggio medio positivo dopo ciascuna esclusione e un successo d'ordine superiore a un terzo per ogni seme.
- **Controprova successiva.** Sulla media dei tre semi il decoder batte WB4 in 11 gruppi su 11. KN12 batte il decoder in 5 gruppi italiani su 6 e in tutti e 5 quelli inglesi. KN12 vince anche nel confronto per singolo seme in ciascuna lingua. Escludendo un gruppo per volta, il decoder costa ancora da 0,0932 a 0,1550 bit per byte in più in italiano e da 0,0881 a 0,1238 in più in inglese.
- **Controllo aggiunto per questo pacchetto.** Incrociando ogni seme con ogni esclusione, KN12 vince in 18 combinazioni su 18 in italiano e 15 su 15 in inglese. Queste combinazioni riutilizzano gli stessi documenti. Sono verifiche di sensibilità, senza valore di repliche indipendenti o intervalli di confidenza.
- **Peso per byte.** Riunendo le due lingue e dando uguale peso a ogni byte, i costi sono 2,7929 per WB4, 2,4051 per il decoder e 2,2783 per KN12. La conclusione resta la stessa.

## Come si è svolto l'esperimento

Il decoder causale di 4.787.712 parametri è stato inizializzato da zero, con sei blocchi e una finestra di 128 posizioni. Le 16.384 finestre di addestramento, metà per lingua, comprendono 1.859.183 byte senza separatori. Il decoder ha fatto due passaggi per seme. Ogni contatore ha letto le stesse finestre una volta. Si ricomincia all'inizio di ogni finestra o frase, senza trasferire il contesto fra documenti, aggiornare i conteggi durante l'esame o fornire l'etichetta della lingua. Il confronto non uguaglia memoria o calcolo.

Il banco comprende 200 frasi autentiche da altrettanti documenti, 100 per lingua, per un totale di 21.024 byte. Ogni frase viene prevista un byte alla volta usando solo il passato. Si include il primo byte, si escludono il riempimento e il simbolo di fine. Due ulteriori versioni per frase cambiano l'ordine di alcune parole a parità di lessico e lunghezza in byte. Sono così disponibili 600 versioni di 200 testi. L'originale deve costare strettamente meno di entrambe le varianti per vincere la prova d'ordine. Un terzo è un termine di paragone, senza ipotesi di perfetta scambiabilità.

| Successi nella prova d'ordine, gruppi a pari peso | Italiano | Inglese |
|---|---:|---:|
| WB4 | 69,3% | 52,9% |
| Decoder, media dei tre semi | 71,7% | 60,5% |
| WB12 | 82,4% | 76,7% |
| KN12 | 80,1% | 78,3% |

WB4 usa al massimo gli ultimi quattro byte per prevedere il quinto. Interpola le frequenze osservate con contesti più corti secondo Witten–Bell. WB12 estende lo stesso principio a dodici byte. KN12 usa fino a dodici byte con interpolazione Kneser–Ney, conteggi di predecessori distinti agli ordini inferiori e sconti multipli determinati sui soli dati di addestramento. WB12 e KN12 sono stati definiti dopo aver visto il risultato originario, prima del calcolo dei due nuovi punteggi. Riportiamo entrambi. WB12 dimostra come una buona quota d'ordine possa accompagnarsi a un alto costo predittivo.

## Come leggere i numeri

[Costi per gruppo](data/costs.csv) contiene una riga per gruppo anonimo. Le colonne sono appaiate e le righe sono ordinate per costo WB4 all'interno di ciascuna lingua. `init` indica lo stato iniziale e `fin` quello finale del seme riportato nel nome. Ogni costo deriva dalla somma delle perdite logaritmiche naturali sulle frasi autentiche del gruppo divisa per il numero dei byte valutati e per ln 2. Il file riporta sette decimali. Il verificatore calcola la media dei gruppi per lingua, poi la media dei tre semi. Non si combinano le probabilità dei tre modelli.

[Totali per lingua](data/language.csv) riporta i documenti, i byte, il costo informativo totale in bit a tre decimali, il numero di successi stretti d'ordine e la quota di successi a pari peso dei gruppi a cinque decimali. I denominatori sono gli stessi per tutti i metodi della lingua. `order_macro` è fornito in forma aggregata. Se si divide `order_wins` per `documents` si ottiene invece il tasso pesato per documento.

Il risparmio è `100 × (riferimento − decoder) / riferimento`. Il programma usa frazioni esatte sui decimali pubblicati. Per le soglie applica margini conservativi di 0,0000001 bit per byte a ogni costo e 0,00001 a ogni quota d'ordine. Le decisioni principali reggono anche con quegli scarti. `saving_pct_rounding_bounds` copre l'arrotondamento dei costi pubblicati. `by_seed_saving_bpb` segue l'ordine dei semi riportato sopra. `omit_one_saving_bpb_range` riguarda la media dei tre semi. `seed_by_omission` indica i controlli incrociati. La precisione mostrata serve al controllo numerico e non misura la certezza sperimentale.

## Limiti della verifica

Questo pacchetto permette di rifare l'aritmetica sui dati aggregati forniti da HumanityAI. Non contiene testi, identificativi di fonte, punteggi individuali, pesi o dati di addestramento. Non permette di ripetere l'inferenza, verificare la separazione delle fonti o ricostruire i giudizi d'ordine per frase. Le impronte proteggono l'integrità dei file rispetto al manifesto ricevuto. Non attestano chi ha condotto l'esperimento o quando. Le analisi supplementari sul seguito a prefisso modificato restano fuori da questa verifica.

Il campione è piccolo e concentrato geograficamente. Un contatore locale spiega il sorpasso del riferimento originario senza richiedere dipendenze lunghe. Rimane aperta la domanda su quali dipendenze il decoder usi davvero. Non si possono dedurre prestazioni di dialogo, ragionamento o classifica generale. Una conferma richiede documenti nuovi e KN12 stabilito fin dall'inizio.

[Licenze e attribuzione](NOTICE.md) · [Test sintetici](test_verify.py)
