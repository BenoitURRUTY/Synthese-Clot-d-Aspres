# -*- coding: utf-8 -*-
"""Socle commun : réglages du projet, lecture des .th, lancement de Therion."""
import collections, csv, glob, json, math, os, re, shutil, subprocess, sys, tempfile, time

try:
    import tomllib
except ImportError:                       # Python < 3.11
    import tomli as tomllib

FICHIER = "boite_topo.toml"
IGNORES = re.compile(r"(?i)(^|[\\/])(archives?[^\\/]*|old|ancien[^\\/]*|minutes|sauvegardes?|outputs?|resultats_boite|\.git)([\\/]|$)")


# ------------------------------------------------------------------ réglages
class Projet:
    """Réglages d'un projet (boite_topo.toml, posé à la racine du projet Therion)."""

    def __init__(self, dossier):
        self.racine = os.path.abspath(dossier)
        # à la racine du projet, ou dans le dossier de la boîte si elle est rangée dans le projet
        ici = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        lieux = [self.racine] + ([ici] if os.path.dirname(ici) == self.racine else []) + [os.path.join(self.racine, x) for x in ("Export_carto", "Boite_topo")]
        chemin = next((c for c in (os.path.join(x, FICHIER) for x in lieux) if os.path.exists(c)), "")
        self.reglages = os.path.dirname(chemin)
        if not chemin:
            sys.exit("Pas de %s dans %s : lancer d'abord « init »." % (FICHIER, self.racine))
        with open(chemin, "rb") as f:
            try:
                self.conf = tomllib.load(f)
            except tomllib.TOMLDecodeError as e:
                sys.exit("%s mal écrit : %s" % (FICHIER, e))
        p = self.conf.get("projet", {})
        self.nom = p.get("nom", os.path.basename(self.racine))
        self.principal = os.path.join(self.racine, p["principal"])
        self.epsg = int(p.get("epsg", 2154))
        self.mnt = os.path.join(self.racine, p["mnt"]) if p.get("mnt") else None
        self.sortie = os.path.join(self.racine, p.get("sortie", "Outputs/boite_topo"))
        self.tmp = os.path.join(self.sortie, "tmp")
        os.makedirs(self.tmp, exist_ok=True)
        ign = os.path.join(self.sortie, ".gitignore")          # résultats recalculables : hors du dépôt git
        if not os.path.exists(ign): open(ign, "w").write("*\n")
        self.therion = p.get("therion") or None
        self.cavites = self.conf.get("cavites", {})      # chemin de survey -> nom affiché
        self.groupes = self.conf.get("groupes", {})      # nom du groupe -> liste de chemins de survey
        self._lu = None

    def section(self, nom):
        return self.conf.get(nom, {})

    def lu(self):
        if self._lu is None:
            self._lu = Lecture(self.principal)
        return self._lu

    @staticmethod
    def dans(survey, cle):
        """vrai si le survey « a.b.racine » est « cle » ou se trouve dedans"""
        return "." + cle + "." in "." + survey + "."

    def cavite(self, survey):
        """nom affiché de la cavité à laquelle appartient un survey « a.b.racine »"""
        best = None
        for k, v in self.cavites.items():
            if self.dans(survey, k) and (best is None or len(k) > len(best[0])):
                best = (k, v)
        return best[1] if best else None

    def groupe(self, survey):
        best = None
        for g, L in self.groupes.items():
            for k in L:
                if self.dans(survey, k) and (best is None or len(k) > len(best[0])):
                    best = (k, g)
        return best[1] if best else ""


def ecrire_csv(chemin, entete, lignes):
    """CSV lisible directement par Excel en français (point-virgule, virgule décimale)."""
    def v(x):
        if isinstance(x, float):
            return ("%.2f" % x).replace(".", ",")
        return "" if x is None else x
    try:
        with open(chemin, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(entete)
            for l in lignes:
                w.writerow([v(x) for x in l])
    except PermissionError:
        sys.exit("Impossible d'écrire %s : le fermer dans Excel puis relancer." % chemin)


# ------------------------------------------------------------------ lecture des .th
ANGLE = {"deg": 1.0, "degree": 1.0, "degrees": 1.0, "grad": .9, "grads": .9, "gon": .9,
         "mil": .9, "mils": .9, "min": 1 / 60., "minute": 1 / 60., "minutes": 1 / 60.}
LONG = {"m": 1.0, "meter": 1.0, "meters": 1.0, "metre": 1.0, "metres": 1.0, "cm": .01, "centimeter": .01,
        "centimeters": .01, "centimetre": .01, "centimetres": .01, "in": .0254, "inch": .0254, "inches": .0254,
        "ft": .3048, "feet": .3048, "foot": .3048, "feets": .3048, "yd": .9144, "yard": .9144, "yards": .9144}
ALIAS = {"tape": "length", "bearing": "compass", "gradient": "clino", "backbearing": "backcompass",
         "backgradient": "backclino", "backtape": "backlength", "counter": "count", "fromcounter": "fromcount",
         "tocounter": "tocount", "depthchange": "depthchange", "dz": "depthchange", "ceiling": "up", "floor": "down"}

Visee = collections.namedtuple("Visee", "de vers L az cl v bloc fichier ligne survey drap brut")
# de, vers : « station@survey » ; L, az, cl : longueur (m), azimut et pente (degrés) ; v : vecteur est, nord, haut
Bloc = collections.namedtuple("Bloc", "n survey fichier ligne date equipe explo declinaison")


def _nombre(s):
    try:
        return float(s)
    except ValueError:
        return None


def mots(l):
    """découpe une ligne en respectant "guillemets" et [crochets]"""
    return [(a if q == '"' else b) for q, a, b in re.findall(r'(")([^"]*)"|(?:)(\[[^\]]*\]|[^\s"]+)', l)] or l.split()


class Lecture:
    """Lit tout le projet à partir du fichier principal, en suivant les « input »."""

    def __init__(self, principal):
        self.visees, self.blocs, self.equates, self.fixes = [], [], [], []
        self.scraps, self.maps, self.fichiers = {}, {}, []
        self.entrees, self.alertes, self.compteurs = {}, [], []
        self.plat = []                    # le projet mis à plat (sans dessins), pour un calcul rapide
        self.principal = os.path.abspath(principal)
        self.racine = os.path.dirname(self.principal)
        self.titres = {}
        self._fichier(self.principal, [])

    # noms
    def _abs(self, nom, pile):
        """nom relatif -> « station@a.b.racine »"""
        st, _, sv = nom.partition("@")
        ici = ".".join(reversed(pile))
        return st + "@" + (sv + "." + ici if sv and ici else sv or ici)

    def rel(self, f):
        return os.path.relpath(f, self.racine)

    def _lignes(self, chemin):
        brut = open(chemin, "rb").read()
        for enc in ("utf-8-sig", "cp1252", "latin-1"):
            try:
                t = brut.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        t = t.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        i = 0
        while i < len(t):                 # lignes continuées par « \ »
            l, n = t[i], i + 1
            while l.rstrip().endswith("\\") and i + 1 < len(t):
                i += 1
                l = l.rstrip()[:-1] + " " + t[i]
            yield n, l
            i += 1

    def _fichier(self, chemin, pile):
        self.fichiers.append(chemin)
        scrap = carte = None
        saute = None
        c = None                          # état du centerline en cours
        for n, brut in self._lignes(chemin):
            l = brut.split("#")[0].strip() if not brut.lstrip().startswith("#") else ""
            if not l:
                continue
            w = mots(l)
            k = w[0].lower()
            if saute:
                if k == saute:
                    saute = None
                continue
            if k in ("encoding",):
                continue
            if scrap:
                if k == "endscrap":
                    scrap = None
                continue
            if carte is not None:
                if k == "endmap":
                    carte = None
                elif k not in ("break", "preview"):
                    carte.append((w[0], ".".join(reversed(pile)), chemin, n))
                continue
            if c is not None:
                if k in ("endcenterline", "endcentreline"):
                    c = None
                    self.plat.append("endcenterline")
                else:
                    self.plat.append(l)
                    self._centerline(c, w, l, pile, chemin, n)
                continue
            if k in ("input", "load"):
                nom = re.match(r'\S+\s+(?:"([^"]+)"|(\S+))', l)
                nom = (nom[1] or nom[2]).replace("\\", "/")
                f = os.path.normpath(os.path.join(os.path.dirname(chemin), nom))
                if not os.path.exists(f) and os.path.exists(f + ".th"):
                    f += ".th"
                if not os.path.exists(f):
                    self.alertes.append(("fichier appelé introuvable", self.rel(chemin), n, nom))
                    continue
                reel = _casse_reelle(f)
                if reel != f:
                    self.alertes.append(("casse du nom différente du fichier (bloque sous Linux et Mac)", self.rel(chemin), n, nom))
                    f = reel
                self._fichier(f, pile)
            elif k == "survey":
                pile = pile + [w[1]]
                self.plat.append(re.sub(r"\s-entrance\s+\S+", "", l))
                m = re.search(r'-title\s+(?:"([^"]*)"|(\S+))', l)
                self.titres[".".join(reversed(pile))] = (m[1] or m[2] or "") if m else ""
                m = re.search(r"-entrance\s+(\S+)", l)
                if m:
                    self.entrees.setdefault(self._abs(m[1], pile), "")
            elif k == "endsurvey":
                pile = pile[:-1]
                self.plat.append("endsurvey")
            elif k in ("centerline", "centreline"):
                c = dict(u=dict(length=1., compass=1., clino=1., count=1., depth=1., x=1., y=1., z=1.),
                         cal={}, style=None, ordre=[], drap=set(), date=None, equipe=[], explo=None, decl=None,
                         bloc=None, ligne=n, cs=None, pfx="", sfx="", prec=None, tampon=[])
                self.plat.append("centerline")
            elif k == "scrap":
                scrap = w[1]
                m = re.search(r"-proj(?:ection)?\s+(\[[^\]]*\]|\S+)", l)
                self.scraps[w[1] + "@" + ".".join(reversed(pile))] = (m[1] if m else "plan", chemin, n)
            elif k == "map":
                carte = self.maps.setdefault(w[1] + "@" + ".".join(reversed(pile)), [])
            elif k == "surface":
                saute = "endsurface"
            elif k == "layout":
                saute = "endlayout"
            elif k == "grade":
                saute = "endgrade"
            elif k == "equate":
                E = [self._abs(x, pile) for x in w[1:]]
                self.equates.append((E, self.rel(chemin), n, len(self.plat)))
                self.plat.append(l)
            elif k == "import":
                self.alertes.append(("« import » non lu par la boîte (le calcul Therion complet le prend en compte)", self.rel(chemin), n, l))

    def _centerline(self, c, w, l, pile, chemin, n):
        k = w[0].lower()
        if k == "date":
            c["date"] = w[1]; c["bloc"] = None
        elif k == "explo-date":
            c["explo"] = w[1]
        elif k == "team":
            m = re.match(r'team\s+(?:"([^"]+)"|(\S+(?:\s+\S+)?))', l, re.I)
            if m:
                c["equipe"].append(m[1] or m[2])
        elif k == "declination":
            c["decl"] = w[1]; c["bloc"] = None
        elif k == "cs":
            c["cs"] = w[1] if len(w) > 1 else None
        elif k == "fix":
            self.fixes.append((self._abs(w[1], pile), [_nombre(x) for x in w[2:5]], c["cs"], self.rel(chemin), n))
        elif k == "station":
            if re.search(r"\bentrance\b", l) and "not entrance" not in l:
                m = re.search(r'"([^"]*)"', l)
                self.entrees[self._abs(w[1], pile)] = m[1] if m else ""
        elif k == "equate":
            E = [self._abs(x, pile) for x in w[1:]]
            self.equates.append((E, self.rel(chemin), n, len(self.plat) - 1))
        elif k == "station-names":
            q = re.findall(r'"([^"]*)"|(\S+)', l)[1:]
            q = [("" if a == "" and b == "" else a or b) for a, b in q]
            c["pfx"], c["sfx"] = (q + ["", ""])[:2]
            c["pfx"], c["sfx"] = [("" if x in ("[]",) else x) for x in (c["pfx"], c["sfx"])]
        elif k == "units":
            q = w[1:]
            u = q[-1].lower()
            f = _nombre(q[-2]) if len(q) > 2 else None
            noms = [ALIAS.get(x.lower(), x.lower()) for x in (q[:-2] if f is not None else q[:-1])]
            val = ANGLE.get(u, LONG.get(u))
            if val is None:
                if u in ("percent", "percentage"):
                    val = -1.
                else:
                    self.alertes.append(("unité inconnue", self.rel(chemin), n, l)); return
            for x in noms:
                c["u"][x] = val * (f or 1.)
                if x in ("compass", "clino", "length"):
                    c["u"].pop("back" + x, None)
                if x == "position":
                    c["u"].update(x=val, y=val, z=val)
        elif k == "calibrate":
            q = w[1:]
            nb = [_nombre(x) for x in q if _nombre(x) is not None]
            for x in q:
                if _nombre(x) is None:
                    c["cal"][ALIAS.get(x.lower(), x.lower())] = (nb[0], nb[1] if len(nb) > 1 else 1.)
        elif k == "flags":
            non = False
            for x in w[1:]:
                x = {"approx": "approximate"}.get(x.lower(), x.lower())
                if x == "not":
                    non = True; continue
                (c["drap"].discard if non else c["drap"].add)(x)
                non = False
        elif k == "data":
            c["style"] = w[1].lower()
            c["ordre"] = [ALIAS.get(x.lower(), x.lower()) for x in w[2:]]
            c["prec"] = None; c["tampon"] = []
        elif k in ("break",):
            c["prec"] = None
        elif k in ("extend", "sd", "grade", "infer", "instrument", "mark", "walls", "vthreshold", "group",
                   "endgroup", "copyright", "explo-team", "grid-angle", "comment", "author", "title"):
            pass
        elif c["style"] in ("normal", "topofil", "diving", "cylpolar", "cartesian", "nosurvey"):
            self._donnee(c, w, pile, chemin, n)

    def _donnee(self, c, w, pile, chemin, n):
        o = c["ordre"]
        if "newline" in o:                # données entrelacées (station, puis visée)
            i = o.index("newline")
            c["tampon"].append(w)
            if len(c["tampon"]) == 1:
                c["prec"] = dict(zip(o[:i], w)).get("station"); return
            if len(c["tampon"]) == 2:
                c["mes"] = dict(zip(o[i + 1:], w)); return
            d = dict(zip(o[:i], w)); a = c["prec"]; b = d.get("station"); d = c["mes"]
            c["tampon"] = [w]; c["prec"] = b
        else:
            d = dict(zip(o, w))
            if "station" in d and "from" not in d:
                a, c["prec"], b = c["prec"], d["station"], d["station"]
                if a is None: return
            else:
                a, b = d.get("from"), d.get("to")
        if a is None or b is None or len(w) < 3 and c["style"] != "nosurvey":
            return

        def val(x):
            s = d.get(x)
            if s is None: return None
            if x in ("clino", "backclino") and s.lower() in ("up", "+", "u", "down", "d", "level", "h"):
                return 90. if s.lower() in ("up", "+", "u") else -90. if s.lower() in ("down", "d") else 0.
            v = _nombre(s)
            if v is None: return None
            base = x[4:] if x.startswith("back") else "count" if x.endswith("count") else "depth" if x == "depthchange" else x
            z, e = c["cal"].get(x, c["cal"].get(base, (0., 1.)))
            u = c["u"].get(x, c["u"].get(base, 1.))
            if u == -1.: return math.degrees(math.atan((v - z) * e / 100))
            return (v - z) * e * u        # le décalage de « calibrate » est dans l'unité de la donnée

        L = val("length")
        if L is None and "tocount" in d and "fromcount" in d:
            p, q = _nombre(d["fromcount"]), _nombre(d["tocount"])
            if p is not None and q is not None:
                z, e = c["cal"].get("count", (0., 1.))
                ec = q - p
                if ec < 0: ec += 10 ** max(4, len(d["fromcount"].split(".")[0]))
                L = ec * e * c["u"]["count"]
                self.compteurs.append((".".join(reversed(pile)), a, b, p, q, self.rel(chemin), n))
        az, baz = val("compass"), val("backcompass")
        cl, bcl = val("clino"), val("backclino")
        if baz is not None:
            baz = (baz + 180) % 360
            az = baz if az is None else math.degrees(math.atan2(math.sin(math.radians(az)) + math.sin(math.radians(baz)), math.cos(math.radians(az)) + math.cos(math.radians(baz)))) % 360
        if bcl is not None:
            cl = -bcl if cl is None else (cl - bcl) / 2
        st = c["style"]
        dz = val("depthchange")
        if dz is None and "todepth" in d and "fromdepth" in d:
            p, q = _nombre(d["fromdepth"]), _nombre(d["todepth"])
            dz = None if p is None or q is None else (q - p) * c["u"]["depth"]
        if st == "cartesian":
            v = [_nombre(d.get(x, d.get({"x": "easting", "y": "northing", "z": "altitude"}[x], ""))) or 0. for x in "xyz"]
            L = math.dist(v, (0, 0, 0)); az = math.degrees(math.atan2(v[0], v[1])) % 360; cl = math.degrees(math.asin(v[2] / L)) if L else 0.
        elif st == "nosurvey" or L is None:
            v = None
        elif st in ("diving", "cylpolar") and dz is not None:
            # diving : longueur suivant la pente ; cylpolar : longueur horizontale
            h = L if st == "cylpolar" else math.sqrt(max(0., L * L - dz * dz))
            r = math.radians(az or 0.)
            v = [h * math.sin(r), h * math.cos(r), dz]
            L = math.hypot(h, dz); cl = math.degrees(math.atan2(dz, h))
        else:
            if cl is None: cl = 0.
            r, p = math.radians(az if az is not None else 0.), math.radians(cl)
            v = [L * math.cos(p) * math.sin(r), L * math.cos(p) * math.cos(r), L * math.sin(p)]
        if c["bloc"] is None:
            c["bloc"] = len(self.blocs)
            self.blocs.append(Bloc(len(self.blocs), ".".join(reversed(pile)), self.rel(chemin), c["ligne"], c["date"], c["equipe"], c["explo"], c["decl"]))
        antenne = a in (".", "-") or b in (".", "-") or "splay" in c["drap"]
        nom = lambda s: s if s in (".", "-") else self._abs(s if "@" in s else c["pfx"] + s + c["sfx"], pile)
        self.visees.append(Visee(nom(a), nom(b), L, az, cl, v, c["bloc"], self.rel(chemin), n, ".".join(reversed(pile)),
                                 frozenset(c["drap"] | ({"splay"} if antenne else set())), d))

    # ---------------------------------------------------------- graphe
    def vraies(self):
        """visées de cheminement (sans les antennes)"""
        return [v for v in self.visees if "splay" not in v.drap]

    def classes(self, sauf=()):
        """station -> station de référence, d'après les « equate »"""
        p = {}

        def f(x):
            p.setdefault(x, x)
            while p[x] != x:
                p[x] = p[p[x]]; x = p[x]
            return x
        for i, (E, *_r) in enumerate(self.equates):
            if i in sauf: continue
            for e in E[1:]:
                p[f(e)] = f(E[0])
        return f

    def texte_plat(self, sauf=()):
        """projet sans dessins ; « sauf » : numéros d'equate à retirer"""
        ote = {self.equates[i][3] for i in sauf}
        return "encoding utf-8\n" + "\n".join("# equate retiré" if i in ote else l for i, l in enumerate(self.plat)) + "\n"


def _casse_reelle(f):
    """chemin avec la casse réelle des noms (Windows accepte les deux, pas Linux)"""
    d, b = os.path.split(f)
    try:
        L = os.listdir(d or ".")
    except OSError:
        return f
    if b in L: b2 = b
    else: b2 = next((x for x in L if x.lower() == b.lower()), b)
    return os.path.join(d, b2)


# ------------------------------------------------------------------ Therion
def therion_exe(P):
    e = P.therion or shutil.which("therion") or next(iter(
        glob.glob(r"C:\Program Files*\Therion\therion.exe") + glob.glob(r"C:\Therion\therion.exe")), None)
    if not e:
        sys.exit("Therion introuvable : indiquer son chemin dans %s (therion = 'C:/...')." % FICHIER)
    return e


def lancer(P, corps, attendus, dossier):
    """Lance Therion sur un thconfig ; juge sur les fichiers produits et rend le journal.
    (Therion peut planter en écrivant son journal alors que tout est exporté.)"""
    os.makedirs(dossier, exist_ok=True)
    conf = os.path.join(dossier, "boite.thconfig")
    with open(conf, "w", encoding="utf-8", newline="\n") as f:
        f.write("encoding utf-8\n" + corps)
    t0 = time.time()
    r = subprocess.run([therion_exe(P), "boite.thconfig"], cwd=dossier, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    log = os.path.join(dossier, "therion.log")
    J = open(log, encoding="utf-8", errors="replace").read() if os.path.exists(log) else r.stdout.decode("utf-8", "replace")
    manque = [a for a in attendus if not os.path.exists(os.path.join(dossier, a)) or os.path.getmtime(os.path.join(dossier, a)) < t0 - 3]
    if manque:
        err = [l for l in (J + "\n" + r.stdout.decode("utf-8", "replace")).splitlines() if "error" in l.lower() and "loop error" not in l][:5]
        print("Therion n'a pas produit : " + ", ".join(manque))
        for e in dict.fromkeys(err): print("   ", e)
        return None
    return J


def source(P, dossier):
    """chemin du fichier principal vu depuis le dossier de calcul : relatif, pour éviter accents et espaces à Therion"""
    try: return os.path.relpath(P.principal, dossier).replace("\\", "/")
    except ValueError: return P.principal.replace("\\", "/")          # autre disque sous Windows


def table(chemin):
    import shapefile
    return shapefile.Reader(chemin, encoding="utf8", encodingErrors="replace")


class Modele:
    """Résultat du calcul de Therion : positions des stations, visées, journal des boucles."""

    def __init__(self, P, sauf=(), nom="modele"):
        L = P.lu()
        d = os.path.join(P.tmp, nom)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "plat.th"), "w", encoding="utf-8", newline="\n") as f:
            f.write(L.texte_plat(sauf))
        corps = "source plat.th\ncs EPSG:%d\nexport model -fmt esri -enable all -o m\n" % P.epsg
        self.journal = lancer(P, corps, ["m/stations3d.shp", "m/shots3d.shp"], d)
        self.ok = self.journal is not None
        self.st, self.legs, self.entrees = {}, [], []
        if not self.ok: return
        for s in table(os.path.join(d, "m", "stations3d")).iterShapeRecords():
            r = s.record
            if not r["_NAME"] or r["_NAME"] in (".", "-"):
                continue
            k = "%s@%s" % (r["_NAME"], r["_SURVEY"] or "")
            self.st[k] = tuple(s.shape.points[0][:2]) + (s.shape.z[0],)
        S = []
        for s in table(os.path.join(d, "m", "shots3d")).iterShapeRecords():
            r = s.record
            if r["_SPLAY"]: continue
            z = s.shape.z
            a, b = tuple(s.shape.points[0][:2]) + (z[0],), tuple(s.shape.points[-1][:2]) + (z[-1],)
            S.append((a, b, r["_SURVEY"] or "", bool(r["_DUPLICATE"]), bool(r["_APPROXIM_"]), bool(r["_SURFACE"])))
        # L'export abîme les noms du genre « 1.10 » (rangés comme nombres) : on suit donc l'ordre des visées,
        # qui est celui des fichiers, après avoir vérifié que les deux listes se correspondent.
        V = L.vraies()
        if len(V) == len(S) and all(v.survey == s[2] for v, s in zip(V, S)):
            for v, s in zip(V, S): self.st[v.de], self.st[v.vers] = s[0], s[1]
            self.paires = list(zip(V, S))
        else:
            print("Attention : %d visées lues, %d calculées ; correspondance par nom." % (len(V), len(S)))
            self.paires = [(v, (self.st[v.de], self.st[v.vers], v.survey, "duplicate" in v.drap, "approximate" in v.drap, "surface" in v.drap)) for v in V if v.de in self.st and v.vers in self.st]
        self.legs = [s[:5] for s in S if not s[5]]
        self.entrees = [e for e in L.entrees]
        # stations liées par un equate : toutes au même endroit
        f = L.classes(sauf)
        rep = {}
        for k in list(self.st): rep.setdefault(f(k), self.st[k])
        for E, *_ in L.equates:
            for e in E:
                if e not in self.st and f(e) in rep: self.st[e] = rep[f(e)]


# ------------------------------------------------------------------ MNT
def lire_mnt(P):
    """MNT : fichier « surface » de Therion, .asc ou .tif. Rend (grille sud->nord, x0, y0, pas) ou None."""
    import numpy as np
    f = P.mnt
    if not f: return None
    if not os.path.exists(f):
        print("MNT introuvable :", f); return None
    if f.lower().endswith((".tif", ".tiff")):
        try:
            import rasterio
        except ImportError:
            print("Pour lire un MNT .tif : pip install rasterio"); return None
        with rasterio.open(f) as r:
            Z = r.read(1).astype(float); t = r.transform
            if r.nodata is not None: Z[Z == r.nodata] = np.nan
        return Z[::-1], t.c + t.a / 2, t.f + t.e * (Z.shape[0] - .5), t.a
    T = open(f, encoding="utf-8", errors="replace").read()
    if f.lower().endswith(".asc"):
        h = dict((k.lower(), float(v)) for k, v in re.findall(r"(?m)^\s*([A-Za-z_]+)\s+(-?[\d.]+)\s*$", T[:600]))
        nx, ny, dx = int(h["ncols"]), int(h["nrows"]), h["cellsize"]
        v = np.array([x for l in T.splitlines() if l.strip() and not l.strip()[0].isalpha() for x in l.split()], float)
        Z = v.reshape(ny, nx); Z[Z == h.get("nodata_value", -9999)] = np.nan
        x0 = h.get("xllcenter", h.get("xllcorner", 0) + dx / 2); y0 = h.get("yllcenter", h.get("yllcorner", 0) + dx / 2)
        return Z[::-1], x0, y0, dx
    m = re.search(r"(?m)^\s*grid\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(\d+)\s+(\d+)", T)
    nx, ny = int(m[5]), int(m[6])
    vals = []
    for l in T[m.end():].splitlines():
        l = l.split("#")[0].strip()
        if not l or l[0].isalpha(): continue
        vals += l.split()
        if len(vals) >= nx * ny: break
    Z = np.array(vals[:nx * ny], float).reshape(ny, nx); Z = np.where(Z <= 0, np.nan, Z)
    return (Z if re.search(r"(?m)^\s*grid-flip\s+vertical", T) else Z[::-1]), float(m[1]), float(m[2]), float(m[3])


def altitude_mnt(M, x, y):
    import numpy as np
    Z, x0, y0, d = M
    i, j = (y - y0) / d, (x - x0) / d
    a, b = int(math.floor(i)), int(math.floor(j))
    if not (0 <= a < Z.shape[0] - 1 and 0 <= b < Z.shape[1] - 1): return None
    f, g = i - a, j - b
    z = Z[a, b] * (1 - f) * (1 - g) + Z[a + 1, b] * f * (1 - g) + Z[a, b + 1] * (1 - f) * g + Z[a + 1, b + 1] * f * g
    return None if np.isnan(z) else float(z)
