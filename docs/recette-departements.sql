-- Athena : afficher uniquement les départements dont la synthèse diverge du détail.
-- Vérifier aussi la non-vacuité de la source avec sql/03_validation.sql.
WITH detail AS (
    SELECT department, COUNT(*) AS volume, COUNT(DISTINCT empid) AS effectif,
           COUNT_IF(code_dq = 'OK') AS conformes,
           COUNT_IF(code_dq = 'DQ01') AS c1, COUNT_IF(code_dq = 'DQ02') AS c2,
           COUNT_IF(code_dq = 'DQ03') AS c3, COUNT_IF(code_dq = 'DQ04') AS c4,
           COUNT_IF(code_dq = 'DQ05') AS c5,
           SUM(grosspay) AS brut, SUM(netpay) AS net, SUM(deduction) AS deductions
    FROM human_resources.vw_salary_data_quality
    GROUP BY department
), synthese AS (
    SELECT *, COUNT(*) OVER (PARTITION BY department) AS occurrences
    FROM human_resources.vw_department_performance
)
SELECT COALESCE(d.department,s.department) AS departement_a_verifier
FROM detail d FULL OUTER JOIN synthese s ON d.department = s.department
WHERE s.occurrences IS DISTINCT FROM 1
   OR d.volume IS DISTINCT FROM s.nb_lignes_controlees
   OR d.effectif IS DISTINCT FROM s.nb_employes
   OR d.conformes IS DISTINCT FROM s.nb_lignes_conformes
   OR d.volume - d.conformes IS DISTINCT FROM s.nb_anomalies
   OR d.c1 IS DISTINCT FROM s.dq01 OR d.c2 IS DISTINCT FROM s.dq02
   OR d.c3 IS DISTINCT FROM s.dq03 OR d.c4 IS DISTINCT FROM s.dq04
   OR d.c5 IS DISTINCT FROM s.dq05
   OR d.brut IS DISTINCT FROM s.masse_salariale_brute
   OR d.net IS DISTINCT FROM s.masse_salariale_nette
   OR d.deductions IS DISTINCT FROM s.total_deductions;
