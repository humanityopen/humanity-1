# K · KRONOS-ASTRA e una prova di deriva

HumanityAI · 29 dicembre 2026 · Controllo negativo

**Il tempo di 6,11 milioni di anni ricavato dalla simulazione è vicino ai 6,09 ottenibili da una deriva perfettamente lineare. La stima da sola non identifica il caos.**

> **English**  
> The reported 6.11 million years is close to 6.09 from pure linear drift. The fitted timescale alone cannot establish chaos.

## Riscontri

### Un controllo senza dati astronomici

Il rapporto dinamico è distinto dal lavoro sui cataloghi della [scheda 03](03.md). L’analisi originaria adatta una retta al logaritmo della distanza nella finestra da 3 a 10 milioni di anni e inverte la pendenza. I tempi ottenuti per Mercurio e Terra sono circa 6,250 e 5,976 milioni di anni, con media 6,113.

Ripetiamo lo stesso procedimento su 351 punti equidistanti con passo di 0,02 milioni di anni. Prendiamo il tempo in milioni di anni, con distanze in unità arbitrarie.

| Controllo sintetico | Legge scelta | Inverso della pendenza, milioni di anni |
|---|---|---:|
| Deriva uniforme | d(t) = t | 6,091487 |
| Crescita esponenziale nota | d(t) = exp(t/5) | 5,000000 |

Per la deriva uniforme si ottiene persino R² = 0,977038. La curva del logaritmo di una retta appare quasi lineare su un intervallo limitato. Un adattamento eccellente in quella finestra non distingue i due meccanismi. Questo esempio riguarda il metodo di identificazione, senza trarre conclusioni generali sulla dinamica del Sistema solare.

### Cosa resta dalle prove astronomiche

I programmi del progetto sono stati ricompilati nella verifica tecnica. Due ripetizioni delle simulazioni galattiche e dei sorvoli concordano fra loro. Nel modello galattico completo dopo andata e ritorno su cinque miliardi di anni rimane un errore di chiusura di 14,17 kpc. Poter invertire il passo di integrazione non ricostruisce da solo la storia fisica reale.

- Le 1.539 voci di catalogo comprendono almeno 12 ripetizioni. Rimangono al massimo 1.527 oggetti distinti.
- Il recupero 18/20 riguarda tracce iniettate, costruite da 12 orbite di catalogo e otto simulate. Su 32 semi il recupero medio è 87,5% con il calendario originario e 75,16% variando due date.
- Mascherando pianeti interni conosciuti, si riconoscono l’intervallo giusto e il periodo entro ±10% in 25/146 casi. Fornendo in anticipo l’intervallo corretto si sale a 71/146. La seconda procedura gode di un’informazione che una ricerca cieca deve ancora trovare.

## Limiti e prossima prova

Per studiare la dinamica confrontare le curve con più leggi di crescita e finestre preregistrate. Per una scoperta astronomica occorrono una previsione datata anteriore alle osservazioni, dati indipendenti e confronti con cataloghi e ricerche esterne. I recuperi su casi iniettati o mascherati misurano il comportamento del metodo.

## Che cosa si può riprodurre qui

La funzione `controllo_negativo()` esegue entrambe le prove sintetiche senza dati esterni. Le integrazioni astronomiche e gli esperimenti di recupero sono riscontri separati del progetto. L’archivio non include dati o motori astronomici.

[Controlli generali](../repliche/verifica.py) · [Esito di riferimento](../esiti/verifica.txt)

## Fonti e versioni

[Articolo divulgativo sul sito](https://humanityopen.ai/ricerca/astrofisica-kronos-astra/)

- [Ricerca di oggetti transnettuniani con TESS](https://arxiv.org/abs/2611.18452)
- [NASA Exoplanet Archive · dizionario dei campi](https://exoplanetarchive.ipac.caltech.edu/docs/API_PS_columns.html)

---

[Indice](../README.md) · [English index](../README.en.md) · [Bibliografia](../FONTI.md) · [Dati e metodi](../METODO.md)
