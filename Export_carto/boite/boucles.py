# -*- coding: utf-8 -*-
"""boucles : écarts de fermeture, moyennes, et recherche de la visée fautive dans les mauvaises boucles."""
import collections, math, os, re
from .commun import Modele, ecrire_csv

NOMBRE = r"(-?[\d.]+)"


def lire_journal(J):
    """tableau « loop errors » du journal de Therion"""
    if "loop errors" not in J: return []
    t = J[J.index("loop errors"):].split("end of loop")[0]; R = []
    for l in t.splitlines():
        m = re.match(r"\s*%s%%\s+%sm\s+%sm\s+(\d+)\s+%sm\s+%sm\s+%sm \[(.*)" % ((NOMBRE,) * 6), l)
        if not m: continue
        st, sv = [], ""
        for x in re.split(r"\s+[-=]\s+", m[8].rstrip("]").strip()):
            a, _, b = x.partition("@")
            if b: sv = b
            st.append(a + "@" + sv)
        R.append(dict(pct=float(m[1]), e=float(m[2]), L=float(m[3]), n=int(m[4]), d=[float(m[i]) for i in (5, 6, 7)], st=st))
    return R


class Reseau:
    """visées brutes remises dans le repère du calcul (déclinaison et convergence déduites du modèle, bloc par bloc)"""

    def __init__(self, P, M, sauf=()):
        L = P.lu(); self.P, self.L, self.M = P, L, M
        self.cl = L.classes(sauf)
        rot = collections.defaultdict(list)
        for v, (a, b, *_r) in M.paires:
            if v.v and v.az is not None and math.hypot(*v.v[:2]) > 1.5:
                rot[v.bloc].append((math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) - v.az + 180) % 360 - 180)
        tous = sorted(x for r in rot.values() for x in r)
        med = tous[len(tous) // 2] if tous else 0.
        self.rot = collections.defaultdict(lambda: med)
        for b, r in rot.items():
            if len(r) >= 3: r.sort(); self.rot[b] = r[len(r) // 2]
        self.G = collections.defaultdict(list)
        for v, _ in M.paires:
            if v.v:
                a, b = self.cl(v.de), self.cl(v.vers)
                self.G[a].append((b, v, 1)); self.G[b].append((a, v, -1))

    def vec(self, v, az=None, cl=None, L=None):
        az = v.az if az is None else az; cl = v.cl if cl is None else cl; L = v.L if L is None else L
        r, p = math.radians((az or 0) + self.rot[v.bloc]), math.radians(cl or 0)
        return (L * math.cos(p) * math.sin(r), L * math.cos(p) * math.cos(r), L * math.sin(p))

    def chemin(self, a, b):
        """plus court chemin entre deux stations : [(visée, sens)]"""
        import heapq
        a, b = self.cl(a), self.cl(b); D = {a: 0.}; av = {}; H = [(0., a)]
        while H:
            d, x = heapq.heappop(H)
            if x == b: break
            if d > D[x]: continue
            for y, v, s in self.G[x]:
                e = d + (v.L or .01)
                if e < D.get(y, 1e18): D[y] = e; av[y] = (x, v, s); heapq.heappush(H, (e, y))
        if b not in D: return None
        C = []
        while b != a: x, v, s = av[b]; C.append((v, s)); b = x
        return C[::-1]

    def suite(self, st):
        """visées d'une boucle donnée par la liste de ses stations"""
        C = []
        for a, b in zip(st, st[1:]):
            a, b = self.cl(a), self.cl(b)
            if a == b: continue
            c = [(v, s) for y, v, s in self.G[a] if y == b]
            if not c: return None
            C.append(c[0])
        return C


def hypotheses(R, C, attendu=(0, 0, 0)):
    """essaie sur le cheminement C (visées, sens) toutes les fautes simples ; rend l'écart de départ et les fautes
    qui le font presque disparaître : [(reste, gravité, texte, visées)]"""
    W = [R.vec(v) if v.az is not None or abs(v.cl or 0) > 89 else v.v for v, _ in C]
    E = [sum(s * w[i] for (v, s), w in zip(C, W)) - attendu[i] for i in range(3)]
    n0 = math.dist(E, (0, 0, 0)); H = []
    def essai(k, w, poids, texte):
        s = C[k][1]; r = math.dist([E[i] + s * (w[i] - W[k][i]) for i in range(3)], (0, 0, 0))
        H.append((r, poids, texte, [C[k][0]]))
    for k, (v, s) in enumerate(C):
        if (v.L or 0) < .5: continue
        w = W[k]
        essai(k, (-w[0], -w[1], -w[2]), 1, "visée à l'envers")
        if v.az is not None:
            essai(k, (-w[0], -w[1], w[2]), 1, "azimut à 180°")
            for d in (10, 20, 30, 50, 90, 100):
                for q in (-d, d): essai(k, R.vec(v, az=v.az + q), 2, "azimut faux de %+d°" % q)
            t = "%03d" % round(v.az)
            for p in {t[1] + t[0] + t[2], t[0] + t[2] + t[1], t[2] + t[1] + t[0]} - {t}:
                if int(p) < 360: essai(k, R.vec(v, az=float(p)), 2, "azimut %s lu %s (chiffres permutés)" % (p, t))
        if abs(v.cl or 0) > 1: essai(k, (w[0], w[1], -w[2]), 1, "signe de la pente")
        for d in (-20, -10, 10, 20):
            if abs((v.cl or 0) + d) <= 90: essai(k, R.vec(v, cl=(v.cl or 0) + d), 2, "pente fausse de %+d°" % d)
        for d in (-20, -10, -5, -1, 1, 5, 10, 20):
            if v.L + d > 0 and v.L: essai(k, [x * (v.L + d) / v.L for x in w], 2, "longueur fausse de %+d m" % d)
        essai(k, (0, 0, 0), 3, "visée en trop"); essai(k, [2 * x for x in w], 3, "visée oubliée, du même ordre que celle-ci")
    # séries de visées qui se suivent, dans un même bloc de saisie
    N = len(C)
    for i in range(N):
        a = [0., 0., 0.]; g1 = [0., 0., 0.]; g2 = [0., 0., 0.]
        for j in range(i, N):
            v, s = C[j]
            if v.fichier != C[i][0].fichier: break
            w = W[j]; a = [a[q] + s * w[q] for q in range(3)]
            if v.az is not None:
                x = R.vec(v, az=v.az * .9); y = R.vec(v, az=v.az / .9)
                g1 = [g1[q] + s * (x[q] - w[q]) for q in range(3)]; g2 = [g2[q] + s * (y[q] - w[q]) for q in range(3)]
            if j - i < 2: continue
            vs = [c[0] for c in C[i:j + 1]]
            def bloc(d, t): H.append((math.dist([E[q] + d[q] for q in range(3)], (0, 0, 0)), 1.5, "série de %d visées : %s" % (j - i + 1, t), vs))
            bloc([-2 * q for q in a], "visées à l'envers"); bloc([-2 * a[0], -2 * a[1], 0], "azimuts à 180°"); bloc([0, 0, -2 * a[2]], "signe des pentes")
            if j - i >= 4: bloc(g1, "azimuts en grades saisis en degrés"); bloc(g2, "azimuts en degrés saisis en grades")
    Lg = sum(v.L or 0 for v, _ in C)
    seuil = max(.35 * n0, min(.5 * n0, .01 * Lg))
    H = sorted((h for h in H if h[0] < seuil), key=lambda h: h[0] + .05 * n0 * h[1])
    # une même série décalée d'une visée donne presque le même résultat : on n'en garde qu'une
    G, vus = [], []
    for h in H:
        ids = {(v.fichier, v.ligne) for v in h[3]}; t = re.sub(r"\d+ visées", "", h[2])
        if any(t == u and len(ids & w) > .6 * max(len(ids), len(w)) for u, w in vus): continue
        vus.append((t, ids)); G.append(h)
    return E, G


def decrire(h):
    r, _, t, vs = h; c = lambda s: s.split("@")[0]
    if len(vs) == 1: v = vs[0]; ou = "%s → %s" % (c(v.de), c(v.vers))
    else:
        v = vs[0]; ou = "de %s-%s à %s-%s" % (c(v.de), c(v.vers), c(vs[-1].de), c(vs[-1].vers))
    return "%-44s %-34s reste %5.1f m   %s:%d" % (t, ou, r, v.fichier, min(x.ligne for x in vs))


def lancer(P, args):
    M = Modele(P)
    if not M.ok: return
    B = lire_journal(M.journal); C = P.section("controle")
    pct, mm = float(C.get("boucle_pct", 2)), float(C.get("boucle_m", 3))
    if not B: print("Aucune boucle fermée dans ce projet : aucun contrôle de fermeture possible."); return
    h = lambda b: math.hypot(*b["d"][:2])
    def bilan(B, titre):
        S = sum(b["L"] for b in B)
        print("\n%s : %d boucles, %.0f m de cheminement en boucle" % (titre, len(B), S))
        print("  erreur moyenne pondérée par la longueur : %.2f %%   (moyenne simple : %.2f %%)" % (100 * sum(b["e"] for b in B) / S, sum(b["pct"] for b in B) / len(B)))
        print("  part horizontale : %.2f %%   part verticale : %.2f %%" % (100 * sum(map(h, B)) / S, 100 * sum(abs(b["d"][2]) for b in B) / S))
    bilan(B, P.nom)
    # une boucle parfaite n'existe pas : c'est une série recopiée, ou reportée d'un plan déjà compensé
    faux = [b for b in B if b["e"] < .05 and b["L"] > 100]
    if faux:
        for b in faux: print("  boucle à 0 %% sur %.0f m (%s) : série recopiée, ou reportée d'un plan déjà compensé ? À écarter du bilan" % (b["L"], b["st"][0]))
        if len(faux) < len(B): bilan([b for b in B if b not in faux], "Sans ces boucles")
    R = Reseau(P, M); L = []; mauv = []
    for b in sorted(B, key=lambda b: -b["e"]):
        cav = sorted({P.cavite(s.split("@")[1]) or s.split("@")[1].split(".")[0] for s in b["st"]})
        sus = b["pct"] > pct and b["e"] > mm
        L.append((", ".join(cav), b["pct"], b["e"], b["L"], b["n"], h(b), b["d"][2], "oui" if sus else "", b["st"][0], b["st"][len(b["st"]) // 2]))
        if sus: mauv.append((b, cav))
    f = os.path.join(P.sortie, "boucles.csv")
    ecrire_csv(f, ("cavités", "erreur %", "erreur m", "longueur m", "stations", "horizontal m", "vertical m", "suspecte", "départ", "milieu"), L)
    print("\n  err %   err m  longueur   horiz.   vert.  cavités")
    for l in L[:15]: print("%6.2f %8.1f %8.0f %8.1f %7.1f  %s %s" % (l[1], l[2], l[3], l[5], l[6], l[0], "  <-- suspecte" if l[7] else ""))
    for b, cav in mauv[:8]:
        c = R.suite(b["st"])
        print("\nBoucle suspecte (%s) : %.1f m sur %.0f m" % (", ".join(cav), b["e"], b["L"]))
        if not c: print("  cheminement non retrouvé dans les fichiers"); continue
        a, z = b["st"][0], b["st"][-1]           # boucle fermée par deux points fixes : on compare à leurs coordonnées
        rapport(R, c, (0, 0, 0) if R.cl(a) == R.cl(z) else [q - p for p, q in zip(M.st[a], M.st[z])])
    if not mauv: print("\nAucune boucle au-delà de %.1f %% et %.1f m." % (pct, mm))
    print("\nTableau complet :", f)


def rapport(R, C, attendu):
    E, H = hypotheses(R, C, attendu)
    print("  écart brut : est %+.1f, nord %+.1f, haut %+.1f m  (%d visées, %.0f m)" % (E[0], E[1], E[2], len(C), sum(v.L or 0 for v, _ in C)))
    if not H: print("  Aucune faute simple n'explique l'écart : plusieurs fautes, ou une portion à relever."); return
    for h in H[:15]: print("   ", decrire(h))
    if len(H) > 3: print("  %d explications possibles : le calcul seul ne tranche pas. Regarder carnet, plan et coupe avant de corriger." % len(H))
    else: print("  À confirmer sur le carnet avant de corriger.")
