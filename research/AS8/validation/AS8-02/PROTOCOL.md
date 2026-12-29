# AS8-02 · Protocollo di validazione locale | Local validation plan

**HumanityAI · 2026-12-29 · prima della generazione del campione / before sample generation**

## Italiano

Il confronto nasce da un’analisi esplorativa sul test pubblico AS8-01. In questa seconda fase congeleremo il programma, i pesi e la regola di assegnazione prima di produrre nuovi esempi. La verifica resta interna. La stessa famiglia di generatori limita l’interpretazione.

1. Per i contatori interi da zero in avanti, usare l’ASCII esatto `HumanityAI/AS8-02/fresh/000000`, incrementando l’ultima parte in decimale a sei cifre. Nessun terminatore. Leggere i primi quattro byte SHA-256 come intero senza segno con il byte più significativo per primo. Escludere semi o intere matrici già presenti nelle 5.608 di AS8-01 o accettate nel nuovo campione. Conservare in ordine le prime 1.352 ammissibili. Registrare gli scarti.
2. Ricostruire costi interi 8 × 8 con il generatore di AS8-01. Usare i pesi già pubblicabili senza addestramento. L’inferenza indipendente NumPy usa float64, blocchi di 32 e i pesi float32 archiviati. La matrice dei punteggi vede soltanto i costi.
3. Per ciascun metodo usare due ordini delle righe, crescente e decrescente. Scegliere tra le colonne libere il costo minimo per il metodo greedy o il punteggio massimo per la rete. A parità prevale l’indice di colonna minore. Mantenere le righe nelle coordinate originali.
4. Su ogni soluzione provare tutti i 28 scambi fra due righe e accettare la maggiore riduzione strettamente positiva, risolvendo le parità per la coppia di righe lessicograficamente minore. Ripetere fino all’assenza di uno scambio vantaggioso. Fra i due ordini scegliere la soluzione a costo osservabile minore, poi la sequenza lessicograficamente minore. Calcolare separatamente le varianti con e senza scambi. Nessun accesso all’ottimo durante la scelta.
5. Confronto principale fra **appreso con due ordini e scambi** e **greedy con due ordini e scambi**. Riportare per ogni metodo il numero di costi ottimi, le corrispondenze con la sequenza canonica e l’eccesso di costo totale, medio e massimo. Per i confronti appaiati contare i costi inferiori, uguali e superiori e le transizioni fra ottimo e mancato ottimo. Conservare tutte le varianti e ogni peggioramento. Il numero di percorsi coincide, la quantità di lavoro può differire.
6. Congelare le previsioni prima di generare le soluzioni esatte. Verificare ogni caso con programmazione dinamica, algoritmo ungherese e enumerazione integrale. L’ottimo è il costo minimo con assegnazione valida. L’ordine lessicografico definisce la risposta canonica. In caso di discordanza fermare la verifica. Nessuna modifica di soglie, campione, metodo, pesi o metriche in base all’esito.

## English

The two-order method emerged during exploration of the public AS8-01 test. This second check locks the code, weights and decision rule before producing new instances. This is a local check with the same generator.

1. Start the counter at zero. Encode `HumanityAI/AS8-02/fresh/000000` as ASCII, incrementing the last field as six decimal digits, without a line ending. Interpret the first four SHA-256 bytes as an unsigned big-endian seed. Skip seeds or complete matrices already in AS8-01 or accepted earlier in this sample. Retain the first 1,352 eligible cases in counter order. Record exclusions.
2. Reconstruct the 8 × 8 integer costs with the AS8-01 generator. Use the fixed float32 weights without fitting. The independent NumPy forward pass uses float64 arithmetic in batches of 32. Only costs enter the scorer.
3. Process rows in ascending and descending order. At each step choose the cheapest available column for the greedy method or the highest scoring available column for the learned method. Break ties by the smallest column number. Keep decisions indexed by the original row.
4. For each candidate inspect all 28 pair exchanges, accept the largest strict cost decrease and break ties by row pair in lexicographic order. Stop at a local minimum. Choose the cheaper of the two orders using observable costs, then the lexicographically smaller column vector. Record results both with and without exchanges. Selection has no access to the optimum.
5. The main comparison is **learned vs greedy, both with two orders and swaps**. Report optimum counts, canonical matches, total, mean and worst additive gaps. Paired comparisons report lower, equal and higher costs and gains or losses of optimality. Retain all variants and unfavorable results. Both methods have two starts. Their computational work can differ.
6. Freeze all choices before generating targets. Check every target by subset dynamic programming, the Hungarian method and full enumeration. A valid assignment at the minimum cost counts as optimal. Lexicographic order defines the canonical answer. Stop if reference methods disagree. No outcome-dependent change of thresholds, sample, method, weights or metrics.

The lock identifies bytes and the local procedure. It carries no external timestamp, registration or independent attestation.
