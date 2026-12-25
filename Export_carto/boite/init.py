# -*- coding: utf-8 -*-
"""init : devine les réglages d'un projet Therion et écrit boite_topo.toml, à relire ensuite."""
import collections, glob, os, re, sys
from .commun import FICHIER, IGNORES, Lecture


def _principal(d):
    """fichier appelé par les .thconfig de la racine et qui charge le plus de fichiers"""
    c = {}
    for f in glob.glob(os.path.join(d, "*.thconfig")):
        for m in re.finditer(r'(?m)^\s*source\s+"?([^"\r\n]+?\.th)"?\s*$', open(f, encoding="utf-8", errors="replace").read()):
            s = os.path.normpath(os.path.join(d, m[1].strip()))
            if os.path.exists(s): c[s] = 0
    for s in c:
        try: c[s] = len(Lecture(s).fichiers)
        except Exception: pass
    return max(c, key=c.get) if c else None


def lancer(dossier, args):
    d = os.path.abspath(dossier)
    cible = os.path.join(d, FICHIER)
    if os.path.exists(cible) and "--refaire" not in args:
        sys.exit("%s existe déjà (ajouter --refaire pour le remplacer)." % cible)
    P = _principal(d)
    if not P: sys.exit("Aucun .thconfig avec une ligne « source ….th » dans " + d)
    L = Lecture(P)
    # une cavité = le survey de niveau 1 ; s'il en regroupe plusieurs (réseaux), on descend
    ent = collections.defaultdict(set)
    chem = [s for s in L.titres]
    racine = min(chem, key=lambda s: s.count(".")) if chem else ""
    enfants = lambda s: [x for x in chem if x.endswith("." + s) and x.count(".") == s.count(".") + 1]
    porte = lambda s: sum(1 for f in L.fixes if f[0].split("@")[1] == s or f[0].split("@")[1].endswith("." + s))
    groupes = collections.OrderedDict()
    cav = []
    for g in enfants(racine):
        f = [x for x in enfants(g) if porte(x)]
        if len(f) > 1 and all("-tot" in os.path.basename(v) or True for v in f):
            groupes[g] = enfants(g); cav += enfants(g)
        else: cav.append(g)
    def court(s): return s[:-len(racine) - 1] if racine and s.endswith("." + racine) else s
    mnt = ""
    for f in glob.glob(os.path.join(d, "**", "*"), recursive=True):
        if IGNORES.search(os.path.relpath(f, d)): continue
        if re.search(r"(?i)mnt|dem|surface", os.path.basename(f)) and f.lower().endswith((".th", ".asc")) and os.path.getsize(f) > 2e5:
            mnt = os.path.relpath(f, d).replace("\\", "/"); break
    q = lambda s: '"%s"' % s.replace("\\", "/").replace('"', "'")
    T = ["# Réglages de la boîte à outils topo pour ce projet. Tout se corrige à la main.", "",
         "[projet]", "nom = " + q(L.titres.get(racine) or racine or os.path.basename(d)),
         "principal = " + q(os.path.relpath(P, d)), "epsg = 2154                    # système de sortie (2154 = Lambert-93)",
         "mnt = %s   # « surface » Therion, .asc ou .tif ; vide si aucun" % q(mnt),
         'sortie = "Outputs/boite_topo"   # dossier des résultats', 'therion = ""                    # chemin de therion.exe si non trouvé', "",
         "# Chaque ligne : chemin du survey = nom affiché. Une « cavité » doit avoir son entrée ;",
         "# les « equate » entre deux cavités sont traités comme des jonctions à contrôler.",
         "[cavites]"]
    for s in cav: T.append("%s = %s" % (q(court(s)), q((L.titres.get(s) or s.split(".")[0]).replace("_", " "))))
    T += ["", "# Groupes : couleurs du plan et sous-totaux du tableau (facultatif).", "[groupes]"]
    for g, C in groupes.items(): T.append("%s = [%s]" % (q((L.titres.get(g) or court(g)).replace("_", " ")), ", ".join(q(court(x)) for x in C)))
    T += ["", "[controle]",
          "boucle_pct = 2.0        # signaler une boucle au-delà de ce % ...", "boucle_m = 3.0          # ... et de cet écart en mètres",
          "entree_mnt = 8.0        # écart toléré entre l'altitude d'une entrée et le MNT (m)",
          "doublon_m = 3.0         # deux visées parallèles plus proches que ça : galerie comptée deux fois ?", "",
          "[carte]", "titre = " + q(L.titres.get(racine) or racine.split(".")[0].replace("_", " ") or os.path.basename(d)), 'sous_titre = ""', 'auteurs = """"""', 'note_plan = ""',
          "echelle_plan = 0        # 0 = automatique (tient dans un A0)", "echelle_atlas = 500", 'police = "Arial"',
          "recalculer_planches = false   # true après l'ajout de galeries : les numéros de page changent",
          "# jonctions franchies mais non raccordées, tracées en rouge : [station, station, texte]", "ecarts = []", ""]
    with open(cible, "w", encoding="utf-8", newline="\n") as f: f.write("\n".join(T))
    print("Écrit :", cible)
    print("Fichier principal : %s, %d fichiers lus, %d visées, %d cavités, %d entrées positionnées" % (os.path.relpath(P, d), len(L.fichiers), len(L.vraies()), len(cav), len(L.fixes)))
    print("À relire maintenant : la liste [cavites] et leurs noms.")
