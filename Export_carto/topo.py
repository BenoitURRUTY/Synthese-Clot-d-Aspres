#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Boîte à outils topo : contrôle, calcul et mise en page d'un projet Therion.

    python topo.py                          menu
    python topo.py <commande> <dossier du projet> [options]

Voir LISEZ-MOI.md pour le détail des commandes."""
import importlib, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CMD = [("init", "init", "préparer un projet (écrit boite_topo.toml)"),
       ("controle", "controle", "chercher les erreurs de saisie et les oublis"),
       ("boucles", "boucles", "écarts de fermeture et visées suspectes"),
       ("jonctions", "jonctions", "calculer chaque cavité depuis son entrée, écart à chaque jonction"),
       ("faute", "faute", "chercher la faute entre deux stations qui devraient coïncider"),
       ("comparer", "comparer", "comparer deux saisies d'une même topo"),
       ("dessins", "dessins", "inventaire des dessins, symboles et textes incomplets"),
       ("etat", "etats", "photographier l'état des dessins avant une modification"),
       ("deformation", "etats", "mesurer ce que la modification a déformé"),
       ("tableau", "tableau", "développement, dénivelé, années, équipes ; graphiques"),
       ("plan", "carte", "plan d'ensemble PDF (A4 à A0)"),
       ("coupe", "carte", "coupe développée PDF"),
       ("projetee", "carte", "coupe projetée PDF (azimut du regard facultatif)"),
       ("atlas", "carte", "atlas A4 PDF"),
       ("cartes", "carte", "plan et atlas d'un coup"),
       ("superposer", "scan", "poser la polygonale sur un plan ancien scanné"),
       ("pdf", "scan", "sortir les textes et flèches d'un ancien plan PDF")]
SANS_PROJET = {"init"}


def executer(c, dossier, args):
    mod = next(m for n, m, _ in CMD if n == c)
    try: m = importlib.import_module("boite." + mod)
    except ImportError as e: sys.exit("Module Python manquant (%s). Lancer INSTALLER.bat, ou : pip install -r requirements.txt" % e.name)
    if c in SANS_PROJET: return m.lancer(dossier, args)
    from boite.commun import Projet
    return m.lancer(Projet(dossier), args) if mod not in ("etats", "carte", "scan") else m.lancer(Projet(dossier), args, c)


def menu():
    memo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dernier_projet.txt")
    der = open(memo, encoding="utf-8").read().strip() if os.path.exists(memo) else ""
    parent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))         # boîte rangée dans un projet
    if not der and any(os.path.exists(os.path.join(x, "boite_topo.toml")) for x in (parent, os.path.dirname(os.path.abspath(__file__)))): der = parent
    d = input("Dossier du projet Therion%s : " % (" [%s]" % der if der else "")).strip().strip('"') or der
    if not os.path.isdir(d): sys.exit("Dossier introuvable : " + d)
    open(memo, "w", encoding="utf-8").write(d)
    while True:
        print("\nProjet :", d)
        for i, (n, _, t) in enumerate(CMD, 1): print("%3d  %-12s %s" % (i, n, t))
        r = input("\nNuméro (Entrée pour quitter) : ").strip()
        if not r: return
        if not r.isdigit() or not 1 <= int(r) <= len(CMD): continue
        n = CMD[int(r) - 1][0]
        q = {"faute": "Les deux stations (a@survey b@survey), ou vide pour toutes les boucles suspectes : ",
             "comparer": "Ancien fichier puis nouveau fichier, entre guillemets : ", "etat": "Nom de l'état (ex. avant) : ", "deformation": "Nom de l'état à comparer : ",
             "superposer": "Image puis fichier de calage : ", "pdf": "Fichier PDF : ", "projetee": "Azimut du regard en degrés, vide = automatique : "}.get(n)
        a = [x or y for x, y in re.findall(r'"([^"]*)"|(\S+)', input(q))] if q else []
        try: executer(n, d, a)
        except SystemExit as e:
            if e.code: print(e.code)
        except KeyboardInterrupt: print("interrompu")


if __name__ == "__main__":
    A = sys.argv[1:]
    if not A: menu()
    elif A[0] not in [c[0] for c in CMD]: print(__doc__); [print("  %-12s %s" % (n, t)) for n, _, t in CMD]
    else: executer(A[0], A[1] if len(A) > 1 else ".", A[2:])
