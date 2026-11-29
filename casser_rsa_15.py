#!/usr/bin/env python3
"""Casser une (toute petite) clé RSA avec l'algorithme de Shor, sur une vraie puce IBM.

Le scénario :
  1. Alice fabrique une clé RSA avec deux nombres premiers secrets p = 3 et q = 5.
     Elle publie N = 15 et e = 3. Elle garde secrète la clé de déchiffrement d.
  2. Bob chiffre un mot avec la clé publique et l'envoie : seul le message chiffré circule.
  3. Ève l'espionne ne connaît que N, e et le message chiffré. Pour trouver d, elle doit
     retrouver p et q, c'est-à-dire FACTORISER N. Elle confie ce travail à la puce quantique
     (algorithme de Shor), puis calcule d et déchiffre le message.

  python casser_rsa_15.py --simu           -> gratuit : simulateur parfait + bruit imité d'ibm_fez
  python casser_rsa_15.py --vraie --oui    -> vraie puce IBM (plan gratuit vérifié avant l'envoi)
  Options : --tirs 4000 (par défaut)

HONNÊTETÉ (à lire avant de s'emballer) :
  - Comme dans toutes les démonstrations publiées, la multiplication « x a modulo 15 » est
    câblée à la main pour N = 15 (version du manuel Qiskit). Un Shor complet, qui marcherait
    pour n'importe quel N, demanderait des milliers de portes : aucune puce actuelle n'y arrive.
  - Factoriser 15 est trivial pour un ordinateur ordinaire, et même un tirage au hasard réussit
    souvent. On compare donc toujours la puce au hasard.
  - Une vraie clé RSA fait 2048 bits (un nombre de 617 chiffres). Il faudrait des millions de
    qubits corrigés d'erreurs : les clés réelles ne sont pas menacées aujourd'hui.
"""
import json
import math
import os
import random
import sys
import time
from collections import Counter
from fractions import Fraction

from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import QFTGate

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ibm_compte import journal, service_gratuit  # noqa: E402

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultats")
NC = 3                      # qubits « compteurs » (lisent la période)
TIRS = int(sys.argv[sys.argv.index("--tirs") + 1]) if "--tirs" in sys.argv else 4000
BASES = [7, 11]             # deux choix de a, essayés tous les deux dans le même envoi

# ------------------------------------------------------------------ 1. la clé d'Alice
P, Q = 3, 5                 # SECRETS d'Alice
N = P * Q                   # public : 15
E = 3                       # public
PHI = (P - 1) * (Q - 1)     # 8, secret (il faut p et q pour le calculer)
D = pow(E, -1, PHI)         # clé secrète : 3 (à cette taille, d = e : curiosité des petits nombres)

LETTRES = "ABCDEFGHIJKLMN"  # 14 lettres codées 1..14 : il faut des nombres plus petits que N = 15
MESSAGE = "MALIN"


def chiffrer(mot, e, n):
    return [pow(LETTRES.index(c) + 1, e, n) for c in mot]


def dechiffrer(nombres, d, n):
    return "".join(LETTRES[pow(c, d, n) - 1] if 1 <= pow(c, d, n) <= 14 else "?" for c in nombres)


# ------------------------------------------------------------------ 2. le circuit de Shor
def c_amod15(a, puissance):
    """Multiplication contrôlée par a^puissance modulo 15, câblée (manuel Qiskit)."""
    U = QuantumCircuit(4)
    for _ in range(puissance):
        if a in (2, 13):
            U.swap(2, 3); U.swap(1, 2); U.swap(0, 1)
        if a in (7, 8):
            U.swap(0, 1); U.swap(1, 2); U.swap(2, 3)
        if a in (4, 11):
            U.swap(1, 3); U.swap(0, 2)
        if a in (7, 11, 13):
            for q in range(4):
                U.x(q)
    g = U.to_gate()
    g.name = f"x{a}^{puissance} mod 15"
    return g.control()


def circuit_shor(a):
    """3 compteurs en superposition, registre de travail à |1>, puis a^x mod 15, puis Fourier inverse."""
    qc = QuantumCircuit(NC + 4, NC, name=f"shor_a{a}")
    qc.h(range(NC))
    qc.x(NC)
    for k in range(NC):
        p = 2 ** k
        if pow(a, p, N) == 1:      # multiplier par 1 : rien à faire
            continue
        qc.append(c_amod15(a, p), [k] + list(range(NC, NC + 4)))
    qc.append(QFTGate(NC).inverse(), range(NC))
    qc.measure(range(NC), range(NC))
    return qc


# ------------------------------------------------------------------ 3. le travail classique d'Ève
def periode_depuis(mesure, a):
    """mesure / 8 ≈ s / r : fractions continues -> r, vérifié en calculant a^r mod N"""
    if mesure == 0:
        return None
    r = Fraction(mesure, 2 ** NC).limit_denominator(N).denominator
    return r if pow(a, r, N) == 1 else None


def facteurs_depuis(mesure, a):
    r = periode_depuis(mesure, a)
    if r is None or r % 2:
        return r, None
    x = pow(a, r // 2, N)
    if x == N - 1:                 # a^(r/2) = -1 mod N : ce tir ne sert à rien
        return r, None
    f = sorted({math.gcd(x - 1, N), math.gcd(x + 1, N)} - {1, N})
    if len(f) == 1:
        f = sorted({f[0], N // f[0]})
    return r, (f if len(f) == 2 and f[0] * f[1] == N else None)


def analyser(comptes, a, titre):
    n = sum(comptes.values())
    p = {int(k, 2): v / n for k, v in comptes.items()}
    utiles = sum(v for m, v in p.items() if facteurs_depuis(m, a)[1])
    # hasard : 8 résultats équiprobables
    hasard = sum(1 for m in range(8) if facteurs_depuis(m, a)[1]) / 8
    journal(f"{titre} | a = {a} : tirs qui donnent p x q : {100 * utiles:.1f} % (hasard {100 * hasard:.1f} %)")
    lignes = []
    for m in range(2 ** NC):
        r, f = facteurs_depuis(m, a)
        lignes.append({"mesure": m, "proportion": p.get(m, 0), "periode": r, "facteurs": f})
        journal(f"     mesure {m} ({m}/8) : {100 * p.get(m, 0):5.1f} %   période {r}   facteurs {f}")
    return {"a": a, "tirs": n, "comptes": {str(m): int(round(p.get(m, 0) * n)) for m in range(8)},
            "utiles": utiles, "hasard": hasard, "detail": lignes}


def eve_casse(analyses, message_chiffre):
    """Ève tire des mesures au hasard parmi les tirs de la puce, jusqu'à en trouver une qui factorise."""
    rng = random.Random(1)
    essais = []
    for res in analyses:
        a = res["a"]
        sac = [m for m, c in ((int(k), v) for k, v in res["comptes"].items()) for _ in range(c)]
        for _ in range(20):
            m = rng.choice(sac)
            r, f = facteurs_depuis(m, a)
            essais.append({"a": a, "mesure": m, "periode": r, "facteurs": f})
            if f:
                p, q = f
                phi = (p - 1) * (q - 1)
                d = pow(E, -1, phi)
                clair = dechiffrer(message_chiffre, d, N)
                journal(f"Ève : a = {a}, la puce a donné la mesure {m} -> période {r} -> "
                        f"pgcd({a}^{r // 2} ± 1, 15) -> {p} x {q}")
                journal(f"Ève : φ = ({p}-1)({q}-1) = {phi} ; clé secrète d = inverse de {E} modulo {phi} = {d}")
                journal(f"Ève : message déchiffré : « {clair} »  (il fallait {len(essais)} tir(s) de la puce)")
                return {"essais": essais, "p": p, "q": q, "d": d, "message_dechiffre": clair}
    journal("Ève : aucun tir utile, elle n'a rien appris")
    return {"essais": essais, "message_dechiffre": None}


def scenario():
    journal(f"Alice : p = {P}, q = {Q} (secrets) ; clé publique N = {N}, e = {E}")
    chiffre = chiffrer(MESSAGE, E, N)
    journal(f"Bob : « {MESSAGE} » -> nombres {[LETTRES.index(c) + 1 for c in MESSAGE]} "
            f"-> chiffré (m^{E} mod {N}) : {chiffre}")
    assert dechiffrer(chiffre, D, N) == MESSAGE
    return chiffre


def main():
    if "--simu" not in sys.argv and "--vraie" not in sys.argv:
        print(__doc__)
        return
    os.makedirs(RES, exist_ok=True)
    date = time.strftime("%Y-%m-%d_%Hh%M%S")
    chiffre = scenario()
    qcs = [circuit_shor(a) for a in BASES]
    sortie = {"N": N, "e": E, "message_chiffre": chiffre, "tirs": TIRS}
    if "--simu" in sys.argv:
        from qiskit_aer import AerSimulator
        from qiskit_ibm_runtime.fake_provider import FakeFez
        parfait = AerSimulator()
        r = parfait.run(transpile(qcs, parfait), shots=TIRS, seed_simulator=1).result()
        sortie["parfait"] = [analyser(r.get_counts(i), a, "simulateur parfait") for i, a in enumerate(BASES)]
        fez = FakeFez()
        tq = transpile(qcs, fez, optimization_level=3, seed_transpiler=1)
        journal("portes à 2 qubits après traduction pour ibm_fez : " + str([c.num_nonlocal_gates() for c in tq]))
        r = AerSimulator.from_backend(fez).run(tq, shots=TIRS, seed_simulator=1).result()
        sortie["bruit"] = [analyser(r.get_counts(i), a, "bruit imité ibm_fez") for i, a in enumerate(BASES)]
        sortie["eve"] = eve_casse(sortie["bruit"], chiffre)
        f = f"{RES}/rsa15_simu_{date}.json"
    else:
        if "--oui" not in sys.argv:
            raise SystemExit("Il faut --oui : accord explicite avant d'utiliser la vraie puce.")
        from qiskit_ibm_runtime import SamplerV2
        s = service_gratuit()
        be = s.least_busy(operational=True, simulator=False, min_num_qubits=NC + 4)
        journal(f"Machine : {be.name} (file : {be.status().pending_jobs} jobs)")
        tq = transpile(qcs, be, optimization_level=3, seed_transpiler=1)
        journal("portes à 2 qubits : " + str([c.num_nonlocal_gates() for c in tq]))
        sp = SamplerV2(mode=be)
        sp.options.max_execution_time = 60
        job = sp.run(tq, shots=TIRS)
        journal(f"Job envoyé : {job.job_id()} — attente...")
        res = job.result()
        sortie["vraie"] = [analyser(res[i].data.c.get_counts(), a, f"VRAIE puce {be.name}")
                           for i, a in enumerate(BASES)]
        sortie["eve"] = eve_casse(sortie["vraie"], chiffre)
        sortie.update({"machine": be.name, "job": job.job_id(), "portes_2q": [c.num_nonlocal_gates() for c in tq]})
        f = f"{RES}/rsa15_vraie_{date}.json"
    json.dump(sortie, open(f, "w"), indent=1, ensure_ascii=False)
    journal(f"résultats : {f}")


if __name__ == "__main__":
    main()
