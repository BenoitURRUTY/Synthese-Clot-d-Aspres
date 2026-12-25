# -*- coding: utf-8 -*-
"""controle : cherche les erreurs de saisie et les oublis dans les données, sans rien modifier."""
import collections, math, os
from .commun import IGNORES, Modele, altitude_mnt, ecrire_csv, lire_mnt

# grandes familles, de la plus grave à la moins grave
GRAVE, VOIR, INFO = "1 à corriger", "2 à vérifier", "3 pour information"


def lancer(P, args):
    L = P.lu(); R = []; C = P.section("controle")

    def dit(niv, quoi, fic, lig, detail): R.append((niv, quoi, fic, lig, detail))
    for q, f, n, d in L.alertes: dit(GRAVE if "introuvable" in q else VOIR, q, f, n, d)

    # fichiers du dossier jamais appelés
    lus = {os.path.normcase(os.path.abspath(f)) for f in L.fichiers}
    for d, D, F in os.walk(P.racine):
        D[:] = [x for x in D if not IGNORES.search(os.path.relpath(os.path.join(d, x), P.racine))]
        for f in F:
            if not f.lower().endswith((".th", ".th2")): continue
            c = os.path.join(d, f)
            if os.path.normcase(os.path.abspath(c)) in lus or os.path.getsize(c) > 2e6: continue
            t = open(c, encoding="utf-8", errors="replace").read()
            n = t.count("\n") + 1
            if f.lower().endswith(".th") and "centerline" not in t and "centreline" not in t: continue
            if f.lower().endswith(".th2") and "scrap " not in t: continue
            dit(VOIR, "fichier jamais appelé par le projet", os.path.relpath(c, P.racine), "", "%d lignes" % n)

    # blocs : date, déclinaison
    sans = {}
    V = L.vraies(); par = collections.defaultdict(list)
    for v in V: par[v.bloc].append(v)
    for b, vs in par.items():
        B = L.blocs[b]; m = sum(v.L or 0 for v in vs)
        if any(v.az is not None for v in vs):
            if not B.date and B.declinaison is None: dit(VOIR, "ni date ni déclinaison (Therion prend 1988)", B.fichier, B.ligne, "%s, %.0f m" % (B.survey, m))
            if B.date and B.declinaison is not None: dit(INFO, "date et déclinaison données ensemble (la déclinaison l'emporte)", B.fichier, B.ligne, "%s : %s, %s" % (B.survey, B.date, B.declinaison))
        plat = [v for v in vs if (v.L or 0) > 2 and v.brut.get("clino", v.brut.get("backclino", v.brut.get("gradient", ""))) not in ("",) and abs(v.cl or 0) < 1e-6 and (v.v is not None)]
        q = sum(v.L for v in plat)
        if q > 40 and q > .5 * m: dit(VOIR, "série saisie sans dénivelé", B.fichier, B.ligne, "%s : %.0f m à plat sur %.0f m" % (B.survey, q, m))
        if not B.equipe: sans[B.fichier] = sans.get(B.fichier, 0) + m

    for f, m in sans.items(): dit(INFO, "équipe non notée", f, "", "%.0f m" % m)

    # visées
    vu = {}
    for v in V:
        t = "%s → %s" % (v.de.split("@")[0], v.vers.split("@")[0])
        if v.L is None and v.v is None: dit(GRAVE, "visée illisible ou sans longueur", v.fichier, v.ligne, t); continue
        if v.L == 0 and "diving" not in v.brut: dit(INFO, "visée de longueur nulle", v.fichier, v.ligne, t)
        if (v.L or 0) > 60 and abs(v.cl or 0) < 60: dit(VOIR, "visée très longue (> 60 m, peu inclinée)", v.fichier, v.ligne, "%s : %.1f m" % (t, v.L))
        for k in ("compass", "backcompass", "bearing"):
            try: x = float(v.brut.get(k, ""))
            except ValueError: continue
            if x > 360 and abs((v.az if k != "backcompass" else (v.az + 180) % 360) - x % 360) < .2 or x > 400:
                dit(GRAVE, "azimut > 360 en degrés : grades ?", v.fichier, v.ligne, "%s : %s" % (t, x))
        if v.cl is not None and abs(v.cl) > 90.01: dit(GRAVE, "pente > 90°", v.fichier, v.ligne, "%s : %.1f" % (t, v.cl))
        if v.de == v.vers: dit(GRAVE, "visée d'une station vers elle-même", v.fichier, v.ligne, t)
        k = tuple(sorted((v.de, v.vers)))
        if k in vu and v.v and vu[k].v:
            o = vu[k]; s = 1 if o.de == v.de else -1
            e = math.dist(v.v, [s * x for x in o.v])
            deux = "duplicate" in v.drap or "duplicate" in o.drap
            if e > max(.5, .05 * (v.L or 0)): dit(GRAVE, "même visée saisie deux fois avec des valeurs différentes", v.fichier, v.ligne, "%s : %.1f m d'écart avec la ligne %d de %s" % (t, e, o.ligne, os.path.basename(o.fichier)))
            elif not deux: dit(VOIR, "visée en double non marquée « duplicate » (longueur comptée deux fois)", v.fichier, v.ligne, t)
        else: vu[k] = v

    for d in recopiees(V): dit(GRAVE if d[0] else INFO, "série recopiée d'un autre fichier" + (" et comptée deux fois" if d[0] else " (marquée duplicate, donc sans effet)"), *d[1:])

    # compteur topofil : la valeur de départ doit reprendre la valeur d'arrivée précédente
    prec, sauts = None, collections.defaultdict(list)
    for sv, a, b, p, q, f, n in L.compteurs:
        if prec and prec[0] == sv and prec[2] == a:
            if 0 < prec[4] - p < 5000 and p > 50: dit(VOIR, "compteur topofil qui revient en arrière (chiffre mal lu ?)", f, n, "%s → %s : repart à %g après %g" % (a, b, p, prec[4]))
            elif p - prec[4] > 5: sauts[f].append((p - prec[4], n))
        if q < p: dit(INFO, "compteur topofil qui diminue (passage par zéro ?)", f, n, "%s → %s : %g → %g" % (a, b, p, q))
        prec = (sv, a, b, p, q)
    for f, s in sauts.items(): dit(INFO, "compteur topofil avec des sauts en avant (fil déroulé sans mesure)", f, max(s)[1], "%d sauts, le plus grand de %g" % (len(s), max(s)[0]))

    # entrées et points fixes
    bornes = {2154: (0, 1300000, 6000000, 7200000)}.get(P.epsg)
    for s, xyz, cs, f, n in L.fixes:
        if None in xyz or len(xyz) < 3: dit(GRAVE, "point fixe incomplet", f, n, s); continue
        if bornes and cs and "2154" in cs and not (bornes[0] < xyz[0] < bornes[1] and bornes[2] < xyz[1] < bornes[3]):
            dit(GRAVE, "coordonnées qui ne vont pas avec le système déclaré", f, n, "%s : %s" % (cs, s))
        if not cs: dit(VOIR, "point fixe sans système de coordonnées dans le bloc", f, n, s)
    M = Modele(P); fx = {}
    if M.ok:
        cl = L.classes()
        # morceaux du réseau
        G = {}
        def t(x):
            G.setdefault(x, x)
            while G[x] != x: G[x] = G[G[x]]; x = G[x]
            return x
        for v in V: G[t(cl(v.de))] = t(cl(v.vers))
        F = collections.defaultdict(list)
        for s, *_ in L.fixes: F[t(cl(s))].append(s)
        mor = collections.defaultdict(list)
        for v in V: mor[t(cl(v.de))].append(v)
        for r, vs in mor.items():
            if not F.get(r): dit(GRAVE, "série non reliée à une entrée", vs[0].fichier, vs[0].ligne, "%d visées, %s" % (len(vs), vs[0].survey))
        for r, fs in F.items():
            if len(set(cl(x) for x in fs)) > 1 and r in mor:
                fx[r] = fs
                dit(INFO, "réseau calé sur plusieurs points fixes : essayer « faute » entre eux", "", "", ", ".join(fs))
        D = lire_mnt(P)
        if D:
            tol = float(C.get("entree_mnt", 8))
            for s in sorted(set(L.entrees) | {f[0] for f in L.fixes}):
                if s not in M.st: continue
                x, y, z = M.st[s]; h = altitude_mnt(D, x, y)
                if h is not None and abs(z - h) > tol: dit(VOIR, "entrée loin du terrain (MNT)", "", "", "%s : %.0f m, terrain à %.0f m, écart %+.0f m" % (s, z, h, z - h))
            prof = [(altitude_mnt(D, a[0], a[1]), a, v) for v, (a, b, *_r) in M.paires]
            dehors = collections.defaultdict(list)
            for h, a, v in prof:
                if h is not None and a[2] > h + tol and "surface" not in v.drap: dehors[v.survey].append(a[2] - h)
            for s, e in dehors.items(): dit(VOIR, "galeries au-dessus du sol d'après le MNT", "", "", "%s : %d stations, jusqu'à %.0f m" % (s, len(e), max(e)))
        entr = {cl(s) for s in L.entrees}
        for c, nom in P.cavites.items():
            if not any(e.split("@")[1] == c or ("." + e.split("@")[1] + ".").find("." + c + ".") >= 0 for e in L.entrees): dit(VOIR, "cavité sans station marquée « entrance »", "", "", nom)
        # galeries représentées deux fois
        for d in doublons(M, float(C.get("doublon_m", 3))): dit(VOIR, "galeries superposées : comptées deux fois ?", "", "", d)
    R.sort(key=lambda r: (r[0], r[1], str(r[2]), r[3] if isinstance(r[3], int) else 0))
    f = os.path.join(P.sortie, "controle.csv")
    ecrire_csv(f, ("gravité", "problème", "fichier", "ligne", "détail"), R)
    N = collections.Counter((r[0], r[1]) for r in R)
    print("\nContrôle de %s : %d visées, %d fichiers" % (P.nom, len(V), len(L.fichiers)))
    niv = None
    for (g, q), n in sorted(N.items()):
        if g != niv: print("\n" + g[2:].upper()); niv = g
        ex = next(r for r in R if r[0] == g and r[1] == q)
        print("  %3d  %s\n         ex. %s" % (n, q, " ".join(str(x) for x in ((ex[2] and "%s:%s" % (ex[2], ex[3])), ex[4]) if x)))
    if not R: print("Rien à signaler.")
    print("\nListe complète :", f)


def recopiees(V):
    """suites d'au moins 4 visées aux mêmes valeurs (longueur, azimut, pente) à deux endroits : une copie, pas une seconde mesure"""
    k = lambda v: (round(v.L, 2), round(v.az, 1), round(v.cl or 0, 1)) if v.L and v.az is not None and v.L > .5 else None
    I = collections.defaultdict(list); vus = set(); R = []
    for i, v in enumerate(V):
        if k(v): I[k(v)].append(i)
    for i, v in enumerate(V):
        if not k(v): continue
        for j in I[k(v)]:
            if j <= i or (i, j) in vus: continue
            a, b, L, n, saut, S = i, j, 0., 0, 0, []       # on tolère quelques visées refaites au milieu de la copie
            while a < len(V) and b < len(V) and saut < 3 and a < j:
                if k(V[a]) and k(V[a]) == k(V[b]): S.append((a, b)); L += V[a].L; n += 1; saut = 0; a += 1; b += 1; continue
                q = next(((x, y) for s in range(1, 8) for x in range(s + 1) for y in (s - x,) if a + x < len(V) and b + y < len(V) and k(V[a + x]) and k(V[a + x]) == k(V[b + y])), None)
                if not q: break
                a += q[0]; b += q[1]; saut += 1
            vus |= set(S)
            if n >= 4:
                p, q, r = V[S[0][0]], V[S[0][1]], V[S[-1][1]]; dup = all("duplicate" in V[x].drap or "duplicate" in V[y].drap for x, y in S); c = lambda s: s.split("@")[0]
                R.append((not dup, q.fichier, q.ligne, "%d visées, %.0f m, de %s à %s : mêmes valeurs que %s:%d (%s)" % (n, L, c(q.de), c(r.vers), p.fichier, p.ligne, c(p.de))))
    return R


def doublons(M, tol):
    """longueurs de visées parallèles et proches appartenant à deux surveys différents"""
    import numpy as np
    G = collections.defaultdict(list)
    S = [(a, b, s, d) for a, b, s, d, _ in M.legs if not d and math.dist(a[:2], b[:2]) >= 4]
    for i, (a, b, *_r) in enumerate(S):
        n = int(math.dist(a, b) // 5) + 1
        for k in {(int((a[0] + (b[0] - a[0]) * t / n) // 25), int((a[1] + (b[1] - a[1]) * t / n) // 25)) for t in range(n + 1)}: G[k].append(i)
    T = collections.Counter()
    for i, (a, b, s, _) in enumerate(S):
        m = [(p + q) / 2 for p, q in zip(a, b)]; k = (int(m[0] // 25), int(m[1] // 25)); az = math.atan2(b[0] - a[0], b[1] - a[1])
        for j in {j for x in (-1, 0, 1) for y in (-1, 0, 1) for j in G.get((k[0] + x, k[1] + y), ())}:
            c, d, u, _ = S[j]
            if u == s or j == i: continue
            w = [q - p for p, q in zip(c, d)]; l = sum(x * x for x in w)
            t = sum((m[x] - c[x]) * w[x] for x in range(3)) / l
            if not 0 <= t <= 1: continue
            if math.dist(m, [c[x] + t * w[x] for x in range(3)]) > tol: continue
            da = abs((math.degrees(math.atan2(w[0], w[1]) - az) + 90) % 180 - 90)
            if da < 25: T[tuple(sorted((s, u)))] += math.dist(a, b); break
    return ["%s et %s : %.0f m en regard" % (a, b, l / 2) for (a, b), l in T.most_common() if l / 2 > 10]
