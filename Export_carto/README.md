# Boîte topo : ce qu'elle sait faire, ce qu'elle ne fait pas

Liste établie à partir de toutes les demandes faites pendant la synthèse du Clot d'Aspres. Le mode d'emploi des commandes est dans `LISEZ-MOI.md`.

La boîte **mesure, signale et met en page**. Elle **ne lit pas un scan, ne dessine pas, ne corrige pas et ne choisit pas**. Aucune commande ne modifie tes `.th` ou tes `.th2`.

## Ce qu'elle fait seule

| Demande | Commande | Résultat |
|---|---|---|
| Préparer un nouveau projet | `init` | réglages devinés, à relire |
| Trouver les erreurs de saisie | `controle` | fichiers oubliés, unités, dates manquantes, visées en double, compteur topofil, séries sans dénivelé |
| Trouver les galeries comptées deux fois | `controle` | séries recopiées et galeries superposées (c'est lui qui a trouvé les 489 m de l'Oréade) |
| Vérifier les entrées | `controle` | altitude comparée au MNT |
| Connaître l'erreur de bouclage | `boucles` | moyenne pondérée et simple, part horizontale et verticale, boucles suspectes |
| Tester une jonction | `jonctions` | chaque cavité calculée depuis son entrée, écart en plan et en altitude |
| Voir si un raccord déforme les dessins | `etat`, puis `deformation` | étirement, déplacement et rotation de chaque dessin |
| Sortir les chiffres | `tableau` | développement, part approximative, dénivelé, années, topographes, par cavité et par réseau |
| Direction et étagement des galeries | `tableau` | deux graphiques, plus le développement par cavité |
| Plan d'ensemble | `plan` | PDF de A3 à A0, relief, légende limitée à ce qui est dessiné, tableau, auteurs |
| Atlas | `atlas` | PDF A4 sans planches en double, index, renvois cliquables, numéros de page stables |
| Coupe développée | `coupe` | PDF, seulement à partir des coupes déjà dessinées |
| Coupe projetée | `projetee` | PDF de tout le réseau, avec la surface du sol |
| Montrer un écart non résolu | réglage `ecarts` | trait rouge sur le plan, l'atlas et la coupe projetée |

## Ce qu'elle fait à moitié : elle prépare, tu termines

| Demande | Ce qu'elle apporte | Ce qui te reste |
|---|---|---|
| Trouver où est la faute de levé | `faute` liste les fautes simples qui fermeraient l'écart | choisir, avec le carnet, le plan et la coupe ; il y a souvent plusieurs réponses |
| Reprendre d'anciens fichiers | `comparer` montre les visées qui diffèrent | convertir d'abord avec SpeleoTools ; les stations doivent porter les mêmes noms ; décider quelle valeur garder |
| Vérifier un ancien plan scanné | `superposer` pose la polygonale dessus | pointer au moins trois stations dans l'image, puis juger |
| Retrouver les textes oubliés | `pdf` liste ceux d'un ancien plan PDF qui manquent dans les dessins | les placer dans les `.th2` ; ne marche pas sur un scan |
| Courants d'air et écoulements | `dessins` liste ceux sans saison, sans intensité ou sans orientation ; `pdf` sort les traits en couleur | lire la légende d'origine et saisir les symboles |
| Grades ou degrés | `controle` repère un azimut au-delà de 360 ; `faute` teste une série entière | une série en grades sous 360, hors d'une boucle, passe inaperçue |
| Noms sur des galeries superposées | un nom est relié par un point à la galerie de son dessin | vérifier qu'il est dans le bon dessin |
| Savoir quoi relever en priorité | `boucles` et `jonctions` donnent les secteurs les plus faux | décider selon l'accès et l'intérêt |
| Comparer avant et après | `tableau` et `boucles` sur chaque version du projet | relancer sur l'ancienne version sortie de git, rapprocher les deux tableaux |

## Ce qu'elle ne fait pas

**Lire les archives**
- Lire un carnet, un plan ou une coupe scannés : cotes, noms, légendes, flèches.
- Chercher dans la bibliographie (Scialet, LSD, récits) et confronter les sources.
- Reconnaître une même galerie dans deux documents.

**Dessiner et saisir**
- Dessiner ou refaire une galerie (Vertige prometteur, Nuits Blanches).
- Créer le filaire d'une galerie non levée à partir d'un plan.
- Subdiviser les longues visées et interpoler les altitudes lues sur une coupe. C'est scriptable, mais pas dans la boîte.
- Resserrer la précision des puits (`sd`) pour limiter leur torsion. Même remarque.
- Ajouter les signes + et −, les courants d'air, les lacs et les siphons dans les `.th2`. Elle les affiche s'ils y sont.

**Corriger et décider**
- Appliquer une correction, même évidente.
- Choisir entre deux mesures contradictoires.
- Donner une classe de fiabilité à une cavité.
- Vérifier la position d'une faille ou d'une carte géologique.
- Placer une entrée en falaise : le MNT y est faux.

**Écrire l'article**
- Rédiger, relire, faire la version courte ou le suivi des modifications.
- Mettre à jour les chiffres dans le texte après une correction.
- Refaire les sept figures de l'article : elles ont leurs propres scripts, faits pour le Clot d'Aspres.
- Monter le dossier de publication.

**Le reste**
- Remplacer une mesure manquante : il faut y retourner.
- Faire les commits git.
- Fonctionner dans QGIS : elle n'est pas intégrée au plugin SpeleoTools.

## Qui prend le relais

| Besoin | Outil |
|---|---|
| Convertir un ancien format | SpeleoTools, onglet Conversion |
| Pointer une galerie sur un plan | MapToDat ou SpeleoTools |
| Dessiner | Therion (xtherion) |
| Lire des scans, confronter des sources, rédiger | toi, ou Claude avec le skill `synthese-topo-therion` |
| Trancher | toi et les topographes d'origine |

## Fiabilité

- Essayée sur le Clot d'Aspres (5 866 visées) et le Grand Som (469 visées) : mêmes boucles et mêmes longueurs que Therion.
- Pas encore lancée sous Windows au moment d'écrire ces lignes.
- Un contrôle sans alerte ne prouve pas que la topo est juste : une cavité sans boucle ni seconde entrée ne peut pas être vérifiée.
