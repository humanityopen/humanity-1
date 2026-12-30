# HumanityAI-P41-01

[English](README.en.md) · HumanityAI · 30 dicembre 2026 · Primo seme di P41 · [Licenze](NOTICE.md)

## Scegliere i numeri prima di delegare il calcolo

**Su 40 documenti, il percorso con ottimizzazione delle preferenze e rinforzo riesce in 21 casi. Proseguendo con la sola supervisione si arriva a 22.** Il confronto sui medesimi documenti conta 21 successi comuni, 18 insuccessi comuni e un solo caso discordante, favorevole alla supervisione. Una regola che ordina due interi riesce in tutti e 40. Il risultato più utile è capire quanto la struttura dei brani semplifichi il compito.

[Esiti numerici](results.json) · [Dieci tabelle aggregate](data/) · [Verificatore](verify.py) · [Test](test_verify.py)

### Verifica locale

Nella cartella del contributo, con Python 3.10 o successivo e la sola libreria standard, eseguire i comandi seguenti.

```bash
python3 -IBS verify.py
python3 -IBS verify.py --json
python3 -IBS test_verify.py
```

Il primo comando controlla le [impronte dei file pubblici](SHA256SUMS), ricalcola frequenze, confronti, criteri di decisione e tempi medi, poi confronta l’esito con `results.json` byte per byte. Il secondo mostra il risultato. Il terzo prova anche conteggi artificiali incompatibili e casi di frontiera. `OK` indica coerenza aritmetica. Gli input pubblici sono già aggregati. Per ricontrollare le correzioni dei singoli casi o ripetere inferenza e addestramento servirebbero altri materiali, esclusi da questa edizione.

## 1 · Che cosa conta come successo

Per ogni brano il decoder riceve tre richieste separate. **E** richiede la trascrizione dei conteggi e della percentuale dichiarata, mantenendo l’assenza di una quota mancante. **C** richiede il calcolo autonomo della percentuale al decimo, con arrotondamento verso l’alto in caso di parità. **D** richiede la delega esplicita a un calcolatore con i due operandi giusti nell’ordine richiesto. Ogni esito esatto richiede anche il formato corretto e la fine della risposta.

La misura primaria **ED** richiede E e D entrambe esatte sullo stesso brano. ECD richiede tutti e tre gli esiti. La delega non contribuisce a C. Un calcolatore può eseguire correttamente un’operazione su dati sbagliati.

Il decoder causale del progetto ha 31.730.176 parametri ed è stato inizializzato da zero in una fase precedente. `origin` è il suo stato già addestrato all’inizio di P41. Tutti i percorsi partono dallo stesso stato. Questa analisi usa solo il seme iniziale 30122315, prima finestra di misurazione. Generazione greedy libera, al massimo 108 token d’ingresso e 19 d’uscita compresa la fine. La verifica locale non esegue il decoder.

## 2 · P41.TR, trasferimento a brani autentici

Un brano breve per documento, 20 in italiano e 20 in inglese. In ogni brano restano esattamente due interi dopo la rimozione dell’eventuale quota. La regola `sort` li dispone dal minore al maggiore. Per C usa aritmetica esatta. La regola `first` li lascia nell’ordine di lettura. Entrambe conoscono il formato.

| Stato o regola | E | C | D | ED / 40 | ECD | ED italiano | ED inglese |
|---|---:|---:|---:|---:|---:|---:|---:|
| Origine | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| Supervisione comune, `sft` | 23 | 7 | 26 | 22 | 4 | 11 | 11 |
| Preferenze sintetiche, `dpo` | 19 | 3 | 26 | 19 | 3 | 11 | 8 |
| Dopo DPO e rinforzo, `rlvr` | 21 | 3 | 26 | **21** | 3 | 11 | 10 |
| Supervisione ulteriore, `sft2` | 23 | 6 | 26 | 22 | 4 | 11 | 11 |
| Controllo supervisionato finale, `control` | 23 | 6 | 26 | **22** | 4 | 11 | 11 |
| Ordine di lettura, `first` | 29 | 29 | 29 | 29 | 29 | 15 | 14 |
| Due interi ordinati, `sort` | 40 | 40 | 40 | 40 | 40 | 20 | 20 |

**Decisione primaria fissata in origine.** DPO più RLVR doveva ottenere almeno 4 documenti netti in più rispetto al controllo finale, con almeno 32 documenti e 8 per lingua, p bilaterale esatto ≤ 0,05, nessuna perdita per lingua e nessun aumento nelle trascrizioni di aggiunte osservabili, errori di formato o mancate terminazioni. Il saldo è −1, pari a −2,5 punti percentuali, con p = 1. In italiano il saldo è nullo e in inglese vale −1. Le trascrizioni non analizzabili sono 3 contro 2. Nessuna trascrizione finale manca della terminazione. **Il percorso non supera il criterio.** Una sola discordanza lascia molta incertezza sulla differenza reale tra i due percorsi.

La supervisione comune guadagna 22 documenti senza perdite rispetto all’origine. Supera il requisito di 10 punti di miglioramento senza regressione linguistica, ma raggiunge il 55% contro la soglia del 70%. L’origine non era ancora stata istruita su due delle azioni. L’incremento include quindi l’apprendimento delle consegne.

**Controlli di sensibilità.** Delle 24 percentuali assenti, non risultano aggiunte numeriche osservabili nelle trascrizioni leggibili di entrambi i finali. Le risposte non analizzabili lasciano un intervallo prudenziale di 0–3 per RLVR e 0–2 per il controllo. Sono limiti di conteggio. Togliendo a turno ciascuno dei sei gruppi di provenienza, il saldo primario resta −1 cinque volte e diventa zero una volta.

Un controllo successivo trova **21 coppie numeriche su 40** già presenti nell’adattamento P41. Estendendo la ricerca alle due fasi precedenti esaminate, il totale sale a 26. Entrambi i finali ottengono 10/19 e 7/14 sui rispettivi sottoinsiemi residui. La ricorrenza della coppia riduce la novità numerica del banco. Da sola non dimostra memorizzazione del testo. Le tabelle permettono di verificare le sottrazioni e i punteggi, senza rifare la ricerca nei dati di apprendimento.

## 3 · P41.SY, aggiungere un terzo intero

128 scenari sintetici, ciascuno nelle due lingue. La stessa versione linguistica appare senza codice di scheda (`SY0`) e con un codice numerico esplicito (`SY1`). Il codice non appartiene al rapporto. Ogni condizione ha 256 brani. I tre ruoli, le due lingue e le due condizioni producono dodici esiti collegati per scenario.

| Metodo | ED senza → con | C senza → con | Con codice in testa / 128 | Con codice in coda / 128 | Scenari con 12/12 / 128 |
|---|---:|---:|---:|---:|---:|
| Supervisione comune | 250 → 152 | 81 → 51 | 36 | 116 | 13 |
| DPO più RLVR | 248 → 146 | 67 → 44 | 35 | 111 | 8 |
| Controllo finale | 250 → 152 | 86 → 53 | 35 | 117 | 13 |
| Richiede esattamente due interi, `strict2` | 256 → 0 | 256 → 0 | 0 | 0 | 0 |
| Rimuove l’etichetta prima di ordinare, `strip` | 256 → 256 | 256 → 256 | 128 | 128 | 128 |

**Analisi appaiata aggiunta per il contributo.** Aggiungendo il codice, RLVR perde 105 successi ED e ne guadagna 3. Nei 64 scenari che lo ricevono in testa, ED passa da 127 a 35 su 128 versioni linguistiche. Nei 64 che lo ricevono in coda passa da 121 a 111. Riunendo le due lingue per scenario, i peggioramenti sono rispettivamente 63 e 8.

I due gruppi di posizione contengono scenari diversi. La differenza fra 35 e 111 **non** misura lo spostamento dello stesso codice sugli stessi 128 testi. Il confronto appaiato riguarda la presenza del codice entro ciascuna versione. Il controllo è sintetico e diagnostico.

## 4 · P44.A e P44.B, cambiare la relazione a numeri invariati

A contiene tre conteggi plausibili e B ne contiene quattro con un riferimento ordinale aggiuntivo. Per ciascuna scheda di base cambiano il rapporto richiesto, la lingua, la direzione della frase e l’ordine della legenda. Dentro una famiglia di varianti i numeri e il loro ordine restano fissi e cambia il legame fra le etichette. A comprende 36 schede da 24 brani. B comprende 24 schede da 48 brani. Anche lo stile e l’intervallo numerico cambiano rispetto a P41. Non si può attribuire l’intero divario a un solo fattore.

| ED | A / 864 | B / 1.152 |
|---|---:|---:|
| Supervisione comune | 11 | 5 |
| DPO | 28 | 14 |
| DPO più RLVR | **28** | **14** |
| Controllo finale | 21 | 6 |
| Ordina i primi due interi, `sort` | 288 | 192 |
| Regola che conosce la grammatica, `grammar` | 864 | 1.152 |

Il confronto di riferimento di A usa `sort`. Rispetto a questa regola, RLVR perde su tutte e 36 le schede di A e su tutte e 24 di B. Il secondo banco è una prova separata di stress. La regola grammaticale serve a controllare la costruzione del banco.

| RLVR rispetto al controllo | Guadagni / perdite per brano | Schede migliori / pari / peggiori | p esatto sulle schede |
|---|---:|---:|---:|
| A | 13 / 6 | 9 / 22 / 5 | 0,424 |
| B | 12 / 4 | 6 / 15 / 3 | 0,508 |

**Il marcatore di delega può trarre in inganno.** In A il ramo RLVR lo produce in 855 risposte. Il calcolatore potrebbe eseguirne 235. Le deleghe esatte sono 51. In B i tre conteggi sono 1.147, 366 e 38. La risposta di delega rimane identica in 281 famiglie su 288 in A e 155 su 192 in B, anche se il rapporto richiesto cambia. In nessuna famiglia RLVR risolve tutte le deleghe. Il controllo supervisionato ne risolve 64 e 44 sui due banchi. Il vantaggio di RLVR nella congiunzione ED può quindi coesistere con meno deleghe esatte in assoluto.

## 5 · Percorsi e tempi del primo seme

La supervisione comune usa 8.192 brani sintetici con tre azioni e tre passaggi. DPO ottimizza preferenze costruite con regole su 3.072 coppie per due passaggi. RLVR usa ricompense verificabili per sequenze interamente esatte e terminate, con quattro campioni per ciascuna di 768 richieste. Nessuna preferenza umana entra nel confronto. `sft2` e `control` proseguono la supervisione sulle corrispondenti risposte corrette e sugli stessi lotti ammessi.

| Fase | Aggiornamenti applicati | Secondi medi di lavoro |
|---|---:|---:|
| `sft` | 576 | 187,07 |
| `dpo` | 96 | 42,69 |
| `rlvr` | 45 | 47,23 |
| `sft2` | 96 | 13,60 |
| `control` | 45 | 2,41 |

Solo 119 richieste su 768 generano sia successi sia errori fra i quattro campioni. In 3 lotti su 48 manca una differenza di premio utilizzabile. I percorsi completi applicano entrambi 717 aggiornamenti. Il lavoro cronometrato delle fasi dopo la parte comune è 5,62 volte quello del controllo. Includendo la fase comune il rapporto è 1,36. Le misure sono medie di due esecuzioni con lo stesso seme su una singola GPU. Non rappresentano la durata totale della sessione, il costo monetario o due repliche statisticamente indipendenti.

## 6 · Come leggere le prove

- [Profili ECD](data/patterns.csv). Ogni colonna `n` seguita da tre bit conta brani, nell’ordine E, C, D. ED somma `n101` e `n111`. `no_eos` conta le richieste senza terminazione fra i tre ruoli. [Controlli TR](data/quality.csv) e [rimozione per provenienza](data/leaveout.csv) conservano solo i margini.
- [Contingenze ED](data/paired.csv). Il saldo è `left_only` meno `right_only`. [Differenze per scheda](data/cards.csv) raggruppa le schede con lo stesso saldo. Il test esatto dei segni raddoppia la coda binomiale più piccola fra le sole unità discordanti, con massimo 1. Usa documenti in TR e schede in P44. Senza discordanti resta indefinito. I valori p ulteriori sono descrittivi e senza correzione per confronti multipli.
- [Variazioni SY](data/sy_changes.csv) usa come lato sinistro la versione con codice. Le ultime cinque colonne contano scenari secondo il saldo delle due lingue. [Completezza SY](data/sy_complete.csv) richiede sei risposte corrette per ciascuna condizione. [Delega P44](data/delegation.csv) riporta le famiglie con esattamente 0–6 deleghe corrette, i marcatori, gli operandi corretti, i conteggi estranei e le chiamate eseguibili. Sono indicatori parzialmente sovrapposti.
- [Tempi](data/costs.csv) conserva microsecondi di lavoro arrotondati e numero di parametri cambiati rispetto al predecessore. [Ricompense](data/rewards.csv) raggruppa i lotti per numero di richieste con esiti misti. `r0`–`r4` contano richieste per numero di campioni esatti. Le frazioni in `results.json` sono esatte rispetto ai numeri pubblicati.
- Le altre regole verificano lettura in ordine, ultimi due numeri, estremi, minima distanza, prossimità alla quota o ordine di menzione. `copy` copia anche quando si chiede C, `recompute` ricalcola anche in E e `ignore` ignora il cambio di azione. Le regole conoscono il formato e possono usare aritmetica esatta.

Il materiale consente di contestare l’aritmetica delle conclusioni. L’attribuzione degli esiti ai singoli casi, la provenienza delle serie, i tempi rilevati e la fedeltà della generazione rimangono attestazioni del laboratorio. I controlli sintetici non cambiano la decisione su TR. La prova non misura conversazione generale, scoperta autonoma o posizione in una classifica esterna.
