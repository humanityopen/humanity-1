# HumanityAI · Misure appaiate sui modelli 8B e 30B

Edizione del 30 dicembre 2026. Autore collettivo HumanityAI. Revisione statistica su risultati congelati, senza nuova inferenza. Tutti i risultati riguardano compiti sintetici definiti localmente.

**Gli aggiornamenti hanno modificato i pesi. Il confronto principale è sfavorevole.** Nell'esperimento BF16 le tre fasi ottengono 59/192, il controllo di sola supervisione 64/192. Una regola che ignora l'identificativo richiesto ottiene 144/192. È un limite del disegno sperimentale. Questi dati non dimostrano che il modello impieghi quella regola.

## Ricalcolo locale

Python 3.11 o successivo, sola libreria standard. Dalla cartella estratta eseguire `python3 -IBS verifica.py`. L'opzione `--json` stampa il ricalcolo completo. Il verificatore ricontrolla l'impronta di `statistiche.json`, applica prove numeriche, verifica le somme, le tabelle appaiate e le regole di controllo, poi confronta l'uscita byte per byte con `ricalcolo.json`. Le impronte dei file sono in `SHA256SUMS`.

Il pacchetto contiene statistiche aggregate originali e i relativi verificatori. Consente la revisione dei calcoli sui conteggi. Per accertare esecuzione dell'inferenza, correttezza degli oracoli, provenienza delle singole risposte o autenticità delle ricevute servono i materiali di ricerca conservati separatamente. Le repliche con identico seme e dati verificano la stabilità del calcolo. Ogni caso contribuisce una volta.

## Tre fasi BF16 su DoRA 8B

La base del confronto comprende il primo adattatore DoRA. Su 36 strati, 252 proiezioni e 175.988.736 coefficienti dell'adattatore, i due percorsi condividono 12 aggiornamenti SFT. Un ramo prosegue con 6 DPO e 6 RLVR. L'altro prosegue con 6 e 6 SFT sugli stessi esempi, nello stesso ordine e con uguali tassi e dimensioni. I tempi possono differire. Il confronto riguarda la scelta fra quattro token. La ricompensa deriva da una regola verificabile. Nessun giudizio umano entra nella prova.

| Punto | Esatte su 192 | Primo token libero esatto | Conferma | Smentita | Assenza | Conflitto | Quartetti completi su 48 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DoRA 1 iniziale | 49 | 18 | 12 | 2 | 14 | 21 | 0 |
| SFT comune | 61 | 61 | 26 | 19 | 10 | 6 | 0 |
| DPO | 55 | 55 | 6 | 17 | 14 | 18 | 0 |
| RLVR | 59 | 59 | 11 | 19 | 9 | 20 | 0 |
| SFT intermedio | 60 | 60 | 22 | 21 | 11 | 6 | 0 |
| SFT finale | 64 | 64 | 18 | 27 | 6 | 13 | 0 |

Il contrasto preregistrato dell'intera sequenza con il controllo conta 45 successi comuni, 14 guadagni, 19 perdite e 114 errori comuni. Lo scarto è −2,60 punti. L'intervallo bootstrap al 95% registrato è da −7,29 a +2,08 punti a formulazioni fisse. I cinque requisiti della soglia risultano tutti mancati. Le prime due classi insieme perdono almeno 15 successi sui 19 persi. Le ultime due producono almeno 10 dei 14 guadagni. I soli totali di classe non permettono di sapere se una smentita errata sia diventata una conferma, un'assenza o un conflitto.

Il controllo di parità scoperto dopo il test usa soltanto quanti segni positivi e negativi compaiono fra le righe ammesse. Ciascuno dei due elementi estranei alla richiesta contribuisce due segni uguali. La loro influenza scompare modulo due. Se il conteggio positivo è dispari da solo, si predice conferma. Se lo è solo il negativo, si predice smentita. Se entrambi sono dispari, si predice conflitto. Con entrambi pari, si predice assenza. La regola riconosce 24, 24, 48, 48 casi nelle quattro classi e 12 quartetti completi. Il verificatore esaurisce le nove combinazioni dei due elementi estranei per ciascuna delle sei coppie osservabili nel gruppo richiesto. Questo controllo richiede di leggere l'indicatore di validità e la legenda delle classi. Non richiede l'identità dell'oggetto.

## Risposte generate BF16 native

Un unico lotto comune di dieci casi con dieci tipi, sette estrazioni sottostanti e limite 4.096 token per risposta. Si usano le uscite distinte di ciascun modello una volta, con riscontro su due passaggi. I tempi sono medie dei due lotti in secondi. Il totale token riguarda un passaggio. Una risposta trattenuta non si può classificare semanticamente dai dati disponibili.

| Modello | Giuste | Ammesse errate | Trattenute | Troncate | Token | Secondi |
|---|---:|---:|---:|---:|---:|---:|
| 8B base | 7 | 0 | 2 | 1 | 11.851 | 282,83 |
| 8B DoRA 1 | 4 | 0 | 4 | 2 | 11.469 | 279,14 |
| 8B DoRA 2 | 0 | 0 | 10 | 0 | 1.479 | 25,98 |
| 30B base | 6 | 0 | 4 | 0 | 12.126 | 453,52 |
| 30B MoE v1 | 6 | 3 | 1 | 0 | 1.882 | 88,06 |

Sul 30B, tre risposte trattenute diventano corrette, tre successi diventano errori accettati. Contando +1 per una risposta giusta, −1 per una errata ammessa e zero altrimenti, il totale passa da 6 a 3. Tale utilità è un'analisi di sensibilità. Il primo DoRA 8B perde quattro casi e ne recupera uno. Il secondo perde tutti e sette i successi della base. Le dieci risposte trattenute impediscono di dedurre la correttezza intrinseca dei contenuti. La perdita di risposte utilizzabili è misurata.

## Scelta vincolata e prove complementari

| Modello | Esatte / 120 | Ordine ruotato | Due esatte | Stessa lettera | Stesso contenuto | Primo token libero esatto nel primo ordine |
|---|---:|---:|---:|---:|---:|---:|
| 8B base | 38 | 34 | 8 | 103 | 11 | 2 |
| 8B DoRA 1 | 47 | 43 | 18 | 86 | 23 | 1 |
| 8B DoRA 2 | 43 | 37 | 9 | 97 | 10 | 0 |
| 8B M5 | 43 | 37 | 10 | 99 | 13 | 3 |
| 30B base | 34 | 27 | 0 | 119 | 1 | 0 |
| 30B MoE v1 | 44 | 33 | 11 | 93 | 12 | 2 |

Le prime due presentazioni sono due ordinamenti dei medesimi problemi con pesi di base quantizzati e ragionamento chiuso in anticipo. Una lettera costante vale 30/120 nel primo ordine. Il massimo tra quattro token e il massimo sull'intero vocabolario descrivono comportamenti distinti.

In un'altra prova di generazione 8B, limitata a 96 token, la base ha 41/120 e l'adattatore M5 23/120. I troncamenti sono rispettivamente 60 e 61. La parola di assenza richiesta compare senza cifre in 16 dei 18 casi pertinenti per entrambi, ma M5 non la restituisce mai esattamente da sola. Il punteggio formale rimane invariato. A 1.536 token M5 è stato provato su soli 20 casi. Il precedente pilota di sola testa su 96 esempi migliora da 31 a 45, mentre una regola di conteggio ottiene 72. Anche lì zero quartetti completi.

## Criteri e convenzioni

- `X_vs_Y` misura X meno Y. Le righe di una matrice di transizione sono Y, le colonne X. Tabelle binarie ordinate come errore, successo. Le matrici native seguono l'ordine corretta, errata ammessa, trattenuta, troncata. Quelle della generazione breve usano esatta, altra terminata, troncata. Le matrici di classe del pilota hanno la verità sulle righe e la previsione sulle colonne.
- Le matrici di astensione riportano sulle righe presenza e assenza attese. Le colonne sono risposta diversa dall'indicatore di assenza, indicatore di assenza, ed eventualmente esito non valutabile. Nella generazione breve il vettore `assenze` distingue esatta, sola parola con grafia diversa, parola con testo senza cifre, numero, altro, taglio. In `per_tipo` le colonne contano prove, esatte, esatte con tolleranza e tagli. I tipi sono archivio, aritmetica, astensione, conteggio, deduzione, formato, JSON, procedura, recupero, scienza. La tolleranza post hoc ammette un solo numero sulla riga finale per compiti numerici, alcuni delimitatori semplici e JSON racchiuso in blocco.
- I confronti usano McNemar bilaterale esatto sulle righe discordanti. Per stimare la sensibilità alle dipendenze si invertono tutti i segni possibili dei saldi di gruppi interi. Ciascun elemento di `blocchi` è la coppia dimensione, saldo. Le varianti si raggruppano per estrazione originaria o per schema, e le frasi per formulazione o indice condiviso fra le lingue. Sono ipotesi distinte di scambiabilità, senza garanzia d'indipendenza esterna. Gli intervalli ottenuti togliendo un blocco alla volta descrivono sensibilità e non hanno copertura nominale.
- Le correzioni di Holm si applicano in due famiglie esplorative separate, cinque contrasti nel primo ordine e quattro nativi. Per i risultati BF16 si ricalcola il test sui testi. Il bootstrap e il test sui quartetti sono trascritti dalla ricevuta, che conserva conteggi e impronte senza risposte individuali. L'intervallo è espresso nel JSON in unità di risposte su 192. Il controllo dei limiti compatibili usa solo i totali, l'assenza di quartetti perfetti e la probabilità esatta registrata. Non ricostruisce risultati individuali.
- La presenza di determinismo numerico a parità di dati, codice, semi e ambiente non misura stabilità su altri campioni o altri semi. Le prove sono insufficienti per stimare un punteggio su classifiche esterne.

## Licenze

Software originale © 2026 HumanityAI secondo [Apache 2.0](LICENSES/Apache-2.0.txt). Testo e raccolta di statistiche originali © 2026 HumanityAI secondo [CC BY 4.0](LICENSES/CC-BY-4.0.txt). Attribuzione suggerita “HumanityAI, Misure appaiate sui modelli 8B e 30B, 30 dicembre 2026”, indicando le modifiche apportate. Nessun peso, insieme di quesiti, sorgente di terzi o output testuale dei modelli è incluso. Le rispettive licenze rimangono in capo ai titolari.
