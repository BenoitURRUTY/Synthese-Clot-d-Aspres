# -*- coding: utf-8 -*-
"""dessins : inventaire des scraps, symboles incomplets, textes, scraps oubliés dans les maps."""
import collections, os, re
from .commun import ecrire_csv

ORIENTES = {"air-draught": "courant d'air", "water-flow": "écoulement", "gradient": "pente", "entrance": "entrée"}


def lire_th2(f):
    """[(scrap, projection, ligne, [objets])] ; objet = (genre, type, sous-type, options, ligne, x, y)"""
    S, cur = [], None
    for n, l in enumerate(open(f, encoding="utf-8", errors="replace"), 1):
        l = l.strip()
        m = re.match(r"scrap\s+(\S+)(.*)", l)
        if m:
            p = re.search(r"-proj(?:ection)?\s+(\[[^\]]*\]|\S+)", m[2])
            cur = (m[1], p[1].strip("[]").split()[0] if p else "plan", n, [], m[2]); S.append(cur); continue
        if l.startswith("endscrap"): cur = None; continue
        if cur is None: continue
        m = re.match(r"point\s+(\S+)\s+(\S+)\s+(\S+)(.*)", l)
        if m: g, t, o, x, y = "point", m[3], m[4], float(m[1]), float(m[2])
        else:
            m = re.match(r"(line|area)\s+(\S+)(.*)", l)
            if not m: continue
            g, t, o, x, y = m[1], m[2], m[3], None, None
        t, _, st = t.partition(":")
        q = re.search(r'-subtype\s+"?([\w-]+)', o)
        cur[3].append((g, t, st if t != "u" else "", o, n, x, y) if not q else (g, t, q[1], o, n, x, y))
    return S


def lancer(P, args):
    L = P.lu(); R, T, I = [], [], []
    ref = set()                                  # scraps cités dans une map
    connus = {k.split("@")[0] for k in L.scraps} | {k.split("@")[0] for k in L.maps} | {s.split(".")[0] for s in L.titres}
    for k, v in L.maps.items():
        for nom, sv, f, n in v:
            b = nom.split("@")[0]; ref.add(b)
            if b not in connus: R.append(("map qui cite un dessin inexistant", L.rel(f), n, "%s dans %s" % (nom, k.split("@")[0])))
    for k, (pr, f, n) in L.scraps.items():
        if k.split("@")[0] not in ref: R.append(("dessin absent de toutes les maps (n'apparaîtra pas)", L.rel(f), n, k.split("@")[0]))
    vus = set(); S = 0; C = collections.Counter()
    for k, (pr, f, n) in L.scraps.items():
        if f in vus: continue
        vus.add(f); r = L.rel(f)
        for nom, proj, n0, O, opt in lire_th2(f):
            S += 1; c = collections.Counter(o[1] for o in O if o[0] == "point"); li = collections.Counter(o[1] for o in O if o[0] == "line")
            st = c.pop("station", 0)
            I.append((r, nom, proj, st, sum(li.values()), li.get("wall", 0), sum(c.values()), ", ".join("%s %d" % q for q in (c + collections.Counter({a: b for a, b in li.items() if a != "wall"})).most_common(12))))
            if st < 2: R.append(("dessin calé sur moins de 2 stations", r, n0, "%s : %d" % (nom, st)))
            if "-scale" not in opt: R.append(("dessin sans échelle", r, n0, nom))
            if not li.get("wall") and proj == "plan" and O: R.append(("dessin sans paroi", r, n0, nom))
            for g, t, s, o, ln, x, y in O:
                C[t] += g == "point"
                if g == "point" and t in ORIENTES and not re.search(r"-orient", o) and t != "entrance":
                    R.append(("%s sans orientation" % ORIENTES[t], r, ln, nom))
                if t == "air-draught" and s not in ("summer", "winter"): R.append(("courant d'air sans saison", r, ln, nom))
                if t == "air-draught" and "-scale" not in o: R.append(("courant d'air sans intensité (-scale xs à xl)", r, ln, nom))
                if g == "point" and t == "station" and "-name" not in o: R.append(("station du dessin sans nom", r, ln, nom))
                m = re.search(r'-(?:text|value)\s+(?:"([^"]*)"|(\[[^\]]*\])|(\S+))', o)
                if t in ("label", "remark", "altitude", "height", "passage-height", "dimensions", "date"):
                    if m: T.append((r, ln, nom, proj, t, re.sub(r"<[^>]*>", " ", m[1] or m[2] or m[3]).strip()))
                    elif t != "altitude": R.append(("%s sans texte ni valeur" % t, r, ln, nom))
    f1, f2, f3 = (os.path.join(P.sortie, x) for x in ("dessins.csv", "dessins_a_completer.csv", "textes.csv"))
    ecrire_csv(f1, ("fichier", "dessin", "projection", "stations", "lignes", "parois", "points", "contenu"), I)
    ecrire_csv(f2, ("à compléter", "fichier", "ligne", "détail"), sorted(R, key=lambda r: (r[0], r[1], r[2])))
    ecrire_csv(f3, ("fichier", "ligne", "dessin", "projection", "type", "texte"), T)
    print("\n%s : %d dessins, %d textes" % (P.nom, S, len(T)))
    N = collections.Counter(r[0] for r in R)
    for q, n in N.most_common():
        e = next(r for r in R if r[0] == q); print("  %4d  %-58s ex. %s:%s %s" % (n, q, e[1], e[2], e[3]))
    # stations levées qui ne servent à aucun dessin en plan : fait par « plan », à partir du dessin calculé
    print("\nListes :\n  %s\n  %s\n  %s" % (f1, f2, f3))
