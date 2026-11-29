#!/usr/bin/env python3
"""Téléportation quantique : faire passer l'état d'un qubit à un autre, avec une mesure EN COURS de circuit.

Trois qubits : q0 porte l'état à envoyer, q1 (Alice) et q2 (Bob) partagent une paire intriquée.
Alice mesure q0 et q1 ensemble (« mesure de Bell ») : deux bits classiques. Selon ces deux bits,
la puce applique PENDANT le circuit une correction X et/ou Z sur q2 (circuit « dynamique »).
q2 se retrouve alors dans l'état de départ de q0, qui, lui, a été détruit par la mesure.

Pour vérifier, on défait la préparation sur q2 et on mesure : une téléportation parfaite donne 0 à chaque tir.
On envoie 6 états (les 6 pôles de la sphère de Bloch). Deux contrôles :
  - SANS les corrections : Bob reçoit un état brouillé, fidélité moyenne 50 % ;
  - la limite classique : sans intrication, aucune méthode ne dépasse 2/3 = 66,7 % de fidélité moyenne.

  python teleportation.py --simu
  python teleportation.py --vraie --oui
"""
import json
import math
import os
import sys

from qiskit import ClassicalRegister, QuantumCircuit, QuantumRegister

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ibm_compte import envoyer, horodatage, journal, simuler  # noqa: E402

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultats")
TIRS = int(sys.argv[sys.argv.index("--tirs") + 1]) if "--tirs" in sys.argv else 4000
# (nom, θ, φ) : état cos(θ/2)|0> + e^{iφ} sin(θ/2)|1>
ETATS = [("|0>", 0, 0), ("|1>", math.pi, 0), ("|+>", math.pi / 2, 0), ("|->", math.pi / 2, math.pi),
         ("|+i>", math.pi / 2, math.pi / 2), ("|-i>", math.pi / 2, -math.pi / 2)]


def circuit(theta, phi, corriger=True):
    # UN seul registre de 3 bits (c0, c1 : Alice ; c2 : Bob) : l'ordre des bits lus est alors sans ambiguïté
    q = QuantumRegister(3, "q")
    c = ClassicalRegister(3, "c")
    qc = QuantumCircuit(q, c)
    alice, bob = [c[0], c[1]], [c[2]]
    qc.ry(theta, 0)
    qc.rz(phi, 0)                       # l'état à téléporter, sur q0
    qc.h(1)
    qc.cx(1, 2)                         # paire intriquée q1 (Alice) – q2 (Bob)
    qc.cx(0, 1)
    qc.h(0)                             # mesure de Bell d'Alice
    qc.measure(0, alice[0])
    qc.measure(1, alice[1])
    if corriger:
        with qc.if_test((alice[1], 1)):
            qc.x(2)
        with qc.if_test((alice[0], 1)):
            qc.z(2)
    qc.rz(-phi, 2)
    qc.ry(-theta, 2)                    # on défait la préparation : idéalement Bob lit 0
    qc.measure(2, bob[0])
    return qc


def tous():
    qcs, noms = [], []
    for corr in (True, False):
        for nom, t, p in ETATS:
            qcs.append(circuit(t, p, corr))
            noms.append((nom, corr))
    return qcs, noms


def fidelite(comptes):
    """comptes : clés de 3 bits « c2 c1 c0 » (c0 à droite) ; le bit de Bob, c2, est le premier caractère"""
    n = sum(comptes.values())
    bons = sum(v for k, v in comptes.items() if k.replace(" ", "")[0] == "0")
    return bons / n


def analyser(liste, noms, titre):
    out = []
    for (nom, corr), c in zip(noms, liste):
        f = fidelite(c)
        out.append({"etat": nom, "corrections": corr, "fidelite": f, "comptes": c})
    for corr in (True, False):
        fs = [o["fidelite"] for o in out if o["corrections"] == corr]
        m = sum(fs) / len(fs)
        journal(f"{titre} | {'AVEC' if corr else 'SANS'} corrections : fidélités "
                + ", ".join(f"{o['etat']} {100 * o['fidelite']:.1f}" for o in out if o["corrections"] == corr)
                + f" % → moyenne {100 * m:.1f} %  (parfait {'100' if corr else '50'} %, limite classique 66,7 %)")
    return out


def main():
    if "--simu" not in sys.argv and "--vraie" not in sys.argv:
        print(__doc__)
        return
    os.makedirs(RES, exist_ok=True)
    qcs, noms = tous()
    if "--simu" in sys.argv:
        c, _ = simuler(qcs, TIRS, bruit=False)
        r1 = analyser(c, noms, "parfait")
        c, tq = simuler(qcs, TIRS, bruit=True)
        r2 = analyser(c, noms, "bruit imité ibm_fez")
        json.dump({"parfait": r1, "bruit": r2}, open(f"{RES}/teleportation_simu_{horodatage()}.json", "w"), indent=1)
        return
    if "--oui" not in sys.argv:
        raise SystemExit("Il faut --oui : accord explicite avant d'utiliser la vraie puce.")
    r = envoyer(qcs, TIRS, 3)
    out = analyser(r["comptes"], noms, f"VRAIE puce {r['machine']}")
    json.dump({k: v for k, v in r.items() if k not in ("comptes", "backend", "traduits")} | {"res": out},
              open(f"{RES}/teleportation_vraie_{horodatage()}.json", "w"), indent=1)


if __name__ == "__main__":
    main()
