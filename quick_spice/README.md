# Quick Sight et SPICE • lab RH

## D’abord dans la console

Créer manuellement la connexion Athena DS_ATHENA_HR_DEV en us-east-1 et utiliser le workgroup primary. Si un autre groupe de travail est utilisé, adapter datasets.json. Choisir AwsDataCatalog, human_resources, vw_department_performance et importer dans SPICE sous le nom DS_HR_PERFORMANCE. Le nom exact évite les doublons. Contrôler que la vue contient 28 colonnes et une ligne par département.

Créer manuellement une analyse privée. Pour le taux global, créer un champ calculé sum({nb_lignes_conformes}) / sum({nb_lignes_controlees}) au format pourcentage. Ne pas additionner les pourcentages départementaux. Comparer les totaux à sql/03_validation.sql. Les effectifs distincts départementaux ne sont pas forcément additifs.

## Ensuite dans VS Code

Dossier quick_spice à la racine du dépôt. Le script ne souscrit à aucun abonnement. Il ne modifie ni IAM ni le groupe de travail. Une inscription AWS Quick active, un auteur ou administrateur actif et un rôle de service autorisé sur Athena, Glue, les données S3 et les résultats sont nécessaires. Le workgroup doit avoir sa propre sortie S3. Si primary n’en a pas, choisir de préférence un groupe dédié au lab dans Athena, définir sa sortie dans un préfixe distinct de data/ et utiliser son nom dans la connexion manuelle et datasets.json.

Depuis PowerShell à la racine du projet, exécuter une ligne à la fois.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r .\quick_spice\requirements.txt
& $py .\quick_spice\tests.py
& $py .\quick_spice\deploy.py --users
$owner = Read-Host "UserName Quick exact du propriétaire autorisé"
$compte = aws sts get-caller-identity --query Account --output text
$compte
& $py .\quick_spice\deploy.py --user $owner --only quality
```

Vérifier le compte, le propriétaire et la détection de la connexion existante. Si le plan affiche « à créer » pour une source déjà créée, vérifier son nom et sa visibilité. Le profil AWS doit pouvoir la lister, la décrire et la réutiliser. En cas de région d’identité différente ajouter --identity-region REGION. Utiliser --profile NOM de façon cohérente pour Python et AWS CLI.

La vue détaillée contient notamment nom, identifiant, date de naissance et salaire. Réserver son import à un environnement autorisé. Le script donne au seul propriétaire spécifié les permissions explicites de propriétaire des nouvelles ressources. Il ne crée ni RLS ni politique de masquage et ne modifie pas les droits existants. Ne pas diffuser ce dataset à l’ensemble des managers.

Après revue, exécuter uniquement pour la qualité.

```powershell
& $py .\quick_spice\deploy.py --user $owner --only quality --apply --account $compte
```

Vérifier COMPLETED, nombre de lignes attendu et zéro rejet. Les imports vides, en échec ou avec rejets provoquent un arrêt. En cas de délai, relancer sans --refresh pour reprendre le suivi. En cas de refus, vérifier les droits et la capacité SPICE. Les créations se font successivement sans suppression ni rollback. Le script affiche les identifiants des imports et les erreurs dans le terminal. Éviter les exécutions concurrentes.

## Rejeu et limites

Une nouvelle exécution --apply ne demande pas de nouvel import pour un dataset géré existant. Ajouter --refresh uniquement pour demander un rafraîchissement complet après modification des données ou correction d’un échec. La fraîcheur des données n’est pas évaluée automatiquement. L’import consomme de la capacité SPICE et peut entraîner des coûts Athena.

Sans --only le script cible les deux vues. Les objets visibles de même nom mais avec un autre ID de dataset sont laissés intacts. Une connexion existante de même nom est réutilisée si son type et son groupe sont compatibles. Sur un nouveau lab, la connexion est créée en son absence. Le programme contrôle les colonnes physiques et leur type mais ne gère pas les transformations manuelles. Aucun tableau de bord, analyse ni planification n’est créé. Vérifier la précision des montants et les dates face à Athena.

Pour les droits du compte appelant, prévoir selon les opérations STS GetCallerIdentity, Athena GetWorkGroup, Glue GetTable, QuickSight ListUsers ou DescribeUser, ListDataSources, ListDataSets, DescribeDataSource, DescribeDataSet, ListIngestions, DescribeIngestion, CreateDataSource si nécessaire, PassDataSource, CreateDataSet et CreateIngestion pour le rafraîchissement. Les tests hors ligne utilisent le dictionnaire glue_vues/vues.json du projet et ne nécessitent aucune connexion AWS.

## Créer uniquement DS_HR_DETAIL

Le sélecteur historique `--only quality` cible désormais `DS_HR_DETAIL` (ID `hr-detail-dev`). Si un ancien dataset DS_HR_DATA_QUALITY existe, vérifier les dépendances avant toute nouvelle création. Aucun renommage automatique.

Pour le parcours du lab avec connexion Athena existante et dataset de performance déjà créé, utiliser le script dédié à la place du déploiement global. Il requiert la région us-east-1 et le namespace default. Exécuter d’abord la simulation.

```powershell
$py = ".\.venv\Scripts\python.exe"
$owner = Read-Host "Utilisateur QuickSight habilité"
& $py .\quick_spice\creer_detail.py --owner $owner
```

Après validation du compte et de la capacité SPICE, pour une première création uniquement, ajouter `--apply --account` suivi du numéro de compte attendu. Pour consulter le chargement existant, utiliser `--status`. Le script laisse DS_HR_PERFORMANCE intact.
