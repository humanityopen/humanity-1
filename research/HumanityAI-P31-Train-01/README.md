# P31 · Come addestrare da zero un piccolo modello bilingue

[English and full technical instructions](README.en.md) · 30 dicembre 2026 · Autore collettivo HumanityAI · [Scheda di ricerca](https://humanityopen.ai/ricerca/p31/)

**Il modello funziona soprattutto sullo schema che ha visto.** Il ramo finale trascrive esattamente 992 schede sintetiche su 1.024 e 7 estratti pubblici su 32. Una regola elementare che legge i primi numeri ne risolve 25. In una seconda prova abbiamo modificato il testo e usato totali di due e quattro cifre. Le quattro varianti valutate mancano tutti i 960 totali visibili secondo il criterio rigoroso. È un limite pratico importante per chi intende controllare un documento.

## Cosa si può rifare

1. **Controllare l'archivio** con `python3 -IBS verify.py`. Poi eseguire `python3 -IBS verify.py --rebuild-data` nella stessa directory. Con Python 3.13 su CPU little-endian il programma rigenera in memoria vocabolario e dati sintetici e verifica le impronte. Non occorre caricare una rete. I file aggiuntivi nella directory fanno fallire il controllo.
2. **Ricreare i pesi** in un ambiente Linux isolato come quello indicato nella [procedura completa](README.en.md). Questa opzione consuma calcolo. L'archivio contiene il [sorgente originale](programma.py) e [l'avvio esplicito](replay.py). La verifica rifiuta configurazioni diverse da quelle fissate. I pesi e le risorse cloud non sono inclusi. Nei due avvii di riferimento sono occorsi circa 26 minuti ciascuno su una L4 già disponibile. Il programma originale è stato eseguito due volte. Il nuovo involucro pubblico semplifica il trasferimento del medesimo sorgente.
3. **Esaminare dodici esempi** nei file [in ingresso](ingressi.jsonl), [controllo](esempio_control.jsonl) e [rinforzo](esempio_rlvr.jsonl). Sono dimostrazioni dell'interfaccia. Dopo aver rigenerato i pesi si può usare [inferenza.py](inferenza.py) per confrontare byte per byte i risultati e leggere altre schede sintetiche. Scopo della rete è copiare i campi. Un calcolo distinto controlla la percentuale trascritta, senza garantire che i valori siano stati copiati fedelmente.
4. **Ricalcolare i risultati** tramite il [kit degli esiti appaiati](../HumanityAI-P31-01/README.md). Le domande di esame e le chiavi di risposta restano separate. I punteggi non sostituiscono una nuova valutazione cieca.

## Dove si vede il limite

La rete ha 31.730.176 parametri e un vocabolario di 512 simboli costruito su 4.096 testi. La prima fase legge due volte 33.554.432 posizioni provenienti da schemi artificiali. Seguono 384 aggiornamenti supervisionati. Con la stessa supervisione, il preaddestramento porta le trascrizioni esatte da 2 a 978 su 1.024. Il percorso più lungo richiede molto più calcolo.

Dopo il primo addestramento supervisionato il programma crea due rami. Il primo esegue 64 aggiornamenti sulle preferenze e 6 tramite una ricompensa verificabile. Il secondo continua con esempi corretti, nello stesso ordine e con lo stesso numero di aggiornamenti. Il primo risolve 240 gruppi interi su 256, il secondo 243. Una regola che conosce le etichette dei campi li risolve tutti.

Contare quanti numeri della risposta compaiono nel brano permette di scegliere l'opzione preferita in 2.047 coppie su 2.048. Nella fase di rinforzo soltanto 7 richieste su 512 producono esiti sia corretti sia errati tra i quattro campioni. Di conseguenza 26 lotti su 32 non generano un aggiornamento. Le risposte sul test sintetico restano identiche prima e dopo questa fase. P31 non ha ricevuto preferenze umane dirette.

Ripetere lo stesso seme e confrontare tutte le impronte verifica la stabilità del calcolo nell'ambiente indicato. Per misurare la variabilità servono inizializzazioni diverse e testi ulteriori. P31 non può certificare documenti, né fornisce un punteggio ufficiale su Artificial Analysis.

Codice [Apache 2.0](LICENSES/Apache-2.0.txt). Testi, esempi e dati di riferimento originali [CC BY 4.0](LICENSES/CC-BY-4.0.txt). Le dipendenze esterne conservano le proprie licenze.

