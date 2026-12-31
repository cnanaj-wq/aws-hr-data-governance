# Exécution détaillée

## 1. Tester localement sous PowerShell

Depuis la racine du dépôt, avec Python 3.12 et Git.

```powershell
py -3.12 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements-dev.txt
& $py tools/tests_rh.py
& $py scripts/gouvernance_rh.py --local
```

Les [tests de gouvernance](../tests/test_gouvernance_rh.py) utilisent des doublures de Glue. DuckDB exécute les vues avec des données synthétiques. Le [workflow Tests RH](../.github/workflows/ci.yml) lance la suite sur les push et les pull requests.

## 2. Contrôler le catalogue AWS

Utiliser AWS CLI v2 avec le profil du lab. Vérifier le compte, la région et la table externe avant intervention.

```powershell
aws sts get-caller-identity
& $py scripts/catalogue.py --region us-east-1
& $py scripts/documenter_glue.py
& $py scripts/gouvernance_rh.py
```

Les deux dernières commandes simulent les changements. Après revue, suivre la [procédure Glue](gouvernance_rh.md), puis relancer la simulation pour vérifier que le catalogue est stable.

## 3. Rapprocher les chiffres dans Athena

Dans `AwsDataCatalog / human_resources`, sauvegarder les définitions existantes avec `SHOW CREATE VIEW` dans un espace privé. Les deux premiers scripts remplacent les vues. Exécuter séparément [01](../sql/01_detail.sql), [02](../sql/02_performance.sql) puis [03](../sql/03_validation.sql).

La réconciliation renvoie `OK` si la source est non vide, si les volumes concordent et si les anomalies sont toutes classées. Un lot peut donc être correctement rapproché et contenir des anomalies de paie.

```powershell
& $py scripts/catalogue.py --region us-east-1 --vues
```

Exécuter le [rapprochement par département](recette-departements.sql) séparément. Le résultat attendu est zéro ligne. Ce contrôle repère aussi des écarts entre départements qui se compensent au total.

Comparer ensuite le volume importé dans SPICE à la vue départementale. En cas d’écart, suspendre la diffusion, conserver l’identifiant de requête dans un journal privé et rejouer les contrôles après correction. Voir la [recette QuickSight](quicksight.md).

## 4. Préparer une contribution

Conserver hors de Git les données individuelles, les résultats Athena, les secrets et les sauvegardes. Contrôler les fichiers indexés avant chaque commit.

```powershell
& $py tools/verifier_index_rh.py
git diff --cached --stat
git diff --cached
```

[Catalogue métier](../catalog/README.md) · [Gouvernance Glue](gouvernance_rh.md) · [Recette QuickSight](quicksight.md) · [Retour au README](../README.md)
