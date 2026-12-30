# Recette avant visualisation

1. Créer un jeu de données Athena sur vw_department_performance pour le pilotage par département. Utiliser sum({nb_lignes_conformes}) / sum({nb_lignes_controlees}) au format pourcentage. Ne pas additionner les taux. Pour le brut moyen, diviser la somme de masse_salariale_brute par celle de nb_salaires_bruts_renseignes si elle est positive.
2. Réserver vw_salary_data_quality à l’équipe habilitée. Pour un effectif global, compter les empid distincts sur le détail. Un salarié peut apparaître dans plusieurs départements.
3. Vérifier les droits effectifs sur S3, Glue, Athena, les résultats et le jeu de données avec un compte lecteur. Une vue standard ne suffit pas à isoler les données. Ne pas donner accès au détail si les droits ne permettent pas cette séparation. Valider les seuils de masquage et tester les exports.
4. Comparer les totaux du rapport à sql/03_validation.sql puis tester deux départements de tailles différentes. Faire approuver la restitution par la paie.
5. Pour LinkedIn, privilégier les données fictives. Écarter les petites populations, les identifiants, les chemins S3 et les montants individuels. Distinguer mesures du lab et résultats de tests.
