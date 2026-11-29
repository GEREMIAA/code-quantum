# Casser une petite clé RSA avec l'algorithme de Shor, sur une vraie puce quantique IBM

Cette notice explique pas à pas comment l'algorithme de Shor casse le chiffrement RSA, sur l'exemple le plus petit possible : une clé RSA construite sur le nombre **15 = 3 × 5**. L'expérience a vraiment tourné sur des puces quantiques IBM (ibm_kingston et ibm_fez, 156 qubits), avec le plan gratuit d'IBM Quantum.

**Le résultat en une ligne.** Le 29/11/2026, sur ibm_kingston, la puce a retrouvé la période qui donne 15 = 3 × 5. À partir de là, la clé secrète a été recalculée et le message chiffré « MALIN » a été relu. Avec a = 11, 49,3 % des tirs de la puce donnent la factorisation, alors qu'un tirage au hasard n'en donne que 12,5 %.

> **À lire avant de s'emballer.**
> - Les clés RSA réelles ne sont **pas** menacées par cette expérience.
> - Une vraie clé fait 2 048 bits, soit un nombre de 617 chiffres. Il faudrait une machine quantique corrigée d'erreurs bien plus grande que tout ce qui existe.
> - Comme dans toutes les démonstrations publiées de Shor sur 15, le circuit est simplifié pour ce nombre précis : la section 7 explique comment.
> - L'intérêt est de **voir de ses yeux** le mécanisme de Shor fonctionner sur une vraie machine, avec ses erreurs.

---

## Sommaire

1. [RSA en cinq minutes](#1-rsa-en-cinq-minutes)
2. [Pourquoi factoriser casse RSA](#2-pourquoi-factoriser-casse-rsa)
3. [L'idée de Shor : chercher une période](#3-lidée-de-shor--chercher-une-période)
4. [Ce que fait la puce quantique](#4-ce-que-fait-la-puce-quantique)
5. [Lire les mesures](#5-lire-les-mesures)
6. [Les résultats sur la vraie puce](#6-les-résultats-sur-la-vraie-puce)
7. [Ce que l'expérience ne prouve pas](#7-ce-que-lexpérience-ne-prouve-pas)
8. [Refaire l'expérience](#8-refaire-lexpérience)
9. [Les autres essais du dépôt](#9-les-autres-essais-du-dépôt)

---

## 1. RSA en cinq minutes

RSA est le chiffrement « à clé publique » qui protège une grande partie d'Internet. Il fait intervenir trois personnes :

| Qui | Ce qu'elle fait | Dans notre exemple |
|---|---|---|
| **Alice** fabrique la clé | Elle choisit deux nombres premiers secrets, p et q. | p = 3, q = 5 |
| | Elle publie leur produit N = p × q et un exposant e. | **N = 15**, **e = 3** (clé publique) |
| | Elle calcule sa clé secrète d, telle que e × d laisse le reste 1 quand on divise par φ = (p − 1)(q − 1). | φ = 2 × 4 = 8, et 3 × 3 = 9 = 8 + 1, donc **d = 3** |
| **Bob** envoie un message | Il transforme chaque lettre en nombre m, puis envoie c = mᵉ modulo N. | « MALIN » → 13, 1, 12, 9, 14 → **7, 1, 3, 9, 14** |
| **Alice** lit le message | Elle calcule cᵈ modulo N et retrouve m. | 7³ = 343 = 22 × 15 + 13 → 13 = M |

« Modulo 15 » veut dire : on ne garde que le reste de la division par 15. Par exemple, 13³ = 2 197 = 146 × 15 + 7, donc 13 devient 7.

**Deux curiosités des tout petits nombres :**
- Ici, la clé secrète est égale à la clé publique (d = e = 3).
- Plusieurs lettres ne changent pas une fois chiffrées : A = 1 donne 1, I = 9 donne 9, N = 14 donne 14.

C'est justement ce qui montre pourquoi le vrai RSA utilise des nombres immenses, et un « bourrage » aléatoire des messages.

## 2. Pourquoi factoriser casse RSA

**Ève l'espionne** voit passer N = 15, e = 3 et le message chiffré 7, 1, 3, 9, 14. Pour lire le message, il lui faut d. Pour calculer d, il lui faut φ = (p − 1)(q − 1). Et pour connaître φ, il lui faut p et q.

**Toute la sécurité de RSA repose donc sur une seule difficulté : retrouver p et q à partir de N.** C'est ce qu'on appelle factoriser N.

Pour 15, un enfant y arrive. Pour un nombre de 617 chiffres, les meilleurs algorithmes classiques demanderaient des milliards d'années. L'algorithme de Shor (Peter Shor, 1994) le ferait en un temps raisonnable, mais sur un ordinateur quantique assez grand.

## 3. L'idée de Shor : chercher une période

Shor ne cherche pas directement p et q. Il transforme le problème en une **recherche de période**, que la mécanique quantique sait faire très efficacement.

**Étape 1. Choisir un nombre a au hasard**, qui n'a pas de diviseur commun avec N. Prenons a = 7.

**Étape 2. Regarder les puissances de a modulo N :**

| x | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | … |
|---|---|---|---|---|---|---|---|---|---|
| 7ˣ modulo 15 | 1 | 7 | 4 | 13 | **1** | 7 | 4 | 13 | … |

La suite se répète tous les 4 pas. Sa **période** est r = 4.

**Étape 3. Utiliser la période.** Si r est pair, on calcule y = a^(r/2) modulo N. Ici, y = 7² = 49 = 3 × 15 + 4, donc y = 4. Comme y² = 1 modulo N, le nombre y² − 1 = (y − 1)(y + 1) est un multiple de N. Les facteurs de N se cachent dans y − 1 et y + 1 :

- pgcd(4 − 1, 15) = pgcd(3, 15) = **3**
- pgcd(4 + 1, 15) = pgcd(5, 15) = **5**

Le pgcd est le plus grand diviseur commun, et un ordinateur ordinaire le calcule instantanément, même pour des nombres géants.

**Ce qui est difficile, c'est l'étape 2 : trouver la période r.** Pour un N de 617 chiffres, la période peut elle-même avoir des centaines de chiffres, et la suite est impossible à parcourir. C'est **la seule étape** que Shor confie à la puce quantique. Tout le reste se fait sur un ordinateur ordinaire.

Avec a = 11, la suite vaut 1, 11, 1, 11, … La période est r = 2, et y = 11. On obtient pgcd(10, 15) = 5 et pgcd(12, 15) = 3 : les mêmes facteurs.

## 4. Ce que fait la puce quantique

Le circuit utilise **7 qubits**, répartis en deux groupes :

- **3 qubits « compteurs ».** Ensemble, ils peuvent valoir n'importe quel x de 0 à 7.
- **4 qubits « de travail ».** Ils contiennent un nombre de 0 à 15, au départ égal à 1.

```
compteur 0 : ─H──────●───────────────────────┤        ├─ mesure
compteur 1 : ─H──────┼──────●────────────────┤ Fourier├─ mesure
compteur 2 : ─H──────┼──────┼───────●────────┤ inverse├─ mesure
                     │      │       │
travail    : ─|1>──[×a]──[×a²]───[×a⁴]─────────────────
               (chaque multiplication est faite modulo 15,
                seulement si le compteur au-dessus vaut 1)
```

Le calcul se déroule en trois temps.

1. **Superposition.** Les portes H (Hadamard) mettent les compteurs dans **toutes les valeurs de x à la fois**, de 0 à 7.
2. **Calcul de aˣ modulo 15.** Les multiplications contrôlées écrivent aˣ modulo 15 dans le registre de travail, pour tous les x en même temps. Compteurs et travail sont alors **intriqués** : chaque valeur de x est liée à sa valeur de 7ˣ modulo 15.
3. **Transformée de Fourier quantique inverse.** Elle agit comme un prisme qui décompose la lumière en couleurs : elle transforme la **répétition** de la suite en **pics** sur les compteurs. Les valeurs de x qui ne respectent pas la période s'annulent entre elles par interférence. Seules les valeurs proches d'un multiple de 8 / r survivent.

Avec 3 compteurs, les mesures possibles vont de 0 à 7. Pour r = 4, une puce parfaite donne **0, 2, 4 ou 6**, chacune dans 25 % des cas. Pour r = 2 (a = 11), elle donne **0 ou 4**, chacune dans 50 % des cas.

## 5. Lire les mesures

Chaque mesure m vaut environ 8 × s / r, pour un entier s inconnu. On lit donc la fraction m / 8 et on cherche la fraction simple la plus proche, de dénominateur au plus 15 (méthode des fractions continues). Son dénominateur est un candidat pour r. Pour finir, on **vérifie** classiquement le candidat : aʳ modulo 15 doit valoir 1.

| Mesure m | m / 8 | Fraction simple | Candidat r | Vérification pour a = 7 | Utile ? |
|---|---|---|---|---|---|
| 0 | 0 | 0 | aucun | aucune | non (s = 0, rien à lire) |
| 2 | 2/8 | **1/4** | 4 | 7⁴ = 2 401 = 1 modulo 15 ✓ | **oui → 3 × 5** |
| 4 | 4/8 | 1/2 | 2 | 7² = 4 modulo 15 ✗ | non |
| 6 | 6/8 | **3/4** | 4 | ✓ | **oui → 3 × 5** |
| impaire | k/8 | k/8 | 8 | ✗ | non (erreur de la puce) |

Avec a = 7, une puce parfaite donne donc un tir utile une fois sur deux. Au hasard, on tombe sur 2 ou 6 une fois sur quatre : **25 %**. Avec a = 11, seule la mesure 4 est utile. Une puce parfaite la donne une fois sur deux, et le hasard une fois sur huit : **12,5 %**.

Un tir inutile n'est pas grave : Ève recommence. Elle s'arrête dès qu'un tir donne des facteurs qui, multipliés, redonnent bien 15. **Un mauvais résultat ne peut pas la tromper**, puisqu'elle vérifie toujours sa réponse.

## 6. Les résultats sur la vraie puce

### Casser la clé : `casser_rsa_15.py` (29/11/2026, ibm_kingston)

Job IBM `dc63dg2nj2vs73dm8c20` : 2 circuits × 4 000 tirs. Le temps de puce consommé est d'environ 4 secondes, sur le plan gratuit.

| Mesure | a = 7 : puce parfaite | a = 7 : **vraie puce** | a = 11 : puce parfaite | a = 11 : **vraie puce** |
|---|---|---|---|---|
| 0 | 25 % | 26,3 % | 50 % | 47,6 % |
| 1 | 0 | 1,4 % | 0 | 0,6 % |
| **2** | 25 % | **21,5 %** | 0 | 0,8 % |
| 3 | 0 | 1,0 % | 0 | 0,2 % |
| **4** | 25 % | 25,1 % | 50 % | **49,3 %** |
| 5 | 0 | 0,9 % | 0 | 0,6 % |
| **6** | 25 % | **22,9 %** | 0 | 0,8 % |
| 7 | 0 | 1,1 % | 0 | 0,2 % |
| **Tirs qui donnent 3 × 5** | 50 % | **44,4 %** | 50 % | **49,3 %** |
| Au hasard | 25 % | | 12,5 % | |

Ce que fait Ève avec ces tirs, tel que le programme l'a écrit :

```
Ève : a = 7, la puce a donné la mesure 6 -> période 4 -> pgcd(7^2 ± 1, 15) -> 3 x 5
Ève : φ = (3-1)(5-1) = 8 ; clé secrète d = inverse de 3 modulo 8 = 3
Ève : message déchiffré : « MALIN »  (il fallait 3 tir(s) de la puce)
```

**Comment lire ce tableau :**
- Les erreurs de la puce se voient, mais elles restent petites. Les mesures impaires, impossibles sur une puce parfaite, ne dépassent pas 1,4 %.
- Le circuit a = 7 compte pourtant 256 portes à deux qubits une fois traduit pour la puce.

### Le contrôle qui compte : a = 11

Pour a = 7, la répartition parfaite (0, 2, 4 et 6 à égalité) **ressemble à ce que produirait une puce qui ne calcule rien**. Le bruit a tendance à remplir les mesures paires et impaires de façon assez uniforme. On pourrait donc soupçonner la puce de réussir par chance.

Le circuit a = 11 lève ce doute. Il doit vider les mesures 2 et 6, et c'est ce qu'il fait : 0,8 % pour chacune, au lieu des 12,5 % du hasard. **La puce suit vraiment le calcul.**

### Premier essai, le matin du 29/11/2026 sur ibm_fez (`shor_15.py`)

| Essai | Job | Mesures attendues | Tirs qui donnent 3 × 5 |
|---|---|---|---|
| a = 7 | `dc5ssv5s2omc738h84lg` | 0, 2, 4, 6 : 95,4 % des tirs | 45,8 % (hasard 25 %) |
| a = 11 | `dc5su9inj2vs73dm0d10` | 0 → 48,5 %, 4 → 46,8 %, 2 et 6 ≈ 1,5 % | 46,8 % (hasard 12,5 %) |

Le même résultat se retrouve donc sur deux machines différentes, à quelques heures d'intervalle.

Note : le journal de `shor_15.py` annonçait « 71,2 % des tirs → 3 × 5 ». Il comptait aussi la mesure 4 de a = 7, qui ne donne le facteur 3 que par chance : 7² − 1 = 48 est divisible par 3. `casser_rsa_15.py` vérifie la période avant de l'utiliser. Il est plus strict, et c'est lui qui fait foi.

## 7. Ce que l'expérience ne prouve pas

- **La multiplication est câblée pour 15.** Un vrai Shor calcule aˣ modulo N avec un circuit d'arithmétique général, qui marche pour n'importe quel N. Pour N = 15, ce circuit compterait déjà des milliers de portes, trop pour les puces actuelles. Comme toutes les démonstrations publiées, on utilise une astuce : multiplier par 7 modulo 15 revient à **permuter** les 4 bits du registre de travail et à les inverser (c'est la version du manuel Qiskit). L'astuce n'existe que parce qu'on connaît déjà la réponse. **Ce circuit ne sait pas factoriser autre chose que 15.**
- **Factoriser 15 est trivial**, et le hasard y arrive souvent. C'est pour cela que chaque résultat est comparé au hasard (25 % et 12,5 %), et que le contrôle a = 11 est indispensable.
- **Le chemin vers une clé réelle est immense.** Les estimations publiées les plus récentes parlent d'environ un million de qubits physiques, fonctionnant pendant des jours avec correction d'erreurs, pour casser une clé de 2 048 bits (C. Gidney, 2025). Les puces utilisées ici ont 156 qubits non corrigés.
- **Ce n'est pas une raison d'ignorer la menace.** Des données chiffrées aujourd'hui pourraient être enregistrées et déchiffrées plus tard. C'est pourquoi des chiffrements « post-quantiques » sont en cours de déploiement, comme ML-KEM, normalisé par le NIST en 2024.

## 8. Refaire l'expérience

**Ce qu'il faut :**
- Python 3.12.
- Un compte IBM Quantum avec le plan **Open**. Il est gratuit et donne environ 10 minutes de puce par mois.

**Installation :**
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

**La clé IBM ne doit jamais entrer dans le dépôt.** Les programmes la lisent dans la variable d'environnement `IBM_QUANTUM_CLE` ou dans le fichier `~/.config/ibm_quantum_cle`. Pour protéger ce fichier, faire `chmod 600 ~/.config/ibm_quantum_cle`.

```bash
python casser_rsa_15.py --simu          # gratuit, sans compte : simulateur parfait + bruit imité d'ibm_fez
python casser_rsa_15.py --vraie --oui   # vraie puce, environ 5 s de temps gratuit
```

**Garde-fous intégrés à chaque programme :**
- avant chaque envoi, il vérifie que le compte est bien sur le plan **gratuit** (`open` / `free`), sinon il s'arrête ;
- il refuse d'envoyer s'il reste moins de 3 minutes gratuites ;
- il plafonne chaque envoi à 60 s de puce.

## 9. Les autres essais du dépôt

Tous ces essais ont tourné sur de vraies puces IBM, avec le plan gratuit. Les résultats complets sont dans `resultats/`.

| Programme | Ce qu'il montre | Résultat sur la vraie puce |
|---|---|---|
| `bell_chsh.py` | **Test de Bell (CHSH).** Deux qubits intriqués violent l'inégalité que respecterait toute physique classique (S ≤ 2). | ibm_fez, 28/11/2026, job `dc5l3l6q4uuc73aafae0` : **S = 2,719 ± 0,016** en brut, 2,753 après correction des erreurs de lecture (maximum quantique 2,83). Violation à plus de 40 écarts-types. |
| `shor_15.py` | Shor seul, sans le scénario RSA (section 6). | ibm_fez, 29/11/2026 : voir plus haut. |
| `grover_jumeaux.py` | **Grover** cherche les nombres premiers jumeaux (p et p + 2 premiers) parmi 0 à 31. La probabilité doit monter, puis redescendre quand on ajoute des tours. | ibm_fez, 29/11/2026, job `dc5t1rls2omc738h89h0`, pour 0 / 1 / 2 / 3 tours : **15,8 / 50,8 / 36,0 / 22,0 %** (théorie 15,6 / 88,1 / 80,2 / 8,6 %, hasard 15,6 %). L'amplification au premier tour est nette ; ensuite, le bruit domine. |
| `fourier_jumeaux.py` | La **transformée de Fourier quantique** fait « entendre » les écarts entre jumeaux (presque tous multiples de 6), avec deux contrôles. Programme écrit par Fable 5.2, pour le dépôt Riemann_Other_Ways. | ibm_fez, 29/11/2026, 100 200 tirs par circuit en 6 lots (`fourier_vraie_100k_cumul_2026-11-29.json`) : pics des jumeaux **15,3 %** (hasard 12,5 %) ; contrôle « 1 modulo 4 » **15,5 %** sur ses propres pics (hasard 6,2 %). Une dissymétrie stable favorise les fréquences ≥ 16 dans les trois circuits, même le contrôle sans habitude : c'est très probablement un effet de la machine. |

Dans tous ces essais, l'« oracle » est construit à partir de la réponse calculée à l'avance. La puce ne découvre rien de nouveau sur les nombres premiers : elle **montre** des phénomènes quantiques (interférence, intrication, amplification) sur un problème dont on connaît la solution, ce qui permet de vérifier qu'elle se comporte comme prévu.

---

*Expériences menées par GEREMIAA sur IBM Quantum (plan Open), avec l'aide de Claude (Anthropic). Logiciels : Qiskit 2.6.2, Qiskit Aer 0.18.4, qiskit-ibm-runtime 0.49.1.*

Licence : MIT (voir `LICENSE`).
