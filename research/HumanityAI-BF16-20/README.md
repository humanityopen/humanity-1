# HumanityAI · Misure BF16 su L4, A100 40 GB e A100 80 GB

**Supplemento tecnico · 29 dicembre 2026 · info@humanityopen.ai**

Apri [la relazione con il confronto dei costi](index.html) nel browser locale. Funziona senza server, script di rete, caratteri esterni o analisi delle visite. Il selettore del grafico consente di passare dal lavoro a regime alla finestra che include le fasi di avvio documentate.

## Conclusione applicabile alle condizioni osservate

- **8B, sequenze di 512 posizioni** · Con due sequenze per aggiornamento, la L4 ha raggiunto 125.876 token supervisionati per unità Colab (CCU). La A100 da 40 GB ne ha raggiunti 82.475 in meno della metà del tempo per passo. I loro parametri addestrabili sono differenti già all'inizio. È un confronto operativo fra le due esecuzioni.
- **8B, sequenze di 1.024 posizioni** · Con otto sequenze in un unico microbatch, la A100 da 40 GB ha fornito 530.249 token supervisionati/CCU a regime contro 419.188 sulla A100 da 80 GB. La seconda è stata più veloce dell'8,0%. La stessa configurazione non è stata eseguita sulla L4.
- **8B, otto sequenze in quattro accumuli** · A parità di compito Q8L, la A100 da 40 GB è risultata più veloce della L4 di un fattore 3,84 e ha prodotto il 9,19% in più per unità a regime. Contando anche le fasi di avvio registrate, nella breve prova osservata la L4 consuma meno unità. Il pareggio lineare a 15,37 passi è una stima da verificare.
- **30B MoE integrale in BF16** · Misurato soltanto sulla A100 da 80 GB, con 59,22–62,09 GiB di picco allocato. Le altre schede qui provate non dispongono di quella capacità in una singola GPU. Nessuna conclusione per addestramento quantizzato o distribuito.

I risultati riguardano il costo computazionale del protocollo. Non misurano generazione libera, punteggi AA, qualità di Humanity 2, capacità di astenersi, miglioramento SFT, DPO o RL. La perdita di addestramento in questa prova è un controllo del percorso numerico su obiettivi sintetici.

## Materiali e provenienza

| File | Uso |
| --- | --- |
| [index.html](index.html) | Relazione, grafico interattivo senza JavaScript, tabelle e limiti |
| [dati/misure.jsonl](dati/misure.jsonl) | Venti ricevute tecniche minimizzate, una per riga. Sono esclusi i campi di memoria libera della sessione. Restano le misure e gli identificativi crittografici delle fonti. |
| [dati/celle.csv](dati/celle.csv) | Dieci configurazioni aggregate. Separatore virgola, decimale punto |
| [dati/passi.csv](dati/passi.csv) | 160 tempi di aggiornamento. Solo le 100 righe con `in_rate=1` entrano nella resa a regime |
| [dati/incroci.csv](dati/incroci.csv) | Nove confronti numerici fra schede o modi di accumulo. Uno indica uguaglianza, zero differenza |
| [dati/risultati.json](dati/risultati.json) | Risultati strutturati, rapporti, sensibilità del punto di pareggio e impronte |
| [dati/codifiche.json](dati/codifiche.json) e [dati/conteggi.json](dati/conteggi.json) | Codifiche delle intestazioni sintetiche, suffissi e simboli aritmetici usati per rigenerare input ed etichette, con conteggi e impronte attesi |
| [verifica.py](verifica.py), [ricostruisci_input.py](ricostruisci_input.py), [tabelle.py](tabelle.py), [test_verifica.py](test_verifica.py) | Programmi originali in Python per la replica delle analisi |
| [SHA256SUMS.txt](SHA256SUMS.txt) | SHA-256 dei file distribuiti, escluso il manifesto |

L'impronta `original_sha256` si riferisce alla ricevuta di origine prima della minimizzazione. `local_source_sha256` identifica la versione del programma locale associata alla prova. Queste impronte mantengono la tracciabilità interna. Con il pacchetto si può verificare l'integrità dei dati distribuiti e riprodurre i calcoli. Per attestare identità della macchina remota, corrispondenza integrale con l'originale o addebito occorrerebbero riscontri separati.

Per la A100 40 GB, 9,59 CCU/ora proviene da un campo tariffa salvato durante l'assegnazione. Le tariffe della A100 80 GB e della L4, rispettivamente 13,10 e 2,73 CCU/ora, sono state riferite dal responsabile del laboratorio dopo lettura in diretta sia a pannello sia con il programma di quota. Non sono disponibili ricevute autonome per queste ultime. Nessuna delle tre è indicata come prezzo futuro, tariffa universale o conversione monetaria.

## Replica locale, senza GPU o dipendenze esterne

Usare Python 3.9 o successivo e la libreria standard. Dalla cartella estratta, il primo comando ricostruisce le 20 prove, il secondo modifica anche copie in memoria di singole registrazioni per controllare che le incoerenze siano intercettate. Le prove non installano componenti, non scrivono nei file di origine e non chiamano servizi.

```bash
python3 -I -S -B verifica.py
python3 -I -S -B test_verifica.py
```

Per un confronto esatto su sistemi POSIX, i seguenti comandi non modificano i file distribuiti. Se manca `shasum`, usare `sha256sum -c SHA256SUMS.txt`.

```bash
shasum -a 256 -c SHA256SUMS.txt
python3 -I -S -B -O verifica.py | cmp - dati/risultati.json
python3 -I -S -B ricostruisci_input.py | cmp - dati/conteggi.json
python3 -I -S -B tabelle.py celle | cmp - dati/celle.csv
python3 -I -S -B tabelle.py passi | cmp - dati/passi.csv
python3 -I -S -B tabelle.py incroci | cmp - dati/incroci.csv
```

Il formato JSON di sintesi è arrotondato a otto decimali dopo i calcoli. L'analisi di riferimento ha prodotto file identici con Python 3.13 senza ottimizzazioni e Python 3.9 con `-O`. Il codice usa controlli espliciti attivi anche in modalità ottimizzata. L'integrità dei dati è controllata rispetto a impronte fissate nel codice. Per studiare tariffe ipotetiche usare le formule sottostanti separatamente, senza modificare le ricevute.

## Se cambiano le tariffe

[scenari.py](scenari.py) permette di confrontare le sole schede già misurate per un profilo. Le proiezioni usano i tempi medi registrati e il costo delle fasi di avvio conosciute. È un calcolo locale senza acquisti o attività cloud. Ad esempio, per confrontare 16 passi Q8L alle tariffe della prova e con un'ipotetica nuova tariffa di 10,50 CCU/ora per la A100 40 GB, si possono usare i comandi seguenti.

```bash
python3 -I -S -B scenari.py Q8L 16
python3 -I -S -B scenari.py Q8L 16 --a40 10.50
```

Al primo valore, per 16 passi, la A100 40 GB ha un costo previsto di circa 0,18129 CCU contro 0,18178 della L4. La differenza è piccola rispetto all'incertezza. Con la tariffa ipotetica del secondo comando l'ordine economico si inverte. Altri parametri facoltativi sono `--l4` e `--a80`. Un profilo non osservato per una GPU viene escluso. Il comando non stima la qualità dell'addestramento.

## Controllo facoltativo con i tokenizer ufficiali

L'analisi predefinita rigenera le sequenze con le codifiche dei soli frammenti di testo necessari. Per un controllo ulteriore, chi possiede già il corrispondente file pubblico `tokenizer.json` può passarlo come ultimo argomento. I due comandi sono alternativi e presuppongono che il percorso di esempio sia sostituito con quello del rispettivo file già disponibile. Il programma rifiuta versioni diverse da quelle fissate. Nessun download automatico o peso richiesto.

```bash
python3 -I -S -B ricostruisci_input.py --tokenizer 8 tokenizer-8.json
python3 -I -S -B ricostruisci_input.py --tokenizer 30 tokenizer-30.json
```

I modelli di base sono [Qwen3-8B, revisione b968826d](https://huggingface.co/Qwen/Qwen3-8B/tree/b968826d9c46dd6066d109eabc6255188de91218) e [Qwen3-30B-A3B-Thinking-2507, revisione 144afc2f](https://huggingface.co/Qwen/Qwen3-30B-A3B-Thinking-2507/tree/144afc2f379b542fdd4e85a1fcd5e1f79112d95d). Questi collegamenti identificano le revisioni dei resoconti locali. I file ufficiali completi e i pesi non sono inclusi.

Per entrambi i tokenizer il controllo indipendente applica in Python il solo sottoinsieme ASCII delle regole BPE necessarie al generatore. Ricostruisce le intestazioni, riconosce le cifre isolate e tratta i delimitatori speciali separatamente. La verifica è valida per questo alfabeto e queste sequenze. Non è un'implementazione generale del tokenizer. Sono state confrontate anche le codifiche del testo completo con la concatenazione di domanda e risposta. I due file ufficiali locali hanno prodotto gli stessi tre digest delle ricevute.

## Criteri di conteggio e confronto

1. **Gruppi di dati.** Per ciascun formato si rigenerano sette gruppi. Le prime due iterazioni della sequenza effettiva formano il riscaldamento. Le ultime cinque costituiscono la misura. Il primo aggiornamento è anche eseguito una volta e scartato prima del ripristino degli adattatori e dell'ottimizzatore. Ogni esecuzione contiene quindi otto tempi di aggiornamento e cinque termini nella somma a regime.
2. **Token.** Ogni sequenza è riempita a destra. Il conteggio `processed` esclude il riempimento, `padded` è il numero totale di posizioni, `valid` indica le etichette di risposta. Sono esclusi domanda e riempimento dalla perdita. I token elaborati dal modello sono più numerosi di quelli supervisionati. Il totale dei 100 passi è 481.280 posizioni, 471.340 token escluso riempimento e 225.600 token supervisionati.
3. **Riutilizzo degli esempi.** Q8 e Q30 usano gli stessi gruppi brevi. Q8L e Q8M usano gli stessi gruppi lunghi dell'8B. Q30L usa gruppi più lunghi. Contando una sola volta ciascuno dei tre insiemi, i passi misurati contengono 10 + 40 + 10 = 60 sequenze e 28.960 posizioni supervisionate. Le repliche non aumentano la varietà del campione. Anche tra formati ci sono porzioni correlate perché il seme delle coppie numeriche è lo stesso.
4. **Resa a regime.** Per ciascuna combinazione, V indica la somma di `tokens_valid` nei dieci eventi di tipo `step`, T la somma dei corrispondenti `seconds` e r la tariffa in CCU/ora. La velocità è V/T. La resa è 3.600 × V / (T × r). Non viene fatta la media semplice dei rapporti delle singole prove.
5. **Sessione con avvio.** A T si aggiungono, per entrambe le sessioni, caricamento e i tre tempi precedenti alla misura. Il primo passo ripetuto rientra fra i due riscaldamenti. Non sommare una seconda volta i campi aggregati delle ricevute. Rimangono costi non osservati. La formula non costituisce un consuntivo di spesa.
6. **Intersezione proiettata.** Costo di N passi = F + N × S, dove F è `average_fixed_ccu` e S è `average_step_ccu`. L'intersezione fra due rette è (F₂ − F₁) / (S₁ − S₂), quando il denominatore è diverso da zero. La proiezione assume costanza del tempo medio e caricamento comparabile. La soglia di tariffa a regime della prima scheda è la tariffa della seconda per il rapporto delle due velocità. Le quattro combinazioni fra le due sessioni A100 40 GB e le due L4 sul carico Q8L danno pareggi fra 15,25 e 15,49 passi. Questi limiti descrivono le poche prove disponibili.
7. **Variabilità.** La distanza relativa tra le rese delle due esecuzioni è il valore assoluto della loro differenza diviso per la loro media. Il CV dei tempi è calcolato sui dieci passi con deviazione standard campionaria. Una coppia di esecuzioni e due sequenze di cinque tempi consecutivi non consentono di stimare affidabilmente la variabilità tra macchine fisiche o giorni diversi. Le frequenze di clock e le temperature non sono state registrate.
8. **Impronte.** `data_sha256` identifica l'intero flusso di sette gruppi di vettori di input ed etichette. Le altre impronte identificano nomi, forme, tipi e contenuto dei soli parametri addestrabili prima, dopo il primo e dopo l'ultimo aggiornamento. La replica controlla le uguaglianze registrate fra adattatori e ricalcola le impronte dei dati, senza ricostruire pesi non distribuiti. Si controllano anche loss e norme dei gradienti di tutte le iterazioni.

Non ci sono prove valide H100 e G4 in questo campione. Le assegnazioni richieste sono state sostituite su Colab secondo il resoconto operativo. La T4 non dispone del BF16 nativo richiesto. Nessun risultato è stato imputato alle tre schede.

© 2026 HumanityAI · Software originale [Apache 2.0](LICENSE) · Testi e misure originali [CC BY 4.0](CC-BY-4.0.txt). Citare HumanityAI e indicare eventuali modifiche. I prodotti e i modelli citati restano soggetti alle rispettive condizioni.

