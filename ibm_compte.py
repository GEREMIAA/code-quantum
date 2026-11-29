"""Connexion au compte IBM Quantum, en refusant tout ce qui n'est pas le plan GRATUIT.

La clé n'est jamais écrite dans le code ni dans un dépôt. Elle est lue, dans cet ordre :
  - la variable d'environnement IBM_QUANTUM_CLE ;
  - le fichier ~/.config/ibm_quantum_cle (à protéger : chmod 600).
"""
import os
import time

MARGE_S = 180   # on refuse d'envoyer s'il reste moins de 3 minutes gratuites


def journal(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def lire_cle():
    cle = os.environ.get("IBM_QUANTUM_CLE")
    if not cle:
        chemin = os.path.expanduser("~/.config/ibm_quantum_cle")
        if not os.path.exists(chemin):
            raise SystemExit("Pas de clé IBM : définir IBM_QUANTUM_CLE ou créer ~/.config/ibm_quantum_cle")
        cle = open(chemin).read()
    return cle.strip()


def service_gratuit():
    from qiskit_ibm_runtime import QiskitRuntimeService
    s = QiskitRuntimeService(channel="ibm_quantum_platform", token=lire_cle())
    plans = {(i.get("plan"), i.get("pricing_type")) for i in s.instances()}
    if plans != {("open", "free")}:
        raise SystemExit(f"ARRÊT : compte non gratuit ou inattendu {plans}")
    u = s.usage()
    reste = u.get("usage_remaining_seconds", 0)
    journal(f"Compte : plan open / free ; temps gratuit restant {reste} s")
    if u.get("usage_limit_reached") or reste < MARGE_S:
        raise SystemExit("ARRÊT : pas assez de temps gratuit restant")
    return s


def horodatage():
    """à la seconde près : deux envois dans la même minute ne s'écrasent pas"""
    return time.strftime("%Y-%m-%d_%Hh%M%S")


def comptes_de(pub):
    """comptes d'un résultat SamplerV2, tous registres classiques réunis (clé : bits, le premier bit à droite)"""
    return pub.join_data().get_counts()


def simuler(qcs, tirs, bruit=True, methode="automatic"):
    """gratuit : simulateur parfait, ou bruit imité d'ibm_fez (FakeFez). Rend (comptes, circuits traduits)."""
    from qiskit import transpile
    from qiskit_aer import AerSimulator
    if bruit:
        from qiskit_ibm_runtime.fake_provider import FakeFez
        fez = FakeFez()
        sim = AerSimulator.from_backend(fez, method=methode)
        tq = transpile(qcs, fez, optimization_level=3, seed_transpiler=1)
    else:
        sim = AerSimulator(method=methode)
        tq = transpile(qcs, sim)
    # un circuit à la fois : en lot, Aer calcule mal les circuits sans « if » quand d'autres en ont (vu le 29/11/2026)
    return [sim.run(c, shots=tirs, seed_simulator=1).result().get_counts() for c in tq], tq


def envoyer(qcs, tirs, min_qubits, traduire=None, plafond_s=60):
    """vraie puce : vérifie le plan gratuit, traduit, envoie UN seul job, attend. Rend un dict.
    traduire(backend, qcs) -> circuits traduits ; par défaut transpile niveau 3."""
    from qiskit import transpile
    from qiskit_ibm_runtime import SamplerV2
    s = service_gratuit()
    reste_avant = s.usage().get("usage_remaining_seconds")
    be = s.least_busy(operational=True, simulator=False, min_num_qubits=min_qubits)
    journal(f"Machine : {be.name} (file : {be.status().pending_jobs} jobs)")
    tq = traduire(be, qcs) if traduire else transpile(qcs, be, optimization_level=3, seed_transpiler=1)
    p2 = [c.num_nonlocal_gates() for c in tq]
    journal(f"{len(tq)} circuits ; portes à 2 qubits : {p2}")
    sp = SamplerV2(mode=be)
    sp.options.max_execution_time = plafond_s
    job = sp.run(tq, shots=tirs)
    journal(f"Job envoyé : {job.job_id()} — attente...")
    res = job.result()
    try:
        usage = job.usage()
    except Exception:
        usage = None
    journal(f"Temps quantique consommé (selon IBM) : {usage} s")
    return {"machine": be.name, "job": job.job_id(), "usage_s": usage, "reste_avant_s": reste_avant,
            "portes_2q": p2, "comptes": [comptes_de(res[i]) for i in range(len(tq))], "backend": be, "traduits": tq}
