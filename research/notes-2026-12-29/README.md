# Verifiche di ricerca e repliche numeriche

**HumanityAI** · 29 dicembre 2026 · [English](README.en.md) · [Metodi e dati](METODO.md) · [Fonti](FONTI.md)

Quanto di un risultato sopravvive se si cambia il denominatore, si osserva una seconda serie di misure o si prova un caso in cui il fenomeno è assente? Questa edizione documenta quei controlli, compresi gli esiti negativi.

L’inventario comprende **20 posizioni**, con **18 note di riesame** e due sole voci di catalogo. Quattordici note rimandano a copie storiche redazionali del sito. Le altre quattro trattano un progetto interno, le revisioni precedenti del telefono, un rapporto fuori collana e il programma di ricerca. Il totale non equivale a venti articoli sottoposti a revisione scientifica.

## Tre risultati da verificare subito

- [Il punteggio storico](schede/08.md) si ricostruisce con frazioni esatte. Cambiare un denominatore ne sposta il valore. Nessuna delle due somme determina il posto di Humanity 2 su Artificial Analysis.
- [I tempi dei kernel](schede/04.md) permettono di rifare il confronto su 2.880 turni. La differenza fra i casi vinti per mediana e i turni vinti spiega come due graduatorie possano apparire discordanti.
- [Il controllo astronomico](schede/K.md) riproduce quasi lo stesso tempo caratteristico con una distanza che cresce in modo lineare. La stima numerica è ripetibile, l’interpretazione fisica rimane aperta.

## Esecuzione senza rete

Dalla cartella di questo archivio, con la sola libreria standard di Python, eseguire i due controlli principali.

```sh
python3 -B -I -S repliche/verifica.py
python3 -B -I -S repliche/tempi.py
```

Per la simulazione facoltativa della [scheda 14](schede/14.md) occorre NumPy. L’ambiente di riferimento usa Python 3.13.15 e NumPy 2.5.4.

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python3 -B repliche/rumore.py
```

Confrontare il testo prodotto con gli esiti dei [controlli generali](esiti/verifica.txt), dei [tempi](esiti/tempi.txt) e della [simulazione](esiti/rumore.txt). Il [metodo](METODO.md) distingue calcoli completi, ricostruzioni da aggregati e risultati dipendenti da dati esterni. Nessun programma avvia inferenze, scarica dati o riesegue prove sull’hardware.

## Indice delle verifiche

| ID | Tema | Riscontro principale |
|---|---|---|
| [00](schede/00.md) | Architettura di risposta e simulazione del punteggio | Il 76,78 della simulazione dipende dalle probabilità scelte a monte. Va tenuto distinto dal 76,91 ricostruito nell’analisi dei costi. |
| [01](schede/01.md) | Cinciallegra e classificazione dei contesti acustici | Il classificatore storico riconosce 63 registrazioni su 112. Per la categoria generica “call” ne riconosce 2 su 28. |
| [02](schede/02.md) | Tre specie e frequenza di picco | Le frequenze restano separate con lo stesso filtro applicato alle tre specie. Dieci registrazioni non producono una mediana con quel filtro. |
| [03](schede/03.md) | Fusioni, masse degli esopianeti e curve di rotazione | Nel campione di 64 fusioni nella fascia di massa indicata, 27 hanno l’estremo inferiore sopra 50 masse solari. Dei 6.414 pianeti, 3.037 hanno una massa derivata dal raggio. |
| [04](schede/04.md) | Tempi dei kernel su Apple M5 Max | K6 vince il 51,18% dei turni contro C8 nel primo gruppo e il 52,15% nel secondo. La graduatoria per mediana passa da quattro a tre casi favorevoli su sei. |
| [05](schede/05.md) | Risposte di riferimento e incongruenze numeriche | Un riferimento di fisica differisce del 7,66% dal dato atomico di confronto. Anche il valore attribuito alla fonte nella prima relazione richiede una correzione di 3,4573 eV. |
| [06](schede/06.md) | Fisica computazionale e sensibilità delle stime | Il controllo ideale di equilibrio stellare concorda con la soluzione analitica. Una stima basata su catalogo peggiora sensibilmente su un intervallo escluso dalla calibrazione. |
| [07](schede/07.md) | Rispondere, sbagliare e astenersi | Su 48 casi il sistema esaminato dà 19 risposte corrette, 4 errori e 25 astensioni. Gli stessi 48 identificativi erano già presenti in prove precedenti. |
| [08](schede/08.md) | Origine del 76,9062 e costi di inferenza | La somma del registro interno dà 76,9062187812. La sola rettifica del denominatore di Omniscience la porta a 76,6332302755. Nessuno dei due numeri attribuisce un posto nella classifica ufficiale. |
| [09](schede/09.md) | Sentinella e il conteggio degli avvisi | Nel campione storico di 1.166 testi, sei articoli generano tutti i 64 segnali di livello massimo. Tre ne generano 58. |
| [10](schede/10.md) | Le 270 proposte e le variazioni di classifica | Fra le 270 proposte, 101 cambiano posizione nella graduatoria interna e solo 24 cambiano punteggio. Il catalogo esterno osservato conta ancora 270 voci. |
| [11](schede/11.md) | Quando un controllo vuoto ottiene esito positivo | Dei 241 lavori presi in esame, 122 non hanno neppure un esito positivo documentato che riporti un controllo effettivo. |
| [12](schede/12.md) | FE3, prove ingegneristiche e telemetria | Quando le prove tentate diventano il denominatore per entrambi i gruppi, il valore p del confronto F6 passa da 0,000003319 a 0,05912. Il disegno iniziale lascia 45 prove ineseguite. |
| [13](schede/13.md) | Humanity Phone 8–10 e continuità fra revisioni | Nella versione 8 gli 89 solidi superano il controllo geometrico adottato. Il confronto aggiuntivo fra schema e circuito stampato principale genera 199 avvisi. |
| [13v11](schede/13v11.md) | Humanity Phone 11, geometria e corrispondenza delle reti | I tre assiemi superano la verifica sulle intersezioni nominali. Il confronto tra schema e circuito stampato rileva 330 avvisi, compresi 180 conflitti di rete. |
| [14](schede/14.md) | Allarmi sotto rumore correlato e rampe simulate | Con rumore fortemente correlato il correttivo spettrale riduce gli allarmi. In 4.000 rampe considerate positive non si osserva alcun attraversamento della soglia di collasso nei campioni registrati. |
| A | Solo inventario | Nessun contenuto distribuito. |
| B | Solo inventario | Nessun contenuto distribuito. |
| [K](schede/K.md) | KRONOS-ASTRA e una prova di deriva | Il tempo di 6,11 milioni di anni ricavato dalla simulazione è vicino ai 6,09 ottenibili da una deriva perfettamente lineare. La stima da sola non identifica il caos. |
| [P](schede/P.md) | Programma 15–20 e confini della collana | Le sei posizioni dal 15 al 20 appartengono al programma. Non sono state identificate sei pubblicazioni concluse. |

## Come citare e controllare l’edizione

HumanityAI, *Verifiche di ricerca e repliche numeriche*, 29 dicembre 2026. Per una singola conclusione citare anche la scheda. Una verifica interna, anche con una seconda implementazione, richiede ulteriore conferma esterna prima di generalizzarne l’esito.

- [Catalogo bilingue in CSV](dati/catalogo.csv) · [Versioni e impronte dei PDF storici](dati/edizioni.csv) · [Impronte del pacchetto](SHA256SUMS.txt)
- [Sito e archivio di ricerca](https://humanityopen.ai/ricerca/) · [Bibliografia ragionata](FONTI.md)

Testi e dati originali di HumanityAI con licenza [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Codice con licenza [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0). I collegamenti esterni rinviano a opere soggette ai propri termini.
