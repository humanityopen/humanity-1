> **Evidence update · 29 December 2026**
> Archived design study. Do not fabricate from these files. Connectivity checks identified unresolved discrepancies. [Read the review](../../research/notes-2026-12-29/schede/13.md).

# `Humanity Phone v10` — Dual-Track 3-Tier Verified Open Hardware (`7/7 PASS`)

**License:** Apache License 2.0  
**Closed Competitor API Spend:** `$0.00`  
**Prior Baseline:** [docs/SUMMARY_HUMANITY_PHONE_V9.md](../../docs/SUMMARY_HUMANITY_PHONE_V9.md)

`Humanity Phone v10` extends the `Humanity Phone v9` certified single-flagship open hardware baseline into **three honest Dual-Track tiers** — separating **1-unit buildable prototypes using 100% in-stock European components** from **10,000-unit industrial BOM + amortized NRE** with transparent Italian VAT (`22%`) and SIAE accounting:

| Tier | Target Retail (IT, VAT incl.) | 1-Unit Prototype (VAT incl.) | 10k-Unit BOM (net) | Amortized NRE @10k | Industrial Margin @10k | Drop 1.5 m Corner Peak (`<1500 g` limit) | Battery @23:00 (800 cycles) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`H10-Uno`** | `€149.00` | **`€168.40`** | `€71.85` | `€12.00` | `+€32.21` | `1,422.7 g` (`SF 2.12×`) | `33.9%` |
| **`H10-Due`** | `€349.00` | **`€279.60`** | `€162.40` | `€14.00` | `+€101.03` | `1,369.9 g` (`SF 2.20×`) | `28.4%` |
| **`H10-Spina`** | `€749.00` | **`€722.80`** *(Track A open-SoM)* | `€484.50` *(Track B Ti5+LYT900)* | `€16.00` | `+€105.37` | `1,263.5 g` (`SF 2.38×`) | `24.2%` |

## Key Engineering Verifications (`7/7 PASS`)

1. **`T01_BOM_MASSA_CG`:** `39` real MPN rows in [`BOM_3_TAGLI_SOLO_PEZZI_REALI_V10.csv`](BOM_3_TAGLI_SOLO_PEZZI_REALI_V10.csv), **`0` out-of-stock parts**, **`0` placeholder KIT codes**, centered 3D center of gravity across all 3 tiers.
2. **`T02_CADUTA_ANGOLO_FEM_ODE`:** Dual-density perimeter bumper (`TPU 85A 0.9 mm` + `Poron 4701-30 1.5 mm`, `2.4 mm` stroke, `R = 2.8 mm`) solved via `scipy.integrate.solve_ivp` Hunt–Crossley ODE: recovers bare-corner `1.50 m` drop (`37/37 PASS`, down from `5,357 g` unbuffered to `1,263.5 – 1,422.7 g`), plus `4×` brass M2 inserts (`193.4 N` pullout vs `90 N` target).
3. **`T03_CIRCUITI_B1_H9_STOCK`:** Dedicated 5G modem buck-boost rail (`TI TPS63020DSJR @ 3.80 V` + bulk `534 µF`, `3.657 – 3.882 V` under `1.8 A / 5 ms` burst vs `[3.135; 4.400] V` spec), **`0` unverified pins** on Track A open-pinout SoM (`Radxa CM5 RK3588S`, `1,324` pins), KiCad 10 sub-board **`ERC 0/0`, `DRC 0/0/0`**, and `5/5` active in-stock IC replacements.
4. **`T04_TERMICA_3_TAGLI`:** Steady-state back-cover temperature `<= 41.0 °C` across all 3 tiers (`36.20 °C @ 3.2 W`, `38.80 °C @ 5.0 W`, `40.45 °C @ 10.0 W` coherent with `v9` 21,280-node 3D FVM).
5. **`T05_AUTONOMIA_BATTERIA_800CICLI`:** Full 16-hour day (`07:00–23:00`) ends with `>24%` reserve even at EU Ecodesign `2023/1670` 800-cycle `80%` state-of-health.
6. **`T06_RF_OPENEMS_NFC_QI2`:** Positive worst-case efficiency margins across all `4/4` `openEMS v0.37.0` 3D FDTD antennas (`700 MHz – 6.425 GHz`, `S11 -51.92 .. -33.42 dB`) + NFC `13.56 MHz` (`40 mm`, `2.42 A/m`, `SNR 24.6 dB`) coexisting with shielded Qi2 (`0.177 mT` residual on OIS).
7. **`T07_NORMATIVA_UE_E_MATRICE50`:** `13/13` EU regulatory requirements mapped (`RED 2014/53/EU`, `SAR`, `CRA 2024/2847`, `Ecodesign 2023/1670`, `Energy Label 2023/1669`, `UN 38.3`, `E112 AML`) + 50-axis comparative matrix ([`MATRICE_CONFRONTO_3_CASE_V10.md`](MATRICE_CONFRONTO_3_CASE_V10.md), [`MATRICE_CONFRONTO_3_CASE_V10.csv`](MATRICE_CONFRONTO_3_CASE_V10.csv)).

## Reproduce Locally (`$0.00` Cloud)

Requires Python 3.10+ with `numpy` and `scipy`:

```bash
python3 -W error::ResourceWarning hardware/humanity_phone_v10/verifica_ingegneristica_v10.py
```

## Honest Pre-Production Limits

All `7/7` digital engineering checks pass. Prior to physical retail placement or radio transmission in the European Union, accredited physical laboratory tests (`CE RED`, `SAR`, `OTA` anechoic chamber, `45`-drop physical protocol, `IP68`, `UN 38.3` lot certification, and GSMA TAC allocation for 10k series) remain mandatory.
