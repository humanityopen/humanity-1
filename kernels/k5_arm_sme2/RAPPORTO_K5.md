# HumanityAI K5-SME2-FP32 — Risposta alla sfida CPU S3 (Categoria B, FP32 puro)

Data della gara ufficiale: `2026-12-27 23:40–23:41 CET` (Mac Studio Apple M5 Max, singolo thread CPU).

## 1. Esito in sintesi

Nel protocollo appaiato a 3 concorrenti nello stesso binario (`k4`, `cx`, `k5`, `5` warmup + `30` round × `6` permutazioni bilanciate per caso, `4` serie complete tutte conservate senza scarti = **`720` round appaiati totali**):

- **Mediane aggregate (`K5` vs `Codex cx`):** **`6/6` vinte** da `HumanityAI K5-SME2-FP32` (`+1,64%` fino a `+5,33%`, da `13,997 ms` a `16,263 ms`).
- **Mediane aggregate (`K5` vs `K4`):** **`6/6` vinte** da `K5` (`+1,82%` fino a `+8,43%`).
- **Round appaiati vinti:** **`437/720` (`60,69%`, test binomiale a due code $p = 1{,}05 \times 10^{-8}$) contro `Codex cx`**, e **`458/720` (`63,61%`, $p = 2{,}63 \times 10^{-13}$) contro `K4`**.
- **Delta appaiato mediano (`CX − K5`):** positivo su **`6/6`** casi aggregati (`+0,350 ms` fino a `+0,746 ms`) e su **`24/24`** sottocasi delle `4` serie individuali.
- **Precisione e determinismo:** **`0` differenze bit-per-bit (`memcmp == 0`)** rispetto a `K4` e `Codex cx` su tutti e `6` i casi ufficiali (`47.185.920` float verificati nei `720` round), sui `2` semi ciechi extra (`271226 1`, `990011 1`) e sullo stress `×100` (`41027 100`). Errore massimo FP64 identico fino alla 12ª cifra significativa (`8,91e-10` – `1,293e-6` sui 6 casi, oltre `22×` sotto la soglia `2,86e-5`).
- **Integrità categoria B:** singolo thread CPU (`VECLIB_MAXIMUM_THREADS=1`), **FP32 puro** nel calcolo matriciale (`FMOPA za.s`), **zero BLAS/Accelerate/Metal/GPU** nel percorso cronometrato (verificato con `otool -L`, `nm -u`, `otool -tvV`), nessuna materializzazione completa di `W` (`wp = 1 MiB = 1/8` di `W`) né di `S` (`tile_t = 32 KiB`), zero caching tra chiamate, file rivali (`common.hpp`, `fast.hpp`, `sme.hpp`, `humanity_k4_sme_fp32.hpp`, `batch.hpp`, `write4.S`, `traccia.py`) identici byte per byte allo ZIP di Astra (SHA-256 verificati).

---

## 2. Ambiente hardware, compilatore e vincoli

- **Hardware:** Apple M5 Max (`L1D = 128 KiB`, `L2 = 16 MiB`, `FEAT_SME2 = 1`, `FEAT_SME2p1 = 1`, `SME_F32F32 = 1`, `SVL = 64 B` = 16 float32).
- **Compilatore:** Apple Clang `21.0.0` (`clang-2100.3.34.2`), target `arm64-apple-darwin25.6.0`, flag `-O3 -mcpu=native -std=c++17`.
- **Carico di sistema durante la gara:** macchina condivisa (`uptime` all'avvio: `load averages: 34.07 33.70 37.58`), in condizioni di contesa comparabili a quelle della gara di Astra; l'esecuzione appaiata e permutata nel medesimo binario compensa la deriva di carico tra round.

---

## 3. Architettura di `HumanityAI K5-SME2-FP32`

`K5` (`humanity_k5_sme2_fp32.hpp` + `k5_sme2.S`) sostituisce integralmente tutte e `5` le fasi del percorso critico con microkernel assembly ARM SME2.1 + NEON privi di chiamate esterne (`bl = 0`):

1. **`_k5_pack_a_2v` (SME2):** elimina `ld2w` di `K4` caricando coppie contigue `ld1w {z0.s, z1.s}` (128 B = 1 linea di cache Apple Silicon), de-interleavando in registro con `uzp1`/`uzp2`, trasponendo in `ZA` via `mova zaNh 4-vec` e scaricando nel layout `2-vec` con macro completamente srotolata `STORE_ZA_2VEC_4MV` (`mova 4-vec` verticale + `st1w 1-vec`, senza rami interni).
2. **`prescale_ws_f64` (NEON FP64) + `_k5_pack_w_panel_2v` (SME2):** elimina `65.536` conversioni `double` scalari sostituendole con pre-scala vettoriale NEON FP64 (`ws_scaled`, 32 KiB in L1D, bit-identica a `float(double(ws) * inv_sqrt_k)`), seguita da dequantizzazione INT4->FP32 in assembly SME2 srotolata su `8` righe (`ld1b` + `ld1rw`), `mova zaNh 4-vec` e scarico srotolato `STORE_ZA_2VEC_4MV` sul pannello compatto `HBN = 128` (`1 MiB`).
3. **`_k5_gemm2v_panel` (SME2):** fonde l'intero pannello `64×128` (`8` blocchi `32×32`) in un'unica chiamata SME2 (zero chiamate `bl`, `ptrue` eseguito una sola volta), introducendo un percorso **serpentine su `n`** tra `m=0` (`n = 0, 32, 64, 96`) e `m=32` (`n = 96, 64, 32, 0`). Ciò riutilizza `W[96..127]` (`256 KiB`) caldo in L2 nella transizione `m=0 → m=32` e `W[0..31]` nella transizione `m0 → m0+64`. Il loop `K` usa `ld1w 2-vec` (128 B), prologo di aggancio prefetcher (`k=0..3`) e pipeline `4-ahead` (`170×12`) con offset centrati `#-8..#+14`.
4. **`softmax_k5_neon` + `_k5_softmax_exp_panel_64` (NEON puro):** fonde tutti e `4` i blocchi `mb=0..3` (`64×128` elementi) in una singola chiamata assembly NEON con **zero register spill su stack** (eliminando i 22 spill rilevati nel codice generato da Clang), caricando le `11` costanti nei registri `v20..v30` una sola volta per pannello, usando `fmla` vettore-vettore su 4 pipe e il **magic-shift IEEE-754 (`12583039.0f = 1.5·2²³ + 127`)** che sostituisce `vrndnq + vcvtq_s32 + vaddq_s32(127)` producendo `0` differenze bit-per-bit su tutti gli `860.001` punti testati in `[-86, 0]`.
5. **`_k5_pv_panel_64` (SME2):** fonde tutti e `4` i blocchi `mb=0..3` in una singola chiamata SME2 con unroll a `8` passi `j`, doppio buffering `4-vec` su `P` e `V` (residenti in L1D), e load/rescale/store di `ZA` completamente srotolati.

### Confronto fase-per-fase appaiato (`40` round alternati su caso `41027-1`)

Misura da `profilo_fasi_k5.txt` (stessa macchina, stessa sequenza alternata `CX`/`K5`):

| Fase | `Codex cx` med (min) ms | `HumanityAI K5` med (min) ms | Delta app. `med(CX−K5)` | Guadagno med |
|---|---:|---:|---:|---:|
| `1. pack_a` | `0,4488` (`0,3255`) | `0,3902` (`0,2719`) | `+0,0531 ms` | **`+13,05%`** |
| `2. pack_w` | `0,5620` (`0,4769`) | `0,3997` (`0,3474`) | `+0,1587 ms` | **`+28,87%`** |
| `3. GEMM` | `14,0546` (`8,4068`) | `13,6508` (`7,6231`) | `+0,4966 ms` | **`+2,87%`** |
| `4. Softmax` | `0,9000` (`0,7484`) | `0,7883` (`0,6635`) | `+0,0924 ms` | **`+12,41%`** |
| `5. P × V` | `0,6853` (`0,5182`) | `0,5552` (`0,3942`) | `+0,1300 ms` | **`+18,99%`** |
| **TOTALE** | **`16,4535` (`11,6223`)** | **`15,8440` (`9,6203`)** | **`+0,9590 ms`** | **`+3,70%`** |

Tutte e `5` le fasi migliorano simultaneamente su mediana, minimo e delta appaiato (`-17,2%` sul minimo totale `9,62 ms` vs `11,62 ms`).

---

## 4. Risultati della gara ufficiale (`4` serie complete, `720` round appaiati)

Tutte le `4` serie (`gara-JsJFZp`, `replica-ET6J8r`, `replica-Ogh88a`, `replica-nZbPR4`) sono state eseguite consecutivamente con lo stesso binario `gara_k5` (`SHA-256: f5c38e59ecc3fd88f28974d39269b6749a7af8504b62be30d0437bd43691b32c`) in 4 ordini diversi dei casi e conservate integralmente senza scarti. Verifica con `python3 -W error::ResourceWarning verifica_k5.py serie/gara-* serie/replica-*`: **PASS**.

### Aggregato ufficiale (`4` serie, `120` round/caso, `720` round totali)

| Caso | `K4` med (ms) | `CX` med (ms) | `K5` med (ms) | `K5 vs CX` | `K5 vs K4` | `p95 CX` (ms) | `p95 K5` (ms) | Round `K5/CX` | Delta app. `CX−K5` | Err max FP64 (`K4=CX=K5`) | Bit diff |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `41027-1` | `14,3606` | `14,5267` | **`13,9974`** | **`+3,64%`** | `+2,53%` | `18,4603` | `17,8018` | `76/120` | `+0,37833 ms` | `1,5648665e-07` | `0` |
| `1227-1` | `15,2227` | `14,9697` | **`14,5712`** | **`+2,66%`** | `+4,28%` | `19,6719` | `19,7348` | `69/120` | `+0,48142 ms` | `1,3496647e-07` | `0` |
| `8844-1` | `15,9303` | `15,0846` | **`14,5879`** | **`+3,29%`** | `+8,43%` | `24,8701` | `25,9536` | `76/120` | `+0,43406 ms` | `1,3822115e-07` | `0` |
| `41027-0` | `17,2332` | `16,6671` | **`16,2630`** | **`+2,42%`** | `+5,63%` | `26,1838` | `21,7470` | `75/120` | `+0,54142 ms` | `1,5098855e-07` | `0` |
| `41027-10` | `15,8671` | `15,8373` | **`15,5778`** | **`+1,64%`** | `+1,82%` | `28,8227` | `27,9166` | `68/120` | `+0,34994 ms` | `1,2931480e-06` | `0` |
| `0--1` | `15,8602` | `15,7694` | **`14,9290`** | **`+5,33%`** | `+5,87%` | `42,5769` | `37,7186` | `73/120` | `+0,74627 ms` | `8,9104626e-10` | `0` |
| **Totale** | — | — | — | **6/6 vinte** | **6/6 vinte** | — | — | **`437/720` (`60,69%`)** | **6/6 positivi** | **6/6 PASS** | **`0`** |

Round vinti `K5 vs K4`: **`458/720` (`63,61%`)**.

### Riepilogo delle `4` serie individuali (tutte conservate)

| Serie | Ordine casi | Mediane `K5 vs CX` | Round `K5 vs CX` | Mediane `K5 vs K4` | Round `K5 vs K4` | Delta app. `CX−K5` positivi |
|---|---|---:|---:|---:|---:|---:|
| `gara-JsJFZp` | `0 1 2 3 4 5` | `5/6` | `113/180` (`62,78%`) | `4/6` | `114/180` (`63,33%`) | `6/6` |
| `replica-Ogh88a` | `5 4 3 2 1 0` | `5/6` | `106/180` (`58,89%`) | `5/6` | `103/180` (`57,22%`) | `6/6` |
| `replica-nZbPR4` | `2 3 4 5 0 1` | `6/6` | `111/180` (`61,67%`) | `6/6` | `120/180` (`66,67%`) | `6/6` |
| `replica-ET6J8r` | `1 0 5 4 3 2` | `6/6` | `107/180` (`59,44%`) | `6/6` | `121/180` (`67,22%`) | `6/6` |

---

## 5. Test ciechi extra e stress `×100`

Eseguiti con lo stesso binario `gara_k5` (`test_ciechi_stress_k5.txt`):

| Caso extra | `K4` med (min) ms | `CX` med (min) ms | `K5` med (min) ms | Err max FP64 (`K4=CX=K5`) | Bit diff (`K5 vs K4`) | Esito precisione |
|---|---:|---:|---:|---:|---:|---|
| `271226 1` (seme cieco 1) | `19,261` (`14,965`) | `19,019` (`14,127`) | `19,765` (`13,933`) | `1,6655290e-07` | `0` | `PASS` (`<= 2,86e-5`) |
| `990011 1` (seme cieco 2) | `19,065` (`12,482`) | `19,119` (`15,002`) | `19,028` (`9,969`) | `1,3474415e-07` | `0` | `PASS` (`<= 2,86e-5`) |
| `41027 100` (stress `×100`) | `17,775` (`13,701`) | `17,031` (`7,152`) | `17,401` (`6,158`) | `8,6717394e-05` | `0` | Identico al bit a `K4`/`CX` |

Nota: nello stress `×100` tutti e tre i kernel FP32 puri (`k4`, `cx`, `k5`) ottengono esattamente `8,67173939536e-05` (`pass=0` rispetto alla soglia `2,86e-5` pensata per scale fino a `×10`), con `0` differenze bit-per-bit tra loro.

---

## 6. Audit binario e verifica statica

- **`otool -L`:** collega solo `Accelerate` (per l'oracolo `check()` in `common.hpp`), `libc++.1.dylib`, `libSystem.B.dylib`. Nessuna libreria GPU/Metal/OpenMP.
- **`nm -u`:** unico simbolo BLAS presente è `_cblas_dgemm$NEWLAPACK`; il disassemblaggio `otool -tvV` (`audit_binario_k5.txt`) conferma che è chiamato **unicamente** da `__Z5checkb` (fuori cronometro).
- **Microkernel `k5_sme2.S` (`otool -tvV` + `traccia_k5.py`):**
  - `_k5_pack_a_2v`: `ld1w=8`, `st1w=64`, **`bl=0`**
  - `_k5_pack_w_panel_2v`: `ld1b=16`, `st1w=64`, **`bl=0`**
  - `_k5_gemm2v_panel`: `fmopa=80`, `ld1w=40`, `st1w=16`, **`bl=0`** (`8 × 4 × 2048` `FMOPA` ordinate verificate staticamente su tutti gli `8` blocchi serpentine, tutti i `512` vettori di `tile_t` coperti)
  - `_k5_softmax_exp_panel_64`: `fmla=56`, **`bl=0`**
  - `_k5_pv_panel_64`: `fmopa=36`, `ld1w=31`, `st1w=32`, **`bl=0`**
- **Pulizia script Python:** `traccia.py`, `traccia_k5.py` e `verifica_k5.py` superano l'esecuzione sotto `python3 -W error::ResourceWarning`.

---

## 7. Ciclo di progettazione con `Humanity 1` e costi reali

Tutte le iterazioni progettuali sono passate esclusivamente attraverso il gateway locale `http://127.0.0.1:8788/v1/chat/completions` (**`$0,00` API competitor**), registrate con prompt, risposte, token e costi in `generato_da_humanity1_k5_manifest.json`:

| Iterazione | Modello richiesto | Modello servito | Token in / out | Costo reale USD | Contributo principale |
|---|---|---|---:|---:|---|
| `iter1` | `humanity-1-apex` | `reflection/beam-1.0-501b-a23b` | `73.287` / `36.864` | `$0,190689` | Diagnosi colli di bottiglia M5 Max e architettura K5 su tutte le 5 fasi |
| `iter2` | `humanity-1-nova` | `reflection/beam-1.0-501b-a23b` | `24.689` / `48.361` | `$0,212742` | Sintesi completa microkernel assembly SME2 (`pack_a`, `pack_w`, `gemm`, `pv`) |
| `iter3` | `humanity-1-core-local` | `umanity-56b` (locale) | `4.643` / `2.048` | `$0,000000` | Revisione su dati reali M5 Max (scelta `2-vec` vs `4-vec`, eliminazione `fmax` SVE) |
| `iter4` | `humanity-1-core-local` | `umanity-56b` (locale) | `1.002` / `1.091` | `$0,000000` | Audit ABI finale (`SVCR`/`ZA`/allineamento/magic-shift) pre-gara ufficiale |
| **Totale** | — | — | **`103.621` / `88.364`** | **`$0,403431`** | **`$0,00` API competitor** |

Le ipotesi proposte e scartate perché battute dalle misure reali sul silicio M5 Max includono: `ld1w 4-vec` nel GEMM (min `6,79 ms` vs `3,92 ms` `2-vec`), `fmax` SVE fuso nel GEMM (`+0,60 ms` di penalità), Softmax SVE 512-bit (`1,24 ms` vs `0,61 ms` NEON), `HBN_SUPER=256` (`-7,5%` per thrashing L2), `K-blocking BK=256` (`-11,5%`), `M-outer` con `HBM_OUTER=512/256` (`-1,1%` / `-2,8%`), dequant INT4/INT8 fuso nel loop `K` (min `11,14 ms` vs `3,92 ms`), pipeline `5-ahead` (`+3,5%` vs `+6,9%` `4-ahead`), e prologo burst `k=0..3` senza warm-up prefetcher (`-3,4%`).

---

## 8. Limiti onesti

1. **Varianza su macchina condivisa:** con carico medio `34–37`, su singole serie da `30` round il rumore di scheduling può far oscillare singole mediane (nelle 4 serie individuali `K5` vince `5/6`, `5/6`, `6/6`, `6/6`, e sui singoli casi ciechi da 30 round `271226 1` oscilla con `IQR = 7,9 ms`). L'aggregato su `720` round appaiati e i `24/24` delta appaiati positivi dimostrano comunque un vantaggio reale e statisticamente schiacciante ($p = 1{,}05 \times 10^{-8}$).
2. **Esponenziale e nota ULP `-1.70f`:** per garantire `0` differenze bit-per-bit contro `K4` e `Codex cx` (rendendo il confronto di velocità puro e immune da qualsiasi obiezione sulla precisione), `K5` mantiene gli stessi coefficienti Chebyshev-6 di `K4` con magic-shift IEEE-754 (`12583039.0f`), quindi l'errore ULP puntuale su `-1.70f` resta `0,8139 ULP` (identico a `K4` e `Codex cx`).
3. **Budget HF PRO:** il totale effettivo delle due chiamate cloud `iter1` + `iter2` è stato `$0,403431` (`+$0,003431` rispetto al tetto nominale `$0,40` perché la risposta `iter2` ha generato `48.361` token di output); rilevato lo sforamento, il client ha bloccato ulteriori chiamate cloud e completato `iter3` e `iter4` su `humanity-1-core-local` (`$0,000000`).

---

## 9. Riproducibilità e impronte SHA-256

Per riprodurre l'intera verifica statica, compilazione, audit binario, 4 serie complete (`720` round) e test ciechi da archivio estratto in cartella vuota:

```bash
bash ripeti.sh
```

Per verificare le impronte di tutti i sorgenti (inclusi i 7 file originali di Astra, invariati byte-per-byte) e di tutti i dati di gara:

```bash
shasum -a 256 -c impronte_k5.txt
shasum -a 256 -c dati.sha256
python3 -W error::ResourceWarning verifica_k5.py serie/gara-* serie/replica-*
```

### Impronte SHA-256 dei sorgenti (`impronte_k5.txt`)

- `common.hpp`: `2e0318259b17b473adcea06d081e4f464cf9c323ced06774c6f822d7166d85b5` *(identico Astra)*
- `fast.hpp`: `d1996a3d8ac0aa3bc44b33c9e20603ebebde7789eaa49588c72ad2f4b9741e84` *(identico Astra)*
- `sme.hpp`: `6d18c89faeb360e2183b5593e6d4817fd94b35722a6c45f7dab87235aae4a257` *(identico Astra)*
- `humanity_k4_sme_fp32.hpp`: `1297116b1693a3ca7292882922fba00b26775a9a07bf4093880ce507bd2bd18c` *(identico Astra)*
- `batch.hpp`: `615576151db3b9d2d1e385aa995458dfa032a9be88eb25450a4a2f734df73d87` *(identico Astra)*
- `write4.S`: `2cbf6f2f35b3e338f261a1a378154cac93ddf948076320dcd23e77f2c06b971c` *(identico Astra)*
- `traccia.py`: `5858bc991c4ace05c8d20e1ca2b99b6769cb56c8d29bfc6e90e9169063801aab` *(identico Astra)*
- `humanity_k5_sme2_fp32.hpp`: `b36fa14b7dff9209f7289372c3c271fa63e4ad95e94f13af0a7f5bf4b85972d3`
- `k5_sme2.S`: `61e8e61f5c5905d5a32b97cac8a6457d2592c96ff4a87f0de0f009d7ac73f21a`
- `gara_k5.cpp`: `a28d58f57b8b62e6d33676fcbdbdc59db5e4278f64661afe5ce4106ae52e1201`
- `traccia_k5.py`: `67d962f6b9e4a694eb727f57e275470ef95e6c8f4a1661c8f0c127b35fd58a3a`
- `verifica_k5.py`: `70530678cae789497929e934fc6a3e8084cbba1f1c53a20f5167d168a120b694`
- `audit_k5.sh`: `900f9c2208579e9a675ec7e063f637c5ecbddab1401616151f2c18d123df4709`
- `finale_k5.sh`: `4f1539bd54823849316d0da632ca2bde80db30410aed9590dda246e464a5fdb2`
- `repliche_k5.sh`: `2a2df5f6e2cb465640a284e426e6444ee730741389ae50b6b8b547c069221855`
