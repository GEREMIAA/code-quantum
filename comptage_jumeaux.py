#!/usr/bin/env python3
"""Faire COMPTER les jumeaux par la puce : estimation d'amplitude à partir de la vague de Grover.

Grover fait monter puis redescendre la probabilité de tomber sur un jumeau, comme une vague :
    P(k tours) = sin²((2k + 1) θ),   avec sin²θ = M / N,
M = nombre de jumeaux (p et p + 2 premiers) parmi les N = 2^n nombres du registre.
La VITESSE de la vague dépend de M. En mesurant P après plusieurs nombres de tours, on remonte à M,
sans jamais lire la liste : chaque tir donne un nombre, et un ordinateur ordinaire vérifie seulement
si CE nombre est un jumeau.

Le bruit de la vraie puce aplatit la vague. Deux modèles :
  - NAÏF : quand la puce « oublie », elle tire un nombre au hasard (fond = M/N), et le signal est
    multiplié par λ à chaque tour :  P(k) = M/N + λ^k (sin²((2k+1)θ) − M/N)
  - LIBRE : le fond b est ajusté (le bruit peut préférer certains nombres) et le signal décroît selon
    le nombre réel de portes à 2 qubits du circuit :  P(k) = b + λ^(g_k/g_1) (sin²((2k+1)θ) − b)
On ajuste par maximum de vraisemblance (comptes binomiaux) ; intervalle à 95 % sur M par vraisemblance
profilée. Avec 7 points (0 à 6 tours) et 3 réglages (M, λ, b), il reste 4 degrés de liberté pour
VÉRIFIER le modèle (test du χ²), au lieu de seulement l'ajuster.

Comparaison honnête : avec 0 tour, la puce tire juste des nombres au hasard ; compter les jumeaux
parmi ces tirs est un comptage CLASSIQUE par échantillonnage.

  python comptage_jumeaux.py --matin          gratuit : les données Grover du 29/11/2026 au matin (5 qubits, 0-3 tours)
  python comptage_jumeaux.py --simu           gratuit : 5 et 6 qubits, 0 à 6 tours, bruit imité d'ibm_fez
  python comptage_jumeaux.py --vraie --oui    vraie puce : 14 circuits × 8 000 tirs (≈ 130 s, plafond 150 s)
"""
import glob
import json
import os
import sys

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ICI, "resultats")
sys.path.insert(0, ICI)
TIRS = int(sys.argv[sys.argv.index("--tirs") + 1]) if "--tirs" in sys.argv else 8000
TAILLES = [5, 6]
TOURS = list(range(7))


def premier(n):
    return n > 1 and all(n % d for d in range(2, int(n ** 0.5) + 1))


def jumeaux(nq):
    return [p for p in range(2 ** nq) if premier(p) and premier(p + 2)]


# ------------------------------------------------------------------ circuits
def circuit(nq, tours):
    from qiskit import QuantumCircuit
    from qiskit.circuit.library import Diagonal
    cibles = set(jumeaux(nq))
    qc = QuantumCircuit(nq, nq, name=f"grover{nq}_t{tours}")
    qc.h(range(nq))
    for _ in range(tours):
        qc.append(Diagonal([-1 if k in cibles else 1 for k in range(2 ** nq)]), range(nq))
        qc.h(range(nq))
        qc.x(range(nq))
        qc.h(nq - 1)
        qc.mcx(list(range(nq - 1)), nq - 1)
        qc.h(nq - 1)
        qc.x(range(nq))
        qc.h(range(nq))
    qc.measure(range(nq), range(nq))
    return qc


def tous():
    qcs, meta = [], []
    for nq in TAILLES:
        for t in TOURS:
            qcs.append(circuit(nq, t))
            meta.append((nq, t))
    return qcs, meta


def succes_de(comptes, nq):
    cibles = set(jumeaux(nq))
    n = sum(comptes.values())
    return sum(v for k, v in comptes.items() if int(k.replace(" ", ""), 2) in cibles), n


# ------------------------------------------------------------------ ajustement
GRILLE_L = np.linspace(0, 1, 201)
GRILLE_B = np.linspace(0.005, 0.6, 120)


def modele(M, lam, ks, N, fond=None, expo=None):
    th = np.arcsin(np.sqrt(np.clip(M / N, 0, 1)))
    ideal = np.sin((2 * np.asarray(ks, float) + 1) * th) ** 2
    if fond is None:
        base, e = M / N, np.asarray(ks, float)
    else:
        base, e = fond, np.asarray(expo, float)
    return np.clip(base + lam ** e * (ideal - base), 1e-12, 1 - 1e-12)


def profil(ks, succes, tirs, N, grille_M, fixer_lambda=None, fond_libre=False, expo=None, paquet=40):
    """vraisemblance profilée sur M (λ et b réajustés pour chaque M), par paquets de M :
    d'un coup, la grille 6 qubits (3171 × 201 × 120 × 7) prenait > 8 Go et a gelé le PC le 29/11/2026"""
    morceaux = [_profil(ks, succes, tirs, N, grille_M[i:i + paquet], fixer_lambda, fond_libre, expo)
                for i in range(0, len(grille_M), paquet)]
    return tuple(np.concatenate([m[j] for m in morceaux]) for j in range(3))


def _profil(ks, succes, tirs, N, grille_M, fixer_lambda=None, fond_libre=False, expo=None):
    Ms = grille_M[:, None, None, None]
    Ls = (np.array([fixer_lambda]) if fixer_lambda is not None else GRILLE_L)[None, :, None, None]
    K = np.asarray(ks, float)[None, None, None, :]
    ideal = np.sin((2 * K + 1) * np.arcsin(np.sqrt(Ms / N))) ** 2
    if fond_libre:
        Bs, e = GRILLE_B[None, None, :, None], np.asarray(expo, float)[None, None, None, :]
    else:
        Bs, e = Ms / N, K
    P = np.clip(Bs + Ls ** e * (ideal - Bs), 1e-12, 1 - 1e-12)
    lv = np.sum(succes * np.log(P) + (tirs - succes) * np.log(1 - P), axis=-1)
    flat = lv.reshape(len(grille_M), -1)
    il, ib = np.unravel_index(flat.argmax(axis=1), lv.shape[1:])
    return flat.max(axis=1), Ls.ravel()[il], (GRILLE_B[ib] if fond_libre else np.full(len(grille_M), np.nan))


def fr(x, n=2):
    return f"{x:.{n}f}".replace(".", ",")


def ajuster(titre, ks, succes, tirs, N, M_vrai, fixer_lambda=None, fond_libre=False, expo=None):
    grille_M = np.linspace(0.3, N / 2, int((N / 2 - 0.3) / 0.01) + 1)
    lv, lams, bs = profil(ks, succes, tirs, N, grille_M, fixer_lambda, fond_libre, expo)
    i = int(np.argmax(lv))
    M, lam, b = grille_M[i], lams[i], bs[i]
    ok = lv >= lv[i] - 1.92
    morceaux, debut = [], None
    for j, o in enumerate(list(ok) + [False]):
        if o and debut is None:
            debut = j
        if not o and debut is not None:
            morceaux.append((float(grille_M[debut]), float(grille_M[j - 1])))
            debut = None
    larg = sum(c - a for a, c in morceaux)
    # test du χ² : le modèle colle-t-il aux points ?
    p = modele(M, lam, ks, N, None if not fond_libre else b, expo)
    chi2 = float(np.sum((succes - tirs * p) ** 2 / (tirs * p * (1 - p))))
    nparam = 1 + (fixer_lambda is None) + fond_libre
    ddl = len(ks) - nparam
    pval = None
    if ddl > 0:
        from scipy.stats import chi2 as loi
        pval = float(loi.sf(chi2, ddl))
    zones = " ou ".join(f"[{fr(a)} ; {fr(c)}]" for a, c in morceaux)
    print(f"  {titre}")
    print(f"     M = {fr(M)}   (vrai : {M_vrai})   95 % : {zones}  (largeur {fr(larg)})"
          + (f"  λ = {fr(lam)}" if fixer_lambda is None else "") + (f"  fond = {fr(100 * b, 1)} %" if fond_libre else "")
          + (f"  | χ² = {fr(chi2, 1)} pour {ddl} ddl, p = {fr(pval, 3)}" if pval is not None else ""))
    return {"titre": titre, "M": float(M), "lambda": float(lam), "fond": None if not fond_libre else float(b),
            "intervalles_95": morceaux, "largeur": float(larg), "contient_le_vrai": any(a <= M_vrai <= c for a, c in morceaux),
            "chi2": chi2, "ddl": ddl, "p": pval}


def analyse_complete(nq, ks, succes, tirs, portes, titre):
    N, Mv = 2 ** nq, len(jumeaux(nq))
    ks, succes, tirs = map(lambda x: np.asarray(x, float), (ks, succes, tirs))
    g1 = portes[1] if len(portes) > 1 and portes[1] else 1
    expo = np.asarray(portes, float) / g1
    print(f"\n=== {titre} : {nq} qubits, N = {N}, vrai nombre de jumeaux M = {Mv} {jumeaux(nq)}")
    print("    tours        : " + "  ".join(f"{int(k):>6d}" for k in ks))
    print("    mesuré (%)   : " + "  ".join(f"{100 * s / t:6.1f}" for s, t in zip(succes, tirs)))
    print("    parfait (%)  : " + "  ".join(f"{100 * modele(Mv, 1, [k], N)[0]:6.1f}" for k in ks))
    print("    portes 2q    : " + "  ".join(f"{int(g):>6d}" for g in portes))
    r = {"n_qubits": nq, "N": N, "M_vrai": Mv, "tours": ks.tolist(), "succes": succes.tolist(), "tirs": tirs.tolist(),
         "portes_2q": list(portes), "ajustements": []}
    r["ajustements"].append(ajuster("CLASSIQUE (0 tour : tirage au hasard)", ks[:1], succes[:1], tirs[:1], N, Mv, fixer_lambda=1.0))
    r["ajustements"].append(ajuster("QUANTIQUE, bruit naïf, tous les tours", ks, succes, tirs, N, Mv))
    r["ajustements"].append(ajuster("QUANTIQUE, bruit libre, tous les tours", ks, succes, tirs, N, Mv, fond_libre=True, expo=expo))
    r["ajustements"].append(ajuster("QUANTIQUE, bruit libre, SANS le tour 0", ks[1:], succes[1:], tirs[1:], N, Mv,
                                    fond_libre=True, expo=expo[1:]))
    att = np.round(modele(Mv, 1, ks, N) * tirs)
    r["ajustements"].append(ajuster("puce PARFAITE, mêmes tirs", ks, att, tirs, N, Mv, fixer_lambda=1.0))
    return r


# ------------------------------------------------------------------ programme
def main():
    os.makedirs(RES, exist_ok=True)
    if "--matin" in sys.argv:
        g = json.load(open(sorted(glob.glob(os.path.join(RES, "grover_vraie_*.json")))[-1]))
        ks = [o["tours"] for o in g["res"]]
        tirs = [sum(o["comptes"].values()) for o in g["res"]]
        succes = [round(o["p_jumeaux"] * t) for o, t in zip(g["res"], tirs)]
        r = analyse_complete(5, ks, succes, tirs, [0, 104, 196, 306], f"{g['machine']}, job {g['job']} (matin)")
        json.dump({"source": {"machine": g["machine"], "job": g["job"]}, "res": r},
                  open(os.path.join(RES, "comptage_jumeaux_matin.json"), "w"), indent=1, ensure_ascii=False)
        return
    from ibm_compte import envoyer, horodatage, simuler
    qcs, meta = tous()
    if "--simu" in sys.argv:
        comptes, tq = simuler(qcs, TIRS, bruit=True)
        titre, extra = "bruit imité ibm_fez", {}
    elif "--vraie" in sys.argv:
        if "--oui" not in sys.argv:
            raise SystemExit("Il faut --oui : accord explicite avant d'utiliser la vraie puce.")
        r = envoyer(qcs, TIRS, max(TAILLES), plafond_s=150)  # 14 × 8 000 tirs ≈ 130 s
        comptes, tq = r["comptes"], r["traduits"]
        titre = f"VRAIE puce {r['machine']}, job {r['job']}"
        extra = {k: v for k, v in r.items() if k not in ("comptes", "backend", "traduits")}
    else:
        print(__doc__)
        return
    portes = [c.num_nonlocal_gates() for c in tq]
    sortie = {"source": titre, **extra, "res": []}
    for nq in TAILLES:
        idx = [i for i, (n, _) in enumerate(meta) if n == nq]
        s_t = [succes_de(comptes[i], nq) for i in idx]
        sortie["res"].append(analyse_complete(nq, [meta[i][1] for i in idx], [a for a, _ in s_t], [b for _, b in s_t],
                                              [portes[i] for i in idx], titre))
        sortie["res"][-1]["comptes"] = [comptes[i] for i in idx]
    f = os.path.join(RES, f"comptage_jumeaux_{'simu' if '--simu' in sys.argv else 'vraie'}_{horodatage()}.json")
    json.dump(sortie, open(f, "w"), indent=1, ensure_ascii=False)
    print(f"\nrésultats : resultats/{os.path.basename(f)}")


if __name__ == "__main__":
    main()
