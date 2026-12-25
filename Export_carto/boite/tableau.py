# -*- coding: utf-8 -*-
"""tableau : chiffres par cavité et par groupe (longueur, dénivelé, altitudes, années, équipes) et graphiques."""
import collections, math, os, re
from .commun import Modele, ecrire_csv


def chiffres(P, M=None):
    L = P.lu(); M = M or Modele(P)
    if not M.ok: return None
    A = {}
    def acc(k): return A.setdefault(k, dict(L=0., appr=0., dup=0., z=[], n=0, dates=set(), eq=collections.OrderedDict()))
    for v, (a, b, sv, dup, ap, *surf) in M.paires:
        if surf and surf[0] or v.v is None: continue
        cav = P.cavite(sv) or sv.split(".")[-2 if sv.count(".") else 0]; B = L.blocs[v.bloc]
        for k in ("total", ""), ("groupe", P.groupe(sv)), ("cavité", cav):
            if k[0] == "groupe" and not k[1]: continue
            x = acc(k); d = v.L or 0.
            if dup: x["dup"] += d
            else:
                x["L"] += d; x["n"] += 1
                if ap: x["appr"] += d
            x["z"] += [a[2], b[2]]
            y = B.date or ""; x["dates"] |= {int(q) for q in re.findall(r"\b(1[89]\d\d|20\d\d)\b", y)}
            for e in B.equipe: x["eq"][e] = x["eq"].get(e, 0) + d
    for s in L.entrees:
        if s in M.st:
            x = A.get(("cavité", P.cavite(s.split("@")[1])))
            if x: x.setdefault("ent", []).append(M.st[s][2])
            if x and P.groupe(s.split("@")[1]): A[("groupe", P.groupe(s.split("@")[1]))].setdefault("ent", []).append(M.st[s][2])
    return A


def lancer(P, args):
    M = Modele(P); A = chiffres(P, M)
    if A is None: return
    R = []
    ordre = {"cavité": 0, "groupe": 1, "total": 2}
    for (g, n), x in sorted(A.items(), key=lambda q: (ordre[q[0][0]], -q[1]["L"])):
        z = x["z"]; d = sorted(x["dates"]); e = x.get("ent")
        R.append((g, n or P.nom, x["L"], x["appr"], x["dup"], x["n"], max(z) - min(z), max(e) - min(z) if e else None, max(z), min(z), max(e) if e else None, "%d-%d" % (d[0], d[-1]) if len(d) > 1 else (d[0] if d else ""), ", ".join(sorted(x["eq"], key=lambda q: -x["eq"][q]))))
    f = os.path.join(P.sortie, "tableau.csv")
    ecrire_csv(f, ("niveau", "nom", "développement m", "dont approximatif m", "doublons non comptés m", "visées", "dénivelé total m", "profondeur sous l'entrée haute m", "altitude max", "altitude min", "entrée la plus haute", "années de levé", "topographes"), R)
    print("\n%-10s%-36s%10s%9s%10s%10s  %s" % ("", "", "dévelop.", "approx.", "dénivelé", "prof.", "années"))
    for r in R: print("%-10s%-36s%8.0f m%7.0f m%8.0f m%8s m  %s" % (r[0], r[1][:35], r[2], r[3], r[6], "%.0f" % r[7] if r[7] is not None else "?", r[11]))
    print("\nTableau :", f)
    graphiques(P, M, A)


def graphiques(P, M, A):
    import numpy as np, matplotlib
    matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#777"})
    G = [(a, b, s) for a, b, s, d, _ in M.legs if not d]; C = "#2f5d8a"
    # rose des directions (visées peu inclinées) et étagement des galeries
    az, w, zz, wz = [], [], [], []
    for a, b, s in G:
        h = math.hypot(b[0] - a[0], b[1] - a[1]); l = math.dist(a, b); p = abs(math.degrees(math.atan2(b[2] - a[2], h)))
        if p < 45 and h > 1:
            az.append(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 180); w.append(h)
        if p < 30 and l: zz.append((a[2] + b[2]) / 2); wz.append(l)
    fig = plt.figure(figsize=(9, 4.4)); ax = fig.add_subplot(121, projection="polar"); H, E = np.histogram(az, 18, (0, 180), weights=w)
    t = np.radians(E[:-1] + 5); ax.bar(np.r_[t, t + np.pi], np.r_[H, H] / max(1, sum(H)) * 100, np.radians(9.4), color=C); ax.set_theta_zero_location("N"); ax.set_theta_direction(-1)
    ax.set_thetagrids(range(0, 360, 45), ["N", "NE", "E", "SE", "S", "SO", "O", "NO"]); ax.tick_params(labelsize=8); ax.set_title("Direction des galeries\n(% de la longueur, pente < 45°)", fontsize=9.5)
    ax = fig.add_subplot(122)
    if zz:
        pas = 10 if max(zz) - min(zz) < 600 else 20; bn = np.arange(math.floor(min(zz) / pas) * pas, max(zz) + pas, pas); H, E = np.histogram(zz, bn, weights=wz); ax.barh(E[:-1] + pas / 2, H, pas * .88, color=C)
        ax.set_ylabel("altitude (m)"); ax.set_xlabel("longueur de galerie par tranche de %d m (m)" % pas); ax.set_title("Étagement des galeries (pente < 30°)", fontsize=9.5)
    fig.tight_layout(); f = os.path.join(P.sortie, "directions_et_etages.png"); fig.savefig(f, dpi=200); plt.close(fig); print("Graphiques :", f)
    # développement par cavité
    Q = sorted(((x["L"], x["appr"], n) for (g, n), x in A.items() if g == "cavité" and x["L"] > 0))[-30:]
    if len(Q) > 1:
        fig, ax = plt.subplots(figsize=(7, .9 + .26 * len(Q))); y = range(len(Q)); ax.barh(y, [q[0] - q[1] for q in Q], color=C, label="levé"); 
        if any(q[1] > 1 for q in Q): ax.barh(y, [q[1] for q in Q], left=[q[0] - q[1] for q in Q], color="#b9cbdc", label="approximatif"); ax.legend(frameon=False, loc="lower right")
        for i, q in enumerate(Q): ax.text(q[0], i, "  " + "{:,.0f} m".format(q[0]).replace(",", " "), va="center", fontsize=8)
        ax.set_yticks(list(y)); ax.set_yticklabels([q[2] for q in Q]); ax.set_xticks([]); ax.spines["bottom"].set_visible(False); ax.set_xlim(0, Q[-1][0] * 1.15); ax.set_title("Développement par cavité", fontsize=9.5, loc="left")
        fig.tight_layout(); f = os.path.join(P.sortie, "developpement.png"); fig.savefig(f, dpi=200); plt.close(fig); print("            ", f)
