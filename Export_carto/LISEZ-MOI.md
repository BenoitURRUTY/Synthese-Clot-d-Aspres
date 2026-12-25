# Boîte à outils topo : mode d’emploi

Ce qu’elle sait faire et ce qu’elle ne fait pas : voir `README.md`.

Contrôler, calculer et mettre en page un projet Therion, sans IA. Fonctionne avec n'importe quel projet : tout ce qui est propre à une cavité est dans un seul fichier de réglages, `boite_topo.toml`, posé à la racine du projet, ou dans le dossier de la boîte si elle est rangée dedans.

Aucune commande ne modifie les `.th` ou les `.th2`. Les résultats vont dans `Outputs/boite_topo/` (ignoré par git).

## Démarrer

1. Double-cliquer `INSTALLER.bat` (une seule fois ; il faut Python et Therion).
2. Double-cliquer `LANCER.bat`, donner le dossier du projet, choisir `1` (init).
3. Relire `boite_topo.toml` : noms des cavités, groupes, titre, auteurs.
4. Relancer et choisir une commande.

En ligne de commande : `python topo.py controle "C:\...\Synthese_Grand_Som"`.

## Commandes

| Commande | Ce qu'elle fait | À quoi ça sert |
|---|---|---|
| `init` | devine les réglages | premier lancement |
| `controle` | fichiers oubliés, unités, dates, visées en double, séries recopiées d'un fichier à l'autre, compteur topofil, altitude des entrées contre le MNT, galeries comptées deux fois | à lancer après chaque saisie |
| `boucles` | écarts de fermeture, moyennes, part horizontale et verticale ; pour chaque mauvaise boucle, les fautes simples qui l'expliqueraient | qualité d'ensemble |
| `jonctions` | recalcule chaque cavité depuis sa seule entrée et mesure l'écart à chaque jonction | avant de raccorder deux cavités |
| `faute A B` | même recherche entre deux stations qui devraient coïncider, ou entre deux entrées positionnées | trouver où est l'erreur |
| `comparer ancien.th nouveau.th` | deux saisies de la même topo, visée par visée | reprise d'archives |
| `dessins` | inventaire, textes, courants d'air sans saison ni intensité, dessins oubliés dans les maps | avant la mise en page |
| `etat avant` puis `deformation avant` | étirement et déplacement de chaque dessin entre deux états | avant et après chaque raccord |
| `tableau` | développement, dénivelé, années, topographes par cavité et par groupe ; rose des directions et étagement | article |
| `projetee [azimut]` | coupe projetée de tout le réseau, avec la surface du sol ; sans azimut, vue perpendiculaire au grand axe | vue d'ensemble en profondeur |
| `plan`, `coupe`, `atlas`, `cartes` | PDF ; `coupe` reprend les coupes développées dessinées ; `cartes` fait le plan et l'atlas | rendu |
| `superposer plan.png calage.csv` | pose la polygonale sur un plan ancien scanné | voir où ils divergent |
| `pdf plan.pdf` | textes et traits en couleur d'un ancien plan vectoriel, avec ceux qui manquent dans les dessins | reprise d'archives |

Les formats anciens (`.tro`, TopoCalc'R, Compass…) passent d'abord par l'onglet Conversion de SpeleoTools.

## Ordre conseillé pour une synthèse

1. `init`, puis `controle` : corriger tout ce qui est « à corriger ».
2. `boucles` : noter l'état de départ.
3. `jonctions` : au-delà de 3 % du parcours, chercher la faute avant de raccorder.
4. Une boucle à 0 % n'est pas une bonne boucle : c'est une série recopiée ou reportée d'un plan.
5. `etat avant`, raccorder, `deformation avant`. Un dessin étiré de plus de 5 % : retirer le raccord, l'écart cache une faute.
6. `dessins`, compléter les `.th2`.
7. `tableau`, `cartes`, `coupe`.

## Lire « faute »

Le programme essaie toutes les fautes simples (visée à l'envers, azimut à 180°, chiffres permutés, pente de signe inversé, longueur ou visée oubliée, série entière à l'envers ou en grades) et liste celles qui ferment presque l'écart. Il y en a souvent plusieurs : le calcul ne prouve rien. Regarder le carnet, le plan et la coupe à l'endroit indiqué. Si rien ne tranche, laisser l'écart ouvert et l'afficher (`ecarts`).

## Superposer un plan scanné

Fichier de calage `.csv`, une ligne par point : `station@survey ; x ; y`. Les pixels se lisent dans Paint, en bas à gauche. Trois points au moins, bien écartés. Un point qui reste à plusieurs mètres signale une station mal pointée ou un plan qui ne va pas avec la polygonale.

## Réglages de la mise en page (`[carte]`)

- `titre`, `sous_titre`, `auteurs`, `note_plan` (texte libre sous les auteurs), `police`
- `echelle_plan`, `echelle_coupe` : 0 = automatique ; le format (A3 à A0) suit
- `bandes = 2` : réseau allongé nord-sud, découpé en deux parties côte à côte
- `plan_sans = ["survey"]` : cavités écartées du plan, gardées dans l'atlas
- `regard`, `echelle_projetee`, `textes_projetee` (`"cavites"`, `"principaux"`, `"tous"`) : coupe projetée
- `echelle_atlas` ; `recalculer_planches = true` pour tout redécouper
- `map_plan`, `map_coupe` : map Therion à exporter, vide = toutes
- `dossier_pdf`, `nom_fichiers`
- `ecarts = [["a@survey", "b@survey", "écart 85 m"]]` : jonctions franchies mais non raccordées, en rouge

Les planches sont gardées dans `boite_planches.json`, à côté des réglages. Une galerie nouvelle ajoute des planches à la fin : les numéros déjà imprimés ne bougent pas.

## Limites

- La coupe projetée vient des volumes que Therion déduit des plans : hauteurs approximatives, et les puits non dessinés sont de simples traits.
- Une boucle ou une cavité n’est contrôlée que si elle a deux chemins, ou deux points fixes.
- `import` (Survex, Compass en direct) n'est pas lu.
- Le MNT est faux en falaise : une entrée signalée n'est pas forcément mal placée.
- Le plan ne vaut que ce que valent les dessins : tout texte se corrige dans les `.th2`.
- Fermer les PDF et les CSV avant de relancer, sinon Windows refuse de les réécrire.

## Pour modifier

`boite/commun.py` lit les `.th` et lance Therion ; `boucles.py` contient la recherche de faute ; `carto_rendu.py` les symboles ; `carte.py` les pages. Vérifié sur le Clot d'Aspres (5 866 visées) et le Grand Som (469 visées) : longueurs et boucles identiques à celles de Therion.
