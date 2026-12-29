"""HumanityAI · 04. Ricalcolo appaiato sulle sole durate di prove già effettuate.
SPDX-License-Identifier: Apache-2.0
"""
from collections import Counter, defaultdict
from csv import DictReader
from itertools import permutations, product
from pathlib import Path
from statistics import median


def leggi():
    gruppi = defaultdict(list)
    file = Path(__file__).resolve().parents[1] / "dati" / "tempi.csv"
    attesi = set(product("ab", (1, 2), range(1, 5), range(1, 7), range(30)))
    ordini = defaultdict(Counter)
    with file.open(encoding="utf-8", newline="") as src:
        for x in DictReader(src):
            gruppo = x["gruppo"]
            prova, serie, caso, turno = (int(x[k]) for k in ("prova","serie","caso","turno"))
            chiave = (gruppo, prova, serie, caso, turno)
            if chiave not in attesi:
                raise ValueError("Turno duplicato o imprevisto")
            attesi.remove(chiave)
            ordini[chiave[:-1]][x["ordine"]] += 1
            riga = [int(x[k]) for k in ("k5_ns","c8_ns","k6_ns")]
            if min(riga) <= 0:
                raise ValueError("Durata non positiva")
            for p in (prova, 0):
                gruppi[gruppo, p].append((caso,*riga))
    bilanciato = Counter({"".join(p): 5 for p in permutations("568")})
    if attesi or any(t != bilanciato for t in ordini.values()):
        raise ValueError("Turni mancanti o ordine sbilanciato")
    return gruppi


def statistiche(righe, riferimento):
    differenze = [r[riferimento] - r[3] for r in righe]
    vinte = sum(d > 0 for d in differenze)
    mediane = 0
    for caso in range(1, 7):
        durate = [r for r in righe if r[0] == caso]
        mediane += median(r[riferimento] for r in durate) > median(r[3] for r in durate)
    return vinte, mediane, median(differenze) / 1000


def main():
    attesi = {("a",1):(362,3),("a",2):(375,2),("a",0):(737,4),
              ("b",1):(390,4),("b",2):(361,3),("b",0):(751,3)}
    gruppi = leggi()
    print("gruppo prova riferimento turni_K6 mediane_K6 mediana_delta_us")
    for chiave, conteggi in attesi.items():
        righe = gruppi[chiave]
        for nome, col in (("C8",2),("K5",1)):
            vinte, casi, delta = statistiche(righe, col)
            if nome == "C8" and (vinte, casi) != conteggi:
                raise ValueError(f"Conteggi inattesi per {chiave}")
            if nome == "K5" and chiave[1] == 0:
                if (vinte, casi) != ({"a":792,"b":867}[chiave[0]], 6):
                    raise ValueError("Confronto K5 inatteso")
            print(chiave[0], chiave[1] or "1+2", nome, f"{vinte}/{len(righe)}",
                  f"{casi}/6", f"{delta:.4f}")


if __name__ == "__main__":
    main()
