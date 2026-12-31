"""Crée uniquement DS_HR_DETAIL. Simulation par défaut, sans écriture AWS."""
import argparse
import re
import sys
import time
import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from botocore.validate import validate_parameters

REGION = "us-east-1"
SOURCE = "DS_ATHENA_HR_DEV"
DATABASE = "human_resources"
VIEW = "vw_salary_data_quality"
NAME = "DS_HR_DETAIL"
DATASET_ID = "hr-detail-dev"
FIELDS = """empid name gender date_naissance age date_embauche tenureinorginmonths
jobtitle department grosspay netpay deduction deductionpercentage fichier_source
net_attendu ecart ecart_absolu code_dq libelle_dq dimension_dq flag_conforme
flag_anomalie montant_anomalie salaire_brut_conforme""".split()
OWNER_ACTIONS = """DescribeDataSet DescribeDataSetPermissions PassDataSet
DescribeIngestion ListIngestions UpdateDataSet DeleteDataSet CreateIngestion
CancelIngestion UpdateDataSetPermissions""".split()


def pages(fn, field, **args):
    while True:
        response = fn(**args)
        yield from response.get(field, [])
        if not response.get("NextToken"):
            return
        args["NextToken"] = response["NextToken"]


def column(c):
    name = c["Name"]
    t = c["Type"].lower().replace(" ", "")
    if t in ("int", "integer", "bigint", "smallint", "tinyint"):
        kind = "INTEGER"
    elif t in ("date", "timestamp"):
        kind = "DATETIME"
    elif re.fullmatch(r"string|varchar(?:\(\d+\))?", t):
        kind = "STRING"
    elif t in ("float", "double", "real") or re.fullmatch(r"decimal\(\d+,\d+\)", t):
        return dict(Name=name, Type="DECIMAL",
                    SubType="FIXED" if t.startswith("decimal") else "FLOAT")
    else:
        raise ValueError(f"Type Glue non prévu pour {name} : {t}")
    return dict(Name=name, Type=kind)


def prepare(q, glue, account, owner):
    base = dict(AwsAccountId=account)
    user = q.describe_user(**base, Namespace="default", UserName=owner)["User"]
    if user.get("Role") not in {"ADMIN", "AUTHOR", "ADMIN_PRO", "AUTHOR_PRO"}:
        raise ValueError("Le propriétaire doit être auteur ou administrateur QuickSight.")
    ids = [s["DataSourceId"] for s in pages(q.list_data_sources, "DataSources", **base)
           if s["Name"] == SOURCE]
    if len(ids) != 1:
        raise ValueError(f"{SOURCE} : {len(ids)} sources visibles. Une seule attendue.")
    src = q.describe_data_source(**base, DataSourceId=ids[0])["DataSource"]
    if (src.get("Type") != "ATHENA" or src.get("Name") != SOURCE
            or src.get("Status") not in {"CREATION_SUCCESSFUL", "UPDATE_SUCCESSFUL"}):
        raise ValueError("Source Athena indisponible ou non conforme.")
    view = glue.get_table(CatalogId=account, DatabaseName=DATABASE, Name=VIEW)["Table"]
    if view.get("TableType") != "VIRTUAL_VIEW" or view.get("Name") != VIEW:
        raise ValueError("Vue Glue inattendue.")
    cols = [column(c) for c in view["StorageDescriptor"]["Columns"]]
    names = [c["Name"] for c in cols]
    if sorted(names) != sorted(FIELDS):
        raise ValueError(f"Schéma inattendu. Différences : {set(names) ^ set(FIELDS)}. "
                         f"Nombre de champs : {len(names)}. Vérifier les doublons.")
    table = dict(DataSourceArn=src["Arn"], Catalog="AwsDataCatalog",
                 Schema=DATABASE, Name=VIEW, InputColumns=cols)
    payload = dict(**base, DataSetId=DATASET_ID, Name=NAME, ImportMode="SPICE",
                   PhysicalTableMap={"detail": {"RelationalTable": table}},
                   Permissions=[dict(Principal=user["Arn"],
                                     Actions=["quicksight:" + a for a in OWNER_ACTIONS])])
    validate_parameters(payload, q.meta.service_model.operation_model("CreateDataSet").input_shape)
    return payload


def existing(q, payload):
    account = payload["AwsAccountId"]
    seen = False
    for ds in pages(q.list_data_sets, "DataSetSummaries", AwsAccountId=account):
        if ds["Name"].casefold() == NAME.casefold():
            if ds["DataSetId"] != DATASET_ID:
                raise ValueError(f"{NAME} existe sous un autre ID. Aucune création.")
            seen = True
        if ds["Name"] == "DS_HR_DATA_QUALITY":
            print("Note : DS_HR_DATA_QUALITY existe déjà. Vérifier la capacité SPICE.")
    try:
        current = q.describe_data_set(AwsAccountId=account, DataSetId=DATASET_ID)["DataSet"]
    except q.exceptions.ResourceNotFoundException:
        if seen:
            raise RuntimeError("Dataset listé mais inaccessible. Réessayer plus tard.")
        return False
    tables = list(current.get("PhysicalTableMap", {}).values())
    actual = tables[0].get("RelationalTable", {}) if len(tables) == 1 else {}
    wanted = payload["PhysicalTableMap"]["detail"]["RelationalTable"]
    if (current.get("Name") != NAME or current.get("ImportMode") != "SPICE"
            or any(actual.get(k) != wanted[k] for k in ("Schema", "Catalog", "Name", "DataSourceArn"))
            or [(c["Name"], c["Type"]) for c in actual.get("InputColumns", [])]
            != [(c["Name"], c["Type"]) for c in wanted["InputColumns"]]):
        raise ValueError("ID déjà utilisé avec une autre définition. Aucune modification.")
    return True


def monitor(q, key, ingestion_id, timeout, expected):
    end = time.monotonic() + timeout
    last = None
    while True:
        try:
            if not ingestion_id:
                runs = q.list_ingestions(**key, MaxResults=10).get("Ingestions", [])
                if runs:
                    ingestion_id = max(runs, key=lambda x: x["CreatedTime"])["IngestionId"]
            if ingestion_id:
                run = q.describe_ingestion(**key, IngestionId=ingestion_id)["Ingestion"]
                status = run["IngestionStatus"]
                if status != last:
                    print("SPICE :", status, flush=True)
                    last = status
                if status in ("FAILED", "CANCELLED"):
                    raise RuntimeError("Ingestion interrompue : " +
                                       run.get("ErrorInfo", {}).get("Type", status) +
                                       ". Consulter l’historique QuickSight.")
                if status == "COMPLETED":
                    info = run.get("RowInfo", {})
                    rows, lost = info.get("RowsIngested"), info.get("RowsDropped")
                    print(f"Lignes importées : {rows} | Rejets : {lost}")
                    if not rows or lost != 0:
                        raise RuntimeError("Import vide, informations absentes ou lignes rejetées.")
                    if expected is not None and rows != expected:
                        raise RuntimeError(f"Volume différent des {expected} lignes attendues.")
                    return
        except q.exceptions.ResourceNotFoundException:
            pass  # Délai de visibilité juste après la création.
        if time.monotonic() >= end:
            raise TimeoutError("Délai dépassé. Relancer avec --status. Aucun chargement annulé.")
        time.sleep(5)


def run(q, glue, account, opts):
    key = dict(AwsAccountId=account, DataSetId=DATASET_ID)
    print(f"Compte ...{account[-4:]} | {REGION} | {NAME} ({DATASET_ID})")
    if opts.account and opts.account != account:
        raise ValueError("Compte AWS différent de celui attendu.")
    if opts.apply and not opts.account:
        raise ValueError("--apply exige --account avec le compte attendu.")
    if opts.status:
        ds = q.describe_data_set(**key)["DataSet"]
        if ds["Name"] != NAME or ds["ImportMode"] != "SPICE":
            raise ValueError("ID occupé par une autre cible.")
        return monitor(q, key, None, opts.timeout, opts.expected_rows)
    payload = prepare(q, glue, account, opts.owner)
    print(f"{SOURCE} → {DATABASE}.{VIEW} → SPICE | 24 champs | propriétaire : {opts.owner}")
    present = existing(q, payload)
    if present:
        print("Dataset déjà présent. Aucune modification, aucun nouveau chargement.")
    if not opts.apply:
        print("Simulation terminée. " + ("Déjà présent." if present else "1 création prévue."))
        return
    ingestion = None
    if not present:
        result = q.create_data_set(**payload)
        print("Création demandée. Contrôle du chargement initial…", flush=True)
        ingestion = result.get("IngestionId")
    monitor(q, key, ingestion, opts.timeout, opts.expected_rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", help="Propriétaire QuickSight (requis hors --status)")
    parser.add_argument("--account")
    parser.add_argument("--profile")
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--expected-rows", type=int)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--status", action="store_true")
    opts = parser.parse_args()
    if not opts.status and not opts.owner:
        parser.error("--owner est requis hors --status")
    session = boto3.Session(profile_name=opts.profile, region_name=REGION)
    config = Config(retries={"mode": "standard", "max_attempts": 5})
    account = session.client("sts", config=config).get_caller_identity()["Account"]
    run(session.client("quicksight", config=config), session.client("glue", config=config),
        account, opts)


if __name__ == "__main__":
    try:
        main()
    except ClientError as exc:
        print(f"Erreur AWS : {exc.operation_name} / {exc.response['Error']['Code']} "
              f"/ requête {exc.response.get('ResponseMetadata', {}).get('RequestId', '-')}",
              file=sys.stderr)
        sys.exit(1)
    except (BotoCoreError, ValueError, RuntimeError, TimeoutError, KeyError) as exc:
        print(f"Échec : {exc}", file=sys.stderr)
        sys.exit(1)
