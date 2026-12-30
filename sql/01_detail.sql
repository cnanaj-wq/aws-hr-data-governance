CREATE OR REPLACE VIEW human_resources.vw_salary_data_quality AS
WITH preparation AS (
    SELECT empid, name, gender, TRY_CAST(dateofbirth AS DATE) AS date_naissance,
           age, TRY_CAST(joindate AS DATE) AS date_embauche, tenureinorginmonths,
           jobtitle, COALESCE(NULLIF(TRIM(department), ''), 'Non renseigné') AS department,
           CAST(grosspay AS DECIMAL(18,2)) AS grosspay,
           CAST(netpay AS DECIMAL(18,2)) AS netpay,
           CAST(deduction AS DECIMAL(18,2)) AS deduction,
           deductionpercentage, "$path" AS fichier_source
    FROM human_resources.salary_data
), calculs AS (
    SELECT *, grosspay - deduction AS net_attendu,
           grosspay - deduction - netpay AS ecart,
           ABS(grosspay - deduction - netpay) AS ecart_absolu
    FROM preparation
), controles AS (
    SELECT *, CASE
        WHEN COALESCE(grosspay, deduction, netpay) IS NULL THEN 'DQ01'
        WHEN grosspay IS NULL THEN 'DQ02'
        WHEN deduction IS NULL THEN 'DQ03'
        WHEN netpay IS NULL THEN 'DQ04'
        WHEN ecart_absolu > DECIMAL '0.01' THEN 'DQ05'
        ELSE 'OK' END AS code_dq
    FROM calculs
)
SELECT *,
    CASE code_dq
        WHEN 'DQ01' THEN 'Tous les montants manquants'
        WHEN 'DQ02' THEN 'Salaire brut manquant'
        WHEN 'DQ03' THEN 'Déduction manquante'
        WHEN 'DQ04' THEN 'Salaire net manquant'
        WHEN 'DQ05' THEN 'Incohérence salariale'
        ELSE 'Conforme' END AS libelle_dq,
    CASE WHEN code_dq = 'DQ05' THEN 'Cohérence'
         WHEN code_dq = 'OK' THEN 'Conforme'
         ELSE 'Complétude' END AS dimension_dq,
    CASE WHEN code_dq = 'OK' THEN 1 ELSE 0 END AS flag_conforme,
    CASE WHEN code_dq = 'OK' THEN 0 ELSE 1 END AS flag_anomalie,
    CASE WHEN code_dq = 'DQ05' THEN ecart_absolu ELSE DECIMAL '0.00' END AS montant_anomalie,
    CASE WHEN code_dq = 'OK' THEN grosspay ELSE DECIMAL '0.00' END AS salaire_brut_conforme
FROM controles;
