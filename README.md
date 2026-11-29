<p align="center"><a href="notice_experiences.md"><img src="affiche_quantique.png" width="620" alt="La puce quantique : au centre, le plan des 156 qubits de la puce, avec en or les 20 qubits intriqués ensemble ; autour, l'anneau de la transformée de Fourier des nombres premiers jumeaux ; dans les huit maisons, les huit expériences avec leur résultat sur la vraie puce"></a></p>

# La puce quantique : huit expériences sur une vraie machine, expliquées simplement

Ce dépôt rassemble huit expériences de calcul quantique qui ont **vraiment tourné** sur des puces d'IBM de 156 qubits (ibm_fez et ibm_kingston), **gratuitement**. Pour chacune, une notice explique l'idée sans formules compliquées, compare le résultat à ce que donnerait une puce parfaite et au hasard, et dit honnêtement ce que l'expérience ne prouve pas.

| | Expérience | Le résultat sur la vraie puce | Notice |
|---|---|---|---|
| 🔑 | **Shor casse une petite clé RSA** | 15 = 3 × 5 retrouvé, clé secrète recalculée, message « MALIN » déchiffré | [notice 1](notice_shor_rsa.md) |
| 🔗 | **Bell** | S = 2,72 (classique ≤ 2) | [notice 2, §1](notice_experiences.md#1-bell--la-physique-classique-ne-suffit-pas) |
| 🔗 | **Mermin** (3, 4, 5 qubits) | 13,6 avec 5 qubits (classique ≤ 4) | [§2](notice_experiences.md#2-mermin--lécart-grandit-avec-le-nombre-de-qubits) |
| ✨ | **GHZ** | **20 qubits** intriqués tous ensemble (30 à la limite) | [§3](notice_experiences.md#3-ghz--combien-de-qubits-peut-on-intriquer-ensemble-) |
| 📡 | **Téléportation** | 94,4 % de fidélité (sans intrication : 66,7 % au mieux) | [§4](notice_experiences.md#4-la-téléportation-quantique) |
| 🛡️ | **Correction d'erreurs** | un qubit seul se trompe ~5 % du temps ; 11 qubits qui se surveillent : 0 erreur sur 8 000 | [§5](notice_experiences.md#5-la-correction-derreurs) |
| 🔍 | **Grover** | 50,8 % en un tour (hasard : 15,6 %) | [§6](notice_experiences.md#6-grover--trouver-une-aiguille-en-amplifiant) |
| 🎵 | **Fourier** + diagnostic | les pics des jumeaux sortent ; leur dissymétrie vient des portes, pas de la lecture | [§7](notice_experiences.md#7-la-transformée-de-fourier-et-le-défaut-de-la-puce) |

## L'affiche

L'affiche se lit du centre vers le bord :
- **au centre**, le vrai plan de la puce : ses 156 qubits et leurs liaisons. Les 20 qubits intriqués ensemble par l'expérience GHZ sont en or.
- **l'anneau** : les 32 fréquences de la transformée de Fourier des jumeaux, mesurées sur 100 200 tirs (barres) et comparées à une puce parfaite (cercles).
- **les huit maisons** : les huit expériences, chacune avec un petit graphique et son résultat. L'or montre la mesure ; le bleu, la limite classique ou le hasard.

Rien n'y est dessiné à la main : `affiche/affiche.py` la fabrique à partir des fichiers de `resultats/`.

## Refaire les expériences

**Ce qu'il faut :**
- Python 3.12 ;
- pour la vraie puce seulement, un compte IBM Quantum avec le plan **Open** (gratuit, environ 10 minutes de puce par mois).

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python casser_rsa_15.py --simu        # gratuit, sans compte : simulateur parfait + bruit imité d'ibm_fez
python casser_rsa_15.py --vraie --oui # vraie puce (vérifie d'abord que le plan est gratuit)
```

Le même principe vaut pour `bell_chsh.py`, `mermin.py`, `ghz_grand.py`, `teleportation.py`, `correction_erreurs.py`, `grover_jumeaux.py`, `fourier_jumeaux.py` et `diagnostic_fourier.py`.

**Compter sans lister : `comptage_jumeaux.py`.** La puce *compte* les nombres jumeaux (p et p + 2 premiers) sans les lister, à partir de la vitesse de la « vague » de Grover (0 à 6 tours, 5 et 6 qubits). Sur la vraie puce ibm_fez (29/11/2026, 14 × 8 000 tirs, 36 s), le **tirage au hasard** trouve le bon nombre (4,96 pour 5 ; 7,18 pour 7), mais **pas l'estimation quantique** (4,57 pour 5 ; 6,81 pour 7, avec un modèle rejeté par le test du χ²). À 6 qubits, la vague est presque écrasée par le bruit (19 % au mieux, au lieu de 72 %). Résultat honnête : sur cette puce, le comptage quantique ne fait pas mieux que le hasard.

**La clé IBM ne doit jamais entrer dans le dépôt.** Les programmes la lisent dans la variable d'environnement `IBM_QUANTUM_CLE` ou dans le fichier `~/.config/ibm_quantum_cle` (à protéger avec `chmod 600`).

**Garde-fous :** avant chaque envoi, chaque programme vérifie que le plan est gratuit. Il refuse d'envoyer s'il reste moins de 3 minutes, et plafonne chaque envoi à 60 s. En tout, les huit expériences ont pris environ 4 min 45 s de puce, pour 0 €.

## Ce que ce dépôt n'est pas

- **Ces expériences ne font rien d'utile plus vite qu'un ordinateur ordinaire.** Elles montrent des phénomènes quantiques sur des problèmes dont on connaît déjà la réponse, justement pour pouvoir vérifier la puce.
- **Les vraies clés RSA ne sont pas menacées** : le circuit de Shor est câblé pour 15, comme dans toutes les démonstrations publiées.
- **Ce n'est pas un projet d'IBM.** C'est un projet personnel, sans lien avec IBM et sans son approbation. IBM, IBM Quantum et Qiskit sont des marques d'IBM, citées seulement pour dire sur quelles machines et avec quels logiciels les expériences ont tourné.

---

*Expériences menées par GEREMIAA, avec l'aide de Claude (Anthropic). `fourier_jumeaux.py` a été écrit par Fable 5.2 pour le dépôt Riemann_Other_Ways. Logiciels : Qiskit 2.6.2, Qiskit Aer 0.18.4, qiskit-ibm-runtime 0.49.1. Licence : MIT (voir `LICENSE`).*
