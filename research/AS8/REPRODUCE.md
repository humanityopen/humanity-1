# AS8 · Riproduzione e provenienza / Reproduction and provenance

**HumanityAI · 1.0.0 · 2026-12-29**  
[Italiano](README.md) · [English](README.en.md) · [Data](data/README.md) · [Protocol](validation/AS8-02/PROTOCOL.md)

## 1 · Verifica locale / Local verification

Usa una copia integra con terminatori di riga LF. Esegui i soli comandi compatibili con le dipendenze disponibili. Gli script di controllo non scaricano file e non modificano i dati. Un esito diverso produce un errore. Confronta le impronte con una copia di riferimento ottenuta separatamente se devi accertare la provenienza.

Use an intact copy with LF line endings. Run only the commands for which the dependencies are available. The checks download nothing and leave the data unchanged. A mismatch fails the check. For provenance, compare digests with a separately obtained trusted copy.

| Command from the package root / Comando dalla radice | Requirement / Requisito | Check / Controllo |
| --- | --- | --- |
| `python3 -B code/verify.py` | Python ≥ 3.10 | Listed file hashes, tests and full integer audit / Impronte dei file elencati, test e verifica intera |
| `python3 -B code/verify.py --numpy` | Python + NumPy | Also reconstruct predictions and both studies / Ricostruisce anche previsioni ed entrambi gli studi |
| `python3 -B code/verify.py --torch` | Python + NumPy + PyTorch | Also check archived weights with PyTorch on CPU / Verifica anche i pesi su CPU con PyTorch |

Per esaminare le singole fasi in dettaglio, i programmi seguenti stampano i risultati. La verifica intera non importa librerie numeriche esterne. Gli altri comandi richiedono NumPy. / To inspect individual stages, these programs print their results. The integer audit needs no third-party numerical library. The other commands use NumPy.

```bash
python3 -B -I -S code/audit.py
python3 -B code/replay.py
python3 -B code/orders.py
python3 -B validation/AS8-02/validate.py --predict
python3 -B validation/AS8-02/validate.py --score
python3 -B validation/AS8-02/validate.py
```

- **AS8-01** · [audit](results/audit.json), [replay](results/replay.json), [orders](results/orders.json). Il primo controllo ricostruisce ogni matrice e verifica due risolutori interi. Il secondo ricostruisce le decisioni dai pesi in float32 e float64. Il terzo ripete l'analisi esplorativa a due ordini in float64. / The first rebuilds all matrices and checks two integer solvers. The second reconstructs float32 and float64 decisions from weights. The third repeats the exploratory two-order analysis in float64.
- **AS8-02** · [predictions](validation/AS8-02/predictions.jsonl), [report](validation/AS8-02/report.json). `--predict` produce solo decisioni. `--score` valuta quelle archiviate. Senza opzioni il programma ricostruisce e confronta le decisioni e il rapporto. / `--predict` only produces choices. `--score` scores the archived ones. The default rebuilds and compares both the choices and the report.
- **Dataset** · La [scheda](data/README.md) contiene la ricetta per rigenerare le celle e la divisione ufficiale. `model/seeds.json` usa il nome storico `training` per `train`. AS8-02 è un campione separato. / The [dataset card](data/README.md) specifies how to regenerate cells and the official split. `model/seeds.json` uses the historical name `training` for `train`. AS8-02 is a separate sample.

## 2 · Esperimento e controlli / Experiment and checks

| Stage / Fase | Environment / Ambiente | Design / Disegno |
| --- | --- | --- |
| AS8-01 Colab | 1 × T4 · CUDA 13.0 · PyTorch 2.14.1+cu130 · NumPy 2.4.6 | Two sequential fits / Due esecuzioni in serie |
| AS8-01 Kaggle | 2 × T4 · CUDA 13.0 · PyTorch 2.11.0+cu130 · NumPy 2.1.3 | Two parallel independent fits / Due esecuzioni parallele separate |
| CPU | Python 3.13.15 · NumPy 2.5.4 | Independent inference and new sample / Inferenza indipendente e nuovo campione |
| CPU | Python 3.13.15 · PyTorch 2.12.1 · NumPy 2.6.0 | Inference only / Sola inferenza |

**Italiano.** Lo stesso seme 103729 definisce l'inizializzazione su CPU e l'ordine casuale degli esempi in tutte le esecuzioni storiche. Questi quattro addestramenti misurano la ripetibilità a seme fisso. Non forniscono quattro campioni indipendenti della variabilità fra semi. I due acceleratori paralleli svolgevano ciascuno un addestramento completo. Le configurazioni hardware e software derivano dai [resoconti tecnici filtrati](results/observations.json).

Sono disponibili le decisioni delle due repliche, uguali fra gli ambienti, e un solo insieme di pesi, identico ai primi file prodotti in entrambi gli ambienti. La seconda replica di ciascun ambiente conserva l'impronta dichiarata dei tensori e le decisioni. Mancano i relativi pesi grezzi. I resoconti riportano impronte uguali dei punteggi per tutte e quattro le esecuzioni, ma mancano gli array originali per ricalcolarle direttamente. Il codice di inferenza ricostruisce le scelte discrete. L'identità dei valori in virgola mobile fra tutti gli ambienti resta da dimostrare.

**English.** The same seed, 103729, fixes CPU initialization and shuffling for all historical fits. These four runs measure fixed-seed repeatability. They cannot estimate variability across random seeds. Each parallel accelerator ran its own complete training job. Hardware and software configurations come from [filtered technical summaries](results/observations.json).

The two replicas' choices match across environments. The package includes a single set of weights matching the first weight file from each environment. For each second fit the reported named-tensor digest and decisions survive, while the actual second weight file is unavailable. The four recorded score hashes agree, but the original floating-point score arrays are unavailable for direct hashing. Inference checks rebuild discrete choices. Full floating-point equality across environments remains unverified.

## 3 · Metodo / Method

**Italiano.** Dividi i costi per 97. Per ogni cella costruisci otto caratteristiche, ossia il valore, le differenze dai minimi di riga e colonna, dalle medie di riga e colonna, dai secondi valori più piccoli di riga e colonna e il valore meno entrambi i minimi. Le parità contano nel secondo valore. Uno strato lineare 8 → 48 seguito da SiLU produce la prima rappresentazione. Tre blocchi residui concatenano lo stato di cella alle medie di riga e colonna, trasformano 144 → 64 → 48 con SiLU intermedia e sommano il risultato allo stato. Un ultimo strato 48 → 1 produce il punteggio.

L'obiettivo è la media fra entropia incrociata sulle righe e sulle colonne con permutazione inversa. AdamW usa passo 0,002 e decadimento dei pesi 0,002. Le 32 epoche hanno 34 aggiornamenti ciascuna, l'ultimo con 32 esempi dopo 33 lotti da 128. Totale 1.088 aggiornamenti. L'ordine degli esempi cambia a ogni epoca tramite un generatore NumPy inizializzato una volta per esecuzione. La rete riceve soltanto le caratteristiche dei costi. Le etichette di addestramento si ottengono dalla prima soluzione ottima in ordine lessicografico.

**English.** Divide costs by 97. Each cell has eight features, namely its value, its differences from the row and column minima, means and second-smallest values, and its value minus both minima. Tied entries count when finding the second-smallest value. A linear 8 → 48 projection followed by SiLU creates the cell representation. Three residual blocks concatenate each state with its row and column means, apply 144 → 64 → 48 with intermediate SiLU, and add the output to the state. A final 48 → 1 projection yields the score.

The objective averages row cross-entropy and column cross-entropy using the inverse permutation. AdamW uses a learning rate and weight decay of 0.002 each. Each of 32 epochs takes 34 steps, ending in 32 examples after 33 batches of 128, for 1,088 updates. A NumPy generator initialized once per fit shuffles each epoch. Only cost features reach the network. The training label is the lexicographically first minimizer.

## 4 · Ricostruzione facoltativa / Optional reconstruction

Il seguente comando di sola inferenza usa i pesi esistenti con PyTorch. / This inference-only command uses the recorded weights with PyTorch.

```bash
python3 -B code/torch_policy.py
```

**Solo per chi intende eseguire due addestramenti completi su una propria risorsa.** Il comando successivo scrive in una nuova cartella esterna al pacchetto. Sostituisci `cpu` con `cuda` esclusivamente su una risorsa disponibile e autorizzata. Imposta i due addestramenti in serie e salva entrambi gli insiemi di pesi e punteggi. Questa interfaccia è stata verificata sul percorso di inferenza. Il controllo della pubblicazione non ha riavviato l'addestramento.

**Only for an intentional pair of full fits on your own compute.** The following command writes to a new directory outside the package. Substitute `cuda` for `cpu` only on an available, authorized resource. The interface runs two fits sequentially and saves both weight and score arrays. The inference path was tested. Publication checks did not rerun training.

```bash
python3 -B code/torch_policy.py --device cpu --fit ../as8-fits
```

Le funzioni numeriche del programma storico sono conservate. L'interfaccia, il salvataggio e la gestione dei dispositivi sono stati adattati per l'esecuzione locale. TF32 è disattivato, i metodi deterministici di PyTorch sono richiesti, il workspace cuBLAS è fissato a `:4096:8`. Confronta le due repliche e il riferimento separatamente. La ripetibilità fra versioni, CPU e GPU richiede verifiche esplicite.

The numerical kernels from the historical program are retained. The interface, output handling and device scheduling were adapted for offline use. TF32 is disabled, PyTorch deterministic algorithms are required, and the cuBLAS workspace is set to `:4096:8`. Check agreement between the two runs and against the archive separately. Reproducibility between versions, CPUs and GPUs requires explicit checks. [PyTorch reproducibility notes](https://docs.pytorch.org/docs/main/notes/randomness.html).

## 5 · Formato e integrità / Format and integrity

- [Weights / Pesi](model/weights.f32) · 37,681 values · 150,724 bytes · IEEE 754 float32 little-endian · C order · [16 named tensors / 16 tensori](model/layout.json).
- File SHA-256 · `716ae6313381b66cb485a5a18471ca911a3061db822ecad8644c0920c2fb763f`
- Name + tensor bytes SHA-256 · `d1de57c8cb2682d685e3b62027875768e258e68a91f27c7a58ee7218ee4d9021`

La seconda impronta concatena il nome ASCII di ogni tensore e i suoi byte, in ordine di nome, senza separatori. Il [catalogo SHA-256](SHA256SUMS.txt) elenca i file del pacchetto escluso il catalogo stesso. Gli orari seguenti provengono dall'orologio locale e non sono una certificazione esterna.

The second digest concatenates each ASCII tensor name followed by its bytes, sorted by name with no separators. The [SHA-256 inventory](SHA256SUMS.txt) lists package files except itself. The following times come from the local clock without external timestamp certification.

| AS8-02 · 2026-12-29 UTC | File | SHA-256 |
| --- | --- | --- |
| 19:04:09 | [Lock / Protocollo e codice](validation/AS8-02/LOCK.sha256) | `c7343a53cd617da322400d36779e0a51aa66b15a3a3d4c476d240d4897fe2d19` |
| 19:04:31 | [Predictions / Scelte](validation/AS8-02/predictions.jsonl) | `1cb27031dd7ae3ae678f0bbc4e957834a1a4a91c222b37405b1ef23ff8fab564` |
| 19:04:53 | [Report / Esito](validation/AS8-02/report.json) | `bebe42cc96f8aaf07373d849a7ee0ac483ff7dacead7b779161774aa15bf641e` |
