# -*- coding: utf-8 -*-
"""faute : deux stations devraient coïncider (jonction, ou deux entrées positionnées) ; où est la faute ?"""
import math, sys
from .commun import Modele
from .boucles import Reseau, rapport


def trouver(L, nom, connus):
    if nom in connus: return nom
    a, _, b = nom.partition("@")
    q = [k for k in connus if k.split("@")[0] == a and (("." + k.split("@")[1] + ".").find("." + b + ".") >= 0 if b else True)]
    if len(q) == 1: return q[0]
    sys.exit("Station %s : %s" % (nom, "introuvable" if not q else "plusieurs possibles, préciser : " + ", ".join(sorted(q)[:8])))


def lancer(P, args):
    if len(args) < 2:
        from . import boucles; return boucles.lancer(P, args)
    L = P.lu()
    connus = {s for v in L.vraies() for s in (v.de, v.vers)} | {f[0] for f in L.fixes}
    a, b = (trouver(L, x, connus) for x in args[:2])
    # si le projet raccorde déjà ces deux stations, on défait ce raccord
    sauf = {i for i, (E, *_r) in enumerate(L.equates) if a in E and b in E}
    M = Modele(P, sauf, "faute")
    if not M.ok: return
    R = Reseau(P, M, sauf); fx = {R.cl(f[0]): f[0] for f in L.fixes}
    A, B = R.cl(a), R.cl(b)
    if A in fx and B in fx:
        C = R.chemin(a, b)
        if C is None: sys.exit("Ces deux points fixes ne sont pas reliés par la topo.")
        att = [q - p for p, q in zip(M.st[fx[A]], M.st[fx[B]])]
        print("\nCheminement de %s à %s, comparé à leurs coordonnées" % (a, b)); return rapport(R, C, att)
    C = R.chemin(a, b); att = (0, 0, 0)
    if C is None:
        def vers_entree(s):
            q = [(sum(v.L or 0 for v, _ in c), f, c) for f in fx.values() for c in [R.chemin(f, s)] if c is not None]
            if not q: sys.exit("%s n'est reliée à aucun point fixe." % s)
            return min(q, key=lambda x: x[0])
        (la, fa, ca), (lb, fb, cb) = vers_entree(a), vers_entree(b)
        C = ca + [(v, -s) for v, s in cb[::-1]]
        att = [q - p for p, q in zip(M.st[fa], M.st[fb])]
        print("\nDe l'entrée %s jusqu'à %s, puis de %s à l'entrée %s" % (fa.split("@")[0], a.split("@")[0], b.split("@")[0], fb.split("@")[0]))
    else: print("\nBoucle qui relie %s et %s par la topo" % (a, b))
    rapport(R, C, att)
