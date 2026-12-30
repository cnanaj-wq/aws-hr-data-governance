# Gouvernance de la table salary_data

Extension du dépôt aws-hr-data-governance. Extraire les fichiers à la racine du dépôt. Le dictionnaire catalog/champs.csv existant reste la source de référence. Aucun CSV salarial n’est nécessaire.

## Exécution sous PowerShell

Utiliser le même profil AWS que pour le lab. Pour un profil nommé ajouter --profile NOM à chaque commande AWS du script. La région par défaut est us-east-1.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install --upgrade "boto3>=1.45.11"
& $py scripts/gouvernance_rh.py --local
& $py -m unittest discover -s tests -p test_gouvernance_rh.py -v
aws sts get-caller-identity
& $py scripts/gouvernance_rh.py --export
& $py scripts/gouvernance_rh.py
```

L’export crée catalog/table_rh.json avec le nom et la description métier déjà saisis. Il refuse d’écraser un fichier existant. Vérifier la cible, la description et les classifications avant application. Le fichier catalog/gouvernance_rh.json propose 13 termes et un formulaire. Le CSV fournit les définitions et classifications. Les clés de partition restent intactes.

```powershell
& $py scripts/gouvernance_rh.py --apply
& $py scripts/gouvernance_rh.py
```

La dernière simulation doit annoncer zéro opération. Après propagation, actualiser la page Schema. Les commentaires natifs relèvent toujours du script documenter_glue.py. Une modification de définition dans le CSV peut nécessiter les deux scripts. Le script ne modifie ni les droits, ni les LF-Tags, ni les données. Le formulaire renseigne la classification métier et la définition, sans modifier la classification technique de la table.

## Gestion des évolutions

Réviser le projet en branche privée. En cas de conflit, vérifier les valeurs source et AWS avant toute utilisation de --apply --remplacer. Cette option autorise le remplacement des champs métier de table, des définitions de termes et des contenus du formulaire géré. Les termes sont partagés dans le glossaire. Garder les noms stables car un changement de nom crée une nouvelle association sans supprimer l’ancienne. Pour changer le modèle du formulaire, prévoir une migration explicite. Aucun nettoyage automatique des anciennes associations.

La sauvegarde local/glue-rh-*.json contient des métadonnées privées. Ne pas la committer. Les écritures sont successives. En cas d’échec, examiner les journaux, corriger la cause et relancer sans --apply. Pour revenir en arrière, restaurer les valeurs depuis Git ou la sauvegarde, puis simuler. Retirer manuellement les nouveaux liens éventuels après revue. Aucun rollback transactionnel.

## Autorisations à vérifier

Lecture Glue : GetTable, GetAsset, BatchGetIterableForms, ListGlossaries, ListGlossaryTerms, ListFormTypes, GetFormType. Écriture selon les écarts : CreateGlossary, CreateGlossaryTerm, PutFormType, PutAttachment, AssociateGlossaryTerms, UpdateGlossaryTerm, UpdateAsset. Les actions Update ne sont nécessaires que pour des modifications. Utiliser un profil de lab restreint. Le script lit aussi l’identité STS.

## Versionnement

```powershell
git add catalog/champs.csv catalog/gouvernance_rh.json catalog/table_rh.json scripts/gouvernance_rh.py tests/test_gouvernance_rh.py docs/gouvernance_rh.md
git diff --cached
git commit -m "Documenter le glossaire et les formulaires Glue de la paie"
```
