# -*- coding: utf-8 -*-
"""Lance toute la chaîne :  python exporter.py            (Therion, plan et atlas)
                         python exporter.py --sans-therion (réutilise le dernier export)"""
import glob, os, shutil, subprocess, sys, time
from parametres import ICI, TMP, SORTIE, THERION
os.makedirs(TMP, exist_ok=True); os.makedirs(SORTIE, exist_ok=True)
def lance(nom):
    print("---", nom, flush=True)
    subprocess.run([sys.executable, os.path.join(ICI, nom)], cwd=ICI, check=True)
if "--sans-therion" not in sys.argv:
    exe = THERION or shutil.which("therion") or next(iter(glob.glob(r"C:\Program Files*\Therion\therion.exe") + glob.glob(r"C:\Therion\therion.exe")), None)
    if not exe: sys.exit("therion introuvable : indiquer son chemin dans parametres.py")
    debut = time.time()
    code = subprocess.run([exe, "export_sig.thconfig"], cwd=ICI).returncode
    # Therion peut planter à l'écriture du journal, une fois les exports terminés :
    # on juge sur les fichiers, pas sur le code de sortie.
    for f in ("plan/outline2d.shp", "plan/lines2d.shp", "plan/areas2d.shp", "plan/points2d.shp", "modele/shots3d.shp"):
        p = os.path.join(TMP, f)
        if not os.path.exists(p) or os.path.getmtime(p) < debut - 2: sys.exit("export Therion incomplet (%s), voir therion.log" % f)
    if code: print("Therion a rendu le code", code, "mais les exports sont complets.")
lance("lecture.py"); lance("plan.py"); lance("atlas.py")
print("Terminé :", SORTIE)
