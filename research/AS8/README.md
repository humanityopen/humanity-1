# AS8 · Imparare ad assegnare otto risorse

**HumanityAI · v1.0.0 · Studio del 29 dicembre 2026**  
[English](README.en.md) · [Dati e schema](data/README.md) · [Riproduzione](REPRODUCE.md) · [Licenze](NOTICE.md) · info@humanityopen.ai

Una piccola rete può suggerire un buon punto di partenza per risolvere un problema di assegnamento? Su **1.352 casi sintetici nuovi**, con due ordini di visita e gli stessi scambi locali, la rete raggiunge il costo minimo **1.269 volte** e il metodo greedy **1.037**. Un risolutore esatto arriva a **1.352**. Per problemi di queste dimensioni la scelta pratica resta il risolutore esatto.

L'esperimento isola un contributo più circoscritto. Su matrici generate nello stesso modo, le scelte iniziali della rete portano più spesso la ricerca locale al minimo globale. Rimangono **83 casi subottimali**. Le prestazioni su altri generatori, matrici più grandi e risorse reali restano da misurare.

## Il problema e la misura

Ogni riga deve ricevere una colonna diversa. Minimizzare la somma delle otto celle selezionate in una matrice 8 × 8 di interi fra 1 e 97. La rete vede i costi della matrice. I risolutori esatti servono a costruire le etichette di addestramento e a giudicare le soluzioni.

Una soluzione è **ottima** se è valida e il suo costo coincide con il minimo. In caso di parità, la prima sequenza in ordine lessicografico è detta *canonica*. La colonna «Eccesso medio» delle tabelle misura il costo della soluzione meno il minimo esatto, in unità di costo per matrice, includendo gli zeri.

## AS8-01 · Esperimento iniziale

Il dataset comprende 4.256 matrici di addestramento e 1.352 di test, separate per lotto di origine. I quattro metodi qui sotto seguono le righe dalla prima all'ultima. Il greedy assegna la colonna libera a costo minore. La rete assegna quella libera con punteggio maggiore. In parità prevale l'indice minore. Gli scambi provano ogni coppia di righe e accettano la massima riduzione strettamente positiva fino all'arresto. Le parità tra coppie si risolvono in ordine lessicografico.

| Metodo | Ottimi / 1.352 | Quota | Eccesso medio | Massimo |
| --- | ---: | ---: | ---: | ---: |
| Greedy | 95 | 7,03% | 52,754 | 188 |
| Greedy e scambi | 679 | 50,22% | 8,861 | 93 |
| Rete | 773 | 57,17% | 12,013 | 139 |
| Rete e scambi | **1.064** | **78,70%** | **2,063** | **51** |
| Risolutore esatto | 1.352 | 100% | 0 | 0 |

La rete da sola trova più ottimi del greedy con scambi ma ha un eccesso medio peggiore. Aggiungendo gli scambi a entrambi, la rete costa meno in 540 casi, lo stesso in 707 e di più in 105. In 84 matrici il minimo è multiplo. Tra i 1.064 risultati ottimi della rete con scambi, 1.025 coincidono anche con la sequenza canonica.

**Controlli esplorativi sul test già osservato.** Assegnare per prima la riga che perderebbe di più rinunciando alla sua colonna migliore porta il controllo greedy adattivo con scambi a 870 ottimi. Invertire l'ordine delle righe cambia 846 delle 1.352 proposte iniziali della rete. Dopo gli scambi, l'ordine inverso guadagna 208 ottimi e ne perde 207. Perciò è interessante provare entrambi gli ordini e conservare la soluzione meno costosa dopo gli scambi. Questa variante raggiunge 1.272 ottimi per la rete e 1.009 per il greedy. L'idea è emersa osservando questi stessi dati.

[Verifica integrale](results/audit.json) · [Ordine inverso](results/replay.json) · [Due ordini](results/orders.json)

## AS8-02 · Controllo locale su nuovi semi

Abbiamo fissato [regola e metriche](validation/AS8-02/PROTOCOL.md), [codice e pesi](validation/AS8-02/LOCK.sha256), poi generato 1.352 matrici diverse dalle 5.608 di AS8-01. Nessuno scarto. Le [scelte](validation/AS8-02/predictions.jsonl) sono state congelate prima del calcolo dei minimi. Abbiamo usato gli stessi pesi senza riaddestramento. Ogni metodo prova i due ordini, migliora separatamente le due proposte e sceglie in base al costo osservabile. In caso di parità conserva la prima sequenza in ordine lessicografico.

| Metodo con due ordini e scambi | Ottimi / 1.352 | Quota | Eccesso medio | Massimo |
| --- | ---: | ---: | ---: | ---: |
| Greedy | 1.037 | 76,70% | 2,477 | 44 |
| Rete | **1.269** | **93,86%** | **0,283** | **30** |
| Risolutore esatto | 1.352 | 100% | 0 | 0 |

Su ciascuna matrice la rete costa meno in **280** casi, lo stesso in **1.026** e di più in **46**. Raggiunge il minimo su 272 casi mancati dal greedy e lo perde su altri 40 che il greedy risolveva. Il saldo è di 232 ottimi in più, pari a 17,16 punti percentuali. Tra i 74 casi con più ottimi, le parità sono ammesse. Nel campione completo le sequenze canoniche sono 1.247 per la rete e 1.008 per il greedy.

Programmazione dinamica, algoritmo ungherese ed enumerazione delle **54.512.640** permutazioni concordano sui costi minimi e sulle soluzioni canoniche. [Rapporto completo con tutte le varianti](validation/AS8-02/report.json).

## Cosa si può concludere

- **Ripetibilità.** Le quattro esecuzioni di addestramento su T4 usano lo stesso seme. Le decisioni archiviate coincidono. Le verifiche locali con NumPy e PyTorch ricostruiscono le 1.352 scelte iniziali di AS8-01. La [nota tecnica](REPRODUCE.md) distingue file disponibili e impronte dichiarate.
- **Limite statistico.** Il test AS8-01 è pubblico ed era stato usato per controlli preliminari. AS8-02 è un controllo interno su nuovi semi dello stesso generatore. Le impronte locali documentano l'integrità dei file. Mancano una preregistrazione esterna e una valutazione indipendente in cieco.
- **Costo.** Dare ai due metodi lo stesso numero di partenze consente di confrontare le soluzioni. Tempi, consumi e lavoro computazionale delle due procedure non sono equiparati.
- **Portata.** La rete ha 37.681 parametri e assegna punteggi alle celle. Lo studio non misura Humanity 2, Artificial Analysis, la capacità di un cluster distribuito o l'efficacia di uno scheduler reale.

## Verifica in locale

Con Python 3.10 o successivo, dalla radice dell'archivio, il primo comando usa soltanto la libreria standard. Il secondo richiede NumPy e ripete anche AS8-02. Nessuno dei due avvia un addestramento.

```bash
python3 -B code/verify.py
python3 -B code/verify.py --numpy
```

Per ripetere l'inferenza anche con PyTorch o ricostruire volontariamente l'addestramento consulta la [procedura completa](REPRODUCE.md). I programmi eseguono calcoli locali e non richiedono account.

**Citazione suggerita** · HumanityAI (2026). *AS8 · Imparare ad assegnare otto risorse*, v1.0.0. [Codice e pesi Apache 2.0](LICENSE) · [Dati e relazioni CC BY 4.0](data/LICENSE) · [Citazione leggibile da software](CITATION.cff).
