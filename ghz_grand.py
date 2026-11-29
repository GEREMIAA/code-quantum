#!/usr/bin/env python3
"""Le grand état intriqué (GHZ) : jusqu'où l'intrication tient-elle sur une puce de 156 qubits ?

État GHZ à n qubits : (|00…0> + |11…1>)/√2. Tous les qubits sont « d'accord » (tous 0 ou tous 1)
ET cette double possibilité est cohérente : c'est une seule superposition, pas un tirage à pile ou face.

Deux mesures par taille n :
  - en Z : P = proportion de tirs « tous 0 » ou « tous 1 » (idéal 100 %) ;
  - en X : la parité C = moyenne de (−1)^(nombre de 1) (idéal 1). Elle mesure la cohérence :
    un simple mélange « tous 0 ou tous 1 » donnerait C = 0.
Fidélité estimée F ≈ (P + C) / 2. Au-dessus de 0,5, l'intrication concerne vraiment les n qubits
(intrication « véritablement multipartite »).

Construction : on choisit sur la puce n qubits voisins de bonne qualité (portes et lecture), en partant
du meilleur, puis on propage l'intrication de proche en proche le long de cet arbre (porte CNOT).

HONNÊTETÉ : F ≈ (P + C)/2 est l'estimation courante ; elle suppose que le bruit ne crée pas de cohérences
parasites entre d'autres états (une mesure rigoureuse demanderait 2n réglages de phase par taille).
Aucune correction des erreurs de lecture n'est appliquée : les chiffres sont bruts.

  python ghz_grand.py --simu
  python ghz_grand.py --vraie --oui
"""
import json
import os
import sys

from qiskit import QuantumCircuit, transpile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ibm_compte import envoyer, horodatage, journal  # noqa: E402

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultats")
TIRS = int(sys.argv[sys.argv.index("--tirs") + 1]) if "--tirs" in sys.argv else 4000
TAILLES = [5, 10, 20, 30, 40, 50, 60, 80, 100, 120]


def erreurs(target):
    """erreur de lecture par qubit, erreur de porte à 2 qubits par paire (cz ou ecr selon la machine)"""
    lect = {}
    for (q,), p in target["measure"].items():
        if p is not None and p.error is not None:
            lect[q] = p.error
    nom2 = next(n for n in ("cz", "ecr", "cx") if n in target.operation_names)
    paires = {}
    for (a, b), p in target[nom2].items():
        if p is not None and p.error is not None and p.error < 0.5:
            e = paires.get((min(a, b), max(a, b)), 1)
            paires[(min(a, b), max(a, b))] = min(e, p.error)
    return lect, paires


def arbre(target, n):
    """grandit un amas de n qubits connectés, en ajoutant chaque fois le voisin le moins mauvais.
    Rend la liste des qubits physiques (dans l'ordre d'ajout) et le parent de chacun."""
    lect, paires = erreurs(target)
    voisins = {}
    for (a, b), e in paires.items():
        if lect.get(a, 1) < 0.2 and lect.get(b, 1) < 0.2:
            voisins.setdefault(a, []).append((b, e))
            voisins.setdefault(b, []).append((a, e))
    # racine : bon qubit au milieu d'une zone de bons qubits
    def note(q):
        return lect[q] + sum(e for _, e in voisins.get(q, [])) / max(1, len(voisins.get(q, [])))
    racine = min((q for q in voisins if len(voisins[q]) >= 2), key=note)
    ordre, parent, prof = [racine], {racine: None}, {racine: 0}
    while len(ordre) < n:
        cands = [(e + lect[b] + 0.002 * prof[a], a, b) for a in ordre for b, e in voisins.get(a, []) if b not in parent]
        if not cands:
            raise SystemExit(f"impossible de trouver {n} qubits connectés de bonne qualité")
        _, a, b = min(cands)
        ordre.append(b)
        parent[b] = a
        prof[b] = prof[a] + 1
    return ordre, parent, max(prof.values())


def circuit(n, ordre, parent, base):
    """qubit virtuel i = qubit physique ordre[i] ; base 'Z' ou 'X'"""
    idx = {q: i for i, q in enumerate(ordre)}
    qc = QuantumCircuit(n, n, name=f"ghz{n}_{base}")
    qc.h(0)
    # propagation par profondeur croissante : les branches avancent en parallèle
    prof = {ordre[0]: 0}
    for q in ordre[1:]:
        prof[q] = prof[parent[q]] + 1
    for q in sorted(ordre[1:], key=lambda q: prof[q]):
        qc.cx(idx[parent[q]], idx[q])
    if base == "X":
        qc.h(range(n))
    qc.measure(range(n), range(n))
    return qc


def preparer(target, tailles):
    qcs, plans = [], []
    for n in tailles:
        ordre, parent, h = arbre(target, n)
        plans.append({"n": n, "qubits": ordre, "profondeur_arbre": h})
        for base in ("Z", "X"):
            qcs.append(circuit(n, ordre, parent, base))
    return qcs, plans


def traduire_avec(plans):
    def f(be, qcs):
        out = []
        for i, qc in enumerate(qcs):
            out.append(transpile(qc, be, initial_layout=plans[i // 2]["qubits"], optimization_level=1,
                                 seed_transpiler=1))
        return out
    return f


def analyser(liste, plans, titre):
    res = []
    for i, pl in enumerate(plans):
        n = pl["n"]
        cz, cx = liste[2 * i], liste[2 * i + 1]
        tz, tx = sum(cz.values()), sum(cx.values())
        P = (cz.get("0" * n, 0) + cz.get("1" * n, 0)) / tz
        C = sum(v * (-1) ** k.count("1") for k, v in cx.items()) / tx
        F = (P + C) / 2
        journal(f"{titre} | n = {n:3d} : tous d'accord P = {100 * P:5.1f} %  parité C = {C:+.3f}  "
                f"→ F ≈ {F:.3f} {'(intrication des n qubits : F > 0,5)' if F > 0.5 else ''}")
        res.append({"n": n, "P": P, "C": C, "F": F, "qubits": pl["qubits"], "profondeur_arbre": pl["profondeur_arbre"]})
    return res


def main():
    if "--simu" not in sys.argv and "--vraie" not in sys.argv:
        print(__doc__)
        return
    os.makedirs(RES, exist_ok=True)
    if "--simu" in sys.argv:
        from qiskit_aer import AerSimulator
        from qiskit_ibm_runtime.fake_provider import FakeFez
        fez = FakeFez()
        petites = [n for n in TAILLES if n <= 20]
        qcs, plans = preparer(fez.target, petites)
        sim = AerSimulator.from_backend(fez, method="matrix_product_state")
        tq = traduire_avec(plans)(fez, qcs)
        c = [sim.run(t, shots=1000, seed_simulator=1).result().get_counts() for t in tq]
        r = analyser(c, plans, "bruit imité ibm_fez (≤ 20 qubits)")
        json.dump({"bruit": r}, open(f"{RES}/ghz_simu_{horodatage()}.json", "w"), indent=1)
        qcs, plans = preparer(fez.target, TAILLES)
        journal("arbres choisis sur ibm_fez (imité) : " + ", ".join(f"n={p['n']} profondeur {p['profondeur_arbre']}" for p in plans))
        return
    if "--oui" not in sys.argv:
        raise SystemExit("Il faut --oui : accord explicite avant d'utiliser la vraie puce.")
    holder = {}

    def traduire(be, _):
        qcs, plans = preparer(be.target, TAILLES)
        holder["plans"] = plans
        return traduire_avec(plans)(be, qcs)
    r = envoyer([None] * (2 * len(TAILLES)), TIRS, max(TAILLES), traduire=traduire)
    out = analyser(r["comptes"], holder["plans"], f"VRAIE puce {r['machine']}")
    json.dump({k: v for k, v in r.items() if k not in ("comptes", "backend", "traduits")} | {"res": out},
              open(f"{RES}/ghz_vraie_{horodatage()}.json", "w"), indent=1)


if __name__ == "__main__":
    main()
