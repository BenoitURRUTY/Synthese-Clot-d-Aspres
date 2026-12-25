# Base de données topographiques du système karstique du Clot d'Aspres (38, France)


## Overview

Ce dépôt contient les données topographiques et les dessins associés des cavités du Clot d'Aspres



## Description

Ce dépôt sauvegarde les données topographiques et de dessin. Ces fichiers sont pour le logiciel Therion (data + dessins).

Uniquement les fichiers sources sont sauvegardés pour des raisons de taille  :

> - .thc, .th, .th2 et .thconfig pour le logiciel Therion

Pour obtenir les topographies en plan, coupe et/ou 3D, il faut compiler les fichiers Therion.

Une convention a été mise en place pour la gestion des points d\'interrogation, avec la définition de différents champs :

> -   le champ \"Code\" qui décrit le type de terminus. Il peut prendre
> 	les valeurs :
>
> 	> -   A : il suffit d\'y aller et de continuer, pas d\'obstacles
> 	> -   D : Désobstruction nécessaire,
> 	> -   E : Escalade nécessaire,
> 	> -   P : Puits non descendu,
> 	> -   Q : non renseigné sur les topographies anciennes, c\'est à voir/vérifier,
> 	> -   S : Siphon à plonger,
> 	> -   T : Trémie à désobstruer
>
> -   le champ \"Cavite\" qui donne le nom de la cavité en question,
>
> -   le champ \"Reseau\" qui indique la partie de la cavité où se situe le point d\'interrogation (pour pouvoir le retrouver plus rapidement sur les topographies),
>
> -   le champ \"CA\" qui est rempli si présence de courant d\'air, avec éventuellement des remarques/commentaires.

## Structure

```
Synthèse Clot d'Aspres/
├── synthese.thconfig        # calcul et exports de toute la synthèse
├── synthese-tot.th          # survey principal : appelle les quatre secteurs
├── synthese-maps.th         # map d'ensemble
├── synthese_atlas, synthese_mise_en_page, synthese_vertical, fiabilite (.thconfig)
├── config.thc               # réglages communs (layouts, symboles)
├── Data/
│   ├── Sup, Median, Inf, Fauge, Prospection
│   └── <secteur>/Data/<CAVITE>/
│       ├── CAVITE.thconfig
│       ├── CAVITE-tot.th    # survey de la cavité
│       ├── CAVITE-maps.th
│       ├── Data/            # visées (.th), dessins (CAVITE-plan.th2, CAVITE-coupe.th2), .xvi, fonds d'image utilisés
│       ├── Outputs/         # fichiers générés
│       └── Archive/         # anciennes topos, scans, MapToDat, fichiers écartés
├── legendes/                # coordonnées des entrées
├── GIS/                     # projets QGIS, MNT, styles
├── Export_carto/            # boîte à outils : contrôles, plan, atlas, coupes (LANCER.bat)
├── Outputs/                 # fichiers générés
└── Archive/                 # réseau amont numérisé, journal de la réorganisation
```

Dans `Data/`, un suffixe indique l'origine des visées :

> - `_MTC`, `_MTD` : saisies avec MapToDat
> - `_detail` : longues visées redécoupées d'après la coupe ancienne
> - `_ancien_plan` : galeries reprises sur un ancien plan (visées approximatives)
> - `_dessin` : galeries reprises sur un dessin existant (visées approximatives)

## Licence

- L'ensemble de ces données est publié sous la licence libre Creative Commons Attribution-ShareAlike-NonCommercial (Attribution, partage à l'identique et non commerciale) :

	http://creativecommons.org/licenses/by-nc-sa/4.0/


## Travail en cours

### Dessin fini avec relecture :
- 2-Soeurs
- Amadjide
- Antre des glaces
- Apocalypso
- Bagnards
- Blizzard
- Bourrasque
- Brise_de_Coeur
- Brumes_matinales
- CAF-131
- CAF-132 (Chambre froide)
- Caverne_Clos
- Femmes-Fortes
- FJS P08
- Grotte_Clots_Aspres
- Grotte_du_Serpent-Terre
- Mistral
- Nymphe_emue
- Oreade
- P200
- Perte de la Fauge
- Pre-Achard
- Scialet n°1 de la Fauge
- Scialet-de-la-Malleole
- Silence
- Soleil-Trompeur
- TQF


### Dessin fini sans relecture :
- Candy

### Dessin commencé :

### Manque données
- Vladimir -> livre azimut 0


## Création de données : MapToDat

### A faire
- Blizzard (fait)
- Mistral (ou recupération des données)
- Pre Achard (fait)
- Silence (fait)

### Données générées par MapToDat
- Bagnards
- Bourrasque 
- Nymphe Emue
- Oreade
- Antre des glaces 
- Blizzard 
- Pre Achard 
- Silence 

## Retopographie en cours ou envisagé
- Deux soeurs (en partie)
- Agnès
- ID-cuve
- Vladimir -> livre azimut 0

## Exploration en cours
- CAF 159/Castor

## Remerciement
Merci Barnabé Fourgous pour les données TopoDroid
Clément Garnier pour l'ensemble des données dont ils disposaient.
Martin Gerbaux pour son ébauche de synthèse du clots d'aspres aval qu'il avait commencé sur Therion.
Jean-Paul Hereil pour les données qu'il avait synthétisé sur une partie du clots d'aspres.

## Auteur de la base de données

Benoît Urruty 

## Contact

[b.urruty77@gmail.com](b.urruty77@gmail.com)

## Citation / DOI

[![DOI](https://doi.org/10.5281/zenodo.174559187.svg)](https://doi.org/10.5281/zenodo.17455918)


