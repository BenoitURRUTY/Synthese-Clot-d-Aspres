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
# Jonctions franchies mais non raccordées : station d'une cavité, station de l'autre, texte,
# et position de l'arrivée par rapport à la première station (est, nord, en m) si le passage n'est pas levé
ECARTS = [("jonc@brumes_matinales", "0@jonction_nuits_blanches-brumes_matinales", "écart 85 m", (0, 0)),
          ("1_143232@Scialet_Jeunesse_Automne", "352@reseau_classique", "écart 85 m", (11.5, 16.4))]
# Chiffres imprimés : À METTRE À JOUR À LA MAIN d'après therion.log
LONGUEUR = "47 348 m"
DENIVELE = "1 103 m"
ALTITUDES = "entre 2 114 m et 1 012 m d’altitude"
STAT=[("Réseau supérieur","sup","17 061 m",[("Nymphe Émue","6 525","512"),("Bourrasque","4 001","487"),("2 Soeurs","3 024","302"),("Oréade","1 969","432"),("P200","396","276"),("Mistral","371","192"),("Bagnards","378","254"),("Caverne des Clos","396","41")]),
("Réseau médian","med","11 872 m",[("Silence","3 423","545"),("Pré-Achard","3 381","411"),("Blizzard","2 602","565"),("Brumes Matinales","2 466","647")]),
("Réseau inférieur","inf","18 323 m",[("Candy – grotte à Cédric","8 722","565"),("Nuits Blanches","4 992","717"),("Jeunesse d’Automne","1 423","515"),("Grotte du Clot d’Aspres","1 015","187"),("Antre des Glaces","330","252"),("Soleil Trompeur","200","84")])]
AUT="""Topographie : Daniel Bruyère, Gilbert Bohec, Clément Garnier, Gilles Kirkor, Martin Gerbaux, Guy Masson, Jean Héraud, Cédric Astier David, Jean-Paul Héreil, Jean-François Gaucher, Didier Rigal, Jeffery Wade, Cédric Clary, Guy Lamure, Cyrile Arnaud, Alain Maurice, Océane Terral, Benoît Urruty, Pierre Metzger, Marie Hernequet, Pascal Collet, Éric Laroche-Joubert, Jean-Philippe Grandcolas, Timothée Chauviré, Claude Schaan, Barnabé Fourgous, Agnès Montaufier, Raphaël Charuel, Vianney Gadiolet, Benjamin Lamure, Sophie Brault, Denis Delamarre, Bertrand Lagadec, Bernard Vidal, Manu Tessanne, Vincent Franzy, Alain Marbach, Cécile Pacaud, Thierry Flon, Jean-Yves Bigot, Christian Kupiec, Kori Ditmeyer Moreau, Alexis Delanoë, Laurence Tanguille, Manu Pluchart, Hervé Vico, Gilles Palué, Cécile Souleau, Laurent Cadilhac, Joël Gailhard, Ludovic Nicoli, Baudouin Lismonde, Romain Joly, Jean-Florent Raymond, Fabien Darne, Olivier Venaut, Élise Dubouis, Yann Cairo, Annick Houdeau, Bertrand Houdeau, Jacques Beilin, Florian Quiec, Emmanuel Carrier, Tanguy Carrier, Denis Verstraète (1988 – 2025).
Exploration : FJS, SGCAF, G.S. Vulcain, Clan des Tritons, S.C. Paris, G.S. Pont-de-Claix, Olivier Deschamps, Alex Faucheux, Pierre Garcin, Tristan Godet, Christian Hubert, Loïc Maurice, Sidonie Maurice (1936 – 2013).
Dessin : Martin Gerbaux, Guy Lamure, Alexandre Pont, Jean-Florent Raymond, Clément Garnier. Synthèse : Benoît Urruty (GUCEM, Styx4D)."""
