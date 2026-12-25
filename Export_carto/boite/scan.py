# -*- coding: utf-8 -*-
"""superposer : pose la polygonale calculée sur un plan ancien scanné, pour voir où ils divergent.
pdf : sort les textes et les flèches d'un ancien plan PDF vectoriel, et les textes absents des dessins."""
import collections, csv, math, os, re, sys, unicodedata
from .commun import Modele, ecrire_csv


def chemin(P, f):
    q = f if os.path.exists(f) else os.path.join(P.racine, f)
    if not os.path.exists(q): sys.exit("Fichier introuvable : " + f)
    return q


def superposer(P, args):
    if len(args) < 2: sys.exit("""Il faut deux fichiers : l'image du plan, et un fichier de calage .csv avec une ligne par point :
    station@survey ; x ; y
x et y sont les pixels lus dans un logiciel d'image (Paint les affiche en bas à gauche). Trois points au moins, bien écartés.""")
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    from .faute import trouver
    Image.MAX_IMAGE_PIXELS = None; img, cal = (chemin(P, a) for a in args[:2]); M = Modele(P)
    if not M.ok: return
    pts = []
    for l in open(cal, encoding="utf-8-sig"):
        w = [x.strip() for x in re.split(r"[;\t,]", l.split("#")[0].strip())]
        if len(w) >= 3 and w[0]:
            try: pts.append((trouver(P.lu(), w[0], set(M.st)), float(w[1]), float(w[2])))
            except ValueError: continue
    if len(pts) < 2: sys.exit("Deux points de calage au moins (trois pour contrôler).")
    # similitude (échelle, rotation, translation) : un plan juste ne demande rien de plus
    z = np.array([complex(*M.st[s][:2]) for s, _, _ in pts]); w = np.array([complex(x, -y) for _, x, y in pts]); z0 = z.mean()
    A = np.c_[z - z0, np.ones(len(z))]; (a, b), *_ = np.linalg.lstsq(A, w, rcond=None); f = lambda q: (lambda u: (u.real, -u.imag))(a * (complex(q[0], q[1]) - z0) + b)
    print("\nÉchelle : %.2f pixels par mètre ; plan tourné de %.1f°" % (abs(a), math.degrees(np.angle(a))))
    if len(pts) > 2:
        print("Écart à chaque point de calage :")
        for (s, x, y) in pts: X, Y = f(M.st[s]); print("   %-28s %6.1f m" % (s.split("@")[0], math.hypot(X - x, Y - y) / abs(a)))
    im = Image.open(img).convert("RGB"); d = ImageDraw.Draw(im); W, H = im.size; e = max(2, round(max(W, H) / 1800))
    filtre = args[2] if len(args) > 2 else ""; n = 0
    try: ft = ImageFont.truetype("arial.ttf", 6 * e + 4)
    except OSError:
        try: ft = ImageFont.load_default(6 * e + 4)
        except TypeError: ft = ImageFont.load_default()
    vus = []
    for v, (p, q, sv, *_r) in M.paires:
        if filtre and not P.dans(sv, filtre): continue
        A_, B_ = f(p), f(q)
        if not any(-50 < X < W + 50 and -50 < Y < H + 50 for X, Y in (A_, B_)): continue
        d.line([A_, B_], fill=(225, 0, 0), width=e); n += 1
        for s, o in ((v.de, A_), (v.vers, B_)):
            if all(math.dist(o, u) > 14 * e for u in vus): d.text((o[0] + 2 * e, o[1] + e), s.split("@")[0], fill=(0, 0, 230), font=ft); vus.append(o)
    for s, x, y in pts: d.ellipse([x - 4 * e, y - 4 * e, x + 4 * e, y + 4 * e], outline=(0, 150, 0), width=e)
    o = os.path.join(P.sortie, "superposition_" + os.path.splitext(os.path.basename(img))[0] + ".png"); im.save(o); print("%d visées tracées.\nÉcrit : %s" % (n, o))


def _norme(t):
    t = "".join(c for c in unicodedata.normalize("NFD", re.sub(r"<[^>]*>", " ", t).lower()) if not unicodedata.combining(c)); return re.sub(r"[^a-z0-9]+", "", t)


def pdf(P, args):
    if not args: sys.exit("Donner le fichier PDF.")
    try: import pymupdf
    except ImportError: import fitz as pymupdf
    from .dessins import lire_th2
    f = chemin(P, args[0]); D = pymupdf.open(f); T, F = [], []
    connus = set()
    for g in {x[1] for x in P.lu().scraps.values()}:
        for *_x, O, _o in lire_th2(g):
            for q in O:
                m = re.search(r'-(?:text|value)\s+(?:"([^"]*)"|(\[[^\]]*\])|(\S+))', q[3])
                if m: connus.add(_norme(m[1] or m[2] or m[3] or ""))
    connus.discard("")
    tout = "|".join(sorted(connus))
    for n, pg in enumerate(D, 1):
        for b in pg.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                t = "".join(s["text"] for s in l["spans"]).strip()
                if not t: continue
                s = l["spans"][0]; k = _norme(t); T.append((n, l["bbox"][0], l["bbox"][1], math.degrees(math.atan2(-l["dir"][1], l["dir"][0])), s["size"], "#%06x" % s["color"], t, "" if not k else "oui" if k in connus or len(k) > 4 and k in tout else "non"))
        for g in pg.get_drawings():
            c = g.get("color") or g.get("fill")
            if not c or len(c) < 3 or max(c) - min(c) < .25: continue            # on ne garde que ce qui est en couleur
            q = []
            for i in g["items"]:
                if i[0] == "l": q += [i[1], i[2]]
                elif i[0] == "c": q += [i[1], i[4]]
            if len(q) < 2: continue
            L = sum(math.dist(u, v) for u, v in zip(q, q[1:])); a, z = q[0], q[-1]
            if 2 < math.dist(a, z) < 80: F.append((n, "#%02x%02x%02x" % tuple(round(x * 255) for x in c[:3]), a.x, a.y, z.x, z.y, math.degrees(math.atan2(z.x - a.x, a.y - z.y)) % 360, L, len(g["items"])))
    b = os.path.splitext(os.path.basename(f))[0]; o1, o2 = (os.path.join(P.sortie, x % b) for x in ("pdf_%s_textes.csv", "pdf_%s_traits_couleur.csv"))
    ecrire_csv(o1, ("page", "x", "y", "angle", "taille", "couleur", "texte", "présent dans les dessins"), T); ecrire_csv(o2, ("page", "couleur", "x1", "y1", "x2", "y2", "azimut sur la feuille", "longueur", "segments"), F)
    if not T and not F: print("Aucun texte ni trait : ce PDF est une image scannée. Utiliser « superposer »."); return
    m = [t[6] for t in T if t[7] == "non"]
    print("\n%s : %d textes, dont %d absents des dessins ; %d traits en couleur" % (b, len(T), len(m), len(F)))
    print("  absents : " + ", ".join(m[:40]) + (" …" if len(m) > 40 else "")); print("  couleurs des traits :", ", ".join("%s %d" % q for q in collections.Counter(x[1] for x in F).most_common(6)))
    print("  Un trait dessiné de la queue vers la pointe donne le sens de la flèche ; vérifier sur deux ou trois flèches avant de s'y fier.\nTableaux :\n  %s\n  %s" % (o1, o2))


def lancer(P, args, cmd): return superposer(P, args) if cmd == "superposer" else pdf(P, args)
