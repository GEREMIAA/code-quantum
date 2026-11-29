#!/usr/bin/env python3
"""La transformée de Fourier quantique des jumeaux : faire entendre à la puce leurs habitudes (idée 1 du README).

Après un tour de Grover, le registre de 5 qubits contient surtout les cinq jumeaux 3, 5, 11, 17, 29. On lui applique alors
une transformée de Fourier quantique, puis on mesure : on ne lit plus un nombre, mais une FRÉQUENCE k (de 0 à 31). Les
écarts entre jumeaux sont presque tous des multiples de 6 (à partir de 5, tous valent 5 modulo 6) : la mesure doit se
concentrer sur k = 16 (« tous impairs ») et sur k = 5, 11, 21, 27, les fréquences les plus proches de 1/6, 1/3, 2/3, 5/6.

Deux contrôles, pour écarter le piège d'un bruit qui ferait des pics tout seul :
  - cinq impairs qui ont une AUTRE habitude (1, 5, 9, 13, 17 : tous 1 modulo 4) : les pics doivent se déplacer en k = 8 et 24 ;
  - cinq impairs SANS habitude : il ne doit rester que k = 0 et k = 16.
Un quatrième circuit refait le tour de Grover seul (sans Fourier), pour connaître la qualité de la puce ce jour-là.

HONNÊTETÉ : comme pour grover_jumeaux.py, l'oracle est construit à partir de la liste, calculée à l'avance. La puce ne
découvre rien sur les nombres premiers, et un ordinateur ordinaire fait ce calcul en un instant (c'est d'ailleurs lui qui
donne la prédiction). La transformée de Fourier n'entend pas la position des nombres, seulement leurs écarts : un ensemble
décalé donnerait les mêmes pics.

  python fourier_jumeaux.py --prediction    -> la prédiction seule (numpy ; Qiskit n'est pas nécessaire)
  python fourier_jumeaux.py --simu          -> gratuit : simulateur parfait (comparé à la prédiction) + bruit imité ibm_fez
  python fourier_jumeaux.py --vraie --oui   -> vraie puce IBM (plan gratuit vérifié avant, comme dans bell_chsh.py)
Options : --tirs 8000 (4000 par défaut).

La prédiction est calculée par un petit simulateur écrit ici en numpy, à partir de la MÊME liste de portes que celle qui
est envoyée à Qiskit. La transformée est écrite sans les échanges de qubits de la fin : on retourne l'ordre des bits à la
lecture, ce qui économise des portes. Le mode --simu vérifie que le simulateur parfait de Qiskit redonne bien la
prédiction avec cette lecture ; sinon il s'arrête et le dit. À lancer AVANT la vraie puce.
"""
import json
import math
import os
import sys
import time

import numpy as np

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultats")
NQ = 5
N = 2 ** NQ
TIRS = int(sys.argv[sys.argv.index("--tirs") + 1]) if "--tirs" in sys.argv else 4000
JUMEAUX = [3, 5, 11, 17, 29]
AUTRE_HABITUDE = [1, 5, 9, 13, 17]       # tous 1 modulo 4
SANS_HABITUDE = [1, 5, 7, 21, 31]        # choisi pour que rien ne dépasse, hors k = 0 et k = 16 (voir --prediction)
PICS_JUMEAUX = [5, 11, 21, 27]           # les fréquences les plus proches de 1/6, 1/3, 2/3, 5/6
PICS_AUTRE = [8, 24]                     # 1/4 et 3/4
CIRCUITS = [("jumeaux, Fourier", JUMEAUX, True), ("autre habitude (1 modulo 4), Fourier", AUTRE_HABITUDE, True),
            ("sans habitude, Fourier", SANS_HABITUDE, True), ("jumeaux, sans Fourier", JUMEAUX, False)]


def journal(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ------ la liste de portes, commune à Qiskit et à la prédiction
def portes(marques, fourier):
    """un tour de Grover (les mêmes portes que grover_jumeaux.py), puis la transformée de Fourier sans échanges"""
    ops = [("h", q) for q in range(NQ)]
    ops.append(("oracle", tuple(marques)))
    ops += [("h", q) for q in range(NQ)] + [("x", q) for q in range(NQ)]
    ops += [("h", NQ - 1), ("mcx", tuple(range(NQ - 1)), NQ - 1), ("h", NQ - 1)]
    ops += [("x", q) for q in range(NQ)] + [("h", q) for q in range(NQ)]
    if fourier:
        for j in reversed(range(NQ)):
            ops.append(("h", j))
            for m in reversed(range(j)):
                ops.append(("cp", math.pi / 2 ** (j - m), m, j))
    return ops


def simule(ops):
    """l'état final, par un simulateur de 32 amplitudes : le bit i de l'indice est le qubit i (la convention de Qiskit)"""
    psi = np.zeros(N, complex)
    psi[0] = 1.0
    idx = np.arange(N)
    for op in ops:
        if op[0] == "h":
            b = 1 << op[1]
            bas = idx[(idx & b) == 0]
            a0, a1 = psi[bas].copy(), psi[bas | b].copy()
            psi[bas], psi[bas | b] = (a0 + a1) / math.sqrt(2), (a0 - a1) / math.sqrt(2)
        elif op[0] == "x":
            psi = psi[idx ^ (1 << op[1])]
        elif op[0] == "cp":
            m = (1 << op[2]) | (1 << op[3])
            psi = np.where((idx & m) == m, psi * np.exp(1j * op[1]), psi)
        elif op[0] == "mcx":
            m = sum(1 << c for c in op[1])
            psi = np.where((idx & m) == m, psi[idx ^ (1 << op[2])], psi)
        elif op[0] == "oracle":
            psi = np.where(np.isin(idx, op[1]), -psi, psi)
        else:
            raise ValueError(op)
    return psi


def retourne(i):
    """l'entier dont les 5 bits sont ceux de i dans l'ordre inverse"""
    return int(format(i, f"0{NQ}b")[::-1], 2)


def prediction(marques, fourier):
    """probabilité de chaque résultat : une fréquence k si fourier (les bits lus sont retournés), un nombre sinon"""
    p = np.abs(simule(portes(marques, fourier))) ** 2
    return np.array([p[retourne(k)] for k in range(N)]) if fourier else p


def verifie_prediction():
    """le simulateur de portes contre la formule directe : un tour de Grover, puis la transformée de Fourier de numpy"""
    for marques in (JUMEAUX, AUTRE_HABITUDE, SANS_HABITUDE):
        psi = np.ones(N) / math.sqrt(N)
        psi[marques] *= -1
        psi = 2 * psi.mean() - psi
        direct = np.abs(np.fft.ifft(psi) * math.sqrt(N)) ** 2          # ifft : la phase e^{+2πi xk/32} de la transformée quantique
        assert np.allclose(prediction(marques, True), direct, atol=1e-12), marques
        assert np.allclose(prediction(marques, False), psi ** 2, atol=1e-12), marques
    return True


# ------ l'analyse des comptes rendus par Qiskit
def frequences(comptes, fourier):
    """comptes de Qiskit (clés : chaînes de 5 bits, qubit 0 à droite) -> tableau de 32 comptes, par fréquence ou par nombre"""
    c = np.zeros(N)
    for cle, v in comptes.items():
        i = int(cle, 2)
        c[retourne(i) if fourier else i] += v
    return c


def analyser(liste_comptes, titre):
    out = []
    for (nom, marques, fourier), comptes in zip(CIRCUITS, liste_comptes):
        c = frequences(comptes, fourier)
        n = c.sum()
        f = c / n
        p = prediction(marques, fourier)
        res = {"circuit": nom, "marques": list(marques), "fourier": fourier, "tirs": int(n),
               "comptes": {str(k): int(c[k]) for k in range(N)}, "prediction_parfaite": p.tolist()}
        if fourier:
            sj, sa = float(f[PICS_JUMEAUX].sum()), float(f[PICS_AUTRE].sum())
            zj = (sj - 4 / N) / math.sqrt((4 / N) * (1 - 4 / N) / n)
            za = (sa - 2 / N) / math.sqrt((2 / N) * (1 - 2 / N) / n)
            res.update({"pics_jumeaux": sj, "pics_autre": sa, "z_jumeaux": zj, "z_autre": za})
            journal(f"{titre} | {nom} : k = 0 : {100 * f[0]:.1f} % ; k = 16 : {100 * f[16]:.1f} % ; "
                    f"k = 5, 11, 21, 27 ensemble : {100 * sj:.1f} % (puce parfaite {100 * p[PICS_JUMEAUX].sum():.1f} %, "
                    f"hasard 12,5 % : {zj:+.1f} écarts-types) ; k = 8, 24 ensemble : {100 * sa:.1f} % "
                    f"(puce parfaite {100 * p[PICS_AUTRE].sum():.1f} %, hasard 6,2 % : {za:+.1f} écarts-types)")
        else:
            pj = float(f[marques].sum())
            res.update({"p_marques": pj})
            journal(f"{titre} | {nom} : nombres marqués trouvés {100 * pj:.1f} % (puce parfaite {100 * p[marques].sum():.1f} %, hasard 15,6 %)")
        out.append(res)
    return out


def ecart(comptes, marques, fourier, retournement=True):
    """distance (demi-somme des écarts absolus) entre les fréquences mesurées et la prédiction ; avec ou sans retournement"""
    c = frequences(comptes, fourier and retournement)
    return 0.5 * float(np.abs(c / c.sum() - prediction(marques, fourier)).sum())


def affiche_prediction():
    verifie_prediction()
    print("Prédiction pour une puce parfaite (un tour de Grover, puis la transformée de Fourier ; en % des tirs) :")
    print("   circuit                                   k = 0    k = 16    k = 5, 11, 21, 27 (chacune)    k = 8, 24 (chacune)    la plus haute des autres")
    for nom, marques, fourier in CIRCUITS:
        if not fourier:
            continue
        p = prediction(marques, fourier)
        autres = [k for k in range(N) if k not in [0, 16] + PICS_JUMEAUX + PICS_AUTRE]
        print(f"   {nom:<40}  {100 * p[0]:5.1f}    {100 * p[16]:5.1f}          {100 * p[PICS_JUMEAUX].mean():5.1f}                        "
              f"{100 * p[PICS_AUTRE].mean():5.1f}                  {100 * p[autres].max():5.1f}")
    print(f"   au hasard : {100 / N:.1f} % par fréquence. Sans Fourier, un tour de Grover met {100 * prediction(JUMEAUX, False)[JUMEAUX].sum():.1f} % sur les jumeaux.")
    print("   (le simulateur de portes redonne la formule directe : vérifié)")


# ------ Qiskit (importé seulement ici)
def circuits_qiskit():
    from qiskit import QuantumCircuit
    from qiskit.circuit.library import Diagonal
    qcs = []
    for _, marques, fourier in CIRCUITS:
        qc = QuantumCircuit(NQ, NQ)
        for op in portes(marques, fourier):
            if op[0] == "h":
                qc.h(op[1])
            elif op[0] == "x":
                qc.x(op[1])
            elif op[0] == "cp":
                qc.cp(op[1], op[2], op[3])
            elif op[0] == "mcx":
                qc.mcx(list(op[1]), op[2])
            elif op[0] == "oracle":
                qc.append(Diagonal([-1 if k in op[1] else 1 for k in range(N)]), range(NQ))
        qc.measure(range(NQ), range(NQ))
        qcs.append(qc)
    return qcs


def main():
    if "--prediction" in sys.argv:
        affiche_prediction()
        return
    if "--simu" in sys.argv:
        from qiskit import transpile
        from qiskit_aer import AerSimulator
        from qiskit_ibm_runtime.fake_provider import FakeFez
        os.makedirs(RES, exist_ok=True)
        affiche_prediction()
        qcs = circuits_qiskit()
        date = time.strftime("%Y-%m-%d_%Hh%M")
        parfait = AerSimulator()
        r = parfait.run(transpile(qcs, parfait), shots=TIRS, seed_simulator=1).result()
        comptes = [r.get_counts(i) for i in range(len(qcs))]
        # la vérification : le simulateur parfait de Qiskit doit redonner la prédiction, avec la lecture retournée
        for (nom, marques, fourier), c in zip(CIRCUITS, comptes):
            bon, autre = ecart(c, marques, fourier), ecart(c, marques, fourier, retournement=False)
            journal(f"vérification | {nom} : écart à la prédiction {bon:.3f}" + (f" (sans retourner les bits : {autre:.3f})" if fourier else ""))
            if bon > 0.08:
                raise SystemExit("ARRÊT : le simulateur parfait ne redonne pas la prédiction. Ne pas lancer sur la vraie puce ;"
                                 " la lecture des bits est à revoir (voir les deux écarts ci-dessus).")
        journal("vérification réussie : le circuit fait bien ce que dit la prédiction")
        r1 = analyser(comptes, "parfait")
        fez = FakeFez()
        tq = transpile(qcs, fez, optimization_level=3, seed_transpiler=1)
        journal("portes à 2 qubits par circuit : " + str([c.num_nonlocal_gates() for c in tq]))
        sim = AerSimulator.from_backend(fez)
        r = sim.run(tq, shots=TIRS, seed_simulator=1).result()
        r2 = analyser([r.get_counts(i) for i in range(len(qcs))], "bruit imité ibm_fez")
        json.dump({"parfait": r1, "bruit": r2, "portes_2q": [c.num_nonlocal_gates() for c in tq]},
                  open(f"{RES}/fourier_simu_{date}.json", "w"), indent=1)
        return
    if "--vraie" in sys.argv:
        if "--oui" not in sys.argv:
            raise SystemExit("Il faut --oui : accord explicite de l'utilisateur.")
        from qiskit import transpile
        from qiskit_ibm_runtime import SamplerV2
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from bell_chsh import service_sur          # la clé IBM n'est lue que là, dans l'environnement ; plan gratuit vérifié
        os.makedirs(RES, exist_ok=True)
        verifie_prediction()
        qcs = circuits_qiskit()
        date = time.strftime("%Y-%m-%d_%Hh%M")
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
        out = analyser([res[i].data.c.get_counts() for i in range(len(tq))], f"VRAIE puce {be.name}")
        try:
            u = job.usage()
        except Exception:
            u = None
        journal(f"Temps quantique consommé : {u} s")
        json.dump({"machine": be.name, "job": job.job_id(), "usage_s": u, "portes_2q": [c.num_nonlocal_gates() for c in tq], "res": out},
                  open(f"{RES}/fourier_vraie_{date}.json", "w"), indent=1)
        return
    print(__doc__)


if __name__ == "__main__":
    main()
