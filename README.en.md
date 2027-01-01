<p align="center"><a href="https://cnanaj-wq.github.io/aws-hr-data-governance/"><img src="img/entete.png" alt="AWS HR Data Governance: 1,802 rows checked, 5 rules, 6 screens, fictional data" width="100%"></a></p>

<h1 align="center">AWS HR: check payroll before presenting the total</h1>

<p align="center">A demonstrator for HR and payroll teams: five rules check every row in Amazon Athena,<br>AWS Glue documents the fields and QuickSight displays six screens. Fictional data.</p>

<p align="center"><a href="README.md"><img src="img/langue-fr.svg" alt="FR · Français" height="36"></a>&nbsp;<a href="README.en.md"><img src="img/langue-us-actif.svg" alt="US · English (current language)" height="36"></a></p>

<p align="center">
<a href="https://github.com/cnanaj-wq/aws-hr-data-governance/actions/workflows/ci.yml"><img src="https://github.com/cnanaj-wq/aws-hr-data-governance/actions/workflows/ci.yml/badge.svg?branch=main" alt="HR tests"></a>
<img src="https://img.shields.io/badge/license-MIT-235A92" alt="MIT license">
<img src="https://img.shields.io/badge/Python-3.12-235A92" alt="Python 3.12">
<img src="https://img.shields.io/badge/data-fictional-006E66" alt="Fictional data">
</p>

<p align="center"><a href="https://cnanaj-wq.github.io/aws-hr-data-governance/?lang=en">Demo</a> · <a href="#the-six-quicksight-screens">Six screens</a> · <a href="#quick-start">Quick start</a> · <a href="#architecture">Architecture</a> · <a href="docs/execution.md">Running it (French)</a> · <a href="CHANGELOG.md">Changelog (French)</a></p>

## The project on video

<table>
  <tr>
    <td width="420" valign="top">
      <a href="https://cnanaj-wq.github.io/aws-hr-data-governance/video.html"><img src="img/video-en.jpg" alt="Play the project video (45 seconds): 1,802 rows checked, 154 departments, 5 control rules" width="420"></a>
    </td>
    <td valign="top">
      <a href="https://cnanaj-wq.github.io/aws-hr-data-governance/video.html"><b>Payroll total: can we present these figures?</b></a><br><br>
      Cédric NANA · Data Analytics Consultant<br>
      ▷ 0:45 · video in French, no voice or music<br><br>
      Amazon S3 stores, Athena checks, AWS Glue documents and QuickSight displays: the project in under a minute.
    </td>
  </tr>
</table>

**Open the interactive dashboard (French and English): https://cnanaj-wq.github.io/aws-hr-data-governance/?lang=en**

![HR payroll: from the business need to the correction](img/fil-du-projet.png)

Diagram in French, editable on excalidraw.com: [fil-du-projet.excalidraw](design/fil-du-projet.excalidraw).

## Quick start

With Python 3.12 and Git, in PowerShell. No AWS account is needed.

```powershell
git clone https://github.com/cnanaj-wq/aws-hr-data-governance.git
cd aws-hr-data-governance
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe tools/tests_rh.py
```

The report shows five suites and 37 tests, all "OK". DuckDB runs the Athena views on a small test set.

## Choose your next step

| You want to | Go to |
|---|---|
| See the result | [Interactive dashboard](https://cnanaj-wq.github.io/aws-hr-data-governance/?lang=en) or [45-second video](https://cnanaj-wq.github.io/aws-hr-data-governance/video.html) |
| Try the rules | [DQ01 to DQ05 simulator](https://cnanaj-wq.github.io/aws-hr-data-governance/?lang=en#controles) |
| Read the SQL | [Detail view](sql/01_detail.sql), [department view](sql/02_performance.sql), [reconciliation](sql/03_validation.sql) |
| Understand the catalog | [Data dictionary](catalog/champs.csv) and [Glue governance](docs/gouvernance_rh.md) |
| Run it on AWS | [Detailed steps](docs/execution.md) and [QuickSight checks](docs/quicksight.md) |

## The project

The lab's payroll file holds individual information, a department and amounts. The project checks each record in
Amazon Athena before computing department indicators. AWS Glue documents the fields and their dependencies.
QuickSight reads two SPICE datasets: one for department monitoring, one for payroll detail.

This repository holds the lab code and its web version: the figures read from the QuickSight screens and the same
rules as the Athena view, available online without an AWS account.

## The business need

A correct total can hide two errors. Net pay that is 20 too high in one department and 20 too low in another gives
an overall gap of 0. There is still 40 to look into.

The project answers three questions:

1. HR management: which departments should we review first?
2. Payroll manager: which record needs correcting?
3. BI lead: can we release the figures?

The starting point: 1,802 fictional payroll rows, 154 departments and 316.84 M monetary units of gross pay.

## The solution

| Step | What was done | Tool |
|---|---|---|
| Describe | 13 fields defined, 11 classified "Restreint" (restricted) and 2 "Interne" (internal) | AWS Glue, Python |
| Check | A 24-column view gives each row a single code, from DQ01 to DQ05 | Amazon Athena |
| Aggregate | A 28-column view summarises each department, then a reconciliation checks that no row is missing | Amazon Athena |
| Display | Two separate SPICE datasets feed six screens | QuickSight |
| Correct | The Investigation screen lists the cases, the gap and the payroll record | QuickSight |

### What's inside

| Content | Count |
|---|---:|
| QuickSight screens captured | 6 |
| Athena views | 2 |
| SPICE datasets | 2 |
| Control rules | 5 |
| Documented fields | 13 |
| Offline tests | 37 |

Safeguards around the pipeline:

- **Traceability:** dependencies declared in Glue link each view to its source.
- **Access:** the analysis, dashboard and datasets have a single owner and are not public.
- **Publication:** a check rejects individual data, keys, account numbers and any image that has not been reviewed.

## The six QuickSight screens

Screenshots of the HR payroll dashboard V2, in English, with fictional data. Click an image to open it at full resolution.

### 1. Executive Overview

Gross pay by department, exposure to anomalies and the Pareto curve: 51 of 154 departments hold 80% of the total.

[![Department ranking, exposure to anomalies and Pareto curve of gross pay](docs/dashboard/en/01-executive-overview.png)](docs/dashboard/en/01-executive-overview.png)

### 2. Payroll Analytics

From gross to net: 316.84 M gross, 96.18 M deductions and 220.66 M net, with the salary distribution and the spread by job title.

[![Gross to net, salary distribution and spread by job title](docs/dashboard/en/02-payroll-analytics.png)](docs/dashboard/en/02-payroll-analytics.png)

### 3. Workforce Analytics

Age, tenure and hiring cohorts: 1,215 of the 1,802 employees are aged 25 to 34.

[![Age bands, tenure, age pyramid and hiring cohorts](docs/dashboard/en/03-workforce-analytics.png)](docs/dashboard/en/03-workforce-analytics.png)

### 4. Data Quality

The five rules and their result by department. In this fictional batch, all 1,802 rows are compliant.

[![DQ01 to DQ05 checks and compliance matrix by department](docs/dashboard/en/04-data-quality.png)](docs/dashboard/en/04-data-quality.png)

### 5. Investigation

The list of cases to correct and the matching payroll record. It is empty here because no row is in anomaly.

[![Empty anomaly list and payroll record with no case selected](docs/dashboard/en/05-investigation.png)](docs/dashboard/en/05-investigation.png)

### 6. Governance

The data path, the rules, the catalog of 13 fields and the access granted.

[![Athena views, SPICE datasets, control rules, HR catalog and access rights](docs/dashboard/en/06-governance.png)](docs/dashboard/en/06-governance.png)

## Architecture

![Architecture: Amazon S3, Athena, SPICE and QuickSight, with the AWS Glue catalog](img/architecture.png)

```mermaid
flowchart TD
  s3["Amazon S3<br/>payroll CSV file<br/>13 columns"] --> tab

  subgraph ATH["Amazon Athena"]
    tab["External table<br/>salary_data"] --> det["vw_salary_data_quality<br/>one row per payroll record<br/>codes DQ01 to DQ05"]
    det --> per["vw_department_performance<br/>one row per department"]
    det --> rap{"Reconciliation<br/>volumes and codes"}
    per --> rap
  end

  subgraph SPICE["QuickSight SPICE"]
    dd["DS_HR_DETAIL<br/>1,802 rows"]
    dp["DS_HR_PERFORMANCE<br/>154 rows"]
  end

  det --> dd
  per --> dp
  dd --> qs["Paie RH V2<br/>6 screens"]
  dp --> qs
  glue["AWS Glue<br/>definitions, glossary, dependencies"] -. describes .-> ATH
  qs -. "reviewed screenshots" .-> web["Web version<br/>GitHub Pages"]
```

- **Check before computing:** the status is set on the row, then the summary adds up rows that are already classified.
- **Two separate datasets:** joining on department would repeat aggregated amounts on every payroll row.
- **A repeatable catalog:** the Python sync plans no operation when Glue is already up to date.

### How it behaves

| Situation | What happens | What the user sees |
|---|---|---|
| Compliant batch | Every row gets "OK" | 100% compliance, empty Investigation screen |
| Missing amount | The row gets DQ01, DQ02, DQ03 or DQ04 | The completeness counter goes up |
| Gross minus deduction differs from net | Above 0.01, the row gets DQ05 | The absolute gap is added to the amount to review |
| Volumes differ between the two views | The [reconciliation](sql/03_validation.sql) does not return "OK" | Release is put on hold, per the [procedure](docs/execution.md) |

## Control flowchart

The first rule that is true sets the row's code, so each row counts only once.

```mermaid
flowchart TD
  A["One payroll row"] --> B{"Gross, deduction and net<br/>all missing?"}
  B -- Yes --> D1["DQ01<br/>all amounts missing"]
  B -- No --> C{"Gross missing?"}
  C -- Yes --> D2["DQ02<br/>gross missing"]
  C -- No --> D{"Deduction missing?"}
  D -- Yes --> D3["DQ03<br/>deduction missing"]
  D -- No --> E{"Net missing?"}
  E -- Yes --> D4["DQ04<br/>net missing"]
  E -- No --> F{"Absolute gap<br/>above 0.01?"}
  F -- Yes --> D5["DQ05<br/>inconsistent pay"]
  F -- No --> OK["OK<br/>compliant row"]
```

The [test set](tests/test_lab.py) has 7 rows: 2 compliant and 5 in anomaly, one per code. The consolidated rate is
28.57%. Averaging the two displayed rates (16.67% and 100%) would give 58.33%, so the report recomputes ratios from
volumes.

## Business impact

- **A review order:** 51 of 154 departments hold 80% of gross pay.
- **Amounts that add up:** 316,839,614 gross minus 96,177,295 deductions equals 220,662,319 net.
- **Errors no longer cancel out:** gaps are added up as absolute values.
- **A shared vocabulary:** all 13 fields have a definition and a classification.

These results come from fictional data: this is a demonstrator, not a client case. The 100% compliance applies to the
five rules on this batch. It does not prove that a real payroll would be correct.

## Limitations

- V2 has only been seen on a batch without anomalies: an open case is proven by the test set only.
- Amounts are in monetary units because the source currency is not confirmed.
- Separate access for managers, the acceptance environment and production are not built. They appear in the [target architecture](docs/architecture/architecture-cible.svg).
- The site uses values read from the screenshots. It is not connected to AWS.

## The online dashboard

- Four pages: summary, the 6 screens, controls, governance.
- An FR | EN button switches the text, the figures and the six screenshots, without moving the page.
- Clicking a department recomputes the summary indicators.
- The six screenshots enlarge on click and can be browsed with the keyboard.
- A simulator applies rules DQ01 to DQ05 to the amounts you enter.

The site is plain HTML, CSS and JavaScript, with no external library. To try it on your computer, run
`python -m http.server` in the folder and open http://localhost:8000.

## Repository map

```text
index.html, video.html   GitHub Pages site (style.css, app.js, data.js)
catalog/                 dictionary of the 13 fields, glossary and business sheet
charte_rh/               dashboard colours and theme
design/                  editable Excalidraw diagrams and their scripts
docs/                    screenshots, run guide, governance and QuickSight checks
glue_vues/               view documentation and dependencies in Glue
img/, video/             project visuals and video
quick_spice/             SPICE datasets
scripts/                 Glue catalog check and sync
security/iam/            read policy and permission simulator
site_web/                data.js generation and media fingerprints
sql/                     two Athena views and their reconciliation
tests/, tools/           offline tests and publication check
```

## Data source

The six screenshots and the site's figures come from a fictional payroll batch. No individual data is published in
this repository.

## Contributing, security, license and author

[Contributing](CONTRIBUTING.md) · [Reporting a security issue](SECURITY.md) · [Changelog](CHANGELOG.md) · Code under the [MIT license](LICENSE)

Cédric NANA, Data Analytics Consultant. [All my projects](https://cnanaj-wq.github.io/en/)
