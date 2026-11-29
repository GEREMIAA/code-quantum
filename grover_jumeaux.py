#!/usr/bin/env python3
"""Grover, chasseur de jumeaux premiers (lien : dépôt Riemann_Other_Ways).

Parmi les nombres 0..31 (5 qubits), on cherche les p tels que p et p+2 sont
premiers : 3, 5, 11, 17, 29 (5 sur 32). Au hasard : 15,6 % de chance.
Grover amplifie leurs amplitudes par interférence : idéalement 88 % après
1 tour. Signature impossible à imiter par le bruit : la probabilité MONTE
(0 -> 1 tour) puis REDESCEND (2, puis 3 tours) (l'amplitude « dépasse »).

HONNÊTETÉ : l'« oracle » (qui reconnaît un jumeau) est construit à partir de
la liste calculée classiquement, comme dans toutes les démonstrations de
Grover : la puce ne découvre rien de nouveau, elle montre l'amplification.

  python grover_jumeaux.py --simu          -> gratuit
  python grover_jumeaux.py --vraie --oui   -> vraie puce IBM (plan gratuit vérifié)
"""
import json
import os
import sys
import time

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import Diagonal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bell_chsh import journal, service_sur  # noqa: E402

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultats")
NQ = 5
TIRS = 4000
TOURS = [0, 1, 2, 3]


def premier(n):
    return n > 1 and all(n % d for d in range(2, int(n ** 0.5) + 1))


CIBLES = [p for p in range(2 ** NQ) if premier(p) and premier(p + 2)]


def oracle():
    return Diagonal([-1 if k in CIBLES else 1 for k in range(2 ** NQ)])


def diffusion():
    qc = QuantumCircuit(NQ)
    qc.h(range(NQ))
    qc.x(range(NQ))
    qc.h(NQ - 1)
    qc.mcx(list(range(NQ - 1)), NQ - 1)
    qc.h(NQ - 1)
    qc.x(range(NQ))
    qc.h(range(NQ))
    return qc


def circuit(tours):
    qc = QuantumCircuit(NQ, NQ)
    qc.h(range(NQ))
    for _ in range(tours):
        qc.append(oracle(), range(NQ))
        qc.compose(diffusion(), range(NQ), inplace=True)
    qc.measure(range(NQ), range(NQ))
    return qc


def theorie(tours):
    th = np.arcsin(np.sqrt(len(CIBLES) / 2 ** NQ))
    return np.sin((2 * tours + 1) * th) ** 2


def analyser(liste_comptes, titre):
    out = []
    for t, c in zip(TOURS, liste_comptes):
        n = sum(c.values())
        p = sum(v for k, v in c.items() if int(k, 2) in CIBLES) / n
        top = sorted(c.items(), key=lambda kv: -kv[1])[:5]
        journal(f"{titre} | {t} tour(s) : jumeaux trouvés {100*p:5.1f} % "
                f"(théorie {100*theorie(t):5.1f} %, hasard 15,6 %) ; "
                f"plus fréquents : {[int(k, 2) for k, _ in top]}")
        out.append({"tours": t, "p_jumeaux": p, "theorie": theorie(t),
                    "comptes": {str(int(k, 2)): v for k, v in c.items()}})
    return out


def main():
    os.makedirs(RES, exist_ok=True)
    qcs = [circuit(t) for t in TOURS]
    journal(f"cibles (jumeaux p, p+2 < 34) : {CIBLES}")
    date = time.strftime("%Y-%m-%d_%Hh%M")
    if "--simu" in sys.argv:
        from qiskit_aer import AerSimulator
        from qiskit_ibm_runtime.fake_provider import FakeFez
        parfait = AerSimulator()
        r = parfait.run(transpile(qcs, parfait), shots=TIRS, seed_simulator=1).result()
        r1 = analyser([r.get_counts(i) for i in range(len(qcs))], "parfait")
        fez = FakeFez()
        tq = transpile(qcs, fez, optimization_level=3, seed_transpiler=1)
        journal("portes à 2 qubits par circuit : " + str([c.num_nonlocal_gates() for c in tq]))
        sim = AerSimulator.from_backend(fez)
        r = sim.run(tq, shots=TIRS, seed_simulator=1).result()
        r2 = analyser([r.get_counts(i) for i in range(len(qcs))], "bruit imité ibm_fez")
        json.dump({"parfait": r1, "bruit": r2}, open(f"{RES}/grover_simu_{date}.json", "w"), indent=1)
        return
    if "--vraie" in sys.argv:
        if "--oui" not in sys.argv:
            raise SystemExit("Il faut --oui : accord explicite de l'utilisateur.")
        from qiskit_ibm_runtime import SamplerV2
        s = service_sur()
        be = s.least_busy(operational=True, simulator=False, min_num_qubits=NQ)
        journal(f"Machine : {be.name} (file : {be.status().pending_jobs} jobs)")
        tq = transpile(qcs, be, optimization_level=3, seed_transpiler=1)
        journal("portes à 2 qubits par circuit : " + str([c.num_nonlocal_gates() for c in tq]))
        sp = SamplerV2(mode=be)
        sp.options.max_execution_time = 60
        job = sp.run(tq, shots=TIRS)
        journal(f"Job envoyé : {job.job_id()} — attente...")
        res = job.result()
        out = analyser([res[i].data.c.get_counts() for i in range(len(tq))],
                       f"VRAIE puce {be.name}")
        try:
            u = job.usage()
        except Exception:
            u = None
        journal(f"Temps quantique consommé : {u} s")
        json.dump({"machine": be.name, "job": job.job_id(), "usage_s": u, "res": out},
                  open(f"{RES}/grover_vraie_{date}.json", "w"), indent=1)
        return
    print(__doc__)


if __name__ == "__main__":
    main()
