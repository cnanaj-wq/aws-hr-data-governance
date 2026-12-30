# Catalogue RH · proposition à valider

Le responsable paie valide les règles et la devise. Le référent BI maintient le dictionnaire, analyse les rejets et organise la recette. Les titulaires de ces rôles restent à désigner.

| Objet dans human_resources | Grain et provenance | Usage proposé |
|---|---|---|
| salary_data | Ligne CSV du préfixe data/ dans S3 | Source restreinte à la paie |
| vw_salary_data_quality | Ligne de salary_data avec chemin S3 et code DQ | Investigation par les personnes habilitées |
| vw_department_performance | Département calculé depuis la vue détaillée | Reporting interne après validation des accès et petits effectifs |

## Définitions et arbitrages

Le [dictionnaire](champs.csv) respecte l’ordre du CSV. Devise, période, fréquence et unicité employé/période restent à confirmer. Les montants sont arrondis au centime avant contrôle. La première règle satisfaite gagne.

| Priorité | Condition | Action proposée |
|---|---|---|
| DQ01 | Les trois montants sont absents | Contrôler l’extraction |
| DQ02 | Brut absent | Vérifier le brut source |
| DQ03 | Déduction absente | Distinguer zéro et absence |
| DQ04 | Net absent | Vérifier le net source |
| DQ05 | Valeur absolue de brut moins déduction moins net supérieure à 0,01 | Rapprocher avec la paie |
| OK | Aucun de ces cas | Conforme aux cinq règles seulement |

Taux de conformité = lignes OK divisées par lignes contrôlées. La somme des écarts absolus DQ05 mesure les incohérences calculables, sans présumer une perte financière. Une date illisible devient NULL sans déclencher ces règles.

Avant diffusion, faire approuver la définition, les droits et le seuil de masquage des petits groupes. Ne pas exposer les salaires extrêmes des petits groupes. Conserver la décision dans une revue Git privée sans données individuelles. Les classifications documentées ici ne créent aucun droit AWS.
