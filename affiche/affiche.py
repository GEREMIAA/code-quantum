#!/usr/bin/env python3
"""Dessine l'affiche « La puce quantique » à partir des résultats de la vraie puce (dossier resultats/).

  python affiche/affiche.py            -> affiche/affiche.html (l'affiche, en SVG dans une page)
  puis rendu PNG avec Firefox sans fenêtre :
  firefox --headless --no-remote --profile <dossier vide> --window-size=2400,2800 \
          --screenshot affiche_quantique.png affiche/affiche.html

Tout ce qui est tracé vient des fichiers JSON des essais : rien n'est dessiné « à la main ».
"""
import glob
import json
import math
import os
import random

ICI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ICI, "..", "resultats")
W, H = 2400, 2800
CX, CY = 1200, 1230
OR, OR2, BLEU, ORANGE, VIOLET, GRIS = "#f1d27a", "#c9a54a", "#7fb0ff", "#ff9a6a", "#b9a7ff", "#8b93a8"


def dernier(motif):
    f = sorted(glob.glob(os.path.join(RES, motif)))
    return json.load(open(f[-1])) if f else None


def fr(x, n=1):
    return f"{x:.{n}f}".replace(".", ",")


def polaire(r, a_deg):
    a = math.radians(a_deg - 90)
    return CX + r * math.cos(a), CY + r * math.sin(a)


# ------------------------------------------------------------------ données
def donnees():
    d = {}
    b = json.load(open(os.path.join(RES, "bell_vraie_2026-11-28_23h12.json")))
    d["bell"] = b["S_brut"], b["sigma"]
    m = dernier("mermin_vraie_*.json")
    d["mermin"] = {int(n): v["M"] for n, v in m["res"].items()} if m else None
    g = dernier("ghz_vraie_*.json")
    d["ghz"] = g["res"] if g else None
    t = dernier("teleportation_vraie_*.json")
    if t:
        avec = [o["fidelite"] for o in t["res"] if o["corrections"]]
        sans = [o["fidelite"] for o in t["res"] if not o["corrections"]]
        d["tele"] = sum(avec) / len(avec), sum(sans) / len(sans)
    gr = json.load(open(os.path.join(RES, "grover_vraie_2026-11-29_08h14.json")))
    d["grover"] = [(o["p_jumeaux"], o["theorie"]) for o in gr["res"]]
    rsa = dernier("rsa15_vraie_*.json")
    d["rsa"] = rsa["vraie"], rsa["eve"]["message_dechiffre"]
    fc = json.load(open(os.path.join(RES, "fourier_vraie_100k_cumul_2026-11-29.json")))
    j = fc["cumul"][0]
    tot = sum(j["comptes"].values())
    d["fourier"] = [j["comptes"][str(k)] / tot for k in range(32)], j["prediction_parfaite"], tot
    dg = dernier("diagnostic_fourier_vraie_*.json")
    d["diag"] = dg["res"] if dg else None
    c = dernier("correction_erreurs_vraie_*.json") or dernier("correction_vraie_*.json")
    d["corr"] = c["res"] if c else None
    return d


def sigma_F(o, tirs=4000):
    return 0.5 * math.sqrt(o["P"] * (1 - o["P"]) / tirs + (1 - o["C"] ** 2) / tirs)


def sur(o):
    """intrication des n qubits retenue seulement si F dépasse 0,5 de plus de 3 écarts-types"""
    return o["F"] - 3 * sigma_F(o) > 0.5


# ------------------------------------------------------------------ la puce (heavy-hex d'ibm_fez)
def puce():
    from qiskit_ibm_runtime.fake_provider import FakeFez
    cm = FakeFez().configuration().coupling_map
    aretes = {(min(a, b), max(a, b)) for a, b in cm}
    voisins = {}
    for a, b in aretes:
        voisins.setdefault(a, []).append(b)
        voisins.setdefault(b, []).append(a)
    pos = {}
    for q in range(156):
        r, i = divmod(q, 20)
        if i < 16:
            pos[q] = (i, 2 * r)
    for q in range(156):
        if q not in pos:
            cols = [pos[v][0] for v in voisins[q] if v in pos]
            ys = [pos[v][1] for v in voisins[q] if v in pos]
            pos[q] = (sum(cols) / len(cols), sum(ys) / len(ys))
    return pos, aretes


def svg_puce(ghz):
    pos, aretes = puce()
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    larg, haut = max(xs) - min(xs), max(ys) - min(ys)
    pas = 640 / max(larg, haut)
    x0, y0 = CX - larg * pas / 2, CY - haut * pas / 2 - 10

    def P(q):
        return x0 + (pos[q][0] - min(xs)) * pas, y0 + (pos[q][1] - min(ys)) * pas
    meilleur = None
    if ghz:
        ok = [o for o in ghz if sur(o)]
        meilleur = max(ok, key=lambda o: o["n"]) if ok else None
    dores = set(meilleur["qubits"]) if meilleur else set()
    s = ['<g id="puce">']
    for a, b in sorted(aretes):
        (xa, ya), (xb, yb) = P(a), P(b)
        dor = a in dores and b in dores
        s.append(f'<line x1="{xa:.1f}" y1="{ya:.1f}" x2="{xb:.1f}" y2="{yb:.1f}" stroke="{OR if dor else "#3a4566"}" '
                 f'stroke-width="{3 if dor else 1.6}" opacity="{0.95 if dor else 0.8}"/>')
    for q in range(156):
        x, y = P(q)
        if q in dores:
            s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7.5" fill="{OR}" filter="url(#lueur)"/>')
        else:
            s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#5d6b93"/>')
    s.append("</g>")
    return "\n".join(s), meilleur


# ------------------------------------------------------------------ petits graphiques des maisons
def cadre(x, y, w, h):
    return f'<line x1="{x}" y1="{y + h}" x2="{x + w}" y2="{y + h}" stroke="{OR2}" stroke-width="1.2" opacity=".6"/>'


def barres(x, y, w, h, vals, vmax, couleurs, largeur=0.6):
    n = len(vals)
    s = []
    for i, v in enumerate(vals):
        bw = w / n * largeur
        bx = x + (i + 0.5) * w / n - bw / 2
        bh = h * max(0, min(v, vmax)) / vmax
        s.append(f'<rect x="{bx:.1f}" y="{y + h - bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2" '
                 f'fill="{couleurs[i % len(couleurs)]}"/>')
    return "".join(s)


def ligne_h(x, y, w, h, v, vmax, coul, pointille=True):
    yy = y + h - h * v / vmax
    return (f'<line x1="{x}" y1="{yy:.1f}" x2="{x + w}" y2="{yy:.1f}" stroke="{coul}" stroke-width="1.6" '
            f'{"stroke-dasharray=\"5 4\"" if pointille else ""}/>')


def courbe(x, y, w, h, pts, xmin, xmax, vmin, vmax, coul, epais=2.4, points=True):
    c = [(x + w * (a - xmin) / (xmax - xmin), y + h - h * (b - vmin) / (vmax - vmin)) for a, b in pts]
    s = f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in c)}" fill="none" stroke="{coul}" stroke-width="{epais}"/>'
    if points:
        s += "".join(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="4" fill="{coul}"/>' for a, b in c)
    return s


def maison(i, titre, chiffre, sous, graphe):
    """maison i (0 = en haut, sens horaire) : titre, petit graphique, grand chiffre"""
    a = i * 45 + 22.5
    x, y = polaire(860, a)
    s = [f'<g transform="translate({x:.1f},{y:.1f})">',
         f'<text y="-92" class="maison">{titre}</text>',
         f'<g transform="translate(-105,-72)">{graphe}</g>',
         f'<text y="88" class="chiffre">{chiffre}</text>',
         f'<text y="118" class="sous">{sous}</text>', "</g>"]
    return "\n".join(s)


def maisons(d):
    W_, H_ = 210, 105
    out = []
    # 0 Bell
    S, sig = d["bell"]
    g = cadre(0, 0, W_, H_) + barres(0, 0, W_, H_, [S], 3, [OR], 0.35) + ligne_h(0, 0, W_, H_, 2, 3, BLEU) \
        + ligne_h(0, 0, W_, H_, 2 * math.sqrt(2), 3, OR2)
    out.append(maison(0, "BELL", f"S = {fr(S, 2)}", "classique ≤ 2 · quantique ≤ 2,83", g))
    # 1 Mermin
    if d["mermin"]:
        cl = {3: 2, 4: 4, 5: 4}
        vals, cols = [], []
        for n in (3, 4, 5):
            vals += [cl[n], d["mermin"][n]]
            cols += ["#4a5a86", OR]
        g = cadre(0, 0, W_, H_) + barres(0, 0, W_, H_, vals, 16, cols, 0.75)
        out.append(maison(1, "MERMIN", f"M₅ = {fr(d['mermin'][5], 1)}", "3, 4, 5 qubits · classique ≤ 4", g))
    # 2 GHZ
    if d["ghz"]:
        pts = [(o["n"], max(0, o["F"])) for o in d["ghz"]]
        g = cadre(0, 0, W_, H_) + ligne_h(0, 0, W_, H_, 0.5, 1, BLEU) + courbe(0, 0, W_, H_, pts, 0, 125, 0, 1, OR)
        ok = [o["n"] for o in d["ghz"] if sur(o)]
        lim = [o["n"] for o in d["ghz"] if o["F"] > 0.5 and not sur(o)]
        out.append(maison(2, "GHZ", f"{max(ok) if ok else '—'} qubits intriqués",
                          f"{max(lim)} à la limite · fidélité > 0,5" if lim else "fidélité > 0,5", g))
    # 3 Téléportation
    if d.get("tele"):
        av, sa = d["tele"]
        g = cadre(0, 0, W_, H_) + barres(0, 0, W_, H_, [av, sa], 1, [OR, "#4a5a86"], 0.45) \
            + ligne_h(0, 0, W_, H_, 2 / 3, 1, BLEU)
        out.append(maison(3, "TÉLÉPORTATION", f"{fr(100 * av)} %", "fidélité · limite classique 66,7 %", g))
    # 4 Correction d'erreurs (échelle logarithmique ; 0 erreur vue → borne « < 3 / tirs », règle de trois)
    if d["corr"]:
        ds = sorted({o["d"] for o in d["corr"]})
        tirs = {dd: sum(o["tirs"] for o in d["corr"] if o["d"] == dd) for dd in ds}
        lg = [(dd, sum(o["erreur_logique"] for o in d["corr"] if o["d"] == dd) / 2) for dd in ds]
        ph = [(dd, sum(o["erreur_physique"] for o in d["corr"] if o["d"] == dd) / 2) for dd in ds]
        plancher = {dd: 3 / tirs[dd] for dd in ds}
        L = lambda v, dd: math.log10(max(v, plancher[dd]))
        g = cadre(0, 0, W_, H_) + courbe(0, 0, W_, H_, [(dd, L(v, dd)) for dd, v in ph], 2, 12, -4, -1, BLEU, 1.8) \
            + courbe(0, 0, W_, H_, [(dd, L(v, dd)) for dd, v in lg], 2, 12, -4, -1, OR)
        dd, v = lg[-1]
        chiffre = f"{fr(100 * v, 2)} %" if v > 0 else f"< {fr(100 * plancher[dd], 2)} %"
        out.append(maison(4, "CORRECTION", chiffre,
                          f"erreur à {dd} qubits · un seul : {fr(100 * ph[-1][1], 1)} %", g))
    # 5 Grover
    pts = [(i, v) for i, (v, _) in enumerate(d["grover"])]
    th = [(i, t) for i, (_, t) in enumerate(d["grover"])]
    g = cadre(0, 0, W_, H_) + courbe(0, 0, W_, H_, th, -0.2, 3.2, 0, 1, "#4a5a86", 1.6) \
        + courbe(0, 0, W_, H_, pts, -0.2, 3.2, 0, 1, OR)
    out.append(maison(5, "GROVER", f"{fr(100 * d['grover'][1][0])} %", "jumeaux trouvés en 1 tour · hasard 15,6 %", g))
    # 6 Shor / RSA
    a7 = d["rsa"][0][0]
    vals = [a7["comptes"][str(m)] / a7["tirs"] for m in range(8)]
    g = cadre(0, 0, W_, H_) + barres(0, 0, W_, H_, vals, 0.3, ["#4a5a86", "#4a5a86", OR, "#4a5a86", "#4a5a86", "#4a5a86", OR, "#4a5a86"], 0.7)
    out.append(maison(6, "SHOR", "15 = 3 × 5", f"clé RSA cassée : « {d['rsa'][1]} »", g))
    # 7 Diagnostic
    if d["diag"]:
        c = d["diag"]["circuits"][0]
        lect, port = c["part_lecture"], c["part_portes"]
        vals, cols = [], []
        for q in range(5):
            vals += [abs(lect[q]), abs(port[q])]
            cols += [BLEU, OR]
        vmax = max(vals) * 1.1 or 1
        g = cadre(0, 0, W_, H_) + barres(0, 0, W_, H_, vals, vmax, cols, 0.8)
        out.append(maison(7, "LE DÉFAUT", "les portes", "plus que la lecture (5 qubits)" if sum(map(abs, port)) > sum(map(abs, lect))
                          else "la lecture", g))
    return "\n".join(out)


# ------------------------------------------------------------------ anneau de Fourier
def anneau_fourier(d):
    mes, par, tot = d["fourier"]
    s = []
    r0, rmax = 565, 690
    vmax = 0.22
    for k in range(32):
        a = k * 360 / 32
        # échelle racine : k = 0 (≈ 21 %) ne doit pas écraser les autres
        L = (rmax - r0) * math.sqrt(mes[k] / vmax)
        Lp = (rmax - r0) * math.sqrt(par[k] / vmax)
        x1, y1 = polaire(r0, a)
        x2, y2 = polaire(r0 + L, a)
        pic = k in (5, 11, 21, 27)
        s.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{OR if pic else BLEU}" '
                 f'stroke-width="{15 if pic else 10}" stroke-linecap="round" opacity="{1 if pic else 0.8}"/>')
        xp, yp = polaire(r0 + Lp, a)
        s.append(f'<circle cx="{xp:.1f}" cy="{yp:.1f}" r="4.5" fill="none" stroke="#e9e3cf" stroke-width="1.6"/>')
        xt, yt = polaire(r0 - 22, a)
        s.append(f'<text x="{xt:.1f}" y="{yt + 5:.1f}" class="k">{k}</text>')
    return "\n".join(s)


# ------------------------------------------------------------------ l'affiche
def ciel():
    rng = random.Random(7)
    s = []
    for _ in range(900):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        if math.hypot(x - CX, y - CY) < 1150 and y < 2350:
            continue
        r = rng.choice([0.8, 1, 1.2, 1.6, 2.2])
        s.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#f5e2a8" opacity="{rng.uniform(.25, .9):.2f}"/>')
    # paires intriquées : étoiles doubles reliées
    for _ in range(26):
        x, y = rng.uniform(40, W - 40), rng.uniform(40, H - 40)
        if math.hypot(x - CX, y - CY) < 1170 and y < 2350:
            continue
        a = rng.uniform(0, math.pi)
        dx, dy = 9 * math.cos(a), 9 * math.sin(a)
        s.append(f'<line x1="{x - dx:.0f}" y1="{y - dy:.0f}" x2="{x + dx:.0f}" y2="{y + dy:.0f}" stroke="#f5e2a8" stroke-width=".8" opacity=".5"/>'
                 f'<circle cx="{x - dx:.0f}" cy="{y - dy:.0f}" r="2.2" fill="{OR}"/><circle cx="{x + dx:.0f}" cy="{y + dy:.0f}" r="2.2" fill="{OR}"/>')
    return "\n".join(s)


def graduations():
    s = []
    for i in range(360):
        r1 = 1090
        r2 = 1090 - (14 if i % 10 == 0 else 7)
        x1, y1 = polaire(r1, i)
        x2, y2 = polaire(r2, i)
        s.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{OR2}" stroke-width="1" opacity=".7"/>')
    for i in range(8):
        x1, y1 = polaire(700, i * 45)
        x2, y2 = polaire(1010, i * 45)
        s.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{OR2}" stroke-width="1.6"/>')
    return "\n".join(s)


def affiche():
    d = donnees()
    p, meilleur = svg_puce(d["ghz"])
    n_or = meilleur["n"] if meilleur else 0
    haut = f"M {CX - 1050},{CY} A 1050,1050 0 0 1 {CX + 1050},{CY}"
    bas = f"M {CX - 1070},{CY} A 1070,1070 0 0 0 {CX + 1070},{CY}"
    haut_f = f"M {CX - 715},{CY} A 715,715 0 0 1 {CX + 715},{CY}"
    leg = [
        "Au centre, la puce : ses 156 qubits et leurs liaisons ; en or, les "
        + (f"{n_or} qubits intriqués tous ensemble (état GHZ)." if n_or else "qubits intriqués (état GHZ)."),
        f"L'anneau : la transformée de Fourier des nombres premiers jumeaux, mesurée sur {d['fourier'][2]:,} tirs ".replace(",", " ")
        + "(barres) et prévue pour une puce parfaite (cercles).",
        "Les huit maisons : huit expériences sur une vraie puce, avec leur résultat. En or la mesure, en bleu la limite classique ou le hasard.",
        "Le ciel : des étoiles doubles, comme des paires intriquées. Rien n'est dessiné à la main : tout vient des fichiers de résultats.",
    ]
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cinzel:wght@400;600&family=Lora:ital,wght@0,400;1,400&display=swap">
<style>
html,body{{margin:0;background:#070b1c}}
svg{{display:block}}
.titre-anneau{{font-family:Cinzel,serif;font-size:58px;letter-spacing:8px;fill:{OR}}}
.maison{{font-family:Cinzel,serif;font-size:30px;letter-spacing:4px;fill:{OR};text-anchor:middle}}
.chiffre{{font-family:Lora,serif;font-size:42px;fill:#f6edd2;text-anchor:middle}}
.sous{{font-family:Lora,serif;font-style:italic;font-size:19px;fill:#c9c3ae;text-anchor:middle}}
.k{{font-family:Lora,serif;font-size:15px;fill:#9aa3bd;text-anchor:middle}}
.petit{{font-family:Lora,serif;font-style:italic;font-size:24px;fill:{BLEU};letter-spacing:3px}}
.grand-titre{{font-family:Cinzel,serif;font-size:84px;fill:{OR};text-anchor:middle;letter-spacing:4px}}
.legende{{font-family:Lora,serif;font-style:italic;font-size:26px;fill:#d8d2bd;text-anchor:middle}}
</style></head><body>
<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
 <radialGradient id="fond" cx="50%" cy="44%" r="70%"><stop offset="0" stop-color="#131a36"/><stop offset="1" stop-color="#060914"/></radialGradient>
 <filter id="lueur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
 <path id="haut" d="{haut}"/><path id="bas" d="{bas}"/><path id="hautf" d="{haut_f}"/>
</defs>
<rect width="{W}" height="{H}" fill="url(#fond)"/>
{ciel()}
<circle cx="{CX}" cy="{CY}" r="1130" fill="#0a0f24" stroke="{OR}" stroke-width="5" filter="url(#lueur)"/>
<circle cx="{CX}" cy="{CY}" r="1095" fill="none" stroke="{OR2}" stroke-width="1.5"/>
<circle cx="{CX}" cy="{CY}" r="1010" fill="none" stroke="{OR2}" stroke-width="2"/>
<circle cx="{CX}" cy="{CY}" r="700" fill="none" stroke="{OR2}" stroke-width="1.6"/>
<circle cx="{CX}" cy="{CY}" r="535" fill="#0b1128" stroke="{OR2}" stroke-width="1.6"/>
{graduations()}
<text class="titre-anneau"><textPath href="#haut" startOffset="50%" text-anchor="middle">HUIT EXPÉRIENCES SUR UNE VRAIE PUCE</textPath></text>
<text class="titre-anneau" style="font-size:46px"><textPath href="#bas" startOffset="50%" text-anchor="middle">156 QUBITS · PLAN GRATUIT · NOVEMBRE 2026</textPath></text>
<text class="petit"><textPath href="#hautf" startOffset="50%" text-anchor="middle">la musique des jumeaux</textPath></text>
{anneau_fourier(d)}
{maisons(d)}
{p}
<g font-family="Cinzel,serif" fill="{OR}" text-anchor="middle">
 <text x="{CX}" y="{CY + 400}" font-size="26" letter-spacing="3">{f"EN OR : {n_or} QUBITS INTRIQUÉS ENSEMBLE" if n_or else "LA PUCE : 156 QUBITS"}</text>
</g>
<text x="{CX}" y="2500" class="grand-titre">LA PUCE QUANTIQUE</text>
<line x1="{CX - 620}" y1="2545" x2="{CX - 40}" y2="2545" stroke="{OR2}" stroke-width="2"/>
<line x1="{CX + 40}" y1="2545" x2="{CX + 620}" y2="2545" stroke="{OR2}" stroke-width="2"/>
<path d="M {CX},{2531} l 7,14 l -7,14 l -7,-14 z" fill="{OR}"/>
{"".join(f'<text x="{CX}" y="{2610 + 44 * i}" class="legende">{t}</text>' for i, t in enumerate(leg))}
</svg></body></html>"""


if __name__ == "__main__":
    open(os.path.join(ICI, "affiche.html"), "w").write(affiche())
    print("affiche/affiche.html écrit")
