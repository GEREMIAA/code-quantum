# Notice 2 — Sept expériences quantiques sur une vraie puce, expliquées simplement

Tous ces essais ont tourné les 28 et 29/11/2026 sur de vraies puces d'IBM de 156 qubits, ibm_fez et ibm_kingston, avec le plan **gratuit**. Pour chaque expérience, la notice donne :
- l'idée, en mots simples ;
- ce qu'une puce parfaite donnerait ;
- ce que la vraie puce a donné ;
- ce que le résultat ne prouve pas.

Les fichiers bruts sont dans `resultats/`, avec le numéro de chaque job IBM. N'importe qui peut donc refaire l'expérience et comparer.

La notice sur Shor et le chiffrement RSA est dans [`notice_shor_rsa.md`](notice_shor_rsa.md).

## Sommaire

1. [Bell : la physique classique ne suffit pas](#1-bell--la-physique-classique-ne-suffit-pas)
2. [Mermin : l'écart grandit avec le nombre de qubits](#2-mermin--lécart-grandit-avec-le-nombre-de-qubits)
3. [GHZ : combien de qubits peut-on intriquer ensemble ?](#3-ghz--combien-de-qubits-peut-on-intriquer-ensemble-)
4. [La téléportation quantique](#4-la-téléportation-quantique)
5. [La correction d'erreurs](#5-la-correction-derreurs)
6. [Grover : trouver une aiguille en amplifiant](#6-grover--trouver-une-aiguille-en-amplifiant)
7. [La transformée de Fourier et le défaut de la puce](#7-la-transformée-de-fourier-et-le-défaut-de-la-puce)
8. [Le budget : ce que tout cela a coûté](#8-le-budget--ce-que-tout-cela-a-coûté)

**Trois mots utiles avant de commencer :**
- un **qubit** peut valoir 0, 1, ou une superposition des deux ;
- on le **mesure** autant de fois qu'on veut sur des copies identiques, et chaque mesure s'appelle un **tir** ;
- deux qubits sont **intriqués** quand leurs résultats sont liés plus fortement que ne le permettrait n'importe quel « accord secret » passé à l'avance.

---

## 1. Bell : la physique classique ne suffit pas

**Programme :** `bell_chsh.py`.

**L'idée.**
- Alice et Bob reçoivent chacun un qubit d'une paire intriquée. Chacun choisit au hasard l'une de deux façons de mesurer son qubit.
- On calcule un nombre S à partir de l'accord entre leurs résultats.
- **Toute théorie « classique »**, où chaque qubit porterait d'avance ses réponses comme une fiche cachée, donne **S ≤ 2**. C'est l'inégalité de Bell (version CHSH).
- La mécanique quantique permet d'aller jusqu'à **S = 2√2 ≈ 2,83**.

**Le résultat** : ibm_fez, 28/11/2026, job `dc5l3l6q4uuc73aafae0`, 8 000 tirs.

| | S |
|---|---|
| Limite classique | 2 |
| **Vraie puce (brut)** | **2,719 ± 0,016** |
| Après correction des erreurs de lecture | 2,753 |
| Puce parfaite | 2,828 |

La limite classique est dépassée de plus de **40 écarts-types**. Le programme choisit automatiquement la meilleure paire de qubits de la puce (ici 143 et 144).

**Ce que ça ne prouve pas.** En laboratoire, un « vrai » test de Bell doit fermer des échappatoires : les deux mesures doivent être assez éloignées pour qu'aucun signal ne puisse passer de l'une à l'autre. Sur une puce, les deux qubits sont à quelques millimètres l'un de l'autre. C'est une **démonstration de l'intrication**, pas un test fondamental de la nature.

## 2. Mermin : l'écart grandit avec le nombre de qubits

**Programme :** `mermin.py`.

**L'idée.**
- C'est le test de Bell avec 3, 4 ou 5 qubits, tous intriqués ensemble dans l'état GHZ (|00…0⟩ + |11…1⟩)/√2.
- Chaque qubit est mesuré selon l'axe X ou l'axe Y.
- On additionne, avec les bons signes, les résultats de toutes les combinaisons qui contiennent un nombre pair de Y. On obtient le « polynôme de Mermin » M.
- Pour 3 qubits, M = XXX − XYY − YXY − YYX.

L'intérêt de ce test : **la marge entre classique et quantique augmente** avec le nombre de qubits.

**Le résultat** : ibm_kingston, 29/11/2026, job `dc63loeq4uuc73ab1o10`, 28 réglages de mesure × 4 000 tirs.

| Qubits | Limite classique | **Vraie puce** | Puce parfaite | Rapport mesuré / classique |
|---|---|---|---|---|
| 3 | 2 | **3,70 ± 0,01** | 4 | 1,85 |
| 4 | 4 | **7,01 ± 0,02** | 8 | 1,75 |
| 5 | 4 | **13,59 ± 0,03** | 16 | **3,4** |

Avec 5 qubits, la puce dépasse la limite classique d'un facteur 3,4, soit **près de 300 écarts-types**.

**Ce que ça ne prouve pas.** Les mêmes réserves que pour Bell s'appliquent. Le test montre aussi que l'intrication à 5 qubits est de bonne qualité : 13,6 sur 16, soit 85 % de l'idéal.

## 3. GHZ : combien de qubits peut-on intriquer ensemble ?

**Programme :** `ghz_grand.py`.

**L'idée.**
- On prépare l'état GHZ sur n qubits : tous valent 0, ou tous valent 1, **en même temps**, dans une seule superposition.
- On mesure deux choses :
  1. **P**, la proportion de tirs où les n qubits sont d'accord (tous 0 ou tous 1) ;
  2. **C**, la « parité » mesurée selon X. Elle vérifie que le tout est bien une superposition cohérente, et pas un simple tirage « tous 0 ou tous 1 » à pile ou face.
- La fidélité estimée vaut **F ≈ (P + C) / 2**. Au-dessus de 0,5, les n qubits sont intriqués **tous ensemble**. Ce n'est pas seulement le cas par petits groupes.

Pour construire l'état, le programme choisit sur la puce un amas de qubits voisins de bonne qualité. Il propage ensuite l'intrication de proche en proche, comme une rumeur qui se répand dans un arbre.

**Le résultat** : ibm_kingston, 29/11/2026, job `dc63mm5hdvas73brtbp0`, 4 000 tirs par mesure.

| n qubits | P (tous d'accord) | C (cohérence) | **F** | Intriqués tous ensemble ? |
|---|---|---|---|---|
| 5 | 93,2 % | 0,885 | **0,909** | oui |
| 10 | 85,6 % | 0,782 | **0,819** | oui |
| 20 | 70,2 % | 0,595 | **0,648** | **oui, nettement** |
| 30 | 59,8 % | 0,436 | 0,517 | à la limite |
| 40 | 47,1 % | 0,329 | 0,400 | non démontré |
| 60 | 30,6 % | 0,169 | 0,237 | non démontré |
| 100 | 13,5 % | 0,034 | 0,084 | non démontré |
| 120 | 7,9 % | −0,009 | 0,035 | non démontré |

**Ce qu'on retient : 20 qubits intriqués tous ensemble, de façon sûre.** 30 qubits sont à la limite : à 30, F dépasse 0,5 de moins de 3 écarts-types.

Au-delà, chaque qubit ajouté apporte son lot d'erreurs, et la cohérence s'éteint. Ce ne sont pas des erreurs de programme : c'est **la limite actuelle de la puce** sans correction d'erreurs. Ces 20 qubits sont dessinés en or au centre de l'affiche.

**Ce que ça ne prouve pas.**
- F ≈ (P + C)/2 est l'estimation courante. Une mesure rigoureuse demanderait 2n réglages de phase pour chaque taille.
- Aucune correction des erreurs de lecture n'est appliquée. Avec cette correction, les chiffres seraient un peu meilleurs.
- Des équipes ont publié des états GHZ plus grands, avec des techniques plus élaborées. Le chiffre de 20 est celui de *cette* méthode simple, et ne représente pas un record de la machine.

## 4. La téléportation quantique

**Programme :** `teleportation.py`.

**L'idée.** On veut faire passer l'état d'un qubit q0 sur un autre qubit, q2, **sans déplacer q0**.
1. Alice et Bob partagent une paire intriquée : q1 chez Alice, q2 chez Bob.
2. Alice fait une mesure commune de q0 et q1 (la « mesure de Bell »). Elle obtient deux bits classiques.
3. **Pendant que le circuit tourne**, la puce lit ces deux bits et applique à q2 une correction (X, Z, les deux, ou rien). C'est un circuit « dynamique » : la suite du calcul dépend d'une mesure faite en cours de route.
4. q2 est alors dans l'état de départ de q0. Quant à q0, la mesure l'a détruit : on ne copie pas un état quantique, on le **transfère**.

Pour vérifier, on défait la préparation sur q2 : une téléportation parfaite donne alors 0 à chaque tir. On téléporte 6 états différents (|0⟩, |1⟩, |+⟩, |−⟩, |+i⟩, |−i⟩).

**Le résultat** : ibm_kingston, 29/11/2026, job `dc63lg5hdvas73brta50`, 4 000 tirs par état.

| | \|0⟩ | \|1⟩ | \|+⟩ | \|−⟩ | \|+i⟩ | \|−i⟩ | **Moyenne** |
|---|---|---|---|---|---|---|---|
| **Avec les corrections** | 94,1 | 94,2 | 95,7 | 94,7 | 93,8 | 93,8 | **94,4 %** |
| Sans les corrections (contrôle) | 49,9 | 51,2 | 50,7 | 50,1 | 50,5 | 48,6 | 50,2 % |
| Limite sans intrication | | | | | | | 66,7 % |

- La fidélité de **94,4 %** dépasse nettement les **66,7 %**, le maximum atteignable sans intrication.
- Le contrôle sans corrections retombe bien au hasard, environ 50 % : sans les deux bits d'Alice, Bob n'a rien d'utilisable.

**Ce que ça ne prouve pas.** Rien ne va plus vite que la lumière : Bob doit attendre les deux bits classiques d'Alice. Ici, les trois qubits sont voisins sur la même puce. La difficulté démontrée est de savoir **mesurer puis corriger en cours de calcul**, ce que peu de machines faisaient il y a quelques années.

## 5. La correction d'erreurs

**Programme :** `correction_erreurs.py`.

**L'idée.** C'est la question centrale de l'informatique quantique aujourd'hui. Les qubits se trompent souvent, et sans correction aucun long calcul n'est possible. Le code le plus simple est le **code de répétition** :
1. **Recopier.** On recopie le bit sur d qubits « de données » : 0 devient 000…0, et 1 devient 111…1.
2. **Surveiller.** Entre deux qubits de données voisins, un qubit « vigie » vérifie à chaque tour qu'ils sont encore d'accord, **sans lire leur valeur**. Il le fait avec deux portes, puis une mesure en cours de circuit, puis une remise à zéro.
3. **Voter.** À la fin, on lit les données et on vote à la **majorité**.

La vraie question est la suivante : **quand on ajoute des qubits, l'erreur baisse-t-elle ?** Ce n'est pas garanti, car chaque qubit ajouté apporte aussi ses propres erreurs. Si l'erreur baisse, on dit que la puce est « sous le seuil » pour ce code.

**Le résultat** : ibm_kingston, 29/11/2026, job `dc63m4ts2omc738hg6k0`. Il y a 3 tours de vigie, et 8 000 tirs par taille (4 000 avec le bit 0, 4 000 avec le bit 1).

| d (qubits de données) | Qubits utilisés | Erreur d'un qubit seul | **Erreur après le vote** |
|---|---|---|---|
| 3 | 5 | 3,2 % | **0,44 %** |
| 5 | 9 | 5,6 % | **0,46 %** |
| 7 | 13 | 4,2 % | **0,04 %** (3 tirs faux sur 8 000) |
| 9 | 17 | 4,5 % | **aucune erreur** (moins de 0,04 %) |
| 11 | 21 | 5,1 % | **aucune erreur** (moins de 0,04 %) |

« Moins de 0,04 % » applique la règle de trois : quand aucune erreur n'apparaît sur 8 000 tirs, l'erreur vraie est probablement inférieure à 3 / 8 000.

Un qubit seul se trompe environ **une fois sur vingt**. Avec 9 ou 11 qubits qui se surveillent, **aucune** erreur n'apparaît sur 8 000 tirs. La protection progresse bien quand on ajoute des qubits : **pour ce code, la puce est sous le seuil**.

**Ce que ça ne prouve pas.**
- Ce code ne corrige que les erreurs de « bascule » (un 0 qui devient 1, ou l'inverse).
- Un vrai ordinateur quantique doit aussi corriger les erreurs de **phase**, qui n'existent pas en informatique classique. Il lui faut un code plus complet, comme le code de surface, qui demande beaucoup plus de qubits.
- Ici, la majorité n'utilise pas les mesures des vigies. Elles servent à faire travailler le code (environ 5 % d'alertes par vigie et par tour) et à montrer qu'il résiste malgré ce travail.

## 6. Grover : trouver une aiguille en amplifiant

**Programme :** `grover_jumeaux.py`.

**L'idée.**
- On cherche, parmi les nombres de 0 à 31, ceux qui sont des « jumeaux » : p et p + 2 sont tous deux premiers. Il y en a 5 : 3, 5, 11, 17 et 29.
- Au hasard, on tombe dessus **15,6 %** du temps.
- L'algorithme de Grover **amplifie** leurs chances par interférence. Après un tour, une puce parfaite les trouve **88 %** du temps.
- Si l'on continue, l'amplitude « dépasse » et retombe. Cette montée puis cette descente sont une signature que le bruit ne sait pas imiter.

**Le résultat** : ibm_fez, 29/11/2026, job `dc5t1rls2omc738h89h0`.

| Tours de Grover | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| Puce parfaite | 15,6 % | 88,1 % | 80,2 % | 8,6 % |
| **Vraie puce** | 15,8 % | **50,8 %** | 36,0 % | 22,0 % |

L'amplification au premier tour est nette : on passe de 15,6 % à 50,8 %. Ensuite, le bruit l'emporte. Le circuit à 3 tours compte 306 portes à deux qubits, ce qui est beaucoup pour une puce sans correction.

**Ce que ça ne prouve pas.** « L'oracle » qui reconnaît un jumeau est construit à partir de la liste des jumeaux, calculée à l'avance. La puce ne découvre rien sur les nombres premiers : elle **montre l'amplification**.

## 7. La transformée de Fourier et le défaut de la puce

**Programmes :** `fourier_jumeaux.py` (écrit par Fable 5.2 pour le dépôt Riemann_Other_Ways) et `diagnostic_fourier.py`.

**L'idée.**
- Après un tour de Grover, on applique une **transformée de Fourier quantique**. Elle ne lit plus les nombres eux-mêmes, mais leurs **régularités** : les écarts entre jumeaux sont presque tous des multiples de 6.
- La mesure doit donc se concentrer sur les « fréquences » k = 5, 11, 21 et 27, les plus proches de 1/6, 1/3, 2/3 et 5/6.
- Deux contrôles servent de comparaison :
  - un ensemble d'une autre régularité (1, 5, 9, 13, 17, qui sont tous de la forme « 1 modulo 4 »), dont les pics doivent se déplacer en k = 8 et 24 ;
  - un ensemble sans régularité.

**Le résultat** : ibm_fez, 29/11/2026, 100 200 tirs par circuit en 6 lots. Le fichier est `fourier_vraie_100k_cumul_2026-11-29.json`.

| Circuit | Pics 5, 11, 21, 27 | Pics 8, 24 |
|---|---|---|
| Jumeaux | **15,3 %** | 4,7 % |
| Autre régularité | 4,6 % | **15,5 %** |
| Sans régularité | 7,8 % | 5,4 % |
| Hasard | 12,5 % | 6,2 % |

Les pics sont là où ils doivent être, et se déplacent avec la régularité. C'est l'anneau de l'affiche.

**Une énigme, puis sa solution.** Sur la vraie puce, les fréquences k ≥ 16 sortaient trop souvent, dans les trois circuits, même sans régularité. Était-ce la **lecture** des qubits, ou les **portes** du calcul ?

`diagnostic_fourier.py` tranche avec une astuce :
1. on refait chaque circuit en inversant tous les bits juste avant la mesure, puis on les ré-inverse à la lecture ;
2. le calcul est le même, mais la puce doit lire l'inverse ;
3. une erreur de **lecture** change alors de sens, tandis qu'une erreur de **portes** reste identique.

Le test a tourné sur ibm_kingston le 29/11/2026, job `dc63mduq4uuc73ab1p60`, avec 10 000 tirs par circuit.

| Circuit des jumeaux, qubit lu en position 0 à 4 | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| Excès de « 1 » dû à la **lecture** (points de %) | −1,1 | −0,9 | −0,8 | 0,0 | −0,9 |
| Excès de « 1 » dû aux **portes** (points de %) | **+11,9** | **+8,9** | **+6,2** | **+10,0** | **+4,2** |
| Part des k ≥ 16 : puce parfaite / mesurée / mesurée avec bits inversés | 31,2 % / 42,0 % / 44,2 % | | | | |

**Verdict : ce sont les portes, pas la lecture.** Le calcul de Fourier compte 130 portes à deux qubits, et leurs erreurs poussent chaque qubit vers un mélange 50/50.

Or, dans ce circuit, une puce parfaite donne surtout des 0 : la fréquence k = 0 est la plus probable. Le bruit **ajoute donc des 1**. Et un 1 sur le premier qubit lu signifie précisément « k ≥ 16 ».

La dissymétrie n'est donc pas un défaut caché d'un qubit particulier. C'est **la signature ordinaire du bruit** sur ce circuit. Le simulateur qui imite le bruit d'ibm_fez la reproduit d'ailleurs aussi : 39 % de k ≥ 16, au lieu de 31 %.

## 8. Le budget : ce que tout cela a coûté

Le plan gratuit d'IBM Quantum donne 10 minutes de puce par mois. Pour toutes les expériences de ce dépôt :

Le temps de chaque expérience est calculé d'après le temps restant affiché par le compte avant et après chaque envoi :

| Expérience | Temps de puce |
|---|---|
| Bell | environ 19 s |
| Shor (a = 7 et a = 11), puis le cassage de la clé RSA | environ 10 s |
| Grover | environ 7 s |
| Fourier (4 000, 16 000, puis 100 200 tirs) | environ 146 s |
| Téléportation | 15 s |
| Mermin | 32 s |
| Correction d'erreurs | 13 s |
| Diagnostic de Fourier | 18 s |
| GHZ (5 à 120 qubits) | 23 s |
| **Total** | **environ 4 min 45 s, 0 €** |

**Garde-fous de chaque programme :**
- il vérifie que le compte est bien sur le plan gratuit (`open` / `free`), sinon il s'arrête ;
- il refuse d'envoyer s'il reste moins de 3 minutes gratuites ;
- il plafonne chaque envoi à 60 s ;
- il demande `--oui` sur la ligne de commande avant d'utiliser la vraie puce.

**Avant toute vraie puce, toujours le simulateur.** Chaque programme a un mode `--simu`, gratuit et sans compte. Il simule une puce parfaite, puis une puce qui imite le bruit d'ibm_fez. Le simulateur a d'ailleurs permis de repérer un piège : envoyés ensemble, des circuits avec et sans corrections en cours de route étaient mal calculés par Qiskit Aer. On les simule donc un par un.
