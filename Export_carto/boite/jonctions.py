# -*- coding: utf-8 -*-
"""jonctions : chaque cavité calculée depuis sa seule entrée, puis écart mesuré à chaque jonction.
C'est le contrôle le plus sévère : une faute de levé n'est plus cachée par la compensation du réseau."""
import collections, math, os
from .commun import Modele, ecrire_csv
from .boucles import Reseau


def lancer(P, args):
    L = P.lu()
    cav = lambda s: P.cavite(s.split("@")[1])
    cand = [i for i, (E, *_r) in enumerate(L.equates) if len({cav(e) for e in E if cav(e)}) > 1]
    f = L.classes(set(cand)); p = {}

    def t(x):
        p.setdefault(x, x)
        while p[x] != x: p[x] = p[p[x]]; x = p[x]
        return x
    for v in L.vraies(): p[t(f(v.de))] = t(f(v.vers))
    fixe = {t(f(x[0])) for x in L.fixes}
    # une cavité sans entrée positionnée reste attachée à sa voisine : on garde ce raccord-là
    garde = set(); bouge = True
    while bouge:
        bouge = False
        for i in cand:
            if i in garde: continue
            R = {t(f(e)) for e in L.equates[i][0]}
            if len(R) > 1 and any(r not in fixe for r in R):
                a = next((r for r in R if r in fixe), next(iter(R)))
                for r in R:
                    if r != a and (r not in fixe): p[r] = a; bouge = True
                garde.add(i)
    ote = {i for i in cand if i not in garde}
    print("\n%s : %d raccords entre cavités, %d défaits pour le contrôle" % (P.nom, len(cand), len(ote)))
    for i in sorted(garde & set(cand)): print("  gardé (une des deux n'a pas d'entrée positionnée) :", " = ".join(L.equates[i][0]))
    paires = [(L.equates[i][0], "raccordée") for i in sorted(ote)]
    # jonctions franchies mais laissées ouvertes dans le projet, déclarées dans [carte] ecarts
    from .faute import trouver
    connus = {s for v in L.vraies() for s in (v.de, v.vers)}
    for q in P.section("carte").get("ecarts", []): paires.append(([trouver(L, q[0], connus), trouver(L, q[1], connus)], "ouverte"))
    if not paires: print("Aucune jonction entre deux cavités ayant chacune leur entrée."); return
    M = Modele(P, ote, "jonctions")
    if not M.ok: return
    N = Reseau(P, M, ote); fx = [x[0] for x in L.fixes]; Lg = []

    def parcours(s):
        q = [(sum(v.L or 0 for v, _ in c), k) for k in fx for c in [N.chemin(k, s)] if c is not None]
        return min(q) if q else (0, "?")
    for E, etat in paires:
        a = E[0]
        for b in E[1:]:
            if a not in M.st or b not in M.st or cav(a) == cav(b): continue
            d = [y - x for x, y in zip(M.st[a], M.st[b])]; la, lb = parcours(a)[0], parcours(b)[0]; e = math.dist(d, (0, 0, 0))
            Lg.append((cav(a) or a, cav(b) or b, math.hypot(*d[:2]), d[2], la, lb, 100 * e / max(1, la + lb), etat, a, b))
    Lg.sort(key=lambda l: -l[6])
    print("\n  plan m  alt. m  parcours m     %   jonction")
    for l in Lg: print("%8.1f %7.1f %11.0f %5.1f   %s – %s%s%s" % (l[2], l[3], l[4] + l[5], l[6], l[0], l[1], "  (ouverte)" if l[7] == "ouverte" else "", "  <-- faute probable" if l[6] > 3 else ""))
    o = os.path.join(P.sortie, "jonctions.csv")
    ecrire_csv(o, ("cavité 1", "cavité 2", "écart en plan m", "écart d'altitude m", "parcours 1 m", "parcours 2 m", "% du parcours", "état", "station 1", "station 2"), Lg)
    for l in Lg:
        if l[6] > 3: print("\nPour chercher la faute :\n  python topo.py faute \"%s\" %s %s" % (P.racine, l[8], l[9]))
    print("\nTableau :", o)
