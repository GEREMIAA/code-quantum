#!/usr/bin/env python3
"""Test de Bell (inégalité CHSH) sur une paire de qubits intriqués.

Physique classique (variables cachées locales) : S <= 2
Mécanique quantique, au maximum (borne de Tsirelson) : S = 2*racine(2) = 2,83

  python bell_chsh.py --simu          -> gratuit : simulateur parfait + bruit imité ibm_fez
  python bell_chsh.py --vraie --oui   -> vraie puce IBM (plan gratuit vérifié avant)

Correction des erreurs de LECTURE (méthode standard, annoncée) : on mesure
aussi les 4 états connus |00>,|01>,|10>,|11> pour savoir comment la puce se
trompe en lisant, et on corrige. On donne TOUJOURS le S brut ET le S corrigé.
"""
import json
import os
import sys
import time

import numpy as np
from qiskit import QuantumCircuit, transpile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultats")
TIRS = 8000
# Alice mesure à 0 ou 90 degrés, Bob à 45 ou -45 degrés (réglage optimal)
ALICE = {"a": 0.0, "a'": np.pi / 2}
BOB = {"b": np.pi / 4, "b'": -np.pi / 4}


def journal(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def circuits():
    qcs, noms = [], []
    for na, ta in ALICE.items():
        for nb, tb in BOB.items():
            qc = QuantumCircuit(2, 2)
            qc.h(0)
            qc.cx(0, 1)          # paire intriquée (|00> + |11>)/racine(2)
            qc.ry(-ta, 0)        # orientation du détecteur d'Alice
            qc.ry(-tb, 1)        # orientation du détecteur de Bob
            qc.measure([0, 1], [0, 1])
            qcs.append(qc)
            noms.append((na, nb))
    for etat in ("00", "01", "10", "11"):  # calibration de la lecture
        qc = QuantumCircuit(2, 2)
        if etat[1] == "1":
            qc.x(0)
        if etat[0] == "1":
            qc.x(1)
        qc.measure([0, 1], [0, 1])
        qcs.append(qc)
        noms.append(("cal", etat))
    return qcs, noms


def meilleure_paire(target):
    """Paire de qubits voisins avec la plus petite erreur (porte à 2 qubits
    + lecture des deux qubits), d'après la calibration du jour."""
    porte = "cz" if "cz" in target.operation_names else "ecr"
    meilleur = None
    for qa, props in target[porte].items():
        if props is None or props.error is None:
            continue
        try:
            e = props.error + target["measure"][(qa[0],)].error \
                + target["measure"][(qa[1],)].error
        except (KeyError, TypeError):
            continue
        if meilleur is None or e < meilleur[0]:
            meilleur = (e, qa, props.error,
                        target["measure"][(qa[0],)].error,
                        target["measure"][(qa[1],)].error)
    return meilleur


def probas(c):
    n = sum(c.values())
    return np.array([c.get(k, 0) / n for k in ("00", "01", "10", "11")])


def correlation(p):
    # résultat +1 si les deux qubits sont pareils, -1 sinon
    return p[0] - p[1] - p[2] + p[3]


def S_de(liste_p):
    E = {k: correlation(p) for k, p in liste_p.items()}
    return (E[("a", "b")] + E[("a", "b'")] + E[("a'", "b")]
            - E[("a'", "b'")]), E


def analyser(comptes, noms, titre):
    mesures = {n: probas(c) for n, c in zip(noms, comptes) if n[0] != "cal"}
    cal = {n[1]: probas(c) for n, c in zip(noms, comptes) if n[0] == "cal"}
    M = np.column_stack([cal[e] for e in ("00", "01", "10", "11")])
    S_brut, E_brut = S_de(mesures)
    Minv = np.linalg.inv(M)
    corr = {}
    for n, p in mesures.items():
        q = np.clip(Minv @ p, 0, None)
        corr[n] = q / q.sum()
    S_corr, E_corr = S_de(corr)
    # incertitude statistique (écart-type) sur S brut
    sigma = np.sqrt(sum((1 - E_brut[k] ** 2) / TIRS for k in E_brut))
    journal(f"{titre} : S brut = {S_brut:.3f} ± {sigma:.3f} | "
            f"S corrigé lecture = {S_corr:.3f}   (classique <= 2, max 2,828)")
    return {"S_brut": S_brut, "S_corrige": S_corr, "sigma": sigma,
            "E_brut": {f"{a},{b}": v for (a, b), v in E_brut.items()},
            "erreurs_lecture_diag": np.diag(M).tolist()}


def service_sur():
    from qiskit_ibm_runtime import QiskitRuntimeService
    cle = open(os.path.expanduser("~/.config/ibm_quantum_cle")).read().strip()
    s = QiskitRuntimeService(channel="ibm_quantum_platform", token=cle)
    plans = {(i.get("plan"), i.get("pricing_type")) for i in s.instances()}
    if plans != {("open", "free")}:
        raise SystemExit(f"ARRÊT : compte non gratuit ou inattendu {plans}")
    u = s.usage()
    reste = u.get("usage_remaining_seconds", 0)
    journal(f"Compte : plan open / free ; temps gratuit restant {reste} s")
    if u.get("usage_limit_reached") or reste < 180:
        raise SystemExit("ARRÊT : pas assez de temps gratuit restant")
    return s


def executer(backend, qcs, noms, titre, sampler=None):
    m = meilleure_paire(backend.target)
    journal(f"{titre} : paire choisie {m[1]} (erreur porte {m[2]:.4f}, "
            f"lecture {m[3]:.4f} / {m[4]:.4f})")
    tq = transpile(qcs, backend, initial_layout=list(m[1]),
                   optimization_level=3, seed_transpiler=1)
    if sampler is None:
        res = backend.run(tq, shots=TIRS, seed_simulator=3).result()
        comptes = [res.get_counts(i) for i in range(len(tq))]
        job_id = None
    else:
        job = sampler.run(tq, shots=TIRS)
        job_id = job.job_id()
        journal(f"Job envoyé : {job_id} — attente...")
        r = job.result()
        comptes = [r[i].data.c.get_counts() for i in range(len(tq))]
        try:
            journal(f"Temps quantique consommé : {job.usage()} s")
        except Exception:
            pass
    out = analyser(comptes, noms, titre)
    out.update({"paire": list(m[1]), "job": job_id, "tirs": TIRS})
    return out


def main():
    os.makedirs(RES, exist_ok=True)
    qcs, noms = circuits()
    date = time.strftime("%Y-%m-%d_%Hh%M")
    if "--simu" in sys.argv:
        from qiskit_aer import AerSimulator
        from qiskit_ibm_runtime.fake_provider import FakeFez
        parfait = AerSimulator()
        res = parfait.run(transpile(qcs, parfait), shots=TIRS, seed_simulator=3).result()
        analyser([res.get_counts(i) for i in range(len(qcs))], noms,
                 "simulateur parfait")
        bruit = executer(AerSimulator.from_backend(FakeFez()), qcs, noms,
                         "bruit imité ibm_fez")
        json.dump(bruit, open(f"{RES}/bell_simu_{date}.json", "w"), indent=1)
        return
    if "--vraie" in sys.argv:
        if "--oui" not in sys.argv:
            raise SystemExit("Il faut --oui : accord explicite de l'utilisateur.")
        from qiskit_ibm_runtime import SamplerV2
        s = service_sur()
        be = s.least_busy(operational=True, simulator=False, min_num_qubits=2)
        journal(f"Machine : {be.name} (file : {be.status().pending_jobs} jobs)")
        sp = SamplerV2(mode=be)
        sp.options.max_execution_time = 120
        out = executer(be, qcs, noms, f"VRAIE puce {be.name}", sampler=sp)
        out["machine"] = be.name
        json.dump(out, open(f"{RES}/bell_vraie_{date}.json", "w"), indent=1)
        return
    print(__doc__)


if __name__ == "__main__":
    main()
