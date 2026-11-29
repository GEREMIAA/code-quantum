#!/usr/bin/env python3
"""Test de Mermin : le test de Bell à 3, 4 et 5 qubits, où l'écart avec la physique classique GRANDIT.

On prépare l'état GHZ (|00…0> + |11…1>)/√2, puis on mesure chaque qubit selon X ou Y.
Le « polynôme de Mermin » M_n est la somme, avec signes, de tous les produits contenant un nombre
PAIR de Y (signe + si ce nombre vaut 0, 4, … ; signe − s'il vaut 2, 6, …).
Exemple pour 3 qubits : M_3 = XXX − XYY − YXY − YYX.

  nombre de qubits n          3     4     5
  physique classique (max)    2     4     4
  mécanique quantique         4     8    16
  rapport quantique/classique 2     2     4

« Physique classique » = toute théorie où chaque qubit porte d'avance ses réponses (variables cachées locales).

  python mermin.py --simu
  python mermin.py --vraie --oui
"""
import itertools
import json
import math
import os
import sys

from qiskit import QuantumCircuit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ibm_compte import envoyer, horodatage, journal, simuler  # noqa: E402

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultats")
TIRS = int(sys.argv[sys.argv.index("--tirs") + 1]) if "--tirs" in sys.argv else 4000
TAILLES = [3, 4, 5]
CLASSIQUE = {3: 2, 4: 4, 5: 4}


def termes(n):
    """(réglage 'XYXXY…', signe) pour chaque terme de M_n"""
    out = []
    for r in itertools.product("XY", repeat=n):
        ny = r.count("Y")
        if ny % 2 == 0:
            out.append(("".join(r), 1 if ny % 4 == 0 else -1))
    return out


def circuit(reglage):
    n = len(reglage)
    qc = QuantumCircuit(n, n, name=reglage)
    qc.h(0)
    for q in range(n - 1):
        qc.cx(q, q + 1)
    for q, b in enumerate(reglage):
        if b == "Y":
            qc.sdg(q)
        qc.h(q)
    qc.measure(range(n), range(n))
    return qc


def correlation(comptes):
    """moyenne du produit des résultats ±1 de tous les qubits = (−1)^(nombre de 1)"""
    n = sum(comptes.values())
    return sum(v * (-1) ** k.replace(" ", "").count("1") for k, v in comptes.items()) / n


def tous():
    qcs, meta = [], []
    for n in TAILLES:
        for reg, s in termes(n):
            qcs.append(circuit(reg))
            meta.append((n, reg, s))
    return qcs, meta


def analyser(liste, meta, titre):
    out = {}
    for n in TAILLES:
        lignes = [(reg, s, correlation(c), sum(c.values())) for (m, reg, s), c in zip(meta, liste) if m == n]
        M = sum(s * e for _, s, e, _ in lignes)
        sigma = math.sqrt(sum((1 - e * e) / t for _, _, e, t in lignes))
        q = 2 ** (n - 1)
        journal(f"{titre} | n = {n} : M = {M:.3f} ± {sigma:.3f}  (classique ≤ {CLASSIQUE[n]}, quantique {q}) "
                + (f"→ {(M - CLASSIQUE[n]) / sigma:+.0f} écarts-types au-dessus de la limite classique" if sigma else ""))
        out[str(n)] = {"M": M, "sigma": sigma, "classique": CLASSIQUE[n], "quantique": q,
                       "termes": [{"reglage": r, "signe": s, "correlation": e} for r, s, e, _ in lignes]}
    return out


def main():
    if "--simu" not in sys.argv and "--vraie" not in sys.argv:
        print(__doc__)
        return
    os.makedirs(RES, exist_ok=True)
    qcs, meta = tous()
    journal(f"{len(qcs)} réglages de mesure (4 + 8 + 16)")
    if "--simu" in sys.argv:
        c, _ = simuler(qcs, TIRS, bruit=False)
        r1 = analyser(c, meta, "parfait")
        c, _ = simuler(qcs, TIRS, bruit=True)
        r2 = analyser(c, meta, "bruit imité ibm_fez")
        json.dump({"parfait": r1, "bruit": r2}, open(f"{RES}/mermin_simu_{horodatage()}.json", "w"), indent=1)
        return
    if "--oui" not in sys.argv:
        raise SystemExit("Il faut --oui : accord explicite avant d'utiliser la vraie puce.")
    r = envoyer(qcs, TIRS, 5)
    out = analyser(r["comptes"], meta, f"VRAIE puce {r['machine']}")
    json.dump({k: v for k, v in r.items() if k not in ("comptes", "backend", "traduits")} | {"res": out},
              open(f"{RES}/mermin_vraie_{horodatage()}.json", "w"), indent=1)


if __name__ == "__main__":
    main()
