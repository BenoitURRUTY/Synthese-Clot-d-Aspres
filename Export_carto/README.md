# Export_carto : plan A0 et atlas A4 du Clot d'Aspres

Ces scripts produisent `Outputs/Clot_d_Aspres_plan_A0.pdf` et `Outputs/Clot_d_Aspres_atlas_A4.pdf`.
Therion calcule la topographie et exporte les dessins en SIG ; Python fait la mise en page.

## Lancer

    cd Export_carto
    pip install -r requirements.txt
    python exporter.py

`python exporter.py --sans-therion` refait la mise en page sans recompiler.
Fermer les deux PDF avant de lancer, sinon Windows refuse de les réécrire.
Si Therion n'est pas trouvé ou si la police Inter n'est pas installée : `parametres.py`.

## Fichiers

- `parametres.py` : échelles, cadrage du plan, police, chiffres et auteurs imprimés.
- `export_sig.thconfig` : export du plan et du modèle 3D en shapefile.
- `lecture.py` : lit l'export, retrouve l'orientation des symboles dans les `.th2`, repère les visées sans dessin.
- `rendu.py` : dessin des parois et symboles (courants d’air et écoulements : symboles UIS de Therion ; courant d’air bleu en hiver, rouge en été, le nombre de barbules suit `-scale`, de `xs` = 1 à `xl` = 5 ; cercle + pour un départ à escalader, - à descendre), tri et placement des étiquettes. Un nom posé sur deux galeries superposées est relié par un point à la sienne.
- `plan.py` : relief (MNT de `GIS/Data/MNT_Fauges.th`), deux moitiés nord et sud, tableau, légende.
- `atlas.py` : choix des planches, index, renvois entre pages.
- `planches.json` : cadrage des planches, gardé pour que les numéros de page restent stables.

## À penser

- Les développements, profondeurs et auteurs de `parametres.py` ne sont pas calculés : les reprendre de `therion.log` après chaque nouveau levé.
- Après l'ajout de galeries, lire « points hors planches ». S'il n'est pas à 0, passer `RECALCULER_PLANCHES` à `True` une fois (jusqu'à 7 min) ; les numéros de page changent alors.
- Les étiquettes sont placées automatiquement ; leur texte se corrige dans les `.th2`.

## Comment ça marche

1. **Export.** Therion compile le projet et sort le plan et le modèle 3D en shapefile : contours de scraps (`outline2d`), lignes, zones, points, visées (`shots3d`). Le dessin est donc déjà déformé sur la polygonale.
2. **Lecture.** L'export perd l'orientation des points et la valeur des `height`. `lecture.py` les reprend dans les `.th2`, scrap par scrap. Attention, Therion exporte les points dans l'ordre inverse du fichier : le script essaie les deux ordres et garde celui dont les positions se superposent. Il ajoute la rotation du dessin (les Nuits Blanches et l'entrée du Pré-Achard sont dessinées couchées). Une visée dont le milieu est à plus de 4 m de tout contour est classée « levée sans habillage » et tracée en tireté.
3. **Dessin.** Les scraps sont peints du plus profond au plus haut (`_Z`), avec un fond légèrement transparent pour garder visibles les galeries du dessous. Les symboles ont une taille fixe en millimètres sur le papier, quelle que soit l'échelle. Les points de paroi trop serrés à l'échelle du papier sont retirés pour alléger le PDF.
4. **Étiquettes.** Chaque texte est classé par son contenu : nom de cavité, galerie, salle, puits, cote, note. Les plus importants sont placés d'abord. Pour chacun, on essaie des positions autour du point (8 directions, distance croissante) et on garde la moins coûteuse : distance au point, plus la surface de galerie recouverte, sans chevaucher un texte ou un symbole. Un trait de rappel est ajouté si le texte s'éloigne.
5. **Planches.** Les parois sont échantillonnées tous les 9 m. Environ 11 000 positions de planche sont testées, puis un programme linéaire en nombres entiers (`scipy.optimize.milp`) choisit le plus petit nombre de planches couvrant tous les points avec une marge de 5 m. Les planches devenues inutiles après recentrage sont retirées, et deux planches presque semblables sont fusionnées. Résultat : 77 planches au 1/750 en A4. Les jonctions non raccordées (`ECARTS` dans `parametres.py`) sont tracées en rouge.
6. **Navigation.** Index construit à partir des étiquettes de chaque planche, renvois « p. X » vers les planches voisines quand une galerie passe de l'une à l'autre, vignette de situation. Les liens cliquables sont ajoutés ensuite avec pypdf.
7. **Relief.** Le MNT est lu dans le fichier `surface` de Therion : ombrage à trois directions de lumière, courbes tous les 10 m.

## Pour en faire une fonction de plugin

À généraliser, car propre au Clot d'Aspres aujourd'hui :
- `parametres.py` : cadrages, chiffres, auteurs ;
- `et()` dans `lecture.py` : classement en réseaux supérieur, médian, inférieur d'après le nom de survey ;
- `NMS` et `PET` dans `atlas.py` : noms affichés des cavités, petites cavités mises à part ;
- `legend()` dans `plan.py` : liste fixe de symboles, à limiter à ceux présents ;
- le format et la zone de dessin (A0 en deux moitiés, A4 portrait) sont écrits en dur.

Dépendances absentes de QGIS par défaut : pycairo et pypdf. Dans QGIS, `QPainter` et `QPdfWriter` peuvent remplacer pycairo.
