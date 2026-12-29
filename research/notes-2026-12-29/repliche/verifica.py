"""HumanityAI · controlli numerici ripetibili con la sola libreria standard.
I calcoli sugli aggregati non generano nuove risposte di modelli.
SPDX-License-Identifier: Apache-2.0
"""
from csv import DictReader
from fractions import Fraction as F
from math import comb, exp, fsum, isclose, log, sqrt
from pathlib import Path
from statistics import mean

DATI = Path(__file__).resolve().parents[1] / "dati"


def tabella(nome):
    with (DATI / nome).open(encoding="utf-8", newline="") as src:
        return list(DictReader(src))


def esigi(condizione, motivo):
    if not condizione:
        raise ValueError(motivo)


def vicino(a, b, tolleranza=1e-10):
    esigi(isclose(a, b, rel_tol=tolleranza, abs_tol=0), f"{a} ≠ {b}")


def segni(vittorie, sconfitte):
    n = vittorie + sconfitte
    coda = sum(comb(n, k) for k in range(min(vittorie, sconfitte) + 1))
    return min(F(1), F(2 * coda, 2 ** n))


def esatto_2x2(a, b, c, d):
    """Somma delle probabilità non maggiori di quella osservata, margini fissi."""
    r, n, s = a + b, a + b + c + d, a + c

    def massa(i):
        return comb(r, i) * comb(n - r, s - i)

    minimo, massimo = max(0, r + s - n), min(r, s)
    favorevoli = sum(massa(i) for i in range(minimo, massimo + 1) if massa(i) <= massa(a))
    return F(favorevoli, comb(n, s))


def tentativi():
    residuo = F(45, 100)
    persistenza = F(32, 100)
    successo = 1 - residuo * persistenza ** 3
    chiamate = 1 + residuo * sum(persistenza ** i for i in range(3))
    esigi(successo == F("0.9852544") and chiamate == F("1.64008"), "scenario 00")
    print(f"00  p={float(successo):.7f}   chiamate attese={float(chiamate):.5f}")


def acustica():
    righe = tabella("matrice.csv")
    esigi(len(righe) == 4, "matrice incompleta")
    matrice = [[int(r[c["classe"]]) for c in righe] for r in righe]
    reali = list(map(sum, matrice))
    stime = list(map(sum, zip(*matrice)))
    corretti = [r[i] for i, r in enumerate(matrice)]
    f1 = mean(F(2 * k, n + m) for k, n, m in zip(corretti, reali, stime))
    esigi(reali == [28] * 4 and sum(corretti) == 63, "conteggio 01")
    vicino(f1, 0.5206172287081858)
    print(f"01  63/112   F1 macro={float(f1):.6f}   call={corretti[-1]}/{reali[-1]}")
    esigi(sum((7571, 6665, 3557)) == 17793, "segmenti 02")
    ammessi = sum((109, 101, 88))
    esigi(ammessi == 298, "registrazioni 02")
    print(f"02  file con filtro comune={ammessi}/308")


def cataloghi():
    n = 3037 + 2468 + 894 + 15
    esigi(n == 6414, "provenienze 03")
    scala = 100 * (0.9748 / 1.1903 - 1)
    print(f"03  masse da raggio={3037/n:.4%}   variazione della scala={scala:.3f}%")
    print(f"04  turni vinti da K6 contro C8={(362+375)/1440:.4%}")
    difetto = 100 * (1 - F("11.44") / F("12.3889427"))
    delta = (F("12.3924") - F("12.3889427")) * 1000
    vicino(delta, 3.4573)
    print(f"05  scarto relativo={float(difetto):.4f}%   rettifica interna={float(delta):.4f} eV")


def pressione(passi, compattezza=0.25):
    """Stella ideale a densità costante. x = (r/R)^2, w = pressione / densità di energia."""
    def f(x, w):
        return -0.5 * compattezza * (1 + w) * (1 + 3*w) / (1 - 2*compattezza*x)

    h, w = -1 / passi, 0.0
    for i in range(passi):
        x = 1 + h*i
        k1 = f(x, w)
        k2 = f(x + h/2, w + k1*h/2)
        k3 = f(x + h/2, w + k2*h/2)
        k4 = f(x + h, w + k3*h)
        w += h * (k1 + 2*k2 + 2*k3 + k4) / 6
    return w


def stella():
    s = sqrt(1 - 2*0.25)
    valore = (1 - s) / (3*s - 1)
    stime = [pressione(n) for n in (16, 64, 256, 1024)]
    errori = [abs(x - valore) for x in stime]
    esigi(all(a > b for a, b in zip(errori, errori[1:])), "convergenza 06")
    vicino(stime[-1], valore)
    print(f"06  pressione centrale adimensionale={stime[-1]:.12f}   4 risoluzioni")


def composito():
    valori = tabella("composito.csv")
    esigi(len(valori) == len({r["gruppo"] for r in valori}) == 11, "gruppi 08")
    esigi(sum(int(r["elementi_contabilizzati"]) for r in valori) == 854, "volume 08")
    punti = F(0)
    for r in valori:
        k, n = int(r["numeratore"]), int(r["denominatore"])
        esigi(0 <= k <= n and n > 0, "frequenza 08")
        punti += F(k, n) * F(r["peso"])
    esigi(sum(F(r["peso"]) for r in valori) + 5 == 100, "pesi 08")
    corrette, errori, astensioni = 19, 4, 25
    n = corrette + errori + astensioni
    originario = punti + 5 * F(n - errori, n)
    alternativo = punti + 5 * F(astensioni, errori + astensioni)
    vicino(originario, 76.90621878121878)
    vicino(alternativo, 76.63323027547166)
    storico, corsa, preventivo = (
        sum(F(r[k]) for r in valori) for k in ("storico_usd", "corsa_usd", "proiezione_usd")
    )
    esigi((storico, corsa, preventivo) == (F("117.9734"), F("102.6530"), F("38.1797")), "costi 08")
    print(f"07  copertura={(n-astensioni)/n:.4%}   p appaiato={float(segni(4,1)):.4f}")
    print(f"08  interno={float(originario):.10f}   sensibilità={float(alternativo):.10f}")
    print(f"08  risparmio ipotetico contro corsa singola={float(1-preventivo/corsa):.4%}")


def correzioni():
    righe = sorted(tabella("segnali.csv"), key=lambda r: float(r["p_osservato"]))
    n = len(righe)
    esigi(n == len({r["ipotesi"] for r in righe}) == 8, "serie 09")
    q, basse = 1.0, []
    for i in range(n, 0, -1):
        r = righe[i-1]
        q = min(q, float(r["p_osservato"]) * n / i)
        vicino(q, float(r["q_archiviato"]))
        if q < 0.05:
            basse.append(r["ipotesi"])
    esigi(sorted(basse) == ["H1","H2","H3","H4","H5","H6","H8"], "correzione 09")
    print(f"09  q sotto 0.05={len(basse)}/8   concentrazione top 3={58/64:.3%}")
    esigi(sum([169,57,39,5]) == 270, "conteggio 10")
    print("10  270 voci. Nessuna valutazione di merito.")
    print(f"11  esiti con controllo documentato={357-227-1-4}   lavori coperti={241-122}")
    storico = esatto_2x2(12, 4, 0, 18)
    paritario = esatto_2x2(12, 51, 0, 18)
    vicino(storico, 3.3190236001543823e-6)
    vicino(paritario, 0.059124420776682174)
    print(f"12  p storico={float(storico):.10f}   denominatori omogenei={float(paritario):.8f}")
    print(f"12  5 contro 0 nelle discordanti, p={float(segni(5,0)):.5f}")


def geometria():
    esigi([comb(n, 2) for n in (89,178)] == [3916,15753], "coppie 13")
    esigi([comb(n, 2) for n in (48,56,65)] == [1128,1540,2080], "coppie 13v11")
    print(f"13  coppie fra 178 solidi={comb(178,2)}")
    print(f"13v11  avvisi={sum(60+n+7 for n in (41,43,45))}   conflitti di rete={3*60}")


def controllo_negativo():
    """Stima di log(d) = a + b t. Si restituiscono 1/b e R²."""
    t = [k / 50 for k in range(150,501)]
    def fit(d):
        y = [log(d(u)) for u in t]
        a, b = mean(t), mean(y)
        cov = fsum((x-a)*(v-b) for x,v in zip(t,y))
        vx = fsum((x-a)**2 for x in t)
        vy = fsum((v-b)**2 for v in y)
        return vx/cov, cov**2/(vx*vy)

    lineare, r2 = fit(lambda u:u)
    esponenziale, _ = fit(lambda u:exp(u/5))
    vicino(lineare, 6.091486820538439)
    vicino(esponenziale, 5)
    print(f"K   deriva lineare={lineare:.6f} Myr   R²={r2:.6f}   controllo esponenziale={esponenziale:.6f} Myr")


if __name__ == "__main__":
    for controllo in (tentativi, acustica, cataloghi, stella, composito, correzioni,
                      geometria, controllo_negativo):
        controllo()

