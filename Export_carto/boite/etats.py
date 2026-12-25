# -*- coding: utf-8 -*-
"""etat : photographie le plan calculé.  deformation : compare le plan actuel à une photographie.
À faire avant et après chaque raccord : si un dessin s'étire de plus de quelques %, le raccord cache une faute."""
import math, os, shutil, sys
from .commun import ecrire_csv, lancer as therion, source, table


def exporter(P, dossier):
    corps = "source \"%s\"\nlayout l\n  cs EPSG:%d\nendlayout\nexport map -projection plan -fmt esri -layout l -o p\n" % (source(P, dossier), P.epsg)
    return therion(P, corps, ["p/lines2d.shp", "p/outline2d.shp"], dossier)


def lire(d):
    import numpy as np
    N = {r["_ID"]: (r["_NAME"], r["_SURVEY"] or "") for r in table(os.path.join(d, "p", "outline2d")).iterRecords()}
    D = {}
    for s in table(os.path.join(d, "p", "lines2d")).iterShapeRecords():
        if s.record["_TYPE"] == "centerline" or s.record["_SCRAP_ID"] not in N: continue
        D.setdefault(N[s.record["_SCRAP_ID"]], []).append(np.array(s.shape.points))
    return D


def reech(P, n=40):
    """ligne ramenée à n points régulièrement espacés (Therion n'échantillonne pas toujours pareil)"""
    import numpy as np
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; t = np.linspace(0, d[-1], n)
    return np.c_[np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])]


def lancer(P, args, cmd):
    nom = args[0] if args else "avant"
    d = os.path.join(P.sortie, "etats", nom)
    if cmd == "etat":
        if os.path.exists(d): shutil.rmtree(d)
        if exporter(P, d) is None: return
        print("État « %s » enregistré (%d dessins). Modifier le projet, puis lancer « deformation %s »." % (nom, len(lire(d)), nom)); return
    if not os.path.exists(os.path.join(d, "p")): sys.exit("État « %s » inconnu : lancer d'abord « etat %s »." % (nom, nom))
    import numpy as np
    c = os.path.join(P.tmp, "actuel")
    if exporter(P, c) is None: return
    A, B = lire(d), lire(c); R = []; diff = []
    for k in B:
        if k not in A: diff.append(k); continue
        if len(A[k]) != len(B[k]): diff.append(k); continue
        q = [(x, y) if len(x) == len(y) else (reech(x), reech(y)) for x, y in zip(A[k], B[k])]
        X, Y = np.vstack([x for x, _ in q]), np.vstack([y for _, y in q])
        a = np.concatenate([np.hypot(*np.diff(x, axis=0).T) for x, _ in q]); b = np.concatenate([np.hypot(*np.diff(y, axis=0).T) for _, y in q])
        g = a > .3; e = np.abs(b[g] / a[g] - 1) if g.any() else np.array([0.]); w = a[g] if g.any() else np.array([1.])
        G = np.c_[X - X.mean(0), np.ones(len(X))]; M = np.linalg.lstsq(G, Y - Y.mean(0), rcond=None)[0][:2].T
        dep = np.hypot(*(Y - X).T)
        R.append((k[0], k[1], 100 * float((e * w).sum() / w.sum()), 100 * float(np.percentile(e, 95)), float(dep.mean()), math.degrees(math.atan2(M[1, 0] - M[0, 1], M[0, 0] + M[1, 1]))))
    R.sort(key=lambda r: -r[2])
    f = os.path.join(P.sortie, "deformation.csv")
    ecrire_csv(f, ("dessin", "survey", "étirement moyen %", "étirement 95e centile %", "déplacement moyen m", "rotation °"), R)
    print("\nDéformation depuis l'état « %s » : %d dessins comparés" % (nom, len(R)))
    t = [r for r in R if r[2] > .5 or r[4] > .5]
    if not t: print("Aucun dessin déformé ni déplacé.")
    else:
        print("étir. moy.  95e cent.  déplacement  rotation   dessin")
        for r in t[:25]: print("%8.1f %% %8.1f %% %9.1f m %7.1f°   %s  (%s)%s" % (r[2], r[3], r[4], r[5], r[0], r[1].split(".")[0], "  <-- plié" if r[2] > 5 else ""))
    if diff: print("Dessins ajoutés ou trop modifiés pour être comparés :", ", ".join(k[0] for k in diff[:20]))
    print("Tableau :", f)
