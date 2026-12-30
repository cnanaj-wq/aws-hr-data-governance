WITH source_rh AS (
    SELECT COUNT(*) AS lignes_csv FROM human_resources.salary_data
), bilan AS (
    SELECT SUM(nb_lignes_controlees) AS lignes,
           SUM(nb_lignes_conformes) AS conformes, SUM(nb_anomalies) AS anomalies,
           SUM(dq01+dq02+dq03+dq04+dq05) AS classes
    FROM human_resources.vw_department_performance
)
SELECT *, CASE WHEN lignes_csv>0 AND lignes_csv=lignes
    AND lignes=conformes+anomalies AND anomalies=classes
    THEN 'OK' ELSE 'A VERIFIER' END AS reconciliation
FROM source_rh CROSS JOIN bilan;
