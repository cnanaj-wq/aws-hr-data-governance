<p align="center"><a href="https://cnanaj-wq.github.io/aws-hr-data-governance/"><img src="img/entete.png" alt="AWS RH Data Governance : 1 802 lignes contrôlées, 5 règles, 6 écrans, données fictives" width="100%"></a></p>

<h1 align="center">AWS RH : vérifier la paie avant de présenter la masse salariale</h1>

<p align="center">Un démonstrateur pour la direction RH et la paie : cinq règles contrôlent chaque ligne dans Amazon Athena,<br>AWS Glue documente les champs et QuickSight restitue six écrans. Données fictives.</p>

<p align="center"><a href="README.md"><img src="img/langue-fr-actif.svg" alt="FR · Français (langue affichée)" height="36"></a>&nbsp;<a href="README.en.md"><img src="img/langue-us.svg" alt="US · English" height="36"></a></p>

<p align="center">
<a href="https://github.com/cnanaj-wq/aws-hr-data-governance/actions/workflows/ci.yml"><img src="https://github.com/cnanaj-wq/aws-hr-data-governance/actions/workflows/ci.yml/badge.svg?branch=main" alt="Tests RH"></a>
<img src="https://img.shields.io/badge/licence-MIT-235A92" alt="Licence MIT">
<img src="https://img.shields.io/badge/Python-3.12-235A92" alt="Python 3.12">
<img src="https://img.shields.io/badge/donn%C3%A9es-fictives-006E66" alt="Données fictives">
</p>

<p align="center"><a href="https://cnanaj-wq.github.io/aws-hr-data-governance/">Démo</a> · <a href="#les-six-écrans-quicksight">Les six écrans</a> · <a href="#démarrage-rapide">Démarrage</a> · <a href="#larchitecture">Architecture</a> · <a href="docs/execution.md">Exécution</a> · <a href="CHANGELOG.md">Journal des changements</a></p>

## Le projet en vidéo

<table>
  <tr>
    <td width="420" valign="top">
      <a href="https://cnanaj-wq.github.io/aws-hr-data-governance/video.html"><img src="img/video-fr.jpg" alt="Lire la vidéo du projet (45 secondes) : 1 802 lignes contrôlées, 154 départements, 5 règles de contrôle" width="420"></a>
    </td>
    <td valign="top">
      <a href="https://cnanaj-wq.github.io/aws-hr-data-governance/video.html"><b>Masse salariale : peut-on présenter ces chiffres ?</b></a><br><br>
      Cédric NANA · Consultant Data Analytics<br>
      ▷ 0:45 · vidéo en français, sans voix ni musique<br><br>
      Amazon S3 stocke, Athena contrôle, AWS Glue documente et QuickSight restitue : le projet en moins d'une minute.
    </td>
  </tr>
</table>

**Voir le dashboard interactif : https://cnanaj-wq.github.io/aws-hr-data-governance/**

![Paie RH : du besoin métier à la correction](img/fil-du-projet.png)

Schéma modifiable sur excalidraw.com : [fil-du-projet.excalidraw](design/fil-du-projet.excalidraw).

## Démarrage rapide

Avec Python 3.12 et Git, sous PowerShell. Aucun compte AWS n'est nécessaire.

```powershell
git clone https://github.com/cnanaj-wq/aws-hr-data-governance.git
cd aws-hr-data-governance
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe tools/tests_rh.py
```

Le bilan affiche cinq suites et 37 tests, tous « OK ». DuckDB exécute les vues Athena sur un petit jeu de test.

## Choisis ta prochaine étape

| Tu veux | Va ici |
|---|---|
| Voir le résultat | [Dashboard interactif](https://cnanaj-wq.github.io/aws-hr-data-governance/) ou [vidéo de 45 s](https://cnanaj-wq.github.io/aws-hr-data-governance/video.html) |
| Essayer les règles | [Simulateur DQ01 à DQ05](https://cnanaj-wq.github.io/aws-hr-data-governance/#controles) |
| Lire le SQL | [Vue détaillée](sql/01_detail.sql), [vue départementale](sql/02_performance.sql), [rapprochement](sql/03_validation.sql) |
| Comprendre le catalogue | [Dictionnaire](catalog/champs.csv) et [gouvernance Glue](docs/gouvernance_rh.md) |
| Exécuter sur AWS | [Exécution détaillée](docs/execution.md) et [recette QuickSight](docs/quicksight.md) |

## Le projet

Le fichier de paie du lab regroupe des informations individuelles, un département et des montants. Le projet
contrôle chaque enregistrement dans Amazon Athena avant de calculer les indicateurs par département. AWS Glue
documente les champs et leurs dépendances. QuickSight lit deux datasets SPICE : un pour le pilotage par
département, un pour le détail de la paie.

Ce dépôt contient le code du lab et sa version web : les chiffres relevés sur les écrans QuickSight et les mêmes
règles que la vue Athena, consultables en ligne sans compte AWS.

## Le besoin métier

Un total juste peut cacher deux erreurs. Un net trop élevé de 20 dans un département et trop faible de 20 dans un
autre donnent un écart global de 0. Il reste pourtant 40 à examiner.

Le projet répond à trois questions :

1. Direction RH : quels départements examiner en priorité ?
2. Gestionnaire de paie : quelle donnée faut-il corriger ?
3. Référent BI : peut-on diffuser les chiffres ?

Le point de départ : 1 802 lignes de paie fictives, 154 départements et 316,84 M d'unités monétaires (UM) de brut.

## La solution mise en place

| Étape | Ce qui a été fait | Outil |
|---|---|---|
| Décrire | 13 champs définis, dont 11 classés « Restreint » et 2 « Interne » | AWS Glue, Python |
| Contrôler | Une vue de 24 colonnes attribue un seul code à chaque ligne, de DQ01 à DQ05 | Amazon Athena |
| Agréger | Une vue de 28 colonnes résume chaque département, puis un rapprochement vérifie qu'aucune ligne ne manque | Amazon Athena |
| Restituer | Deux datasets SPICE séparés alimentent six écrans | QuickSight |
| Corriger | L'écran Investigation liste les dossiers, l'écart et la fiche de paie | QuickSight |

### Ce qu'il y a dedans

| Contenu | Nombre |
|---|---:|
| Écrans QuickSight capturés | 6 |
| Vues Athena | 2 |
| Datasets SPICE | 2 |
| Règles de contrôle | 5 |
| Champs documentés | 13 |
| Tests hors ligne | 37 |

Autour de la chaîne, des garanties de confiance :

- **Traçabilité :** les dépendances déclarées dans Glue relient chaque vue à sa source.
- **Accès :** l'analyse, le dashboard et les datasets ont un seul propriétaire et ne sont pas publics.
- **Publication :** un contrôle refuse les données individuelles, les clés, les numéros de compte et toute image non relue.

## Les six écrans QuickSight

Captures du tableau de bord **Paie RH V2**, données fictives. Clique sur une image pour l'ouvrir en pleine résolution.

### 1. Executive Overview

La masse brute par département, l'exposition aux anomalies et la courbe de Pareto : 51 départements sur 154 concentrent 80 % du total.

[![Classement des départements, exposition aux anomalies et courbe de Pareto de la masse brute](docs/dashboard/01-executive-overview.png)](docs/dashboard/01-executive-overview.png)

### 2. Payroll Analytics

Du brut au net : 316,84 M de brut, 96,18 M de déductions et 220,66 M de net. La répartition des salaires et la dispersion par poste complètent la lecture.

[![Passage du brut au net, répartition des salaires et dispersion par poste](docs/dashboard/02-payroll-analytics.png)](docs/dashboard/02-payroll-analytics.png)

### 3. Workforce Analytics

Âge, ancienneté et cohortes d'embauche : 1 215 des 1 802 collaborateurs ont entre 25 et 34 ans.

[![Tranches d'âge, ancienneté, pyramide des âges et cohortes d'embauche](docs/dashboard/03-workforce-analytics.png)](docs/dashboard/03-workforce-analytics.png)

### 4. Data Quality

Les cinq règles et leur résultat par département. Sur ce lot fictif, les 1 802 lignes sont conformes.

[![Contrôles DQ01 à DQ05 et matrice de conformité par département](docs/dashboard/04-data-quality.png)](docs/dashboard/04-data-quality.png)

### 5. Investigation

La liste des dossiers à corriger et la fiche de paie associée. Elle est vide ici, car aucune ligne n'est en anomalie.

[![Liste des anomalies vide et fiche de paie sans dossier sélectionné](docs/dashboard/05-investigation.png)](docs/dashboard/05-investigation.png)

### 6. Governance

Le chemin de la donnée, les règles, le catalogue des 13 champs et les accès ouverts.

[![Vues Athena, datasets SPICE, règles de contrôle, catalogue RH et habilitations](docs/dashboard/06-governance.png)](docs/dashboard/06-governance.png)

## L'architecture

![Architecture : Amazon S3, Athena, SPICE et QuickSight, avec le catalogue AWS Glue](img/architecture.png)

```mermaid
flowchart TD
  s3["Amazon S3<br/>fichier de paie CSV<br/>13 colonnes"] --> tab

  subgraph ATH["Amazon Athena"]
    tab["Table externe<br/>salary_data"] --> det["vw_salary_data_quality<br/>une ligne par paie<br/>codes DQ01 à DQ05"]
    det --> per["vw_department_performance<br/>une ligne par département"]
    det --> rap{"Rapprochement<br/>volumes et codes"}
    per --> rap
  end

  subgraph SPICE["QuickSight SPICE"]
    dd["DS_HR_DETAIL<br/>1 802 lignes"]
    dp["DS_HR_PERFORMANCE<br/>154 lignes"]
  end

  det --> dd
  per --> dp
  dd --> qs["Paie RH V2<br/>6 écrans"]
  dp --> qs
  glue["AWS Glue<br/>définitions, glossaire, dépendances"] -. décrit .-> ATH
  qs -. "captures relues" .-> web["Version web<br/>GitHub Pages"]
```

- **Un contrôle avant le calcul :** le statut est posé sur la ligne, puis la synthèse additionne des lignes déjà classées.
- **Deux datasets séparés :** une jointure sur le département répéterait les montants agrégés sur chaque ligne de paie.
- **Un catalogue rejouable :** la synchronisation Python ne prévoit aucune opération quand Glue est déjà à jour.

Schéma modifiable sur excalidraw.com : [architecture.excalidraw](design/architecture.excalidraw).

### Scénarios de fonctionnement

| Situation | Ce qui se passe | Ce que voit l'utilisateur |
|---|---|---|
| Lot conforme | Chaque ligne reçoit « OK » | Conformité 100 %, écran Investigation vide |
| Montant absent | La ligne reçoit DQ01, DQ02, DQ03 ou DQ04 | Le compteur de complétude augmente |
| Brut moins déduction différent du net | Au-delà de 0,01, la ligne reçoit DQ05 | L'écart absolu s'ajoute au montant à examiner |
| Volumes différents entre les deux vues | Le [rapprochement](sql/03_validation.sql) ne renvoie pas « OK » | La diffusion est suspendue, selon la [procédure](docs/execution.md) |

## Le logigramme de contrôle

La première règle vraie donne son code à la ligne. Chaque ligne compte donc une seule fois.

```mermaid
flowchart TD
  A["Une ligne de paie"] --> B{"Brut, déduction et net<br/>tous absents ?"}
  B -- Oui --> D1["DQ01<br/>tous les montants manquent"]
  B -- Non --> C{"Brut absent ?"}
  C -- Oui --> D2["DQ02<br/>brut manquant"]
  C -- Non --> D{"Déduction absente ?"}
  D -- Oui --> D3["DQ03<br/>déduction manquante"]
  D -- Non --> E{"Net absent ?"}
  E -- Oui --> D4["DQ04<br/>net manquant"]
  E -- Non --> F{"Écart absolu<br/>supérieur à 0,01 ?"}
  F -- Oui --> D5["DQ05<br/>incohérence salariale"]
  F -- Non --> OK["OK<br/>ligne conforme"]
```

| Indicateur | Calcul sur le périmètre filtré |
|---|---|
| Conformité | Lignes conformes divisées par lignes contrôlées |
| Brut moyen | Masse brute divisée par le nombre de bruts renseignés |
| Anomalies | Somme des compteurs DQ01 à DQ05 |
| Écart à corriger | Somme des écarts absolus DQ05 |

Le [jeu de test](tests/test_lab.py) contient 7 lignes, dont 2 conformes et 5 en anomalie, une par code. Le taux
consolidé vaut 28,57 %. La moyenne simple des deux taux affichés (16,67 % et 100 %) donnerait 58,33 % : le rapport
recalcule donc les ratios sur les volumes.

## L'impact métier

- **Un ordre d'examen :** 51 départements sur 154 portent 80 % de la masse brute.
- **Des montants qui se rejoignent :** 316 839 614 de brut moins 96 177 295 de déductions donnent bien 220 662 319 de net.
- **Une erreur ne se cache plus :** les écarts sont cumulés en valeur absolue, ils ne se compensent pas.
- **Un vocabulaire commun :** les 13 champs ont une définition et une classification.

Ces résultats viennent de données fictives : c'est un démonstrateur, pas un cas client. La conformité de 100 %
concerne les cinq règles sur ce lot. Elle ne prouve pas qu'une paie réelle serait juste.

## Limites

- La V2 a été vue sur un lot sans anomalie : le cas d'un dossier ouvert n'est prouvé que par le jeu de test.
- Les montants sont en unités monétaires (UM), car la devise de la source n'est pas confirmée.
- La séparation des accès pour les managers, l'environnement de recette et la production ne sont pas construits. Ils figurent dans l'[architecture cible](docs/architecture/architecture-cible.svg).
- Le site reprend des valeurs relevées sur les captures. Il n'est pas connecté à AWS.

## Le dashboard en ligne

- Quatre pages : Synthèse, Les 6 écrans, Contrôles, Gouvernance.
- Un bouton FR | EN bascule les textes, les chiffres et les six captures, sans déplacer la page.
- Un clic sur un département recalcule les indicateurs de la synthèse.
- Les six captures s'agrandissent au clic et se parcourent au clavier.
- Un simulateur applique les règles DQ01 à DQ05 aux montants saisis.

Le site est écrit en HTML, CSS et JavaScript, sans bibliothèque externe. Pour l'essayer sur ton ordinateur :
lance `python -m http.server` dans le dossier, puis ouvre http://localhost:8000.

## Plan du dépôt

```text
index.html, video.html   site GitHub Pages (style.css, app.js, data.js)
catalog/                 dictionnaire des 13 champs, glossaire et fiche métier
charte_rh/               couleurs et thème du tableau de bord
design/                  schémas Excalidraw modifiables et leurs scripts
docs/                    captures, exécution, gouvernance et recette QuickSight
glue_vues/               documentation des vues et dépendances dans Glue
img/, video/             visuels et vidéo du projet
quick_spice/             datasets SPICE
scripts/                 contrôle et synchronisation du catalogue Glue
security/iam/            politique de lecture et simulateur de droits
site_web/                génération de data.js et empreintes des médias
sql/                     deux vues Athena et leur rapprochement
tests/, tools/           tests hors ligne et contrôle de publication
```

## Source des données

Les six captures et les chiffres du site proviennent d'un lot de paie fictif. Aucune donnée individuelle n'est
publiée dans ce dépôt.

## Contribuer, sécurité, licence et auteur

[Contribuer](CONTRIBUTING.md) · [Signaler un problème de sécurité](SECURITY.md) · [Journal des changements](CHANGELOG.md) · Code sous [licence MIT](LICENSE)

Cédric NANA, consultant Data Analytics. [Tous mes projets](https://cnanaj-wq.github.io/)
