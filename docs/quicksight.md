# Recette avant visualisation

1. Créer un jeu de données Athena sur vw_department_performance pour le pilotage par département. Utiliser sum({nb_lignes_conformes}) / sum({nb_lignes_controlees}) au format pourcentage. Ne pas additionner les taux. Pour le brut moyen, diviser la somme de masse_salariale_brute par celle de nb_salaires_bruts_renseignes si elle est positive.
2. Réserver vw_salary_data_quality à l’équipe habilitée. Pour un effectif global, compter les empid distincts sur le détail. Un salarié peut apparaître dans plusieurs départements.
3. Vérifier les droits effectifs sur S3, Glue, Athena, les résultats et le jeu de données avec un compte lecteur. Une vue standard ne suffit pas à isoler les données. Ne pas donner accès au détail si les droits ne permettent pas cette séparation. Valider les seuils de masquage et tester les exports.
4. Comparer les totaux du rapport à sql/03_validation.sql puis tester deux départements de tailles différentes. Faire approuver la restitution par la paie.
5. Pour LinkedIn, privilégier les données fictives. Écarter les petites populations, les identifiants, les chemins S3 et les montants individuels. Distinguer mesures du lab et résultats de tests.

## Six feuilles du démonstrateur Paie RH

| Feuille | Question métier | Vérification |
|---|---|---|
| Executive Overview | Quel est le niveau de conformité global ? | Recalculer le ratio sur les volumes filtrés. |
| Payroll Analytics | Comment se répartissent brut, net et déductions ? | Rapprocher les trois sommes avec Athena. |
| Workforce Analytics | Comment se distribuent les effectifs par âge et ancienneté ? | Compter les identifiants distincts et contrôler les valeurs manquantes. |
| Data Quality | Quelles règles concentrent les anomalies ? | Comparer DQ01 à DQ05 à la classification SQL exclusive. |
| Investigation | Quels dossiers nécessitent une correction ? | Vérifier le filtre sur les anomalies et le cas sans dossier. |
| Governance | D’où viennent les indicateurs ? | Confronter les définitions et dépendances au catalogue Glue. |

Dans l’analyse privée, rattacher les deux datasets séparément. Tester le filtre département sur les deux sources. Vérifier les droits avec un lecteur habilité et un lecteur sans accès à la paie, y compris les exports et les petits effectifs. Un affichage masqué ne protège pas la source.

Avant diffusion, contrôler la liste des feuilles, les options de partage et les destinataires. Conserver les captures et le PowerPoint en dehors du dépôt public.
