# -*- coding: utf-8 -*-
"""Tout ce qui se règle à la main est ici."""
import os
ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)                 # dossier du projet Therion
TMP = os.path.join(ICI, "tmp")                # fichiers intermédiaires (ignorés par git)
SORTIE = os.path.join(RACINE, "Outputs")
MNT = os.path.join(RACINE, "GIS", "Data", "MNT_Fauges.th")
THERION = None                                # chemin de therion.exe, None = recherche automatique
POLICE = "Inter"                              # police installée sur le PC ; "Arial" si Inter manque

# Plan A0
ECHELLE_PLAN = 2500
COIN_NORD = (902420, 6438910)                 # coin bas-gauche de la moitié nord (Lambert-93)
COIN_SUD = (902460, 6436900)                  # coin bas-gauche de la moitié sud

# Atlas A4
ECHELLE_ATLAS = 750
RECALCULER_PLANCHES = False                   # True après l'ajout de nouvelles galeries
TEMPS_MAX_PLANCHES = 420                      # secondes laissées à l'optimisation

NOTE_APPROX = "dont environ 23 km repris d’anciens plans ou dessins"
# Chiffres imprimés : À METTRE À JOUR À LA MAIN d'après therion.log
LONGUEUR = "47 116 m"
DENIVELE = "1 103 m"
ALTITUDES = "entre 2 114 m et 1 012 m d’altitude"
STAT=[("Réseau supérieur","sup","16 894 m",[("Nymphe Émue","6 456","508"),("Bourrasque","3 959","487"),("2 Soeurs","2 997","301"),("Oréade","1 942","432"),("P200","396","276"),("Mistral","371","199"),("Bagnards","377","254"),("Caverne des Clos","396","41")]),
("Réseau médian","med","11 808 m",[("Silence","3 384","559"),("Pré-Achard","3 327","430"),("Blizzard","2 646","500"),("Brumes Matinales","2 451","625")]),
("Réseau inférieur","inf","18 322 m",[("Candy – grotte à Cédric","8 722","565"),("Nuits Blanches","4 992","717"),("Jeunesse d’Automne","1 423","515"),("Grotte du Clot d’Aspres","1 015","187"),("Antre des Glaces","330","252"),("Soleil Trompeur","200","84")])]
AUT="""Topographie : Daniel Bruyère, Gilbert Bohec, Clément Garnier, Gilles Kirkor, Martin Gerbaux, Guy Masson, Jean Héraud, Cédric Astier David, Jean-Paul Héreil, Jean-François Gaucher, Didier Rigal, Jeffery Wade, Cédric Clary, Guy Lamure, Cyrile Arnaud, Alain Maurice, Océane Terral, Benoît Urruty, Pierre Metzger, Marie Hernequet, Pascal Collet, Éric Laroche-Joubert, Jean-Philippe Grandcolas, Timothée Chauviré, Claude Schaan, Barnabé Fourgous, Agnès Montaufier, Raphaël Charuel, Vianney Gadiolet, Benjamin Lamure, Sophie Brault, Denis Delamarre, Bertrand Lagadec, Bernard Vidal, Manu Tessanne, Vincent Franzy, Alain Marbach, Cécile Pacaud, Thierry Flon, Jean-Yves Bigot, Christian Kupiec, Kori Ditmeyer Moreau, Alexis Delanoë, Laurence Tanguille, Manu Pluchart, Hervé Vico, Gilles Palué, Cécile Souleau, Laurent Cadilhac, Joël Gailhard, Ludovic Nicoli, Baudouin Lismonde, Romain Joly, Jean-Florent Raymond, Fabien Darne, Olivier Venaut, Élise Dubouis, Yann Cairo, Annick Houdeau, Bertrand Houdeau, Jacques Beilin, Florian Quiec, Emmanuel Carrier, Tanguy Carrier, Denis Verstraète (1988 – 2025).
Exploration : FJS, SGCAF, G.S. Vulcain, Clan des Tritons, S.C. Paris, G.S. Pont-de-Claix, Olivier Deschamps, Alex Faucheux, Pierre Garcin, Tristan Godet, Christian Hubert, Loïc Maurice, Sidonie Maurice (1936 – 2013).
Dessin : Martin Gerbaux, Guy Lamure, Alexandre Pont, Jean-Florent Raymond, Clément Garnier. Synthèse : Benoît Urruty (GUCEM, Styx4D)."""
