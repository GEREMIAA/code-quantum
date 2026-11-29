#!/usr/bin/env python3
"""Correction d'erreurs quantique : le code de répétition. Protéger 1 bit avec 3, 5, 7, 9, 11 qubits.

Idée : au lieu de confier un bit à un seul qubit, on le recopie sur d qubits « de données »
(0 → 000…0, 1 → 111…1). Entre deux qubits de données voisins, un qubit « vigie » vérifie à chaque tour
s'ils sont encore d'accord, SANS lire leur valeur (deux portes CNOT, puis mesure de la vigie, en cours
de circuit, et remise à zéro). À la fin, on lit les données et on prend la MAJORITÉ.

La question, dont la réponse dépend de la puce : quand on ajoute des qubits (d plus grand), l'erreur
« logique » (la majorité se trompe) baisse-t-elle ? Si oui, la puce est « sous le seuil » pour ce code :
c'est la condition pour que la correction d'erreurs serve à quelque chose.

  qubits sur la puce : d données + (d − 1) vigies, en ligne : D0 V0 D1 V1 D2 …   (d = 11 → 21 qubits)
  3 tours de vigie ; bit logique 0 puis 1 ; 4 000 tirs par circuit.

HONNÊTETÉ : ce code ne corrige que les erreurs « de bascule » (0 ↔ 1). Un vrai ordinateur quantique
doit corriger aussi les erreurs de phase (code de surface, par exemple). La majorité finale n'utilise
pas les mesures des vigies : elles servent ici à faire travailler le code et à compter les alertes.
Le taux d'erreur « physique » de référence est mesuré dans les mêmes circuits : la proportion de qubits
de données lus faux, un par un.

  python correction_erreurs.py --simu
  python correction_erreurs.py --vraie --oui
"""
import json
import os
import sys

from qiskit import QuantumCircuit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ibm_compte import envoyer, horodatage, journal, simuler  # noqa: E402

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultats")
TIRS = int(sys.argv[sys.argv.index("--tirs") + 1]) if "--tirs" in sys.argv else 4000
DISTANCES = [3, 5, 7, 9, 11]
TOURS = 3


def circuit(d, bit):
    """qubit virtuel 2i = donnée i, 2j+1 = vigie j (une ligne : le traducteur la place sur la puce).
    Un seul registre : bits 0 … TOURS·(d−1)−1 = vigies, puis d bits de données."""
    nv = d - 1
    qc = QuantumCircuit(2 * d - 1, TOURS * nv + d, name=f"rep_d{d}_{bit}")
    if bit:
        for i in range(d):
            qc.x(2 * i)
    for t in range(TOURS):
        for j in range(nv):
            qc.cx(2 * j, 2 * j + 1)
            qc.cx(2 * j + 2, 2 * j + 1)
        for j in range(nv):
            qc.measure(2 * j + 1, t * nv + j)
            qc.reset(2 * j + 1)
    for i in range(d):
        qc.measure(2 * i, TOURS * nv + i)
    return qc


def tous():
    qcs, meta = [], []
    for d in DISTANCES:
        for bit in (0, 1):
            qcs.append(circuit(d, bit))
            meta.append((d, bit))
    return qcs, meta


def analyser(liste, meta, titre):
    out = []
    for (d, bit), c in zip(meta, liste):
        nv = d - 1
        tot = sum(c.values())
        faux_log = faux_phys = alertes = 0
        for k, v in c.items():
            b = k.replace(" ", "")[::-1]                # b[i] = bit classique i
            donnees = [int(x) for x in b[TOURS * nv: TOURS * nv + d]]
            vigies = b[:TOURS * nv]
            maj = int(sum(donnees) > d / 2)
            faux_log += v * (maj != bit)
            faux_phys += v * sum(x != bit for x in donnees)
            alertes += v * vigies.count("1")
        out.append({"d": d, "bit": bit, "tirs": tot, "erreur_logique": faux_log / tot,
                    "erreur_physique": faux_phys / (tot * d), "alertes_par_vigie": alertes / (tot * max(1, TOURS * nv)),
                    "comptes_distincts": len(c)})
    journal(f"{titre} :")
    for d in DISTANCES:
        l = [o for o in out if o["d"] == d]
        el = sum(o["erreur_logique"] for o in l) / 2
        ep = sum(o["erreur_physique"] for o in l) / 2
        al = sum(o["alertes_par_vigie"] for o in l) / 2
        journal(f"   d = {d:2d} ({2 * d - 1:2d} qubits) : erreur d'un qubit seul {100 * ep:5.2f} %  →  erreur logique "
                f"(majorité) {100 * el:6.3f} %   | alertes des vigies {100 * al:5.1f} %")
    return out


def main():
    if "--simu" not in sys.argv and "--vraie" not in sys.argv:
        print(__doc__)
        return
    os.makedirs(RES, exist_ok=True)
    qcs, meta = tous()
    if "--simu" in sys.argv:
        c, _ = simuler(qcs, TIRS, bruit=False)
        r1 = analyser(c, meta, "parfait")
        c, tq = simuler(qcs, TIRS, bruit=True, methode="matrix_product_state")
        r2 = analyser(c, meta, "bruit imité ibm_fez")
        journal("portes à 2 qubits : " + str([t.num_nonlocal_gates() for t in tq]))
        json.dump({"parfait": r1, "bruit": r2}, open(f"{RES}/correction_simu_{horodatage()}.json", "w"), indent=1)
        return
    if "--oui" not in sys.argv:
        raise SystemExit("Il faut --oui : accord explicite avant d'utiliser la vraie puce.")
    r = envoyer(qcs, TIRS, 2 * max(DISTANCES) - 1)
    out = analyser(r["comptes"], meta, f"VRAIE puce {r['machine']}")
    json.dump({k: v for k, v in r.items() if k not in ("comptes", "backend", "traduits")} | {"res": out},
              open(f"{RES}/correction_vraie_{horodatage()}.json", "w"), indent=1)


if __name__ == "__main__":
    main()
