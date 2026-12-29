# HumanityAI · Public cash ledger

**24–29 December 2026 · Europe/Rome · USD · Snapshot 13.0**

[Machine-readable ledger](transparency_ledger.json) · [Local check](verifiche/verifica_1click_humanity.py) · [Sintesi italiana](#sintesi-italiana)

The 12 public receipt rows show **USD 436.60 in payments**, a **USD 0.50 refund** and **USD 436.10 in net cash outflow**. The report lists USD 0.00 in documented revenue. There are no revenue entries to verify independently in this export.

**Correction.** This snapshot supersedes the expense summary dated 28 December in commit `acb3e5663132ae5506a596980779f8e5b250915d`. That summary combined selected experiment estimates with a domain payment. Its total and its implied compute subtotal do not establish project-wide spending. The different accounting bases also prevent interpreting the change as a single day's spending. Use the [current ledger](transparency_ledger.json) for the period above.

## Cash by day

| Date in December | Receipt rows and adjustments | Net USD |
| --- | --- | ---: |
| 24 | Modal charge 0.50 and matching refund −0.50 | 0.00 |
| 25 | No receipt row in the export | — |
| 26 | Vast.ai credits 50.00, Hugging Face credits 150.00 and subscription 2.00 | 202.00 |
| 27 | Domain 159.96 and Hugging Face credits 60.11 | 220.07 |
| 28 | GitHub subscription 4.00 | 4.00 |
| 29 | Hugging Face credits 10.03 | 10.03 |
| **Period** | **Positive rows less refund** | **436.10** |

Credit purchases total **270.14**, subscriptions **6.00** and the domain payment **159.96**. The charge and refund cancel. The domain covers a reported 24 months, equivalent to USD 6.665 per month, rounded half up to 6.67. Cash includes its full price once. The two identical Vast.ai rows on 26 December each carry USD 25.00. The calculation preserves both rows. Their underlying receipts cannot be distinguished from the public fields alone.

## How account usage relates to payments

Funding an account and later using those credits describe different stages of the same money. Adding usage to purchases would double count. The account readings below are separate snapshots. Some providers report more than two decimal places.

| Account | Reported quantities in USD | What can be reconciled |
| --- | --- | --- |
| Hugging Face | 220.14 purchased, 7.73 remaining | 212.41 charged to credits plus 2.00 included equals 214.41 usage. This also equals 211.37 inference plus 3.04 ZeroGPU. |
| Vast.ai | 50.00 purchased, 6.1773 remaining | Estimated drawdown 43.8227 assuming zero opening balance and no other account movements. |
| RunPod | 40.0955 initially observed, 4.6165 remaining | The 35.4790 reduction draws on a previous balance. No new payment is attributed to it here. |
| Modal | 30.35 usage, 30.00 included | The difference of 0.35 was pending at the snapshot. Its treatment is separate from the refunded 0.50 charge. |

One conditional estimate of value used or committed is **USD 458.02**, including the entire domain term. It subtracts unused balances from cash outflow and includes the older credit drawdown and pending amount.

```text
436.10 − 7.73 − 6.1773 + 35.4790 + 0.35 = 458.0217 USD
```

This estimate depends on the account assumptions above. It is an alternative view of the same period. Keep it separate from the cash figure. The export does not allocate all usage to individual experiments. Electricity, equipment depreciation, exchange fees, taxes absent from receipts and earlier payments fall outside the documented cash scope.

## What the local check establishes

Run from the root of the repository with Python 3.10 or later. This command uses only the standard library and runs no other suite, gateway or service.

```bash
python3 -B -I -S -W error::ResourceWarning verifiche/verifica_1click_humanity.py --ledger-only
```

The check reads the current JSON and recalculates signed receipt sums, totals by day and category, the monthly domain equivalent and the account relationships in the table. A mismatch returns a nonzero exit code. The printed SHA-256 identifies the bytes read. The check compares the reported components of the conditional estimate separately. It does not certify the assumptions behind that estimate.

A passing result establishes **internal arithmetic consistency**. It cannot authenticate source receipts, establish completeness, confirm revenue, identify human visitors, determine API charges or markup, or establish fiscal hosting, organizational status or licensing. The export offers no evidence of an active fiscal host. The financing and fee assertions in the superseded summary should not be relied on. This document is a project disclosure, without independent financial assurance.

## Sintesi italiana

Dal 24 al 29 dicembre risultano **436,60 USD di pagamenti**, un rimborso di **0,50 USD** e **436,10 USD di uscite nette**. Il totale comprende 270,14 USD di crediti acquistati, 6,00 di abbonamenti e 159,96 per il dominio biennale. I ricavi documentati sono dichiarati pari a 0,00 USD. Il file pubblico non contiene movimenti di ricavo per una verifica indipendente.

Il valore usato o impegnato è stimato in **458,02 USD**. La stima deduce i crediti residui, considera la riduzione di un saldo RunPod precedente e include 0,35 USD ancora in sospeso. Sommare la stima ai pagamenti conterebbe due volte parte della stessa spesa. Le premesse e i saldi dei singoli conti sono indicati nella tabella.

Questo rendiconto sostituisce il riepilogo del 28 dicembre. Il vecchio totale e le affermazioni su costi delle API e gestione fiscale non sono dimostrati dal registro. Il comando `--ledger-only` controlla la coerenza aritmetica dei valori pubblici. Non attesta l'autenticità o la completezza delle ricevute, i ricavi, l'attribuzione dei consumi ai singoli esperimenti, le licenze o l'esistenza di un intermediario fiscale.
