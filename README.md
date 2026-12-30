# AWS RH | Qualité des données salariales

Ce lab prolonge le projet Terraform du bootcamp. Il utilise la table externe existante human_resources.salary_data. Aucun déploiement Terraform ni transfert de CSV ne fait partie de ce dépôt.

## 1. Préparer VS Code sous Windows

Ouvrir le dossier du projet dans VS Code, installer l’extension Python de Microsoft, puis ouvrir le terminal PowerShell. Utiliser Python 3.12, Git et AWS CLI v2 avec le profil du lab.

```powershell
git init -b main
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Dans la palette Ctrl+Maj+P, choisir Python: Select Interpreter puis .venv. Les tests utilisent DuckDB et sept lignes synthétiques, sans accès AWS. Ils ne valident pas le lecteur CSV Athena.

## 2. Rapprocher le catalogue de Glue

Lire le [catalogue](catalog/README.md). Vérifier le compte avant toute modification. Le contrôle utilise uniquement glue:GetTable. Si la région diffère, remplacer us-east-1.

```powershell
aws sts get-caller-identity
.\.venv\Scripts\python.exe scripts/catalogue.py --region us-east-1
```

Si le schéma diffère, contrôler la table, l’ordre des colonnes et le fichier source avant de modifier le dictionnaire. Le programme ne publie aucune métadonnée dans Glue. Pour rendre les définitions visibles dans AWS, reprendre les descriptions validées dans les commentaires de colonnes de la table Glue, puis vérifier leur présence. Ne modifier ni les types ni l’ordre.

## 3. Valider sur Athena

Dans Athena, sélectionner AwsDataCatalog et human_resources. Vérifier la destination des résultats S3. Si les vues existent déjà, sauvegarder leur définition dans local/ avant de les remplacer. Exécuter séparément SHOW CREATE VIEW human_resources.vw_salary_data_quality puis SHOW CREATE VIEW human_resources.vw_department_performance. Conserver les définitions complètes et vérifier les différences.

Dans un onglet vide par fichier, exécuter sql/01_detail.sql puis sql/02_performance.sql puis sql/03_validation.sql. Les deux premiers remplacent les vues du même nom. Le troisième vérifie les totaux. Attendre OK et comparer lignes_csv avec le nombre d’enregistrements du CSV local. OK ne garantit pas zéro anomalie. Si un champ numérique vide produit HIVE_BAD_DATA avec OpenCSVSerde, interrompre la validation et examiner le CSV avant de prévoir une table de transit texte avec contrôle des conversions.

```powershell
.\.venv\Scripts\python.exe scripts/catalogue.py --region us-east-1 --vues
```

Consigner date, révision, identifiants de requêtes et résultat en espace privé. En cas d’échec, suspendre la diffusion, informer le référent BI et réappliquer les versions précédentes avec CREATE OR REPLACE VIEW dans le même ordre. Relancer les contrôles. Aucune alerte AWS automatique n’est activée.

## 4. Versionner

```powershell
git add .github .vscode .gitignore .gitattributes README.md requirements-dev.txt catalog scripts sql tests docs
git diff --cached --stat
git diff --cached
git commit -m "Ajout du catalogue RH et des contrôles Athena"
```

Après revue, créer si souhaité un dépôt GitHub privé vide et pousser main. Le workflow exécute uniquement les tests locaux sans identifiants AWS. Utiliser des branches et une revue métier pour les changements de règles. Voir [préparation QuickSight](docs/quicksight.md).
