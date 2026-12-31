# Contribuer

Les corrections et les idées sont les bienvenues.

## Signaler une anomalie ou proposer une idée

Ouvre une issue avec le modèle proposé. Indique ce que tu as lancé, ce que tu attendais et ce que tu as obtenu.

## Proposer une modification

1. Crée une branche à partir de `main`.
2. Lance les contrôles avant de pousser :

   ```powershell
   .\.venv\Scripts\python.exe tools/tests_rh.py
   .\.venv\Scripts\python.exe tools/verifier_index_rh.py
   ```

3. Ouvre une pull request qui explique le pourquoi du changement.

## Changer une image, une vidéo ou un chiffre du site

Relis l'image en entier : aucun numéro de compte, nom, adresse ni fenêtre de navigateur. Lance ensuite
`python site_web/generer_data.py`, qui met à jour `data.js` et les empreintes des médias.

## Règles

- Aucune donnée individuelle, aucun secret, aucun résultat Athena.
- Tout chiffre ajouté à la documentation doit se retrouver dans le dépôt.
