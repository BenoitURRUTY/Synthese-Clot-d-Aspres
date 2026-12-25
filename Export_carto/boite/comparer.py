# -*- coding: utf-8 -*-
"""comparer : deux saisies de la même topo (ancienne et nouvelle, .th ; les autres formats passent d'abord
par l'onglet Conversion de SpeleoTools). Les visées sont appariées par noms de stations."""
import collections, math, os, sys
from .commun import Lecture, ecrire_csv


def lancer(P, args):
    if len(args) < 2: sys.exit("Donner deux fichiers .th : l'ancien puis le nouveau.")
    F = [a if os.path.exists(a) else os.path.join(P.racine, a) for a in args[:2]]
    for f in F:
        if not os.path.exists(f): sys.exit("Fichier introuvable : " + f)
        if not f.lower().endswith(".th"): sys.exit("Convertir d'abord %s en .th (onglet Conversion de SpeleoTools)." % os.path.basename(f))
    A, B = (Lecture(f).vraies() for f in F)
    nom = lambda s: s.split("@")[0].lower().lstrip("0") or "0"
    cle = lambda v: tuple(sorted((nom(v.de), nom(v.vers))))
    D = collections.defaultdict(list)
    for v in B: D[cle(v)].append(v)
    L = []; seuls = []; pris = 0
    for a in A:
        q = D.get(cle(a))
        if not q: seuls.append(a); continue
        b = q.pop(0); pris += 1
        if not a.v or not b.v: continue
        s = 1 if nom(a.de) == nom(b.de) else -1
        w = [s * x for x in b.v]; dl = (b.L or 0) - (a.L or 0)
        az = lambda v: math.degrees(math.atan2(v[0], v[1])) % 360
        da = (az(w) - az(a.v) + 180) % 360 - 180 if min(math.hypot(*w[:2]), math.hypot(*a.v[:2])) > .3 else 0.
        dp = math.degrees(math.asin(max(-1, min(1, w[2] / (b.L or 1))))) - (a.cl or 0) if b.L else 0.
        L.append((a, b, dl, da, dp, math.dist(a.v, w)))
    reste = [v for q in D.values() for v in q]
    print("\n%s : %d visées, %.0f m\n%s : %d visées, %.0f m" % (args[0], len(A), sum(v.L or 0 for v in A), args[1], len(B), sum(v.L or 0 for v in B)))
    print("%d visées communes, %d seulement dans l'ancien (%.0f m), %d seulement dans le nouveau (%.0f m)" % (pris, len(seuls), sum(v.L or 0 for v in seuls), len(reste), sum(v.L or 0 for v in reste)))
    if L:
        m = sorted(x[3] for x in L)[len(L) // 2]
        if abs(m) > .3: print("Rotation d'ensemble de %.1f° entre les deux (déclinaison comptée une fois de plus ou de moins ?)" % m)
        c = lambda s: s.split("@")[0]
        R = sorted(((c(a.de), c(a.vers), a.L, b.L, dl, a.az, da - m, dp, e, a.ligne, b.ligne) for a, b, dl, da, dp, e in L), key=lambda r: -max(abs(r[4]), abs(r[6]) * .05 * (r[2] or 0), abs(r[7]) * .05 * (r[2] or 0)))
        n = [r for r in R if abs(r[4]) > .3 or abs(r[6]) > 3 and (r[2] or 0) > 1 or abs(r[7]) > 3]
        print("%d visées diffèrent (plus de 0,3 m ou 3°) :" % len(n))
        for r in n[:25]: print("   %8s → %-8s longueur %6.2f → %6.2f   azimut %+7.1f°   pente %+6.1f°   lignes %s / %s" % (r[0], r[1], r[2] or 0, r[3] or 0, r[6], r[7], r[9], r[10]))
        f = os.path.join(P.sortie, "comparaison.csv")
        ecrire_csv(f, ("de", "vers", "longueur 1", "longueur 2", "diff. longueur", "azimut 1", "diff. azimut", "diff. pente", "écart m", "ligne 1", "ligne 2"), R); print("Tableau complet :", f)
