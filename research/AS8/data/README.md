---
license: cc-by-4.0
pretty_name: "HumanityAI AS8-01 · Exact 8 × 8 assignment data"
size_categories:
  - 1K<n<10K
tags:
  - synthetic
  - combinatorial-optimization
  - linear-assignment
  - reproducibility
configs:
  - config_name: default
    data_files:
      - split: train
        path: train.jsonl
      - split: test
        path: test.jsonl
---

# HumanityAI AS8-01 · Linear assignment / Assegnamento lineare

**HumanityAI · 1.0.0 · 2026-12-29 · [CC BY 4.0](LICENSE) · info@humanityopen.ai**

[English](#english) · [Italiano](#italiano) · [Reproduction / Riproduzione](#offline)

## English

Assign each of eight rows to a different column at minimum total integer cost. Each line contains a synthetic problem and an exact solution. The data support small, fully checkable experiments on optimality, tie handling and reproducibility. The numbers carry no physical units.

| Official split | Matrices | Source groups | Multiple optimal assignments | Sum of minima |
| --- | ---: | ---: | ---: | ---: |
| `train` | 4,256 | 174 | 272 | 551,943 |
| `test` | 1,352 | 52 | 84 | 176,017 |

HumanityAI generated 226 batches of up to 32 cases, retained the validated matrices and removed duplicates. All 5,608 seeds and all 5,608 matrices are distinct. Source groups never cross the split. The check used exact dynamic programming over column subsets and a separate Hungarian solver with dual feasibility checks. For ties, `columns` is the lexicographically smallest optimal permutation. Every valid permutation of equal minimum cost counts as optimal.

**Model input** is `costs` alone. The integer `seed` and `index` fields enable reproduction and group assignment. Keep both labels and both identifiers out of the features. Rows are sorted by seed. The test labels are public and have been used for development checks. Reserve a new sample for future claims. In particular, 1,024 test seeds differ by one from a training seed. Group separation does not prove statistical independence. This synthetic task cannot establish performance on real scheduling or language tasks. No user observations, machine traces or personal data are included.

## Italiano

Assegna ciascuna delle otto righe a una diversa colonna minimizzando il costo intero totale. Ogni riga del file contiene un problema sintetico e una soluzione esatta. I costi non hanno unità fisiche. Il dataset serve a verificare algoritmi di ottimizzazione, gestione delle parità e riproducibilità.

| Divisione ufficiale | Matrici | Gruppi di origine | Casi con più ottimi | Somma dei minimi |
| --- | ---: | ---: | ---: | ---: |
| `train` | 4.256 | 174 | 272 | 551.943 |
| `test` | 1.352 | 52 | 84 | 176.017 |

HumanityAI ha generato 226 lotti di massimo 32 casi, conservando matrici validate e deduplicate. I 5.608 semi e le 5.608 matrici sono tutti distinti. Ogni lotto compare in una sola divisione. La programmazione dinamica sui sottoinsiemi di colonne e un algoritmo ungherese indipendente con verifica duale confermano i minimi. Tra più soluzioni ottime `columns` riporta la prima in ordine lessicografico. Ogni permutazione valida con lo stesso costo minimo è ottima.

**Usa soltanto `costs` come ingresso del modello.** I campi `seed` e `index` consentono di rigenerare il caso e il suo gruppo. Escludi dalle caratteristiche entrambi gli identificativi e le due etichette. I record sono ordinati per seme. Le risposte del test sono pubbliche e già usate per controlli di sviluppo. Per nuove affermazioni occorre un campione nuovo. Ben 1.024 semi di test differiscono di una unità da un seme di addestramento. L'assenza di gruppi condivisi lascia aperto il problema della dipendenza statistica. L'esercizio sintetico non dimostra efficacia nella gestione di risorse reali o in compiti linguistici. Nessun dato personale, osservazione di utenti o registro di macchine è incluso.

## Schema

| Field / Campo | Type / Tipo | Meaning / Significato |
| --- | --- | --- |
| `costs` | int[8][8] | Input cells in 1…97, row first / Celle in ingresso da 1 a 97 per righe |
| `columns` | int[8] | Canonical optimum, zero-based / Colonne ottime canoniche numerate da zero |
| `minimum` | int | Minimum total cost / Costo totale minimo |
| `seed` | uint32 | Initial state / Stato iniziale |
| `index` | int | In-group position 0…31 / Posizione nel lotto da 0 a 31 |

## Offline

This example uses Python 3.10+ and the two local JSONL files. Run it in their directory. The supplied rows are the authoritative list of group members. / L'esempio usa Python 3.10+ e i due file JSONL locali. Eseguilo nella cartella che li contiene. L'elenco dei record determina quali membri di ciascun lotto sono presenti.

```python
import hashlib, json
from pathlib import Path

def cells(seed):
    a = []
    for _ in range(64):
        seed = (1664525 * seed + 1013904223) % 2**32
        a.append(1 + ((seed >> 8) % 97))
    return [a[i:i+8] for i in range(0, 64, 8)]

def split_for(seed, index):
    g = seed ^ ((2654435769 * (index + 1)) % 2**32)
    digest = hashlib.sha256(b"assegnazioni-8x8-v1" + g.to_bytes(4, "big")).digest()
    return "test" if int.from_bytes(digest[:8], "big") % 5 == 0 else "train"

for split in ("train", "test"):
    rows = [json.loads(line) for line in Path(split + ".jsonl").read_text().splitlines()]
    for row in rows:
        a, p = row["costs"], row["columns"]
        if a != cells(row["seed"]) or split_for(row["seed"], row["index"]) != split:
            raise ValueError("matrix or split")
        if sorted(p) != list(range(8)) or sum(a[i][j] for i,j in enumerate(p)) != row["minimum"]:
            raise ValueError("assignment")
    print(split, len(rows), sum(row["minimum"] for row in rows))
```

This checks feasible labels and their recorded costs. To recompute optimality, solve the instances independently. / Il controllo verifica la fattibilità e il costo registrato. Per dimostrare l'ottimalità occorre risolvere nuovamente ciascuna istanza.

With the optional Hugging Face `datasets` library installed, use the local folder containing this card. / Con la libreria facoltativa `datasets` di Hugging Face già installata, indica la cartella locale di questa scheda.

```python
from pathlib import Path
from datasets import load_dataset
data = load_dataset(str(Path.cwd()))
print(len(data["train"]), len(data["test"]))
```

**Credit / Attribuzione** · HumanityAI (2026). *AS8-01 · Exact 8 × 8 assignment data*, v1.0.0. [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). Indicate modifications / Indica le modifiche.

[HumanityAI](https://humanityopen.ai/) · [Interactive example / Esempio interattivo](https://humanityopen.ai/cluster/prova/)
