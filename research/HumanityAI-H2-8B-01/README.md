# HumanityAI · Humanity 2 8B · verifica dei conteggi

[English](README.en.md) · H2-8B-01 · 30 dicembre 2026 · Autore collettivo HumanityAI

**Nei due esperimenti il ramo con preferenze e rinforzo ha risolto meno casi del controllo supervisionato.** Entrambi gli intervalli descrittivi includono zero. Sulle coppie derivate da dati NOAA i due rami finali sono pari. Nessuno degli otto stati di R30 supera entrambe le soglie di trasferimento.

| Prova e unità | Candidato | Sola supervisione | Guadagni / perdite | Scarto in punti percentuali | Intervallo al 95% |
|---|---:|---:|---:|---:|---|
| L22, registri completi | 11/64 | 16/64 | 5 / 10 | −7,8125 | da −20,3125 a +3,125 |
| R30, risposte esatte | 48/160 | 53/160 | 2 / 7 | −3,125 | da −7,24 a +1,56 |
| R30 su schede NOAA, coppie complete | 11/48 | 11/48 | 2 / 2 | 0 | non fissato |

## Come ripetere il calcolo

Estrarre lo ZIP. Dalla cartella che contiene `verify.py`, con CPython 3.9 o successivo, eseguire il primo comando per il riepilogo o il secondo per tutti i risultati.

```sh
python3 -IBS verify.py
python3 -IBS verify.py --json
```

Il collaudo ha usato CPython 3.9.6 e 3.13.15. Bastano i file estratti e la libreria standard. Il programma funziona senza rete, GPU o account e scrive solo sul terminale. Prima verifica le impronte di `SHA256SUMS`, poi la struttura delle tabelle. Calcola i risultati dai quattro CSV e li confronta byte per byte con [results.json](results.json). I valori di esito `False` nel riepilogo indicano che le condizioni sperimentali sono fallite. Nel JSON, `technical_eligibility_recomputed` indica soltanto se è stata rieseguita anche la verifica tecnica. Un errore del verificatore interrompe il programma con codice diverso da zero.

**Perimetro.** Si possono controllare conteggi e confronti a partire dagli indicatori forniti da HumanityAI. Mancano domande, soluzioni, testi generati, identificativi originali, pesi e dati di valutazione umana. Per questo il lettore non può giudicare la classificazione della singola risposta sui testi, ripetere l’inferenza, verificare gli aggiornamenti o autenticare l’origine delle misure. Le impronte verificano la coerenza con una copia di riferimento. Per verificare la provenienza occorre una fonte indipendente e fidata dell’impronta esterna.

## Cosa si confronta

Le prove usano [Qwen3-8B nella revisione fissata](https://huggingface.co/Qwen/Qwen3-8B/tree/b968826d9c46dd6066d109eabc6255188de91218), in BF16 su NVIDIA L4. La decodifica è greedy, in contesti separati, senza strumenti o ragionamento esplicito. Ogni richiesta conta una sola volta per stato. I tentativi ripetuti con lo stesso seme verificano stabilità tecnica e non aumentano la numerosità. Il pacchetto contiene 4.960 osservazioni di stato su 672 richieste distinte nei tre insiemi, molte delle quali dipendenti. Non si sommano i tre punteggi.

- **L22.** `qwen` è il modello originale. `k1` aggiunge il primo adattatore DoRA di Humanity 2, rango 64, addestrato su Kaggle. Dopo la supervisione comune `sft`, un ramo applica preferenze sintetiche `dpo` e rinforzo con ricompensa verificabile `rlvr`. L’altro prosegue con soli esempi corretti, `sft2` e `control`. I due percorsi contano 39 aggiornamenti ciascuno, 16 + 16 + 7, inclusa la fase comune. Il confronto principale è `rlvr_vs_control`.
- **R30.** `base` è Qwen3-8B originale. Si parte con nuove matrici LoRA di rango 8. Dopo `sft`, il candidato segue `dpo`, `rlvr` e `rlhf`. Il controllo segue `sft2`, `sft3` e `control`. I percorsi contano 65 aggiornamenti ciascuno, 24 + 24 + 6 + 11. Il numero di aggiornamenti non pareggia il costo computazionale. Il confronto principale è `rlhf_vs_control`, anche per le schede NOAA.
- **Solo diagnosi.** Lo stadio `rlhf` usa una ricompensa appresa con [Skywork-Reward-V2-Qwen3-0.6B](https://huggingface.co/Skywork/Skywork-Reward-V2-Qwen3-0.6B). Il valutatore non ha superato la soglia prevista contro la preferenza per le risposte brevi. Non ci sono voti diretti di utenti sulle uscite della politica. Questo pacchetto non riesegue la verifica tecnica del valutatore.

## Tre unità di misura

**L22.** Due lingue per due varianti formano un quartetto. Nel blocco principale `core` servono quattro risposte esatte e terminate in un massimo di 12 token. Le due quantità devono rispettare l’ordine e la forma. Il candidato ha 129/256 risposte esatte contro 134/256. Trova 282/384 valori noti contro 256 e inventa 69/128 valori mancanti contro 37. Sono separati 16 gruppi di scambio, 16 di lettura facilitata e 16 coppie di copia. Il test esatto dei segni sui 15 quartetti discordanti dà p = 0,3017578125. Il bootstrap appaiato usa 16.384 ricampionamenti con reinserimento, 32 registri di lettura e 32 di somma per estrazione, seme 222912 e ranghi 410 e 15.975. Solo due criteri su dieci sono soddisfatti. La soglia di 32 quartetti del semplice estrattore è un riferimento fisso del protocollo, senza riesecuzione del parser.

**R30.** 160 richieste sintetiche, 80 per lingua. Corrispondenza integrale dopo normalizzazione degli spazi e casefold, con fine della sequenza entro 48 token. Le 48 risposte esatte sono le stesse dopo DPO, RLVR e RLHF. Cambiano 18 sequenze nel passaggio a RLVR e 24 nel passaggio a RLHF. Il candidato ha 46 troncamenti contro 30 del controllo e 3/48 successi contro 7/48 quando il valore è assente dal testo. Questi 48 casi coincidono con conteggio e aritmetica. Non isolano l’effetto della copiabilità. L’intervallo ricampiona le sei famiglie con reinserimento, tutte le 46.656 sequenze ordinate. Si divide la somma delle differenze per la somma dei denominatori, con ranghi 1.167 e 45.490. L’inversione dei segni su sei blocchi dà p = 0,375. Le 24 celle famiglia × lingua × difficoltà sono una sensibilità aggiuntiva. La differenza fra RLHF e RLVR è riportata separatamente dalle condizioni contro controllo e base.

**Trasferimento NOAA.** Il gruppo ha creato 48 coppie, 24 con oscuramento e 24 con scambio di valori, usando osservazioni giornaliere [NOAA NCEI USCRN](https://doi.org/10.7289/V5H13007) del [2022](https://www.ncei.noaa.gov/pub/data/uscrn/products/daily01/2022/). NOAA fornisce la fonte delle misure e non ha validato la prova. Le due risposte devono essere esatte e terminate entro 64 token ciascuna. Si normalizzano spazi e minuscole. Sulle singole il candidato ottiene 44/96 contro 43. Entrambi risolvono 8/24 coppie con oscuramento e 3/24 con scambio. Le 13 regole di controllo fissano due massimi distinti, 16 coppie e 50 schede. Occorre superarli entrambi. Nel ramo completo tutte le 11 astensioni indebite riguardano casi inglesi. In 12 coppie inglesi di scambio le astensioni indebite passano da 2 a 8. Insieme ai numeri cambia l’intestazione e le lingue usano numeri differenti. Il confronto non identifica la causa.

## Come leggere i CSV

Ogni indice è locale alla tabella o alla partizione. Una riga per stato e richiesta. Le etichette delle classi di uguaglianza ripartono da 1 per ogni richiesta. Non sono impronte dei testi. `ok` vale 1 per un successo stretto. `cut` indica assenza di terminazione. `bad_format` include le troncate nei compiti L22 a due quantità e in R30, mentre nelle schede NOAA riguarda la forma testuale. `tokens` include il termine se presente. `undue` indica astensione indebita, `abstain` astensione corretta e `invented` valore inventato.

| Dati | Struttura e indicatori |
|---|---|
| [L22](data/l22.csv) | `split,block,lang,variant` individua una richiesta. Le famiglie `read,sum` si alternano in ordine di ricampionamento. `style` indica la forma linguistica. Le partizioni sono `core,twins,easy,echo`. Nei primi tre casi `right,wrong,undue,void_known` esauriscono le posizioni note, `abstain,invented,void_missing` quelle mancanti. `trim` è il successo togliendo spazi esterni, `reversed` l’inversione delle posizioni, `ties` il numero di parità e `invalid` un token sconosciuto. Le colonne delle quantità e della loro forma valgono zero per la copia. |
| [R30](data/r30.csv) | `item` individua la richiesta. `family,lang,level` definiscono le 24 celle. `near` indica variazione vicina e `shift` un cambio di struttura. `kind` separa valore presente, da produrre e mancante. `missed` è mancata astensione, `empty` testo vuoto, `match_cut` coincidenza senza fine e `seq_class` classe di sequenza e terminazione. Per la sola forma il conteggio dei token emessi riproduce gli otto totali del valutatore che ritokenizzava il testo. |
| [Schede NOAA](data/noaa.csv) | `block,arm` individua la richiesta, `site,field` sono categorie anonime. `op` indica somma o scarto, `change` oscuramento o scambio. `missing_digit` conta presenze di cifre a dato mancante, `wrong_lang` astensioni nell’altra lingua, `wrong_number` errori numerici su dati disponibili. Tra questi `copied` coincide con un valore visibile e `other` con nessun valore, somma o scarto dei dati visibili. `alternative` conta coincidenze con altre coppie di operandi. `pair_same` è l’uguaglianza del testo normalizzato tra i due bracci. `norm_class,exact_class` rappresentano uguaglianza normalizzata e uguaglianza esatta con terminazione fra stati. |
| [Controlli](data/controls.csv) | `block,arm` è condiviso con le schede NOAA. Le colonne `r01–r05` danno gli esiti di astensione costante, primo valore, ultimo valore, somma e scarto dei primi due. Le `r06–r09` applicano l’operazione richiesta ai primi due, ultimi due, estremi di valore o estremi di posizione. Le `r10–r13` aggiungono il riconoscimento del dato mancante. |

In `results.json`, `stages` contiene i conteggi e `comparisons` i contrasti appaiati. In `A_vs_B` il numeratore netto è `won − lost` a favore di A. `pp` esprime punti percentuali. In `format_partition` la prima cifra indica un difetto nel candidato e la seconda nel riferimento. I confronti successivi sono descrittivi. Le inversioni di segno sono bilaterali. Per le schede NOAA il programma le calcola anche raggruppando per stazione e ripete il contrasto omettendo una stazione alla volta. Nessun risultato stabilisce la competenza generale del modello o una posizione in una classifica esterna.

[Licenze e attribuzione](NOTICE.md) · [HumanityAI](https://humanityopen.ai/)

