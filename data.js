// Généré par site_web/generer_data.py : ne pas modifier à la main.
window.DONNEES_RH = {
 "source": "Valeurs relevées sur les six captures QuickSight de docs/dashboard (données fictives).",
 "chargement_spice": "2026-12-31T15:48Z",
 "totaux": {
  "lignes": 1802,
  "departements": 154,
  "brut": 316839614,
  "deductions": 96177295,
  "net": 220662319,
  "conformes": 1802,
  "anomalies": 0,
  "ecarts_absolus": 0,
  "pareto_80": 51,
  "brut_median": 150330,
  "postes": 390
 },
 "departements": [
  {
   "nom": "Enterprise Applications",
   "effectif": 89,
   "brut": 16804766,
   "net": 11147528,
   "deductions": 5657238
  },
  {
   "nom": "Corporate Systems",
   "effectif": 71,
   "brut": 13995784,
   "net": 9293506,
   "deductions": 4702278
  },
  {
   "nom": "IT DevOps",
   "effectif": 84,
   "brut": 13612011,
   "net": 9633414,
   "deductions": 3978597
  },
  {
   "nom": "Finance - Customer Revenue Operations GA",
   "effectif": 85,
   "brut": 9897660,
   "net": 7823618,
   "deductions": 2074042
  },
  {
   "nom": "Platform Operations",
   "effectif": 74,
   "brut": 9541061,
   "net": 7071589,
   "deductions": 2469472
  },
  {
   "nom": "APJ Security Services - SOCC",
   "effectif": 50,
   "brut": 9337320,
   "net": 6425212,
   "deductions": 2912108
  },
  {
   "nom": "Media Analytics",
   "effectif": 40,
   "brut": 9191581,
   "net": 5436261,
   "deductions": 3755320
  },
  {
   "nom": "Enterprise Access Engineering",
   "effectif": 30,
   "brut": 8967475,
   "net": 5480468,
   "deductions": 3487007
  },
  {
   "nom": "Media Portal",
   "effectif": 41,
   "brut": 8721297,
   "net": 5460754,
   "deductions": 3260543
  }
 ],
 "tranches_brut": [
  [
   "Moins de 100 k",
   391
  ],
  [
   "100 à 150 k",
   504
  ],
  [
   "150 à 200 k",
   358
  ],
  [
   "200 à 300 k",
   380
  ],
  [
   "300 k et plus",
   169
  ]
 ],
 "tranches_age": [
  [
   "Moins de 25 ans",
   112
  ],
  [
   "25 à 34 ans",
   1215
  ],
  [
   "35 à 44 ans",
   448
  ],
  [
   "45 à 54 ans",
   25
  ],
  [
   "55 ans et plus",
   2
  ]
 ],
 "datasets": [
  {
   "vue": "vw_salary_data_quality",
   "dataset": "DS_HR_DETAIL",
   "grain": "Enregistrement de paie",
   "lignes": 1802,
   "usage": "Paie, effectifs, investigation"
  },
  {
   "vue": "vw_department_performance",
   "dataset": "DS_HR_PERFORMANCE",
   "grain": "Département",
   "lignes": 154,
   "usage": "Synthèse et qualité"
  }
 ],
 "habilitations": [
  [
   "Analyse",
   1,
   "Propriétaire",
   "Non"
  ],
  [
   "Dashboard",
   1,
   "Propriétaire",
   "Non"
  ],
  [
   "Datasets",
   1,
   "Propriétaire",
   "Non"
  ]
 ],
 "champs": [
  [
   "empid",
   "string",
   "Restreint",
   "Identifiant salarié conservé en texte"
  ],
  [
   "name",
   "string",
   "Restreint",
   "Nom du salarié"
  ],
  [
   "gender",
   "string",
   "Restreint",
   "Genre déclaré dans la source"
  ],
  [
   "dateofbirth",
   "string",
   "Restreint",
   "Date de naissance au format AAAA-MM-JJ"
  ],
  [
   "age",
   "int",
   "Restreint",
   "Âge fourni à la date de référence à confirmer"
  ],
  [
   "joindate",
   "string",
   "Restreint",
   "Date d’entrée au format AAAA-MM-JJ"
  ],
  [
   "tenureinorginmonths",
   "int",
   "Restreint",
   "Ancienneté en mois"
  ],
  [
   "grosspay",
   "double",
   "Restreint",
   "Montant brut avant déductions"
  ],
  [
   "netpay",
   "double",
   "Restreint",
   "Montant net enregistré"
  ],
  [
   "deduction",
   "double",
   "Restreint",
   "Déductions appliquées au brut"
  ],
  [
   "deductionpercentage",
   "double",
   "Restreint",
   "Pourcentage fourni par la source"
  ],
  [
   "jobtitle",
   "string",
   "Interne",
   "Intitulé du poste"
  ],
  [
   "department",
   "string",
   "Interne",
   "Département de rattachement"
  ]
 ],
 "jeu_test": [
  [
   null,
   null,
   null,
   "DQ01"
  ],
  [
   null,
   null,
   80,
   "DQ02"
  ],
  [
   100,
   null,
   80,
   "DQ03"
  ],
  [
   100,
   20,
   null,
   "DQ04"
  ],
  [
   100,
   20,
   79.98,
   "DQ05"
  ],
  [
   100,
   20,
   79.99,
   "OK"
  ],
  [
   100,
   20,
   80,
   "OK"
  ]
 ],
 "suites": [
  [
   "Catalogue, SQL et gouvernance",
   9
  ],
  [
   "Site et captures",
   4
  ],
  [
   "Glue et dépendances",
   7
  ],
  [
   "QuickSight SPICE",
   10
  ],
  [
   "Sécurité de publication",
   5
  ]
 ]
};
