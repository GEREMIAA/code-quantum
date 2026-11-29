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
