#!/usr/bin/env python3
"""Algorithme de Shor : factoriser 15 = 3 x 5 (avec a = 7).

  python shor_15.py --simu          -> gratuit : simulateur parfait + bruit imité ibm_fez
  python shor_15.py --vraie --oui   -> vraie puce IBM (plan gratuit vérifié avant)

HONNÊTETÉ : comme dans toutes les démonstrations publiées, la multiplication
« x 7 modulo 15 » est câblée à la main pour N = 15 (version du manuel Qiskit).
Un vrai Shor général pour 15 demanderait des milliers de portes : aucune puce
actuelle n'y arrive. Et factoriser 15 est si facile que du pur hasard réussit
souvent : on compare donc TOUJOURS au hasard.

Principe : 3 qubits « compteurs » + 4 qubits « travail ». La puce cherche la
période r de 7^x mod 15 (1, 7, 4, 13, 1, ... -> r = 4). Mesures idéales :
0, 2, 4, 6 (sur 8), chacune 25 %. Puis pgcd(7^(r/2) ± 1, 15) donne 3 et 5.
"""
import json
import math
import os
import sys
import time
from fractions import Fraction

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import QFTGate

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bell_chsh import journal, service_sur  # noqa: E402

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultats")
N, NC, TIRS = 15, 3, 4000
A = int(sys.argv[sys.argv.index("--a") + 1]) if "--a" in sys.argv else 7


def c_amod15(puissance):
    """Multiplication contrôlée par A^puissance modulo 15 (manuel Qiskit)."""
    U = QuantumCircuit(4)
    for _ in range(puissance):
        if A in (7, 8):
            U.swap(0, 1)
            U.swap(1, 2)
            U.swap(2, 3)
        if A in (4, 11):
            U.swap(1, 3)
            U.swap(0, 2)
        if A in (7, 11):
            for q in range(4):
                U.x(q)
    g = U.to_gate()
    g.name = f"x{A}^{puissance} mod 15"
    return g.control()


def circuit_shor():
    qc = QuantumCircuit(NC + 4, NC)
    qc.h(range(NC))
    qc.x(NC)  # registre travail = |1>
    for k in range(NC):
        p = 2 ** k
        if pow(A, p, N) == 1:  # 7^4 mod 15 = 1 : rien à faire
            continue
        qc.append(c_amod15(p), [k] + list(range(NC, NC + 4)))
    qc.append(QFTGate(NC).inverse(), range(NC))
    qc.measure(range(NC), range(NC))
    return qc


def facteurs_depuis(mesure):
    """Post-traitement classique : mesure -> période -> facteurs."""
    if mesure == 0:
        return None, None
    r = Fraction(mesure, 2 ** NC).limit_denominator(N).denominator
    if r % 2:
        return r, None
    x = pow(A, r // 2, N)
    f = {math.gcd(x - 1, N), math.gcd(x + 1, N)} - {1, N}
    return r, (sorted(f) if f else None)


def analyser(comptes, titre):
    n = sum(comptes.values())
    p = {int(k, 2): v / n for k, v in comptes.items()}
    bons = sum(p.get(m, 0) for m in (0, 2, 4, 6))
    ok = sum(v for m, v in p.items() if facteurs_depuis(m)[1])
    journal(f"{titre} : mesures attendues (0,2,4,6) {100*bons:.1f} % "
            f"(hasard 50 %, parfait 100 %) | tirs qui donnent 3 x 5 : {100*ok:.1f} % "
            f"(hasard 37,5 %)")
    for m in range(2 ** NC):
        r, f = facteurs_depuis(m)
        journal(f"   {m} ({m}/8) : {100*p.get(m, 0):5.1f} %  période {r}  facteurs {f}")
    # fidélité : distance à la distribution idéale (0 = parfait, 1 = rien à voir)
    ideal = {0: .25, 2: .25, 4: .25, 6: .25} if A == 7 else {0: .5, 4: .5}
    tv = 0.5 * sum(abs(p.get(m, 0) - ideal.get(m, 0)) for m in range(8))
    journal(f"   écart à l'idéal : {tv:.3f}  (hasard pur : 0.500)")
    return {"probas": {str(m): p.get(m, 0) for m in range(8)},
            "attendues": bons, "factorise": ok, "ecart_ideal": tv}


def main():
    os.makedirs(RES, exist_ok=True)
    qc = circuit_shor()
    date = time.strftime("%Y-%m-%d_%Hh%M")
    if "--simu" in sys.argv:
        from qiskit_aer import AerSimulator
        from qiskit_ibm_runtime.fake_provider import FakeFez
        parfait = AerSimulator()
        c = parfait.run(transpile(qc, parfait), shots=TIRS, seed_simulator=1).result().get_counts()
        r1 = analyser(c, "simulateur parfait")
        fez = FakeFez()
        tq = transpile(qc, fez, optimization_level=3, seed_transpiler=1)
        journal(f"après traduction pour ibm_fez : {tq.num_nonlocal_gates()} portes à 2 qubits, "
                f"profondeur {tq.depth()}")
        sim = AerSimulator.from_backend(fez)
        c = sim.run(tq, shots=TIRS, seed_simulator=1).result().get_counts()
        r2 = analyser(c, "bruit imité ibm_fez")
        json.dump({"parfait": r1, "bruit": r2, "portes_2q": tq.num_nonlocal_gates()},
                  open(f"{RES}/shor_a{A}_simu_{date}.json", "w"), indent=1)
        return
    if "--vraie" in sys.argv:
        if "--oui" not in sys.argv:
            raise SystemExit("Il faut --oui : accord explicite de l'utilisateur.")
        from qiskit_ibm_runtime import SamplerV2
        s = service_sur()
        be = s.least_busy(operational=True, simulator=False, min_num_qubits=NC + 4)
        journal(f"Machine : {be.name} (file : {be.status().pending_jobs} jobs)")
        tq = transpile(qc, be, optimization_level=3, seed_transpiler=1)
        journal(f"{tq.num_nonlocal_gates()} portes à 2 qubits, profondeur {tq.depth()}")
        sp = SamplerV2(mode=be)
        sp.options.max_execution_time = 60
        job = sp.run([tq], shots=TIRS)
        journal(f"Job envoyé : {job.job_id()} — attente...")
        c = job.result()[0].data.c.get_counts()
        out = analyser(c, f"VRAIE puce {be.name}")
        try:
            out["usage_s"] = job.usage()
        except Exception:
            pass
        journal(f"Temps quantique consommé : {out.get('usage_s')} s")
        out.update({"machine": be.name, "job": job.job_id()})
        json.dump(out, open(f"{RES}/shor_a{A}_vraie_{date}.json", "w"), indent=1)
        return
    print(__doc__)


if __name__ == "__main__":
    main()
