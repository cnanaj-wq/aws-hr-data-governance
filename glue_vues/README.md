# Documenter les vues RH et publier leurs dépendances

Cette extension se place dans le dossier glue_vues à la racine du dépôt. Lancer les commandes depuis la racine, une à la fois. Elle lit catalog/champs.csv, catalog/gouvernance_rh.json, sql/01_detail.sql et sql/02_performance.sql. Elle ne modifie aucun fichier du lab existant. Les traces privées sont écrites dans local/vues, exclu par le .gitignore du projet.

## 1. Tester localement

Dans PowerShell, avec le Python 3.12 du projet et AWS CLI configuré sur le même profil que Boto3, exécuter les commandes suivantes.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r .\glue_vues\requirements.txt
& $py .\glue_vues\tests_vues.py
& $py .\glue_vues\lineage.py --local
```

Le test hors ligne emploie de fausses réponses Glue et le modèle de requête Botocore. Le fichier vues.json contient la définition et le terme de chaque champ. Une valeur commençant par @ réutilise un terme existant. Le formulaire PaieRHV1 est réutilisé. La classification proposée est Restreint pour les deux vues, y compris les petits groupes. La classification reste indicative et ne donne aucun droit.

## 2. Contrôler le compte et simuler

```powershell
$compte = aws sts get-caller-identity --query Account --output text
$compte
& $py .\glue_vues\lineage.py
& $py .\glue_vues\documenter.py
& $py .\glue_vues\documenter.py --commentaires
```

Contrôler le numéro affiché et la région du lab avant toute écriture. Si nécessaire ajouter --profile NOM et --region us-east-1 à chaque commande AWS. Ne pas continuer en cas d’erreur. Le plan du lineage est sauvegardé localement. Un plan de documentation vierge peut donner 144 actions métier si tous les termes source existent déjà et deux mises à jour techniques. Les chiffres réels dépendent de l’existant.

## 3. Documenter en deux étapes

Les commentaires sont facultatifs. Ils utilisent UpdateTable avec version attendue et archivage. Le script contrôle le format des vues Athena classiques et réutilise les attributs TableInput, y compris les textes encodés. Les vues multi-dialectes ne sont pas traitées. Tester d’abord dans le lab. Une recréation de la vue peut remplacer les commentaires. En cas de refus du catalogue, ne pas forcer une réécriture SQL.

```powershell
& $py .\glue_vues\documenter.py --commentaires --apply --account $compte
& $py .\glue_vues\documenter.py --commentaires
```

Dans Athena, exécuter séparément les deux instructions suivantes pour contrôler la résolution des vues, puis le fichier sql/03_validation.sql pour la recette métier. Les requêtes Athena peuvent entraîner une facturation.

```sql
SELECT * FROM human_resources.vw_salary_data_quality LIMIT 0;
```

```sql
SELECT * FROM human_resources.vw_department_performance LIMIT 0;
```

Appliquer ensuite les noms métier, descriptions, termes et formulaires.

```powershell
& $py .\glue_vues\documenter.py --apply --account $compte
& $py .\glue_vues\documenter.py
```

Attendre zéro opération sur le périmètre correspondant. Les conflits non vides bloquent le plan sauf avec --remplacer après revue. Aucun terme partagé existant n’est réécrit. Les associations hors périmètre restent en place. La conformité des définitions de termes déjà partagés doit être revue séparément. Le changement de nom d’un terme ne supprime pas l’ancien.

## 4. Publier le lineage déclaré

```powershell
& $py .\glue_vues\lineage.py
& $py .\glue_vues\lineage.py --apply --account $compte
& $py .\glue_vues\lineage.py --verifier
```

La commande de publication envoie trois événements OpenLineage COMPLETE correspondant au travail de déclaration des dépendances. Les jobs sont nommés dependances_declarees. Ils décrivent les relations préfixe S3 vers table externe, table vers vue qualité, vue qualité vers vue agrégée. Ils ne représentent ni un chargement de paie ni une requête Athena observée. La source S3 est le préfixe réel de la table, sans présumer du nombre de fichiers. Aucun contenu de ligne n’est transmis.

Le contrôle compare les dépendances directes des expressions SQL locales à celles de originalSql dans les vues Athena classiques. Il ne valide pas l’équivalence de toutes les règles ou constantes. Les 50 dépendances de sortie explicites excluent $path et COUNT(*). Les influences indirectes du regroupement et de la cardinalité ne sont pas modélisées comme des liens de colonnes.

Dans Glue, ouvrir la vue agrégée, onglet Lineage, puis Refresh après quelques minutes. Vérifier les liens de colonne sur code_dq et taux_conformite_pct. La vérification Python exige les trois relations de jeux de données dans le graphe, avec au plus un nœud de job intermédiaire. Elle ne valide pas chaque arête de colonne. Un événement accepté peut ne pas être encore visible. Vérifier la région, les autorisations, les identifiants et les conventions de préfixe si un lien manque.

## 5. Reprise et audit

Les opérations AWS sont successives. Après une erreur, relancer une simulation et examiner la sauvegarde locale. Réappliquer uniquement les étapes incomplètes. Pour revenir sur des commentaires, comparer la version Glue archivée et la sauvegarde avant de restaurer les valeurs validées. Pour le contexte métier, rétablir les définitions précédentes et retirer manuellement les associations ajoutées à tort après revue. Aucun rollback transactionnel ni suppression automatique de l’historique.

Le journal local évite de republier les événements identiques depuis la même installation. Ne pas lancer deux publications simultanées. En cas de délai réseau, un événement pending bloque la reprise pour éviter un doublon. Vérifier le graphe, sauvegarder le journal et n’utiliser --renvoyer avec --apply que si une nouvelle publication des trois relations est voulue. Un poste neuf ou un runner éphémère ne possède pas ce journal. Réserver la CI aux tests hors ligne sauf gestion explicite de l’état.

## 6. Droits à vérifier et Git

Lecture selon l’étape : glue:GetTable, glue:GetAsset, glue:BatchGetIterableForms, glue:ListGlossaries, glue:ListGlossaryTerms, glue:ListFormTypes, glue:GetLineageNode et identité STS. Écriture selon le besoin : glue:UpdateTable pour les commentaires, glue:UpdateAsset, glue:CreateGlossaryTerm, glue:AssociateGlossaryTerms, glue:PutAttachment pour le métier, glue:PostLineageEvent pour le graphe. Les politiques du compte, Lake Formation et le chiffrement peuvent limiter les opérations. Restreindre les droits aux besoins du lab et contrôler qui peut explorer le graphe.

```powershell
git add -- glue_vues
git diff --cached --stat
git diff --cached
git commit -m "Documenter les vues RH et publier leurs dépendances dans Glue"
```

Pour la CI, ajouter les commandes python -m pip install -r glue_vues/requirements.txt et python glue_vues/tests_vues.py au workflow existant. Ne pas publier les sauvegardes ni les journaux.

Références AWS : [événements](https://docs.aws.amazon.com/glue/latest/dg/catalog-lineage-publish-api.html), [lecture du graphe](https://docs.aws.amazon.com/glue/latest/webapi/API_GetLineageNode.html), [contexte métier](https://docs.aws.amazon.com/glue/latest/dg/catalog-business-context.html).
