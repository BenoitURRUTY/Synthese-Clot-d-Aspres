# -*- coding: utf-8 -*-
"""projetee : coupe projetée du réseau sur un plan vertical, sans distance développée.
Les galeries viennent des volumes que Therion calcule à partir des plans ; ce n'est pas une coupe dessinée."""
import collections, math, os, re, sys
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree
from .commun import altitude_mnt, lancer as therion, lire_mnt, source, table
from . import carto_rendu as R

ROSE = ["nord", "nord-est", "est", "sud-est", "sud", "sud-ouest", "ouest", "nord-ouest"]
LETTRE = ["N", "NE", "E", "SE", "S", "SO", "O", "NO"]
nom_dir = lambda a, T=ROSE: T[int(((a % 360) + 22.5) // 45) % 8]


def regard_auto(legs):
    """direction de regard perpendiculaire au grand axe du réseau, entre 180 et 360°"""
    X = np.array([[(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] for a, b, *_ in legs]); w = np.array([math.dist(a, b) for a, b, *_ in legs])
    X = X - np.average(X, axis=0, weights=w); _, U = np.linalg.eigh((X * w[:, None]).T @ X); e, n = U[:, 1]
    return round((math.degrees(math.atan2(e, n)) + 90) % 180 + 180) % 360


def preparer(P, M, D, args):
    """rend (données pour le moteur de dessin, description de la vue)"""
    K = P.section("carte"); sans = K.get("plan_sans", []); hors = lambda sv: any(P.dans(sv, k) for k in sans)
    legs = [l for l in M.legs if not hors(l[2])]
    try: v = float(str(args[0]).replace(",", ".")) if args else float(K.get("regard", -1))
    except ValueError: sys.exit("La direction de regard est un azimut en degrés, par exemple 270.")
    if v < 0: v = regard_auto(legs)
    r = math.radians(v); ex, ny = math.cos(r), -math.sin(r)          # vers la droite de l'observateur
    s = lambda p: p[0] * ex + p[1] * ny; loin = lambda p: p[0] * math.sin(r) + p[1] * math.cos(r)
    s0 = min(min(s(a), s(b)) for a, b, *_ in legs); s_ = lambda p: s(p) - s0
    # volumes calculés par Therion (un par dessin en plan)
    d = os.path.join(P.tmp, "volumes")
    print("  calcul des volumes par Therion (peut prendre une minute)…", flush=True)
    corps = 'source "%s"\ncs EPSG:%d\nexport model -fmt esri -enable all -o m\n' % (source(P, d), P.epsg)
    if therion(P, corps, ["m/shots3d.shp"], d) is None: return None, None
    SC, LN, et = {}, [], {(q["n"], q["sv"]): q["et"] for q in D[0].values()}; f = os.path.join(d, "m", "walls3d"); zone = {}
    for i, q in enumerate(table(f).iterShapeRecords() if os.path.exists(f + ".shp") else []):
        sv = q.record["_SURVEY"] or ""
        if hors(sv) or not q.shape.points: continue
        pt = np.c_[np.array(q.shape.points)[:, :2], np.array(q.shape.z)]; X = np.c_[pt[:, 0] * ex + pt[:, 1] * ny - s0, pt[:, 2]]; T = []
        F = list(q.shape.parts) + [len(pt)]
        for a, b in zip(F, F[1:]):
            for k in range(a, b - 2): T.append(X[k:k + 3])
        T = np.array(T)
        if not len(T): continue
        aire = np.abs((T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 2, 0] - T[:, 0, 0]) * (T[:, 1, 1] - T[:, 0, 1])); T = T[aire > 1e-3]
        if not len(T): continue
        g = unary_union([Polygon(t) for t in T]).buffer(.15).buffer(-.15)
        if g.is_empty: continue
        G = list(g.geoms) if hasattr(g, "geoms") else [g]; rings = []
        for p in G:
            if p.area < .3: continue
            for o in [p.exterior] + [h for h in p.interiors if Polygon(h).area > 1]: c = np.array(o.simplify(.1).coords); rings.append([tuple(x) for x in c]); LN.append(dict(sc=i, t="wall", st="", tx="", p=c))
        n = q.record["_NAME"]; groupe = et.get((n, sv), P.groupe(sv) or ("" if P.groupes else P.cavite(sv) or ""))
        SC[i] = dict(n=n, sv=sv, z=-float(np.mean(pt[:, 0] * math.sin(r) + pt[:, 1] * math.cos(r))), et=groupe, rings=rings, poly=g); zone[(n, sv)] = (pt[:, 2].min() - 4, pt[:, 2].max() + 4, i)
    # visées qui sortent des volumes : puits et galeries sans dessin, en trait simple
    U = {}
    for q in SC.values(): U.setdefault(P.cavite(q["sv"]), []).append(q["poly"])
    U = {k: unary_union(x).buffer(.8) for k, x in U.items()}; NUL = []; EP = []
    for a, b, sv, dup, _ in legs:
        A, B = (s_(a), a[2]), (s_(b), b[2]); u = U.get(P.cavite(sv)); l = LineString([A, B])
        if l.length < .5: continue
        reste = l if u is None else l.difference(u)
        for g in (reste.geoms if hasattr(reste, "geoms") else [reste]):
            if g.length > 1.5: c = list(g.coords); NUL.append((c[0], c[-1], sv))
    # textes : altitude reprise sur la visée la plus proche du dessin qui porte le texte
    choix = K.get("textes_projetee", "principaux")
    PT = []; mil = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2) for a, b, *_ in legs]; mx = np.array(mil)
    def pose(q, xy):
        z = zone.get((D[0][q["sc"]]["n"], D[0][q["sc"]]["sv"])) if q["sc"] in D[0] else None
        if z is None: return None
        ok = (mx[:, 2] >= z[0]) & (mx[:, 2] <= z[1])
        if not ok.any(): return None
        c = mx[ok]; e = np.hypot(c[:, 0] - xy[0], c[:, 1] - xy[1]); k = int(e.argmin())
        return (s_(xy), float(c[k, 2])), z[2]
    for q in list(D[3]) + [dict(l, p=l["p"][len(l["p"]) // 2]) for l in D[1] if l["t"] == "label"]:
        if choix == "cavites" or choix != "tous" and not re.search(r"(?i)^(r[ée]seau|rivi[èe]re|collecteur|autoroute|canyon|siphon|grande? (salle|galerie))", R.clean(q.get("tx", ""))): continue
        if q["t"] != "label" or R.kind(R.clean(q["tx"]), q["tx"]) not in ("gal", "nom", "puitsn"): continue
        r_ = pose(q, q["p"])
        if r_: PT.append(dict(sc=r_[1], t="label", st="", tx=q["tx"], p=r_[0], o=None))
    # entrées et noms des cavités
    vus = {}
    for e in M.entrees:
        if e not in M.st or hors(e.split("@")[1]): continue
        q = M.st[e]; c = P.cavite(e.split("@")[1])
        if not any(math.dist(q, x) < 1 for a, b, *_ in legs for x in (a, b)): continue        # simple pointage de prospection
        PT.append(dict(sc=None, t="entrance", st="", tx="", p=(s_(q), q[2]), o=180))
        if c and (c not in vus or q[2] > vus[c][1]): vus[c] = (s_(q), q[2])
    for c, _, *_x in [(P.cavite(x[0].split("@")[1]), 0) for x in P.lu().fixes]:                # entrées non marquées : point fixe
        if c and c not in vus:
            k = next((x[0] for x in P.lu().fixes if P.cavite(x[0].split("@")[1]) == c and x[0] in M.st and not hors(x[0].split("@")[1])), None)
            if k: vus[c] = (s_(M.st[k]), M.st[k][2])
    leve = {P.cavite(l[2]) for l in legs}; noms = {R.clean(c).lower() for c in vus}
    PT = [dict(sc=None, t="label", st="", tx="<bf>" + c, p=(x, z), o=None) for c, (x, z) in vus.items() if c in leve] + [q for q in PT if R.clean(q["tx"]).lower() not in noms]
    # surface du sol au-dessus des galeries
    sol = None; m = lire_mnt(P)
    if m:
        pas = max(5., (max(max(s_(a), s_(b)) for a, b, *_ in legs)) / 250); H = collections.defaultdict(list)
        for a, b, *_ in legs:
            for t in (0, .5, 1):
                q = [a[i] + (b[i] - a[i]) * t for i in range(3)]; h = altitude_mnt(m, q[0], q[1])
                if h is not None: H[int(s_(q) // pas)].append(h)
        if len(H) > 5:
            k = np.array(sorted(H)); h = np.array([max(H[x]) for x in k]); sol = []; w = np.array([1, 2, 3, 2, 1.]) / 9
            for q in np.split(np.arange(len(k)), np.nonzero(np.diff(k) * pas > 60)[0] + 1):       # interrompue là où aucune galerie ne passe dessous
                if len(q) < 3: continue
                g = np.arange(k[q[0]], k[q[-1]] + 1); y = np.convolve(np.pad(np.interp(g, k[q], h[q]), 2, mode="edge"), w, "valid"); sol.append(np.c_[(g + .5) * pas, y])
    EC = []
    if K.get("ecarts"):
        from .faute import trouver
        for q in K["ecarts"]:
            a, b = (M.st[trouver(P.lu(), x, set(M.st))] for x in q[:2]); dx, dy = q[3] if len(q) > 3 else (0, 0); c = (a[0] + dx, a[1] + dy, a[2])
            EC.append(((s_(a), a[2]), (s_(c), a[2]), (s_(b), b[2]), q[2] if len(q) > 2 else "écart"))
    print("  regard vers %d° (%s) ; %d volumes, %.0f m de visées en trait simple" % (v, nom_dir(v), len(SC), sum(math.dist(a, b) for a, b, _ in NUL)))
    return (SC, LN, [], PT, NUL, EC), dict(regard=v, sol=sol, gauche=nom_dir(v - 90, LETTRE), droite=nom_dir(v + 90, LETTRE))
