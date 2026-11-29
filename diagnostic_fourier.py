#!/usr/bin/env python3
"""D'où vient la dissymétrie de fourier_jumeaux.py ? La lecture des qubits, ou les portes ?

Le 29/11/2026, sur ibm_fez (100 200 tirs), les fréquences k ≥ 16 sortaient plus souvent que prévu, dans
les TROIS circuits, même dans le contrôle « sans habitude ». Or k ≥ 16 veut dire : le qubit lu en
position 0 vaut 1 (la lecture de fourier_jumeaux.py retourne l'ordre des bits). Deux suspects :

  - la LECTURE : la puce lit mal un 0 ou un 1 sur ce qubit ;
  - les PORTES : le calcul lui-même déforme le résultat.

L'astuce pour les séparer : on refait chaque circuit avec, juste avant la mesure, une porte X sur tous
les qubits (on inverse chaque bit) ; on ré-inverse en lisant. Le calcul est le même, mais la puce doit
lire l'inverse. Une erreur de LECTURE change alors de sens ; une erreur de PORTES reste la même.
  biais de lecture ≈ (écart normal − écart inversé) / 2 ;  biais des portes ≈ (écart normal + écart inversé) / 2
où « écart » = proportion mesurée de 1 sur un qubit − proportion prévue par une puce parfaite.
On mesure aussi directement l'erreur de lecture de chaque qubit (états connus 00000 et 11111).

  python diagnostic_fourier.py --simu
  python diagnostic_fourier.py --vraie --oui     (10 000 tirs par circuit, 6 circuits)
"""
import json
import os
import sys

import numpy as np
from qiskit import QuantumCircuit, transpile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fourier_jumeaux as F  # noqa: E402
from ibm_compte import envoyer, horodatage, journal  # noqa: E402

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultats")
TIRS = int(sys.argv[sys.argv.index("--tirs") + 1]) if "--tirs" in sys.argv else 10000
NQ = F.NQ


def circuit_fourier(marques, inverse):
    base = F.circuits_qiskit()[[c[1] for c in F.CIRCUITS].index(marques)]
    qc = base.remove_final_measurements(inplace=False)
    out = QuantumCircuit(NQ, NQ, name=f"fourier_{'inv' if inverse else 'normal'}")
    out.compose(qc, range(NQ), inplace=True)
    if inverse:
        out.x(range(NQ))
    out.measure(range(NQ), range(NQ))
    return out


def circuit_etat(bit):
    qc = QuantumCircuit(NQ, NQ, name=f"lecture_{bit}")
    if bit:
        qc.x(range(NQ))
    qc.measure(range(NQ), range(NQ))
    return qc


PLAN = [("jumeaux", F.JUMEAUX, False), ("jumeaux", F.JUMEAUX, True),
        ("sans habitude", F.SANS_HABITUDE, False), ("sans habitude", F.SANS_HABITUDE, True)]


def tous():
    return [circuit_fourier(m, inv) for _, m, inv in PLAN] + [circuit_etat(0), circuit_etat(1)]


def proba_un(comptes, inverse=False):
    """proportion de 1 sur chaque qubit (qubit 0 = dernier caractère de la clé)"""
    n = sum(comptes.values())
    p = np.zeros(NQ)
    for k, v in comptes.items():
        b = k.replace(" ", "")[::-1]
        for q in range(NQ):
            p[q] += v * ((b[q] == "1") != inverse)
    return p / n


def prevu_un(marques):
    """proportion de 1 prévue par une puce parfaite, sur chaque qubit mesuré"""
    psi = F.simule(F.portes(marques, True))
    pr = np.abs(psi) ** 2
    return np.array([sum(pr[i] for i in range(F.N) if (i >> q) & 1) for q in range(NQ)])


def traduire(be, qcs):
    """les 4 circuits de Fourier comme dans fourier_jumeaux.py ; puis les circuits de lecture sur les MÊMES qubits physiques"""
    tq = transpile(qcs[:4], be, optimization_level=3, seed_transpiler=1)
    lay = tq[0].layout.final_index_layout()
    traduire.qubits = lay
    lect = transpile(qcs[4:], be, initial_layout=lay, optimization_level=1, seed_transpiler=1)
    return list(tq) + list(lect)


def analyser(liste, titre, qubits=None):
    journal(f"{titre}" + (f" — qubits physiques lus (qubit 0 … 4) : {qubits}" if qubits else ""))
    l0, l1 = proba_un(liste[4]), proba_un(liste[5])
    journal("   lecture directe : P(lire 1 | état 0) = " + ", ".join(f"{100 * x:.1f}" for x in l0)
            + " %  ;  P(lire 0 | état 1) = " + ", ".join(f"{100 * (1 - x):.1f}" for x in l1) + " %")
    out = {"qubits_physiques": qubits, "lecture_0_lu_1": l0.tolist(), "lecture_1_lu_0": (1 - l1).tolist(), "circuits": []}
    for i in (0, 2):
        nom, marques, _ = PLAN[i]
        prev = prevu_un(marques)
        en, ei = proba_un(liste[i]) - prev, proba_un(liste[i + 1], inverse=True) - prev
        lect, port = (en - ei) / 2, (en + ei) / 2
        journal(f"   {nom} : écart sur la proportion de 1 (points de %) par qubit 0…4")
        journal("      normal   " + "  ".join(f"{100 * x:+5.1f}" for x in en))
        journal("      inversé  " + "  ".join(f"{100 * x:+5.1f}" for x in ei))
        journal("      → part LECTURE " + "  ".join(f"{100 * x:+5.1f}" for x in lect)
                + "   | part PORTES " + "  ".join(f"{100 * x:+5.1f}" for x in port))
        # la dissymétrie elle-même : part des k ≥ 16
        for j, inv in ((i, False), (i + 1, True)):
            c = F.frequences({k if not inv else "".join("1" if ch == "0" else "0" for ch in k.replace(" ", "")): v
                              for k, v in liste[j].items()}, True)
            haut = c[16:].sum() / c.sum()
            journal(f"      {'inversé' if inv else 'normal '} : part des k ≥ 16 = {100 * haut:.1f} %  "
                    f"(puce parfaite {100 * F.prediction(marques, True)[16:].sum():.1f} %)")
        out["circuits"].append({"nom": nom, "prevu_un": prev.tolist(), "ecart_normal": en.tolist(),
                                "ecart_inverse": ei.tolist(), "part_lecture": lect.tolist(), "part_portes": port.tolist()})
    out["comptes"] = liste
    return out


def main():
    if "--simu" not in sys.argv and "--vraie" not in sys.argv:
        print(__doc__)
        return
    os.makedirs(RES, exist_ok=True)
    qcs = tous()
    if "--simu" in sys.argv:
        from qiskit_aer import AerSimulator
        from qiskit_ibm_runtime.fake_provider import FakeFez
        fez = FakeFez()
        tq = traduire(fez, qcs)
        sim = AerSimulator.from_backend(fez)
        c = [sim.run(t, shots=TIRS, seed_simulator=1).result().get_counts() for t in tq]
        r = analyser(c, "bruit imité ibm_fez", traduire.qubits)
        json.dump(r, open(f"{RES}/diagnostic_fourier_simu_{horodatage()}.json", "w"), indent=1)
        return
    if "--oui" not in sys.argv:
        raise SystemExit("Il faut --oui : accord explicite avant d'utiliser la vraie puce.")
    r = envoyer(qcs, TIRS, NQ, traduire=traduire)
    out = analyser(r["comptes"], f"VRAIE puce {r['machine']}", traduire.qubits)
    json.dump({k: v for k, v in r.items() if k not in ("comptes", "backend", "traduits")} | {"res": out},
              open(f"{RES}/diagnostic_fourier_vraie_{horodatage()}.json", "w"), indent=1)


if __name__ == "__main__":
    main()
