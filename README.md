# AWS RH · Qualité et gouvernance de la paie

[![Tests RH](https://github.com/cnanaj-wq/aws-hr-data-governance/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/cnanaj-wq/aws-hr-data-governance/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/Python-3.12-235A92)
![Amazon Athena](https://img.shields.io/badge/Amazon-Athena-623B9F)
![AWS Glue](https://img.shields.io/badge/AWS-Glue-006E66)
![QuickSight SPICE](https://img.shields.io/badge/QuickSight-SPICE-165277)

**Avant de présenter une masse salariale en comité de direction, comment vérifier les chiffres et retrouver l’origine d’un écart ?**

[Galerie](#galerie-quicksight) · [Résultats](#résultats) · [Architecture](#architecture-du-lab) · [Contrôles](#contrôles-de-paie) · [Cible](#architecture-cible) · [Exécution](#exécution)

## Galerie QuickSight

Les six feuilles de **Paie RH V2** utilisent des données fictives. Clique sur une capture pour la voir en pleine résolution.

### 01 · Executive Overview

Sur les **154 départements**, 51 concentrent 80 % de la masse brute. Les cinq contrôles de paie ne détectent aucune anomalie parmi les **1 802 lignes** de cette démonstration.

[![Classement des départements, exposition aux anomalies et courbe de Pareto de la masse brute](docs/dashboard/01-executive-overview.png)](docs/dashboard/01-executive-overview.png)

<details>
<summary><strong>02 · Payroll Analytics</strong></summary>

Le passage du brut au net rapproche les **316,84 M** de brut des **96,18 M** de déductions et des **220,66 M** de net. Les montants sont exprimés en unités monétaires.

[![Passage du brut au net, répartition des salaires et dispersion par poste](docs/dashboard/02-payroll-analytics.png)](docs/dashboard/02-payroll-analytics.png)

</details>

<details>
<summary><strong>03 · Workforce Analytics</strong></summary>

La tranche des **25 à 34 ans** regroupe 1 215 des 1 802 collaborateurs. Les cohortes d’embauche et la matrice d’ancienneté complètent cette lecture.

[![Pyramide des âges, cohortes d’embauche et ancienneté par département](docs/dashboard/03-workforce-analytics.png)](docs/dashboard/03-workforce-analytics.png)

</details>

<details>
<summary><strong>04 · Data Quality</strong></summary>

La matrice détaille les cinq contrôles par département. La conformité de **100 %** concerne les règles DQ01 à DQ05 sur le lot illustré.

[![Contrôles DQ01 à DQ05 et matrice de conformité par département](docs/dashboard/04-data-quality.png)](docs/dashboard/04-data-quality.png)

</details>

<details>
<summary><strong>05 · Investigation</strong></summary>

La sélection ne contient aucun dossier en anomalie. La liste et la fiche individuelle restent donc vides.

[![Liste des anomalies vide et fiche de paie sans dossier sélectionné](docs/dashboard/05-investigation.png)](docs/dashboard/05-investigation.png)

</details>

<details>
<summary><strong>06 · Governance</strong></summary>

La feuille relie les deux vues Athena aux datasets SPICE et présente les définitions des 13 champs source, leur classification et les règles de contrôle.

[![Vues Athena, datasets SPICE, règles de contrôle, catalogue RH et habilitations](docs/dashboard/06-governance.png)](docs/dashboard/06-governance.png)

</details>

## Contexte

Le fichier de paie du lab regroupe des informations individuelles, le département de rattachement et les montants versés. Un total cohérent peut masquer deux erreurs qui se compensent. Par exemple, un net supérieur de 20 au montant attendu dans un département et un net inférieur de 20 dans un autre donnent un écart global nul. Le cumul des écarts absolus révèle pourtant 40 à examiner.

Le projet contrôle chaque enregistrement dans Amazon Athena avant de calculer les indicateurs par département. AWS Glue documente les champs et leurs dépendances. QuickSight utilise deux datasets SPICE pour le pilotage par département et les investigations réservées à la paie.

## Besoin métier

| Utilisateur | Décision à prendre | Indicateur ou preuve |
|---|---|---|
| Direction RH | Quels départements examiner en priorité ? | Volume d’anomalies, taux de conformité et montant cumulé des écarts absolus |
| Gestionnaire de paie habilité | Quelle donnée faut-il corriger ? | Code DQ, net attendu, net déclaré, écart signé et fichier source |
| Référent BI | Peut-on diffuser les chiffres ? | Rapprochement des volumes, cohérence des compteurs et contrôle des accès |
| Responsable des données | Qui utilise le champ et que signifie-t-il ? | Définition, classification, terme métier et dépendances dans Glue |

## Résultats

| Périmètre | Observation | Lecture métier |
|---|---|---|
| Catalogue Glue | **13 colonnes sur 13** associées à un terme et à un formulaire | 11 champs classés « Restreint » et 2 « Interne » |
| Synchronisation Python | **0 opération prévue** après réexécution | Les métadonnées relues correspondent à la configuration du lab |
| Athena | **2 vues** de 24 et 28 colonnes | Le détail qualifié alimente la synthèse par département |
| QuickSight | **154 lignes** dans l’aperçu de `DS_HR_PERFORMANCE` | L’accès à la vue agrégée fonctionne depuis QuickSight |
| Intégration continue | [Tests RH sur main](https://github.com/cnanaj-wq/aws-hr-data-governance/actions/workflows/ci.yml) | 31 tests hors ligne sur le catalogue, les vues, SPICE et la sécurité du dépôt |

**Recette sur données synthétiques.** Le [test SQL](tests/test_lab.py) attend 7 lignes contrôlées, 2 conformes et 5 anomalies, une par code. Le taux consolidé vaut **28,57 %**. Une moyenne simple des taux affichés (16,67 % et 100 %), arrondie au centième supérieur, donnerait **58,34 %**. Cet exemple explique pourquoi le rapport recalcule les ratios sur les volumes. Ces chiffres décrivent le jeu de test.

## Architecture du lab

![Du fichier de paie aux vues Athena et à QuickSight, avec le catalogue Glue](docs/architecture/architecture-lab.svg)

La table externe `human_resources.salary_data` pointe sur le CSV dans Amazon S3. Le lab utilise une infrastructure existante. Les dépendances déclarées dans Glue permettent de remonter de la vue départementale à la source.

| Composant | Responsabilité |
|---|---|
| [Dictionnaire](catalog/champs.csv) · [Glossaire](catalog/gouvernance_rh.json) · [Fiche métier](catalog/table_rh.json) | Définir les noms, types, classifications et termes de référence |
| [Contrôle du catalogue](scripts/catalogue.py) | Comparer noms, ordre et types avec Glue |
| [Commentaires](scripts/documenter_glue.py) · [Gouvernance](scripts/gouvernance_rh.py) | Synchroniser les commentaires techniques, termes et formulaires métier |
| [Vue détaillée](sql/01_detail.sql) | Calculer le net attendu, les écarts et le statut de chaque ligne |
| [Vue départementale](sql/02_performance.sql) | Agréger les effectifs, masses salariales, déductions et anomalies |
| [Rapprochement](sql/03_validation.sql) | Vérifier que la synthèse restitue toutes les lignes et tous les codes |
| [Politique IAM](security/iam/quicksight_hr_s3_readonly.json) | Définir les droits de lecture du rôle technique sur la source du lab |

## Tableau de bord QuickSight

| Dataset SPICE | Vue Athena | Granularité |
|---|---|---|
| `DS_HR_PERFORMANCE` | `vw_department_performance` | Une ligne par département |
| `DS_HR_DETAIL` | `vw_salary_data_quality` | Une ligne par enregistrement salarial |

Les deux jeux restent séparés. Une jointure sur le département répéterait les montants agrégés sur chaque ligne de paie.

[Recette des six feuilles](docs/quicksight.md) · [Scripts SPICE](quick_spice/README.md) · [Charte Paie RH](charte_rh/README.md) · [Documentation des vues et lineage](glue_vues/README.md)

Le [simulateur IAM](security/iam/simulate_permissions.py) vérifie la politique proposée avec les variables locales `HR_BUCKET` et `AWS_ACCOUNT_ID`. Il ne modifie pas les droits du rôle. Vérifier séparément les accès des lecteurs dans QuickSight.

## Contrôles de paie

![Logigramme des règles DQ01 à DQ05 et de leur ordre de priorité](docs/architecture/logigramme-dq.svg)

La première condition satisfaite détermine le code de la ligne. Quand seuls le brut et la déduction sont absents, la ligne reçoit DQ02. Elle compte une fois dans le total des anomalies.

Les montants sont convertis en décimaux à deux chiffres après la virgule. Un écart absolu de **0,01** est accepté. **0,02** déclenche DQ05. Seuls les écarts DQ05 alimentent le montant des anomalies. Les absences DQ01 à DQ04 alimentent le compteur de complétude.

### Indicateurs consolidés

| Indicateur | Calcul sur le périmètre filtré |
|---|---|
| Conformité | Somme des lignes conformes divisée par la somme des lignes contrôlées |
| Brut moyen | Masse brute divisée par le nombre de salaires bruts renseignés |
| Anomalies | Somme des compteurs DQ01 à DQ05 |
| Écart financier | Somme des écarts absolus DQ05 |
| Effectif global | Nombre d’identifiants distincts dans le détail, pour éviter de compter deux fois une personne présente dans plusieurs départements |

Dans QuickSight, formater ce calcul en pourcentage.

```text
sum({nb_lignes_conformes}) / nullIf(sum({nb_lignes_controlees}), 0)
```

## Architecture cible

![Séparation des parcours de paie et de pilotage avec promotion des versions](docs/architecture/architecture-cible.svg)

- **Paie habilitée** — réserver les montants et l’investigation au groupe autorisé. Tester la lecture, les filtres et les exports avec un compte habilité.
- **Managers** — alimenter un dataset distinct sans montants, afficher `***` et appliquer une sécurité par ligne (RLS) sur le département. Appliquer le seuil de confidentialité validé par les RH avant diffusion.
- **Exploitation** — suivre chaque chargement SPICE, rapprocher les volumes avec Athena, journaliser les rejets et alerter en cas d’échec.
- **Livraison** — promouvoir les versions testées de DEV vers UAT, recueillir la validation métier et déployer en production avec des rôles séparés.

## Exécution

### 1. Tester localement sous PowerShell

Depuis la racine du dépôt, avec Python 3.12 et Git.

```powershell
py -3.12 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements-dev.txt
& $py tools/tests_rh.py
& $py scripts/gouvernance_rh.py --local
```

Les [tests de gouvernance](tests/test_gouvernance_rh.py) utilisent des doublures de Glue. DuckDB exécute les vues avec des données synthétiques. Le [workflow Tests RH](.github/workflows/ci.yml) lance la suite sur les push et les pull requests.

### 2. Contrôler le catalogue AWS

Utiliser AWS CLI v2 avec le profil du lab. Vérifier le compte, la région et la table externe avant intervention.

```powershell
aws sts get-caller-identity
& $py scripts/catalogue.py --region us-east-1
& $py scripts/documenter_glue.py
& $py scripts/gouvernance_rh.py
```

Les deux dernières commandes simulent les changements. Après revue, suivre la [procédure Glue](docs/gouvernance_rh.md), puis relancer la simulation pour vérifier que le catalogue est stable.

### 3. Rapprocher les chiffres dans Athena

Dans `AwsDataCatalog / human_resources`, sauvegarder les définitions existantes avec `SHOW CREATE VIEW` dans un espace privé. Les deux premiers scripts remplacent les vues. Exécuter séparément [01](sql/01_detail.sql), [02](sql/02_performance.sql) puis [03](sql/03_validation.sql).

La réconciliation renvoie `OK` si la source est non vide, si les volumes concordent et si les anomalies sont toutes classées. Un lot peut donc être correctement rapproché et contenir des anomalies de paie.

```powershell
& $py scripts/catalogue.py --region us-east-1 --vues
```

Exécuter le [rapprochement par département](docs/recette-departements.sql) séparément. Le résultat attendu est zéro ligne. Ce contrôle repère aussi des écarts entre départements qui se compensent au total.

Comparer ensuite le volume importé dans SPICE à la vue départementale. En cas d’écart, suspendre la diffusion, conserver l’identifiant de requête dans un journal privé et rejouer les contrôles après correction. Voir la [recette QuickSight](docs/quicksight.md).

### 4. Préparer une contribution

Conserver hors de Git les données individuelles, les résultats Athena, les secrets et les sauvegardes. Contrôler les fichiers indexés avant chaque commit.

```powershell
& $py tools/verifier_index_rh.py
git diff --cached --stat
git diff --cached
```

[Catalogue métier](catalog/README.md) · [Gouvernance Glue](docs/gouvernance_rh.md) · [Recette QuickSight](docs/quicksight.md)

**Cédric NANA** · BI & Data · [Portfolio](https://cnanaj-wq.github.io/)
