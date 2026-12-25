# -*- coding: utf-8 -*-
"""Refait le plan A0 et l'atlas A4 du Clot d'Aspres dans Outputs/ :  python exporter.py
Réglages : ../boite_topo.toml. Autres commandes (contrôles, boucles, tableau…) : LANCER.bat."""
import os, subprocess, sys
ICI = os.path.dirname(os.path.abspath(__file__))
sys.exit(subprocess.run([sys.executable, os.path.join(ICI, "topo.py"), "cartes", os.path.dirname(ICI)]).returncode)
