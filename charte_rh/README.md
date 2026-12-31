# Charte Paie RH

Depuis la racine du dépôt, après installation des dépendances Python, générer les exports locaux depuis [palette.json](palette.json).

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py .\charte_rh\generer.py
```

Le générateur vérifie les contrastes et écrit les fichiers QuickSight, Qlik, Power BI et CSS dans le dossier local exports. Voir les [mesures](mesures.txt) pour les calculs et les seuils de démonstration.

## Simuler la création du thème privé

```powershell
$owner = Read-Host "Utilisateur QuickSight habilité"
& $py .\charte_rh\theme_aws.py --user $owner --base CLASSIC
```

Pour créer une variante après vérification, ajouter --account avec le numéro de compte attendu et --apply. Dans l’analyse, ouvrir Themes et appliquer le thème Paie RH. La création du thème ne modifie aucune analyse.
