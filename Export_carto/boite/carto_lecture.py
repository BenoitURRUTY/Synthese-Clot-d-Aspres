# -*- coding: utf-8 -*-
"""Lit l'export SIG de Therion et retrouve dans les .th2 ce que l'export perd : orientation, intensité, valeurs."""
import collections, math, os, re
import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from .commun import Modele, lancer, source, table


def _anneaux(s):
    p = list(s.parts) + [len(s.points)]
    return [s.points[a:b] for a, b in zip(p, p[1:])]


def _options(q):
    o = re.search(r"-orient(?:ation)?\s+([\d.]+)", q[4]); k = re.search(r"-scale\s+(\w+)", q[4])
    u = re.search(r"^[\w-]+:([\w-]+)$", q[3]) or re.search(r"-subtype\s+\"?([\w-]+)", q[4]); v = re.search(r"-value (\[[^\]]*\]|\S+)", q[4])
    return (float(o[1]) if o else None, v and v[1].strip("[]"), float(q[1]), float(q[2]), k[1] if k else "m", u[1] if u else "")


def _ch(r, nom):
    """champ d'un enregistrement ; Therion omet les colonnes vides"""
    try: return r[nom]
    except IndexError: return None


def _ecart(G):
    """distance médiane entre positions du .th2 et de l'export, après ajustement affine"""
    if len(G) < 4: return None
    X = np.array([[a[2], a[3], 1.] for a, _ in G]); Y = np.array([p["p"][:2] for _, p in G], float)
    if np.linalg.matrix_rank(X - [X[0, 0], X[0, 1], 0]) < 3: return None
    return float(np.median(np.linalg.norm(X @ np.linalg.lstsq(X, Y, rcond=None)[0] - Y, axis=1)))


def lire(P, proj="plan", M=None):
    """rend (scraps, lignes, zones, points, visées sans dessin, écarts), modèle"""
    L = P.lu(); d = os.path.join(P.tmp, proj); c = P.section("carte"); sel = c.get("map_" + ("plan" if proj == "plan" else "coupe"), "")
    corps = 'source "%s"\n%slayout l\n  cs EPSG:%d\nendlayout\nexport map -projection %s -fmt esri -layout l -o p\n' % (
        source(P, d), "select %s\n" % sel if sel else "", P.epsg, proj)
    if lancer(P, corps, ["p/outline2d.shp", "p/lines2d.shp"], d) is None: return None, None
    def rs(n):
        f = os.path.join(d, "p", n)
        return table(f).shapeRecords() if os.path.exists(f + ".shp") else []
    gr = lambda sv: P.groupe(sv) or ("" if P.groupes else P.cavite(sv) or "")
    SC = {}
    for s in rs("outline2d"):
        a = s.record; rg = _anneaux(s.shape); sv = _ch(a, "_SURVEY") or ""
        SC[_ch(a, "_ID")] = dict(n=_ch(a, "_NAME"), sv=sv, z=_ch(a, "_Z") or 0, et=gr(sv), rings=rg, poly=(unary_union([Polygon(r).buffer(0) for r in rg if len(r) > 3]) if rg else None))
    for s in SC.values():
        if s["poly"] is not None and s["poly"].is_empty: s["poly"] = None
    LN = [dict(sc=s.record["_SCRAP_ID"], t=_ch(s.record, "_TYPE"), st=_ch(s.record, "_SUBTYPE") or "", tx=_ch(s.record, "_TEXT") or "", p=np.array(s.shape.points)) for s in rs("lines2d") if len(s.shape.points) > 1 and _ch(s.record, "_TYPE") != "centerline" and s.record["_SCRAP_ID"] in SC]
    AR = [dict(sc=s.record["_SCRAP_ID"], t=_ch(s.record, "_TYPE"), r=_anneaux(s.shape)) for s in rs("areas2d") if s.shape.points]
    PT = [dict(sc=s.record["_SCRAP_ID"], t=_ch(s.record, "_TYPE"), st=_ch(s.record, "_SUBTYPE") or "", tx=_ch(s.record, "_TEXT") or "", p=s.shape.points[0], o=None) for s in rs("points2d") if _ch(s.record, "_TYPE") != "station" and s.shape.points]
    O = {}
    for f in {x[1] for x in L.scraps.values()}:
        for m in re.finditer(r"^\s*scrap (\S+)(.*?)^\s*endscrap", open(f, encoding="utf8", errors="replace").read(), re.M | re.S):
            D = collections.defaultdict(list)
            for q in re.finditer(r"^\s*point (\S+) (\S+) ([\w:-]+)(.*)$", m[2], re.M): D[q[3].split(":")[0]].append(_options(q))
            O.setdefault(m[1], []).append(D)
    by = collections.defaultdict(lambda: collections.defaultdict(list)); perdus = 0
    for p in PT: by[p["sc"]][p["t"]].append(p)
    # Therion exporte les points dans l'ordre inverse du fichier. On n'en dépend pas : on essaie les deux ordres
    # et on garde celui où les positions se superposent.
    for sc, ty in by.items():
        best = None
        for D in O.get(SC.get(sc, {}).get("n"), []):
            if not all(len(D[t]) == len(ps) for t, ps in ty.items()): continue
            for sens in (-1, 1):
                G = [(a, p) for t, ps in ty.items() for a, p in zip(D[t][::sens], ps)]; e = _ecart(G); k = e if e is not None else (0 if sens == -1 else 1e9)
                if best is None or k < best[0]: best = (k, sens, G)
        if best is None: perdus += sum(map(len, ty.values())); continue
        G = best[2]; rot = 0
        if proj == "plan" and _ecart(G) is not None and len(G) > 5:       # dessin tourné sur le papier
            A = np.linalg.lstsq(np.array([[a[2], a[3], 1.] for a, _ in G]), np.array([p["p"][:2] for _, p in G], float), rcond=None)[0][:2].T
            if np.linalg.det(A) > 0: rot = math.degrees(math.atan2(A[1, 0] - A[0, 1], A[0, 0] + A[1, 1]))
        for (o, v, _, _, k, st), p in G: p["o"] = (o - rot) % 360 if o is not None else None; p["v"] = v; p["ech"] = k; p["st"] = p["st"] or st
    if perdus: print("  %d symboles dont l'orientation n'a pas pu être relue" % perdus)
    NUL, EC = [], []
    M = M or Modele(P)
    if proj == "plan":
        polys = [s["poly"] for s in SC.values() if s["poly"] is not None]
        U = unary_union(polys).buffer(4) if polys else None
        for a, b, sv, dup, _ in M.legs:
            if dup or math.hypot(a[0] - b[0], a[1] - b[1]) < .3 and U is not None: continue
            if U is None or not U.contains(Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)): NUL.append((a, b, sv))
        from .faute import trouver
        for q in c.get("ecarts", []):
            a, b = (M.st[trouver(L, x, set(M.st))][:2] for x in q[:2]); dx, dy = (q[3] if len(q) > 3 else (0, 0))
            EC.append((a, (a[0] + dx, a[1] + dy), b, q[2] if len(q) > 2 else "écart %.0f m" % math.dist(a, b)))
        n = sum(math.dist(a, b) for a, b, _ in NUL)
        print("  %d dessins ; %.0f m de cheminement sans dessin (%d visées, en tireté)" % (len(SC), n, len(NUL)))
        if NUL:
            K = collections.Counter()
            for a, b, sv in NUL: K[P.cavite(sv) or sv.split(".")[0]] += math.dist(a, b)
            print("     " + ", ".join("%s %.0f m" % q for q in K.most_common(8)))
    else:
        # en coupe, Therion décale les altitudes d'une constante : on la retrouve avec les stations du dessin
        e = sorted(s.shape.points[0][1] - M.st[k][2] for s in rs("points2d") if s.record["_TYPE"] == "station" and s.shape.points
                   for k in ["%s@%s" % (_ch(s.record, "_STNAME"), _ch(s.record, "_STSURVEY"))] if k in M.st)
        dz = e[len(e) // 2] if e else 0.
        if e and abs(dz) > .5:
            from shapely.affinity import translate
            for s in SC.values():
                s["rings"] = [[(x, y - dz) for x, y in ((q[0], q[1]) for q in r)] for r in s["rings"]]
                if s["poly"] is not None: s["poly"] = translate(s["poly"], 0, -dz)
            for l in LN: l["p"] = l["p"][:, :2] - [0, dz]
            for a in AR: a["r"] = [[(q[0], q[1] - dz) for q in r] for r in a["r"]]
            for q in PT: q["p"] = (q["p"][0], q["p"][1] - dz)
        print("  %d dessins en coupe" % len(SC))
    return (SC, LN, AR, PT, NUL, EC), M
