# -*- coding: utf-8 -*-
"""plan, coupe, atlas : mise en page PDF à partir des dessins calculés par Therion."""
import collections, datetime, json, math, os, re, sys, unicodedata
import numpy as np
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
from .commun import lire_mnt
from .carto_lecture import lire
from .tableau import chiffres
from . import carto_rendu as R
from .carto_rendu import C, INK, MM, RED, V, bar, cave, clean, ecarts, grid, labels, north, path, riviere, size, sym, signe, text, ticks

GRIS = (.36, .34, .32)
FORMATS = [("A3", 297, 420), ("A2", 420, 594), ("A1", 594, 841), ("A0", 841, 1189)]
ECHELLES = [100, 200, 250, 500, 750, 1000, 1500, 2000, 2500, 5000, 7500, 10000]
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()


# ------------------------------------------------------------------ habillage commun
class Relief:
    def __init__(self, P, b):
        """MNT découpé autour de la zone utile : ombrage et courbes"""
        self.ok = False
        m = lire_mnt(P)
        if m is None: return
        Z, x0, y0, d = m
        i0, i1 = max(0, int((b[1] - y0) / d)), min(Z.shape[0], int((b[3] - y0) / d) + 2); j0, j1 = max(0, int((b[0] - x0) / d)), min(Z.shape[1], int((b[2] - x0) / d) + 2)
        if i1 - i0 < 4 or j1 - j0 < 4: print("  MNT hors de la zone : relief non dessiné"); return
        Z = Z[i0:i1, j0:j1]; self.x0, self.y0, self.d = x0 + j0 * d, y0 + i0 * d, d; self.Z = Z
        if np.isnan(Z).all(): return
        gy, gx = np.gradient(np.nan_to_num(Z, nan=np.nanmin(Z)), d); s = np.zeros_like(gx)
        for az, w in ((315, .5), (270, .25), (0, .25)):
            a = math.radians(az); s += w * (math.sin(math.radians(48)) - (gx * math.sin(a) + gy * math.cos(a)) * math.cos(math.radians(48))) / np.sqrt(1 + gx ** 2 + gy ** 2)
        g = 205 + 50 * np.clip((s - .15) / .85, 0, 1) ** .8; g = np.where(np.isnan(Z), 255, g).astype("uint8")[::-1]
        from PIL import Image
        n = 3 if max(Z.shape) < 2500 else 1
        q = np.asarray(Image.fromarray(g).resize((Z.shape[1] * n, Z.shape[0] * n), Image.BICUBIC)); self.n = n
        B = np.dstack([q, q, np.maximum(0, q.astype(int) - 3).astype("uint8"), np.full_like(q, 255)])
        B = np.ascontiguousarray(B); self.buf = bytearray(B.tobytes()); self.surf = C.ImageSurface.create_for_data(self.buf, C.FORMAT_ARGB32, q.shape[1], q.shape[0])
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        lo, hi = np.nanmin(Z), np.nanmax(Z); pas = 10 if hi - lo < 1500 else 20
        cs = plt.contour(self.x0 + d * np.arange(Z.shape[1]), self.y0 + d * np.arange(Z.shape[0]), Z, levels=np.arange(math.ceil(lo / pas) * pas, hi, pas) if hi - lo > pas else [lo - 1, lo])
        self.seg = [(lv, s) for lv, ss in zip(cs.levels, cs.allsegs) for s in ss if len(s) > 12]; self.pas = pas; plt.close("all"); self.ok = True

    def dessine(self, v, num=True, pas=None):
        if not self.ok: return
        c = v.c; Z, d = self.Z, self.d; c.save(); c.rectangle(v.ox * MM, v.oy * MM, v.w * MM, v.h * MM); c.clip(); c.set_source_rgb(1, 1, 1); c.paint()
        X0, Y0 = v.P(self.x0 - d / 2, self.y0 + d * (Z.shape[0] - .5)); k = v.k * MM * d / self.n; c.save(); c.translate(X0, Y0); c.scale(k, k); c.set_source_surface(self.surf); c.get_source().set_filter(C.FILTER_GOOD); c.paint(); c.restore()
        for lv, s in self.seg:
            if s[:, 0].max() < v.b[0] or s[:, 0].min() > v.b[2] or s[:, 1].max() < v.b[1] or s[:, 1].min() > v.b[3] or (pas and lv % pas): continue
            ma = lv % 50 == 0; c.set_source_rgba(.62, .47, .32, .75 if ma else .38); c.set_line_width((.22 if ma else .10) * MM); path(v, s); c.stroke()
            if num and ma and np.hypot(*np.diff(s, axis=0).T).sum() * v.k > 100:
                n = max(1, int(np.hypot(*np.diff(s, axis=0).T).sum() * v.k / 260)); 
                for j in np.linspace(0, len(s) - 1, n + 2).astype(int)[1:-1]:
                    j = min(max(j, 3), len(s) - 4); p, u = s[j], s[j + 3] - s[j - 3]
                    if not (v.b[0] + 12 / v.k < p[0] < v.b[2] - 12 / v.k and v.b[1] + 8 / v.k < p[1] < v.b[3] - 8 / v.k): continue
                    a = (math.atan2(u[1], u[0]) + math.pi / 2) % math.pi - math.pi / 2; X, Y = v.P(*p); text(c, "%d" % lv, X + math.sin(a) * 2, Y + math.cos(a) * 2, 6.2, (.50, .36, .22), ha="c", halo=.4, a=a)
        c.restore()


def milliers(x): return "{:,.0f}".format(x).replace(",", "\u202f")


def lignes_tableau(P, A):
    """[(groupe, longueur, [(cavité, longueur, dénivelé)])]"""
    cav = sorted(((n, x) for (g, n), x in A.items() if g == "cavité"), key=lambda q: -q[1]["L"]); T = []
    f = lambda n, x: (n, milliers(x["L"]) + " m", "%.0f m" % (max(x["z"]) - min(x["z"])))
    if P.groupes:
        noms = {P.cavite(k) or k: g for g, L in P.groupes.items() for k in L}
        for g in P.groupes:
            q = [f(n, x) for n, x in cav if noms.get(n) == g and x["L"] > 0]
            if q: T.append((g, milliers(A[("groupe", g)]["L"]) + " m", q))
        q = [f(n, x) for n, x in cav if n not in noms and x["L"] > 0]
        if q: T.append(("Autres cavités", "", q))
    else: T.append((None, "", [f(n, x) for n, x in cav if x["L"] > 0]))
    return T


def carre(c, X, y, s, g):
    c.rectangle(X, y - s * .95, s * 1.5, s * 1.1); c.set_source_rgb(*R.FILL.get(g, R.PALE[0])); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(.15 * MM); c.stroke()


def tableau(c, P, T, X, Y, w, s, maxi=60):
    y = Y; n = 0
    text(c, "développement", X + w * .80, y - s * 1.3, s * .8, GRIS, ha="r"); text(c, "dénivelé", X + w, y - s * 1.3, s * .8, GRIS, ha="r")
    for g, l, Q in T:
        if g:
            carre(c, X, y, s, g); nm = g
            while size(c, nm, s * 1.05, False, True)[0] > w * .60 and len(nm) > 4: nm = nm[:-2] + "…" if not nm.endswith("…") else nm[:-3] + "…"
            text(c, nm, X + s * 2, y, s * 1.05, b=True); text(c, l, X + w * .80, y, s * 1.05, b=True, ha="r"); y += s * 1.45
        for a, q, d in Q[:maxi]:
            if not P.groupes: carre(c, X, y, s, a)
            text(c, a, X + s * 2, y, s * .95); text(c, q, X + w * .80, y, s * .95, ha="r"); text(c, d, X + w, y, s * .95, GRIS, ha="r"); y += s * 1.32
        if len(Q) > maxi: text(c, "et %d autres petites cavités" % (len(Q) - maxi), X + s * 2, y, s * .95, GRIS, it=True); y += s * 1.32
        y += s * .6
    return y


LEG = [("wall", "paroi topographiée"), ("wd", "paroi présumée ou non levée"), ("nul", "cheminement sans parois dessinées"), ("pit", "ressaut, puits"), ("chimney", "cheminée"), ("slope", "pente"), ("contour", "ligne de forme"), ("wf", "rivière"), ("water", "eau libre"), ("sump", "siphon"), ("z-clay", "argile"), ("z-sand", "sable"), ("z-ice", "glace"), ("z-flowstone", "concrétion"), ("z-debris", "zone d’éboulis ou de blocs"), ("z-snow", "neige"), ("entrance", "entrée"), ("continuation", "suite possible"), ("air-hiv", "courant d’air en hiver"), ("air-ete", "courant d’air en été"), ("air-inc", "courant d’air, saison non notée"), ("air-int", "intensité : 1 à 5 barbules"), ("plus", "départ à escalader"), ("moins", "départ à descendre"), ("water-flow", "écoulement"), ("narrow-end", "étroiture"), ("breakdown-choke", "trémie, bouchon"), ("dig", "désobstruction"), ("blocks", "blocs"), ("pebbles", "cailloutis"), ("cote", "altitude ou cote"), ("pp", "puits, ressaut, escalade"), ("ecart", "jonction non raccordée"), ("sol", "surface du sol au-dessus des galeries")]


def presents(full=True):
    """entrées de légende limitées à ce qui est dessiné ; full=False : plan d'ensemble, sans les symboles de détail"""
    l = {q["t"] for q in R.LN}; ls = {(q["t"], q["st"]) for q in R.LN}; p = {q["t"] for q in R.PT}; a = {q["t"] for q in R.AR}; ps = {(q["t"], q["st"]) for q in R.PT}; k = {q["k"] for q in R.LAB}
    air = "air-draught" in p
    T = dict(wall="wall" in l, wd=("wall", "presumed") in ls or ("wall", "unsurveyed") in ls, nul=bool(R.NUL), pit=bool(l & {"pit", "floor-step", "pit-chimney"}), chimney="chimney" in l, slope="slope" in l, contour=bool(l & {"contour", "gradient"}),
             wf="water-flow" in l, water="water" in a, sump="sump" in a, cote="cote" in k, pp=bool(k & {"puits", "puitsn"}), ecart=bool(R.EC))
    T.update({"air-hiv": ("air-draught", "winter") in ps, "air-ete": ("air-draught", "summer") in ps, "air-inc": air and any(q["t"] == "air-draught" and q["st"] not in ("winter", "summer") for q in R.PT), "air-int": air and len({q.get("ech") for q in R.PT if q["t"] == "air-draught"}) > 1})
    T.update({"z-" + q: q in a for q in ("clay", "sand", "ice", "flowstone", "snow")}); T["z-debris"] = bool(a & {"debris", "pebbles", "blocks"})
    for t in ("entrance", "continuation", "water-flow", "narrow-end", "breakdown-choke", "dig", "blocks", "pebbles"): T[t] = t in p
    def petit(q): return 7 <= len(q["p"]) <= 40 and np.ptp(q["p"], axis=0).max() < 2.9 and np.hypot(*(q["p"][0] - q["p"][-1])) < .05
    T["plus"] = any(q["t"] == "chimney" and petit(q) for q in R.LN); T["moins"] = any(q["t"] == "pit" and petit(q) for q in R.LN)
    if not full: T = {k: v for k, v in T.items() if k in ("wall", "wd", "nul", "wf", "water", "sump", "entrance", "pp", "ecart") or k.startswith("z-")}
    return [(t, x) for t, x in LEG if T.get(t)]


def legende(c, I, X, Y, w, rh, s, colmax=4):
    """légende sur la largeur w (mm) : chaque colonne prend la largeur de son texte le plus long ;
    on réduit le nombre de colonnes jusqu'à ce que tout tienne sans se recouvrir."""
    if not I: return Y
    z = max(1., s / 9.); larg = lambda q: 12.5 * z + max(size(c, x, s, False, False)[0] for _, x in q) / MM
    for cols in range(colmax, 0, -1):
        n = math.ceil(len(I) / cols); G = [I[k:k + n] for k in range(0, len(I), n)]; W = [larg(q) for q in G]
        if sum(W) + 5 * (len(G) - 1) <= w: break
    libre = max(0, w - sum(W)); esp = min(14, libre / max(1, len(G) - 1)) if len(G) > 1 else 0
    pos, x0 = [], X
    for q, l in zip(G, W):
        for r, (t, tx) in enumerate(q): pos.append((t, tx, x0, Y + r * rh * MM))
        x0 += (l + esp) * MM
    lim = (w - 12.5 * z) * MM
    for t, tx, x1, y1 in pos:
        c.save(); c.translate(x1, y1); c.scale(z, z); x = y = 0.; c.set_dash([]); c.set_source_rgb(*INK); v = V(c, 0, 0, 1000, x / MM, y / MM - 5, 10, 10); Q = np.array([[0., 5.], [10., 5.]])
        if t in ("wall", "wd"): c.set_line_width(.3 * MM); c.set_dash([.9 * MM, .7 * MM] if t == "wd" else []); path(v, Q); c.stroke(); c.set_dash([])
        elif t == "nul" and R.NUL_PLEIN: c.set_source_rgb(.45, .45, .45); c.set_line_width(.2 * MM); path(v, Q); c.stroke()
        elif t == "nul": c.set_source_rgb(.45, .45, .45); c.set_line_width(.2 * MM); c.set_dash([1.2 * MM, .8 * MM]); path(v, Q); c.stroke(); c.set_dash([])
        elif t == "pit": c.set_line_width(.17 * MM); path(v, Q); c.stroke(); ticks(v, Q, .75, .62)
        elif t == "chimney": c.set_line_width(.18 * MM); c.set_dash([.7 * MM, .5 * MM]); path(v, Q); c.stroke(); c.set_dash([]); ticks(v, Q, 1.4, .5)
        elif t == "slope": c.set_line_width(.11 * MM); ticks(v, Q - [0, 1], .8, 2.1)
        elif t == "contour": c.set_source_rgb(.42, .40, .38); c.set_line_width(.12 * MM); path(v, Q); c.stroke()
        elif t == "wf": c.set_source_rgb(*R.BLUE); riviere(v, Q)
        elif t == "sol": c.set_source_rgb(.55, .42, .28); c.set_line_width(.35 * MM); path(v, Q); c.stroke()
        elif t == "ecart": c.set_source_rgb(*RED); c.set_line_width(.45 * MM); c.set_dash([2.4 * MM, 1.5 * MM]); path(v, Q); c.stroke(); c.set_dash([])
        elif t.startswith("z-"): c.rectangle(x + 1 * MM, y - 1.6 * MM, 8 * MM, 3.2 * MM); c.set_source_rgba(*R.ZONES.get(t[2:], R.ZONE)); c.fill()
        elif t in ("water", "sump"): c.rectangle(x + 1 * MM, y - 1.6 * MM, 8 * MM, 3.2 * MM); c.set_source_rgb(*((.45, .70, .90) if t == "water" else (.10, .35, .68))); c.fill()
        elif t in ("air-hiv", "air-ete", "air-inc"): sym(v, dict(t="air-draught", st={"air-hiv": "winter", "air-ete": "summer"}.get(t, ""), p=(5, 5), o=90), True)
        elif t == "air-int":
            for q, k in ((1.6, "xs"), (5, "m"), (8.4, "xl")): sym(v, dict(t="air-draught", st="", p=(q, 5), o=0, ech=k), True)
        elif t in ("plus", "moins"): signe(v, (5, 5), t == "plus")
        elif t == "cote": text(c, "1520", x + 5 * MM, y + .9 * MM, 8, RED, ha="c")
        elif t == "pp": text(c, "P20", x + 5 * MM, y + .9 * MM, 8, (.25, .25, .27), ha="c")
        else: sym(v, dict(t=t, st="", p=(5, 5), o=90 if t != "entrance" else 0), True)
        c.restore(); k = s
        while cols == 1 and size(c, tx, k, False, False)[0] > lim and k > 4: k -= .25      # colonne unique trop étroite
        text(c, tx, x1 + 12.5 * z * MM, y1 + s * .34, k)
    return Y + n * rh * MM


def para(c, t, X, Y, w, s, col=(.3, .29, .28)):
    y = Y
    for p in t.strip().split("\n"):
        c.select_font_face(R.FONT, C.FONT_SLANT_NORMAL, C.FONT_WEIGHT_NORMAL); c.set_font_size(s); l = ""
        for q in p.split(" "):
            if c.text_extents(l + " " + q)[4] > w: text(c, l, X, y, s, col); y += s * 1.35; l = q
            else: l = (l + " " + q).strip()
        text(c, l, X, y, s, col); y += s * 1.75
    return y


def fichier(P, suffixe):
    """nom du PDF : [carte] nom_fichiers et dossier_pdf, sinon le titre et le dossier des résultats"""
    K = P.section("carte"); n = K.get("nom_fichiers") or K.get("titre") or P.nom
    n = re.sub(r"[^\w-]+", "_", "".join(x for x in unicodedata.normalize("NFD", n) if not unicodedata.combining(x))).strip("_")
    d = os.path.join(P.racine, K["dossier_pdf"]) if K.get("dossier_pdf") else P.sortie; os.makedirs(d, exist_ok=True)
    return os.path.join(d, n + suffixe)


def surface(chemin, w, h, titre):
    try: s = C.PDFSurface(chemin, w * MM, h * MM)
    except IOError: sys.exit("Impossible d'écrire %s : le fermer puis relancer." % chemin)
    if hasattr(s, "set_metadata"): s.set_metadata(C.PDF_METADATA_TITLE, titre)
    return s


def boite_utile(coupe=False):
    b = [s["poly"].bounds for s in R.SC.values() if s["poly"] is not None] + [(min(a[0], q[0]), min(a[1], q[1]), max(a[0], q[0]), max(a[1], q[1])) for a, q, _ in R.NUL]
    if not b: return None
    b = np.array(b); return b[:, 0].min(), b[:, 1].min(), b[:, 2].max(), b[:, 3].max()


# ------------------------------------------------------------------ plan d'ensemble et coupe
def bandes(u, nb):
    """réseau allongé nord-sud : découpé en nb bandes posées côte à côte (la 1 au nord), chacune resserrée sur ses galeries"""
    if nb == 1: return [u]
    h = (u[3] - u[1]) / nb; m = h * .03; B = []
    for n in range(nb):
        y0, y1 = u[3] - (n + 1) * h - m, u[3] - n * h + m; X = []
        for s in R.SC.values():
            if s["poly"] is not None and s["poly"].bounds[3] > y0 and s["poly"].bounds[1] < y1:
                q = s["poly"].intersection(box(u[0], y0, u[2], y1))
                if not q.is_empty: X += [q.bounds[0], q.bounds[2]]
        for a, b, _ in R.NUL:
            if y0 < a[1] < y1: X.append(a[0])
        B.append((min(X), y0, max(X), y1) if X else (u[0], y0, u[2], y1))
    return B


def page_unique(P, A, coupe, vue_=None):
    """coupe : altitudes au lieu du quadrillage ; vue_ : coupe projetée (voir projetee.py)"""
    K = P.section("carte"); u = boite_utile()
    if u is None: print("Aucun dessin à mettre en page."); return
    nb = 1 if coupe else max(1, int(K.get("bandes", 1) or 1)); BD = bandes(u, nb)
    lw, lh = max(b[2] - b[0] for b in BD), max(b[3] - b[1] for b in BD); T = lignes_tableau(P, A); aut = K.get("auteurs", "").strip(); note = K.get("note_plan", "").strip() if not coupe else ("Galeries : volumes calculés par Therion à partir des plans, projetés sur un plan vertical. Leur hauteur est approximative là où elle n’a pas été notée ; une galerie qui part vers l’observateur paraît raccourcie. La surface du sol est prise à son point le plus haut au-dessus des galeries : les entrées, plus bas sur le versant, sont souvent sous la ligne." if vue_ else "")
    # hauteur du pied de page, mesurée à blanc
    def pied(c, pw, y0, f):
        M = 12 * f; w = pw - 2 * M; s = 7.2 * f; bas = [y0]; col = w / 3
        nT = sum(len(q[2]) + 2 for q in T); mx = 8 if nT > 20 else 60
        text(c, "Développement et dénivelé", M * MM, y0 * MM, 10.5 * f, b=True); bas.append(tableau(c, P, T, M * MM, (y0 + 9 * f) * MM, (col - 8 * f) * MM, s, mx) / MM)
        I = presents(den <= 1000)
        if vue_: I = [(q, "contour des volumes de galerie" if q == "wall" else "puits, visées hors des dessins" if q == "nul" else x) for q, x in I if q in ("wall", "nul", "entrance", "ecart")] + ([LEG[-1]] if vue_["sol"] is not None else [])
        text(c, "Légende", (M + col) * MM, y0 * MM, 10.5 * f, b=True); bas.append(legende(c, I, (M + col) * MM, (y0 + 7 * f) * MM, col - 6 * f, 6 * f, s, 3) / MM)
        X = M + 2 * col + 6 * f; y = y0
        if aut: text(c, "Auteurs", X * MM, y * MM, 10.5 * f, b=True); y = para(c, aut, X * MM, (y + 6 * f) * MM, (col - 6 * f) * MM, s) / MM + 2 * f
        if note: y = para(c, note, X * MM, (y + (2 * f if aut else 6 * f)) * MM, (col - 6 * f) * MM, s) / MM
        return max(bas + [y]), X, y
    essai = C.Context(C.PDFSurface(None, 10, 10))
    dem = int(K.get("echelle_projetee" if vue_ else "echelle_coupe" if coupe else "echelle_plan", 0) or 0); choix = None
    pref = [f for f in FORMATS if f[0] != "A0"] if not dem and not vue_ else FORMATS
    for den in ([dem] if dem else []) + [e for e in ECHELLES if not dem or e > dem]:
        for nm, a, b in (pref if den == dem or not dem else FORMATS):
            for pw, ph in ((a, b), (b, a)):
                f = min(1.5, pw / 297); hp = pied(essai, pw, 0, f)[0] + 4 * f; top = 30 * f; w, h = (pw - 24 * f - 6 * f * (nb - 1)) / nb, ph - top - hp - 26 * f
                if lw * 1000 / den + (24 if nb == 1 else 8) <= w and lh * 1000 / den + (24 if nb == 1 else 8) <= h: choix = (den, nm, pw, ph, f, top, w, h, hp); break
            if choix: break
        if choix: break
    if not choix: print("Zone trop grande pour un A0 au 1/10 000."); return
    den, nm, pw, ph, f, top, w, h, hp = choix
    if vue_: d = h - (lh * 1000 / den + 34 * f); h -= d; ph -= d; nm = "%dx%d mm" % (pw, round(ph))     # feuille coupée à la hauteur utile
    if dem and den != dem: print("  ne tient pas dans un A0 au 1/%d : passage au 1/%d" % (dem, den))
    nom = K.get("titre") or P.nom; quoi = "coupe projetée, regard vers %d°" % vue_["regard"] if vue_ else "coupe développée" if coupe else "plan d’ensemble"
    out = fichier(P, "_coupe_projetee_%d.pdf" % vue_["regard"] if vue_ else "_%s_%s.pdf" % ("coupe" if coupe else "plan", nm))
    s = surface(out, pw, ph, nom + " – " + quoi); c = C.Context(s); c.set_source_rgb(1, 1, 1); c.paint(); M = 12 * f; t = A[("total", "")]
    text(c, nom, M * MM, 16 * f * MM, 26 * f, b=True); text(c, " · ".join(x for x in (K.get("sous_titre", ""), "%s au 1/%s" % (quoi, milliers(den))) if x), M * MM, 23.5 * f * MM, 10.5 * f, GRIS)
    text(c, milliers(t["L"]) + " m topographiés", (pw - M) * MM, 15 * f * MM, 14 * f, b=True, ha="r")
    text(c, "dénivelé %.0f m, entre %s et %s m d’altitude" % (max(t["z"]) - min(t["z"]), milliers(max(t["z"])), milliers(min(t["z"]))) + (" ; dont %s m approximatifs" % milliers(t["appr"]) if t["appr"] > 1 else ""), (pw - M) * MM, 21.5 * f * MM, 8.5 * f, GRIS, ha="r")
    pl, perdu = [], []; pas = next(p for p in (10, 20, 25, 50, 100, 200, 250, 500, 1000) if p * 1000 / den >= (12 if vue_ else 40)); full = den <= 1000
    ent = [q for q in R.PT if q["t"] == "entrance"]; g = lambda l: True if den <= 1000 or vue_ else l["k"] in ("cave", "nom", "gal") or l["k"].startswith("puits") and int((re.search(r"\d+", l["t"]) or [0])[0]) >= 40
    vs = []
    for n, b in enumerate(BD):
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; vs.append(V(c, cx - w * den / 2000, cy - h * den / 2000, den, M + n * (w + 6 * f), top, w, h))
    for n, v in enumerate(vs):
        if not coupe: Relief(P, v.b).dessine(v)
        if coupe:
            c.save(); c.set_line_width(.1 * MM)
            for z in np.arange(math.ceil(v.b[1] / pas) * pas, v.b[3], pas): X, Y = v.P(v.b[0], z); c.set_source_rgba(.5, .5, .5, .5); c.move_to(X, Y); c.line_to(X + v.w * MM, Y); c.stroke(); text(c, milliers(z) + " m", X + 1.5 * MM, Y - 1 * MM, 7 * f, GRIS)
            c.restore()
        else: grid(v, pas)
        if vue_ and vue_["sol"] is not None:
            c.save(); c.rectangle(v.ox * MM, v.oy * MM, v.w * MM, v.h * MM); c.clip(); c.set_source_rgb(.55, .42, .28); c.set_line_width(.35 * MM); [path(v, q) for q in vue_["sol"]]; c.stroke(); c.restore()
        cave(v, full)
        if vue_:
            for tx, X, ha in ((vue_["gauche"], v.ox + 16 * f, "l"), (vue_["droite"], v.ox + v.w - 5 * f, "r")): text(c, tx, X * MM, (v.oy + 10 * f) * MM, 18 * f, GRIS, b=True, ha=ha)
        if not full or vue_:
            for q in ent: sym(v, q)
        a, b = labels(v, R.LAB, .95 + .12 * f, 24, [(v.P(*q["p"])[0] - 4, v.P(*q["p"])[1] - 4, v.P(*q["p"])[0] + 4, v.P(*q["p"])[1] + 4) for q in ent], g, .65, 1.5, .03); pl += a; perdu += b
        if not coupe or vue_: ecarts(v, 1.1, (.5,))
        if nb > 1:                                # limite commune avec la bande voisine
            for m, y in ((n + 1, vs[n + 1].b[3] if n + 1 < nb else None), (n - 1, vs[n - 1].b[1] if n else None)):
                if y is None or not v.b[1] < y < v.b[3]: continue
                X, Y = v.P(v.b[0], y); c.set_source_rgb(*RED); c.set_line_width(.25 * MM); c.set_dash([3 * MM, 2 * MM]); c.move_to(X, Y); c.line_to(X + w * MM, Y); c.stroke(); c.set_dash([])
                text(c, "suite : partie %d" % (m + 1), X + (w - 3) * MM, Y - 1.5 * MM if m < n else Y + 4 * f * MM, 7.5 * f, RED, it=True, ha="r", halo=.6)
            text(c, "%d" % (n + 1), (v.ox + 3 * f) * MM, (v.oy + 8 * f) * MM, 16 * f, b=True, halo=.8)
        c.set_source_rgb(*INK); c.set_line_width(.3 * MM); c.set_dash([]); c.rectangle(v.ox * MM, v.oy * MM, v.w * MM, v.h * MM); c.stroke()
    perdu = [x for x in perdu if not any(x is y[0] for y in pl)]
    lb = next((p for p in (400, 200, 100, 50, 20, 10) if p * 1000 / den <= pw * .25), 10); yb = top + h + 5 * f
    bar(c, M * MM, yb * MM, den, lb, 4, 7 * f); X = M + lb * 1000 / den + 12 * f
    if not coupe: north(c, X * MM, (yb + 5 * f) * MM, .8 * f); X += 8 * f
    j = datetime.date.today()
    text(c, ("Quadrillage de %d m, Lambert-93" % pas if P.epsg == 2154 and not coupe else "Altitudes tous les %d m" % pas if coupe else "Quadrillage de %d m, EPSG:%d" % (pas, P.epsg)) + ". %d %s %d." % (j.day, MOIS[j.month - 1], j.year), X * MM, (yb + 3 * f) * MM, 7.5 * f, GRIS)
    pied(c, pw, yb + 17 * f, f); s.finish()
    print("  %s au 1/%d, %d textes placés%s" % (nm, den, len(pl), ", %d sans place : %s" % (len(perdu), ", ".join(x["t"].replace("\n", " ") for x in perdu[:10])) if perdu else "")); print("Écrit :", out)


# ------------------------------------------------------------------ atlas
def choisir_planches(P, Q, tw, th, k, calcul, gardees=()):
    """plus petit nombre de planches couvrant tous les points Q ; k = échelle relative au 1/750.
    gardees : planches déjà numérotées, à conserver devant les nouvelles"""
    MG = 3 * k; iw, ih = tw - 2 * MG, th - 2 * MG; m = .1
    def ins(t): return (Q[:, 0] >= t[0] + MG - m) & (Q[:, 0] <= t[0] + tw - MG + m) & (Q[:, 1] >= t[1] + MG - m) & (Q[:, 1] <= t[1] + th - MG + m)
    f = os.path.join(P.reglages, "boite_planches.json")
    if os.path.exists(f) and not calcul and not gardees:
        J = json.load(open(f))
        if J.get("k") == k: return J["T"], ins
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import csr_matrix
    pas, mg = 13 * k, 9 * k; q = np.unique(np.round(Q / mg), axis=0) * mg; vus, rows, cols, W = set(), [], [], []
    # positions possibles : une grille, limitée à ce qui contient au moins un point
    gx = lambda x: range(int(math.floor((x - tw + mg) / pas)), int(math.floor((x - mg) / pas)) + 1); gy = lambda y: range(int(math.floor((y - th + mg) / pas)), int(math.floor((y - mg) / pas)) + 1)
    for x, y in q:
        for i in gx(x):
            for j in gy(y): vus.add((i, j))
    deja = set()
    for i, j in sorted(vus):
        x, y = i * pas, j * pas; n = np.nonzero((q[:, 0] >= x + mg) & (q[:, 0] <= x + tw - mg) & (q[:, 1] >= y + mg) & (q[:, 1] <= y + th - mg))[0]; z = n.tobytes()
        if not len(n) or z in deja: continue
        deja.add(z); rows += list(n); cols += [len(W)] * len(n); W.append((x, y, len(n)))
    S = csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(q), len(W))); ok = np.asarray(S.sum(1)).ravel() > 0
    print("  choix des planches (%d positions possibles)…" % len(W), flush=True)
    r = milp(1 - 1e-4 * np.array([z[2] for z in W]) / 50, constraints=LinearConstraint(S[ok], 1, np.inf), integrality=np.ones(len(W)), bounds=Bounds(0, 1), options=dict(time_limit=float(P.section("carte").get("temps_planches", 120)), mip_rel_gap=.02))
    if r.x is None: sys.exit("Choix des planches impossible dans le temps donné : augmenter temps_planches dans boite_topo.toml.")
    T = [[W[n][0], W[n][1]] for n in np.nonzero(r.x > .5)[0]]
    cnt = sum(ins(t).astype(int) for t in T)
    for t in T:                                   # recentrage sans perdre de point
        if (ins(t) & (cnt == 1)).any():
            al = Q[ins(t)]; n = [(al[:, 0].min() + al[:, 0].max() - tw) / 2, (al[:, 1].min() + al[:, 1].max() - th) / 2]
            if (ins(n) | ~(ins(t) & (cnt == 1))).all(): cnt += ins(n).astype(int) - ins(t).astype(int); t[0], t[1] = n
    encore = True
    while encore:                                 # planches devenues inutiles, ou fusionnables deux à deux
        encore = False; I = [ins(t) for t in T]; cnt = np.sum(I, axis=0); z = [(i.sum(), n) for n, i in enumerate(I) if not (i & (cnt == 1)).any()]
        if z: T.pop(min(z)[1]); encore = True; continue
        for a in sorted(range(len(T)), key=lambda n: (I[n] & (cnt == 1)).sum()):
            for b in range(len(T)):
                if a == b or abs(T[a][0] - T[b][0]) > tw or abs(T[a][1] - T[b][1]) > th: continue
                p = Q[(I[a] | I[b]) & (cnt - I[a].astype(int) - I[b].astype(int) == 0)]; lo, hi = p.min(0), p.max(0)
                if hi[0] - lo[0] <= iw and hi[1] - lo[1] <= ih: T = [t for n, t in enumerate(T) if n not in (a, b)] + [[(lo[0] + hi[0] - tw) / 2, (lo[1] + hi[1] - th) / 2]]; encore = True; break
            if encore: break
    # planches proches à plus de 45 % : la moins utile s'écarte de l'autre
    com = lambda x, y: (x & y).sum() / max(1, min(x.sum(), y.sum())); refus = set()
    while True:
        I = [ins(t) for t in T]; cnt = np.sum(I, axis=0); K = sorted(((com(I[a], I[b]), a, b) for a in range(len(T)) for b in range(a) if (tuple(T[a]), tuple(T[b])) not in refus), reverse=True)
        if not K or K[0][0] < .45: break
        c0, a, b = K[0]; refus |= {(tuple(T[a]), tuple(T[b])), (tuple(T[b]), tuple(T[a]))}
        for a, b in ((a, b), (b, a)):
            seul = I[a] & (cnt == 1); p = Q[seul]; lo, hi = p.min(0), p.max(0); best = None
            for x in np.linspace(hi[0] - tw + MG, lo[0] - MG, 11):
                for y in np.linspace(hi[1] - th + MG, lo[1] - MG, 11):
                    J = ins([x, y])
                    if not J[seul].all(): continue
                    e = max(com(J, I[n]) for n in range(len(T)) if n != a) - 2e-5 * J.sum()
                    if best is None or e < best[0]: best = (e, [float(x), float(y)])
            if best and best[0] < c0 - .08: T[a] = best[1]; break
    T.sort(key=lambda t: (-round(t[1] / (th * .55)), t[0])); T = list(gardees) + [[float(x) for x in t] for t in T]
    json.dump(dict(k=k, T=T), open(f, "w")); return T, ins


def atlas(P, A):
    K = P.section("carte"); DEN = int(K.get("echelle_atlas", 500)); k = DEN / 750; W, H, OX, OY, PW, PH = 186, 226, 12, 24, 210, 297; tw, th = W * DEN / 1000, H * DEN / 1000
    Q = []
    def smp(co):
        X = np.array([q[:2] for q in co], float)
        for p, q in zip(X, X[1:]): n = max(1, int(np.hypot(*(q - p)) / (3 * k))); Q.extend(p + (q - p) * np.arange(n + 1)[:, None] / n)
    for s in R.SC.values():
        if s["poly"] is not None: [smp(r) for r in s["rings"]]
    for a, b, _ in R.NUL: smp([a, b])
    if not Q: print("Rien à dessiner."); return
    Q = np.unique(np.round(np.array(Q) / (3 * k)), axis=0) * 3 * k
    T, ins = choisir_planches(P, Q, tw, th, k, bool(K.get("recalculer_planches", False)))
    hors = ~np.any([ins(t) for t in T], axis=0)
    if hors.any():                                # galeries nouvelles : planches ajoutées à la fin, les numéros existants ne bougent pas
        n = len(T); T, _ = choisir_planches(P, Q[hors], tw, th, k, True, T)
        print("  galeries nouvelles : %d planches ajoutées à la suite des %d existantes" % (len(T) - n, n))
    geo = [s["poly"] for s in R.SC.values() if s["poly"] is not None] + [LineString([a[:2], b[:2]]).buffer(.5) for a, b, _ in R.NUL]
    U = unary_union(geo).simplify(.5); u = U.bounds; nom = K.get("titre") or P.nom; t0 = A[("total", "")]
    cav = lambda sv: P.cavite(sv) or sv.split(".")[0]
    names = []; CP = collections.defaultdict(set)
    big = lambda l: l["k"] in ("cave", "gal", "nom", "puitsn") and l["t"].lower() not in ("puits", "salle", "boyau", "méandre", "amont", "aval")
    IDX = collections.defaultdict(set)
    ks = {re.sub(r"\s+", " ", l["t"].replace("\n", " ")) for l in R.LAB if big(l)}; ligi = 27; npi = math.ceil(len(ks) / 4 / 78) if ks else 0
    P0 = 4 + npi
    for n, t in enumerate(T):
        b = box(t[0], t[1], t[0] + tw, t[1] + th); S = collections.Counter(); G = collections.Counter()
        for s in R.SC.values():
            if s["poly"] is not None and s["poly"].intersects(b): a = s["poly"].intersection(b).area; S[cav(s["sv"])] += a; G[s["et"]] += a
        for a, q, sv in R.NUL:
            if b.contains(Point(a[:2])): S[cav(sv)] += 1; G[P.groupe(sv)] += 1
        names.append(([x for x, _ in S.most_common(4)], G.most_common(1)[0][0] if G else ""))
        for x in S: CP[x].add(n + P0)
        for l in R.LAB:
            if big(l) and b.contains(Point(l["x"], l["y"])): IDX[re.sub(r"\s+", " ", l["t"].replace("\n", " "))].add(n + P0)
    out = fichier(P, "_atlas_A4.pdf")
    s = surface(out, PW, PH, nom + " – atlas"); c = C.Context(s); LK = []; lost = []; j = datetime.date.today()
    def cadre(w, h, m):                           # vue d'ensemble : échelle qui fait tout tenir
        return max((u[2] - u[0]) / (w - m), (u[3] - u[1]) / (h - m)) * 1000
    # 1 couverture
    d = cadre(210, 215, 30); v = V(c, (u[0] + u[2]) / 2 - 105 * d / 1000, (u[1] + u[3]) / 2 - (297 - 170) * d / 1000, d, 0, 0, 210, 297); c.set_source_rgb(.95, .955, .95); c.paint(); Relief(P, v.b).dessine(v, False, 50); (cave(v, False) if d < 6000 else vue(c, v, .1))
    c.rectangle(0, 0, PW * MM, 62 * MM); c.set_source_rgba(1, 1, 1, .93); c.fill(); sz = 34
    while size(c, nom, sz, False, True)[0] > 182 * MM: sz -= 1
    text(c, nom, 14 * MM, 30 * MM, sz, b=True); text(c, "Atlas topographique au 1/%d" % DEN, 14 * MM, 42 * MM, 17, GRIS); text(c, " · ".join(x for x in (K.get("sous_titre", ""), "%s %d" % (MOIS[j.month - 1], j.year)) if x), 14 * MM, 51 * MM, 11, GRIS)
    c.rectangle(0, 277 * MM, PW * MM, 20 * MM); c.set_source_rgba(1, 1, 1, .93); c.fill(); text(c, "%s m topographiés  ·  dénivelé total %.0f m  ·  %d planches" % (milliers(t0["L"]), max(t0["z"]) - min(t0["z"]), len(T)), 14 * MM, 289 * MM, 11, b=True); c.show_page()
    # 2 tableau d'assemblage
    text(c, "Tableau d’assemblage", 12 * MM, 20 * MM, 20, b=True); text(c, "Les numéros sont ceux des pages.", 12 * MM, 27 * MM, 9, GRIS)
    b = [min(t[0] for t in T), min(t[1] for t in T), max(t[0] for t in T) + tw, max(t[1] for t in T) + th]
    nb = min(3, max(1, round(math.sqrt((b[3] - b[1]) / (b[2] - b[0]) / 1.4)))); w, h = (126 - 4 * (nb - 1)) / nb, 250; dy = (b[3] - b[1]) / nb; LV = []
    for g in range(nb):                           # réseau allongé : plusieurs bandes côte à côte, la première au nord
        lo, hi = b[3] - (g + 1) * dy, b[3] - g * dy; q = [t for t in T if lo <= t[1] + th / 2 <= hi] or T; LV.append((min(t[0] for t in q), min(t[1] for t in q), max(t[0] for t in q) + tw, max(t[1] for t in q) + th, q))
    d = max(max((x[2] - x[0]) / (w - 4), (x[3] - x[1]) / (h - 4)) for x in LV) * 1000
    for g, x in enumerate(LV):
        v = V(c, (x[0] + x[2]) / 2 - w * d / 2000, x[3] + 2 * d / 1000 - h * d / 1000, d, 72 + g * (w + 4), 34, w, h)
        bas = min(v.P(0, x[1])[1] + 1 * MM, (v.oy + h) * MM); c.save(); c.rectangle(v.ox * MM, v.oy * MM, w * MM, bas - v.oy * MM); c.clip(); vue(c, v, .1)
        for n, t in enumerate(T):
            if not any(t is o for o in x[4]): continue
            a, q = v.P(t[0], t[1] + th); a1, q1 = v.P(t[0] + tw, t[1]); c.set_source_rgba(*RED, .55); c.set_line_width(.15 * MM); c.rectangle(a, q, a1 - a, q1 - q); c.stroke()
            mx, my = (a + a1) / 2, (q + q1) / 2; text(c, str(n + P0), mx, my + 2.6, max(5.5, min(9, (a1 - a) / 3)), RED, b=True, ha="c", halo=.55); LK.append((2, mx - 6, my - 5, mx + 6, my + 5, n + P0))
        c.restore()
    y = 42 * MM; ordre = list(P.groupes) + [""] if P.groupes else [""]
    gc = {x: next((P.groupe(q["sv"]) for q in R.SC.values() if cav(q["sv"]) == x), "") or next((P.groupe(sv) for _, _, sv in R.NUL if cav(sv) == x), "") for x in CP}
    for g in ordre:
        q = sorted(x for x in CP if gc[x] == g or not P.groupes)
        if not q: continue
        if g: carre(c, 12 * MM, y, 7.5, g); y = para(c, g, 17 * MM, y, 50 * MM, 8.4, INK) + 1
        for x in q:
            if not P.groupes: carre(c, 12 * MM, y, 6, x)
            if y < 284 * MM: y = para(c, "%s, p. %s" % (x, ", ".join(map(str, sorted(CP[x])))), 17 * MM, y, 50 * MM, 7.6, GRIS) - 1.8
        y += 2.5 * MM
    c.show_page()
    # 3 légende, tableau, auteurs
    TT = lignes_tableau(P, A); aut = K.get("auteurs", "").strip()
    def page3(c, s):                              # s : taille du texte ; rend la hauteur occupée
        text(c, "Légende", 12 * MM, 20 * MM, 20, b=True); y = legende(c, presents(), 14 * MM, 30 * MM, 184, 6.5 * s / 9, s) + 7 * MM
        text(c, "Développement et dénivelé", 12 * MM, y, 14, b=True); y1 = tableau(c, P, TT, 12 * MM, y + 10 * MM, 118 * MM, s)
        para(c, "Échelle des planches : 1/%d. Quadrillage de 50 m, nord en haut. Deux planches voisines se recouvrent de quelques mètres ; les renvois en marge mènent à la page suivante. Les coordonnées des entrées ne sont pas imprimées." % DEN, 140 * MM, y + 10 * MM, 58 * MM, 8.5)
        if aut: text(c, "Auteurs", 12 * MM, y1 + 5 * MM, 14, b=True); y1 = para(c, aut, 12 * MM, y1 + 12 * MM, 186 * MM, min(7.4, s))
        return y1
    essai = C.Context(C.PDFSurface(None, 10, 10)); sz = 9.
    while sz > 4.5 and page3(essai, sz) > 287 * MM: sz -= .25
    page3(c, sz); c.show_page()
    # index
    ks = sorted(IDX, key=lambda q: "".join(x for x in unicodedata.normalize("NFD", q.lower()) if x.isalnum()))
    for pg in range(npi):
        text(c, "Index des lieux", 12 * MM, 18 * MM, 20, b=True); part = ks[pg * 312:(pg + 1) * 312]; rows = max(1, math.ceil(len(part) / 4)); rh = min(9.4, 262 * MM / rows)
        for i, q in enumerate(part):
            x = (12 + (i // rows) * 47) * MM; y = 27 * MM + (i % rows) * rh; z = ", ".join(map(str, sorted(IDX[q]))); q2 = q
            while size(c, q2, 6.2, False, False)[0] > 45 * MM - size(c, z, 6.2, False, True)[0] - 6 and len(q2) > 3: q2 = q2.rstrip("…")[:-2].rstrip() + "…"
            text(c, q2, x, y, 6.2); text(c, z, x + 44.5 * MM, y, 6.2, RED, b=True, ha="r")
        c.show_page()
    # planches
    for n, t in enumerate(T):
        nm, e = names[n]; tx = "  ·  ".join(nm); sz = 13
        while size(c, tx, sz, False, True)[0] > 165 * MM and sz > 7: sz -= .5
        text(c, tx, OX * MM, 15 * MM, sz, b=True); text(c, e if P.groupes else "", OX * MM, 20.5 * MM, 8.5, GRIS); text(c, str(n + P0), (PW - 12) * MM, 18 * MM, 22, RED, b=True, ha="r")
        v = V(c, t[0], t[1], DEN, OX, OY, W, H); grid(v, 50); cave(v); B = box(*v.b); ob = []
        for p in R.PT:
            if p["t"] in ("continuation", "entrance", "air-draught", "water-flow", "narrow-end", "dig", "breakdown-choke") and B.contains(Point(p["p"])): X, Y = v.P(*p["p"]); ob.append((X - 4, Y - 4, X + 4, Y + 4))
        _, l = labels(v, R.LAB, 1.0, 20, ob, None, .6, .9, .035); lost += [(n + P0, x["t"].replace("\n", " ")) for x in l]; ecarts(v)
        c.set_source_rgb(*INK); c.set_line_width(.3 * MM); c.set_dash([]); c.rectangle(OX * MM, OY * MM, W * MM, H * MM); c.stroke(); PR = collections.defaultdict(list)
        def libre(cote, x, pas, lo, hi):
            for q in range(40):
                for z in (x + q * 3, x - q * 3):
                    if lo <= z <= hi and all(abs(z - o) >= pas for o in PR[cote]): PR[cote].append(z); return z
            return x
        for m, q in enumerate(T):
            if m == n: continue
            du, dv = q[0] - t[0], q[1] - t[1]; I = B.intersection(box(q[0], q[1], q[0] + tw, q[1] + th)).intersection(U)
            if I.is_empty: continue
            o = I.centroid
            if abs(dv) > abs(du) * .6 and abs(dv) > 20 * k: X = libre("h" if dv > 0 else "b", min(max(v.P(o.x, 0)[0], (OX + 6) * MM), (OX + W - 6) * MM), 34, (OX + 6) * MM, (OX + W - 6) * MM); Y = (OY - 1.6) * MM if dv > 0 else (OY + H + 4) * MM; text(c, "p. %d" % (m + P0), X, Y, 7.5, RED, b=True, ha="c"); LK.append((n + P0, X - 14, Y - 8, X + 14, Y + 3, m + P0))
            elif abs(du) > 20 * k: Y = libre("d" if du > 0 else "g", min(max(v.P(0, o.y)[1], (OY + 6) * MM), (OY + H - 6) * MM), 26, (OY + 6) * MM, (OY + H - 6) * MM); X = (OX + W + 4.2) * MM if du > 0 else (OX - 2) * MM; text(c, "p. %d" % (m + P0), X, Y, 7.5, RED, b=True, ha="c", a=math.pi / 2); LK.append((n + P0, X - 8, Y - 14, X + 3, Y + 14, m + P0))
        lb = 50 if DEN > 300 else 20; bar(c, (OX + 2) * MM, (PH - 32) * MM, DEN, lb, 5, 7); X = OX + lb * 1000 / DEN + 6; text(c, "1/%d" % DEN, X * MM, (PH - 30.6) * MM, 9, b=True); north(c, (X + 24) * MM, (PH - 25) * MM); text(c, nom + " – atlas %d" % j.year, (OX + 2) * MM, (PH - 14) * MM, 7, GRIS)
        # vignette de situation, en bas à droite
        q = max(min((u[2] - u[0]) / 42, (u[3] - u[1]) / 36), 2.2 * tw / 44) * 1000; vw, vh = 44, 38
        def centre(x, lo, hi, l): return (lo + hi) / 2 if hi - lo <= l else min(max(x, lo + l / 2), hi - l / 2)
        gx, gy = centre(t[0] + tw / 2, u[0], u[2], (vw - 2) * q / 1000), centre(t[1] + th / 2, u[1], u[3], (vh - 2) * q / 1000)
        vv = V(c, gx - vw * q / 2000, gy - vh * q / 2000, q, PW - 12 - vw, PH - 42, vw, vh); c.save(); c.rectangle(vv.ox * MM, vv.oy * MM, vw * MM, vh * MM); c.clip_preserve(); c.set_source_rgb(.965, .965, .96); c.fill(); vue(c, vv, .13)
        a, z = vv.P(t[0], t[1] + th); a1, z1 = vv.P(t[0] + tw, t[1]); c.set_source_rgba(*RED, .18); c.rectangle(a, z, a1 - a, z1 - z); c.fill_preserve(); c.set_source_rgb(*RED); c.set_line_width(.3 * MM); c.stroke(); c.restore(); c.show_page()
    s.finish()
    try:                                          # liens cliquables entre pages
        from pypdf import PdfReader, PdfWriter
        from pypdf.annotations import Link
        w = PdfWriter(clone_from=out)
        for p, a, b, a1, b1, z in LK: w.add_annotation(p - 1, Link(rect=(a, PH * MM - b1, a1, PH * MM - b), target_page_index=z - 1, border=[0, 0, 0]))
        for pg in w.pages: pg.compress_content_streams()
        w.write(out)
    except ImportError: print("  pypdf absent : atlas sans liens cliquables")
    print("  %d planches%s" % (len(T), ", %d textes sans place : %s" % (len(lost), ", ".join("%s (p. %d)" % (b, a) for a, b in lost[:10])) if lost else "")); print("Écrit :", out)


def vue(c, v, q):
    for i in R.ZS:
        s = R.SC[i]
        if s["poly"] is None: continue
        c.set_source_rgb(*[x * .58 for x in R.FILL.get(s["et"], R.PALE[0])]); c.new_path()
        for r in s["rings"]: path(v, r, True, q)
        c.fill_preserve(); c.set_line_width(.08 * MM); c.stroke()
    c.set_source_rgb(.45, .45, .45); c.set_line_width(.12 * MM)
    for a, b, _ in R.NUL: c.move_to(*v.P(*a[:2])); c.line_to(*v.P(*b[:2]))
    c.stroke()


def lancer(P, args, cmd):
    print("\n%s : %s" % (P.nom, cmd)); D, M = lire(P, "extended" if cmd == "coupe" else "plan")
    if D is None: return
    if cmd == "coupe" and not D[0]: print("Aucun dessin en coupe dans les maps du projet."); return
    A = chiffres(P, M); noms = list(P.groupes) or [n for (g, n), x in sorted(A.items(), key=lambda q: -q[1]["L"]) if g == "cavité"]
    K = P.section("carte"); police = K.get("police", "Arial")
    if cmd in ("atlas", "cartes"): R.preparer(D, police, noms); atlas(P, A)
    if cmd in ("plan", "cartes"):
        sans = K.get("plan_sans", []); hors = lambda sv: any(P.dans(sv, k) for k in sans)
        if sans:                                  # petites cavités écartées du plan (elles restent dans l'atlas)
            S = {i: s for i, s in D[0].items() if not hors(s["sv"])}
            D = (S,) + tuple([q for q in x if q["sc"] in S] for x in D[1:4]) + ([q for q in D[4] if not hors(q[2])], D[5])
        R.preparer(D, police, noms); page_unique(P, A, False)
    if cmd == "projetee":
        from . import projetee
        D, vu = projetee.preparer(P, M, D, args)
        if D: R.NUL_PLEIN = True; R.preparer(D, police, noms); page_unique(P, A, True, vu)
    if cmd == "coupe": R.preparer(D, police, noms); page_unique(P, A, True)
