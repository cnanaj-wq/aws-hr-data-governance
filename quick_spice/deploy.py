"""Déploiement initial SPICE RH. Par défaut, lecture seule sur AWS."""
import argparse
import json
import re
import sys
import time
import uuid
from pathlib import Path
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

BASE = Path(__file__).resolve().parent
CFG = json.loads((BASE/"datasets.json").read_text(encoding="utf-8-sig"))
SOURCE_ACTIONS = "DescribeDataSource DescribeDataSourcePermissions PassDataSource UpdateDataSource DeleteDataSource UpdateDataSourcePermissions"
DATA_ACTIONS = "DescribeDataSet DescribeDataSetPermissions PassDataSet DescribeIngestion ListIngestions UpdateDataSet DeleteDataSet CreateIngestion CancelIngestion UpdateDataSetPermissions"
DONE = {"COMPLETED","FAILED","CANCELLED"}


def grants(owner, actions):
    return [{"Principal":owner,"Actions":["quicksight:"+a for a in actions.split()]}]


def column(c):
    t = c["Type"].lower().strip()
    types = {"string":"STRING","varchar":"STRING","int":"INTEGER","bigint":"INTEGER",
             "smallint":"INTEGER","tinyint":"INTEGER","date":"DATETIME","timestamp":"DATETIME",
             "boolean":"BOOLEAN"}
    if t in types:
        return dict(Name=c["Name"],Type=types[t])
    if t in ("double","float") or re.fullmatch(r"decimal\(\d+,\s*\d+\)", t):
        return dict(Name=c["Name"],Type="DECIMAL",SubType="FIXED" if t.startswith("decimal") else "FLOAT")
    raise ValueError(f"Type Glue non pris en charge : {t} pour {c['Name']}")


def dataset(account,owner,arn,d,t):
    if t.get("TableType")!="VIRTUAL_VIEW" or t.get("Name")!=d["view"]:
        raise ValueError("Vue attendue : "+d["view"])
    cols=[column(c) for c in t["StorageDescriptor"]["Columns"]]
    names=[c["Name"] for c in cols]
    if len(cols)!=d["columns"] or len(set(names))!=len(names):
        raise ValueError("Nombre ou unicité des colonnes à vérifier : "+d["view"])
    ref=BASE.parent/"glue_vues"/"vues.json"
    if ref.exists() and names!=list(json.loads(ref.read_text(encoding="utf-8-sig"))[d["view"]]["champs"]):
        raise ValueError("Ordre ou noms différents du dictionnaire : "+d["view"])
    rel=dict(DataSourceArn=arn,Catalog="AwsDataCatalog",Schema=CFG["database"],Name=d["view"],InputColumns=cols)
    return dict(AwsAccountId=account,DataSetId=d["id"],Name=d["name"],ImportMode="SPICE",
                PhysicalTableMap={"athena-view":{"RelationalTable":rel}},Permissions=grants(owner,DATA_ACTIONS))


def source(account,owner):
    s=CFG["source"]
    return dict(AwsAccountId=account,DataSourceId=s["id"],Name=s["name"],Type="ATHENA",
                DataSourceParameters={"AthenaParameters":{"WorkGroup":CFG["workgroup"]}},
                Permissions=grants(owner,SOURCE_ACTIONS))


def optional(fn,**kw):
    try:
        return fn(**kw)
    except ClientError as err:
        if err.response["Error"]["Code"]!="ResourceNotFoundException":
            raise
        return {}


def pages(fn,key,**kw):
    while True:
        r=fn(**kw)
        yield from r.get(key,[])
        if not r.get("NextToken"):
            break
        kw["NextToken"]=r["NextToken"]


def by_name(records, name, key):
    ids={r[key] for r in records if r["Name"]==name}
    if len(ids)>1:
        raise ValueError(f"Nom Quick ambigu : {name}")
    return next(iter(ids),None)


def check_dataset(old,target):
    if old.get("ImportMode")!="SPICE" or old.get("Name")!=target["Name"] or len(old.get("PhysicalTableMap",{}))!=1:
        raise ValueError("Dataset existant incompatible : "+target["Name"])
    actual=next(iter(old["PhysicalTableMap"].values())).get("RelationalTable",{})
    desired=target["PhysicalTableMap"]["athena-view"]["RelationalTable"]
    for k in ("Schema","Name","Catalog","DataSourceArn"):
        if actual.get(k)!=desired[k]:
            raise ValueError(f"{target['Name']} : écart sur {k}. Aucune mise à jour automatique.")
    fields=actual.get("InputColumns",[])
    if len(fields)!=len(desired["InputColumns"]) or any(
        any(a.get(k)!=v for k,v in b.items()) for a,b in zip(fields,desired["InputColumns"])):
        raise ValueError("Schéma SPICE différent : "+target["Name"])


def wait_source(q,key,timeout):
    end=time.monotonic()+timeout
    while True:
        s=optional(q.describe_data_source,**key).get("DataSource",{})
        if s.get("Status") in ("CREATION_SUCCESSFUL","UPDATE_SUCCESSFUL"):
            return
        if s.get("Status","").endswith("FAILED") or s.get("Status")=="DELETED":
            raise RuntimeError(f"Source Athena : {s.get('ErrorInfo',s.get('Status'))}")
        if time.monotonic()>=end:
            raise TimeoutError("Source en attente. Relancer le plan.")
        time.sleep(4)


def latest(q,key):
    return max(pages(q.list_ingestions,"Ingestions",**key),key=lambda x:x["CreatedTime"],default=None)


def report(item):
    rows=item.get("RowInfo",{})
    print("SPICE",item["IngestionStatus"],"ID",item["IngestionId"],
          "lignes importées",rows.get("RowsIngested","?"),"rejetées",rows.get("RowsDropped","?"),
          "durée (s)",item.get("IngestionTimeInSeconds","?"))
    if item.get("ErrorInfo"):
        print(item["ErrorInfo"])


def monitor(q,key,ident,timeout):
    end=time.monotonic()+timeout
    while True:
        if not ident:
            ident=(latest(q,key) or {}).get("IngestionId")
        item=optional(q.describe_ingestion,**key,IngestionId=ident).get("Ingestion") if ident else None
        if item and item["IngestionStatus"] in DONE:
            report(item)
            rows=item.get("RowInfo",{})
            if item["IngestionStatus"]!="COMPLETED" or rows.get("RowsDropped")!=0 or not rows.get("RowsIngested"):
                raise RuntimeError("Import à contrôler : "+key["DataSetId"])
            return
        if time.monotonic()>=end:
            raise TimeoutError("Suivi expiré, import non annulé. Relancer sans --refresh.")
        time.sleep(5)


def process(q,payload,exists,refresh,timeout):
    key={k:payload[k] for k in ("AwsAccountId","DataSetId")}
    print(payload["Name"])
    if not exists:
        result=q.create_data_set(**payload)
        monitor(q,key,result.get("IngestionId"),timeout)
        return
    last=latest(q,key)
    if refresh and (not last or last["IngestionStatus"] in DONE):
        ident=str(uuid.uuid4())
        q.create_ingestion(**key,IngestionId=ident,IngestionType="FULL_REFRESH")
    elif last:
        ident=last["IngestionId"]
    else:
        raise RuntimeError("Aucun import connu. Vérifier Quick puis utiliser --refresh si nécessaire.")
    monitor(q,key,ident,timeout)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile")
    p.add_argument("--identity-region",default=CFG["region"])
    p.add_argument("--namespace",default="default")
    p.add_argument("--user",help="UserName Quick exact, y compris le préfixe du rôle")
    p.add_argument("--users",action="store_true")
    p.add_argument("--account",help="Compte AWS attendu pour appliquer")
    p.add_argument("--apply",action="store_true")
    p.add_argument("--refresh",action="store_true",help="Réimport complet explicite")
    p.add_argument("--only",choices=["performance","quality"])
    p.add_argument("--timeout",type=int,default=600)
    a=p.parse_args()
    if a.refresh and not a.apply or a.users and a.apply or a.timeout<=0:
        p.error("Vérifier --apply, --refresh, --users et --timeout")
    region=CFG["region"]
    sess=boto3.Session(profile_name=a.profile,region_name=region)
    retry=Config(retries={"mode":"standard","max_attempts":5})
    account=sess.client("sts").get_caller_identity()["Account"]
    print("Compte",account,"région",region)
    if a.apply and a.account!=account:
        raise ValueError("Vérifier --account avant écriture")
    ath=sess.client("athena",config=retry)
    wg=ath.get_work_group(WorkGroup=CFG["workgroup"])["WorkGroup"]
    output=wg["Configuration"].get("ResultConfiguration",{}).get("OutputLocation","")
    print("Workgroup",wg["Name"],wg["State"],"résultats",output or "Destination S3 absente")
    qi=sess.client("quicksight",region_name=a.identity_region,config=retry)
    identity=dict(AwsAccountId=account,Namespace=a.namespace)
    if a.users:
        for u in pages(qi.list_users,"UserList",**identity):
            print(u["UserName"],u["Role"],"actif" if u.get("Active") else "inactif")
        return
    if not a.user:
        raise ValueError("Utiliser --users puis --user avec le nom exact du propriétaire Quick.")
    user=qi.describe_user(**identity,UserName=a.user)["User"]
    if not user.get("Active") or user["Role"] not in ("AUTHOR","ADMIN","AUTHOR_PRO","ADMIN_PRO"):
        raise ValueError("Propriétaire Quick actif de rôle auteur ou administrateur requis")
    if wg["State"]!="ENABLED" or not output.startswith("s3://"):
        raise ValueError("Choisir un workgroup Athena actif avec sortie S3. Voir README.md.")
    owner=user["Arn"]
    q=sess.client("quicksight",config=retry)
    g=sess.client("glue",config=retry)
    src=source(account,owner)
    manual=by_name(pages(q.list_data_sources,"DataSources",AwsAccountId=account),src["Name"],"DataSourceId")
    if manual:
        src["DataSourceId"]=manual
        print("Connexion existante détectée",src["Name"])
    sk={k:src[k] for k in ("AwsAccountId","DataSourceId")}
    present=optional(q.describe_data_source,**sk).get("DataSource")
    arn=f"arn:aws:quicksight:{region}:{account}:datasource/{src['DataSourceId']}"
    if manual and not present:
        raise ValueError("Source listée mais inaccessible. Aucun doublon ne sera créé.")
    if present:
        if (present.get("Arn")!=arn or present["Type"]!="ATHENA" or present["Name"]!=src["Name"]
            or present.get("DataSourceParameters",{}).get("AthenaParameters",{}).get("WorkGroup")!=CFG["workgroup"]):
            raise ValueError("Source de même ID incompatible. Vérifier datasets.json.")
    print("Source",src["Name"],present["Status"] if present else "à créer")
    jobs=[]
    known=list(pages(q.list_data_sets,"DataSetSummaries",AwsAccountId=account))
    for d in CFG["datasets"]:
        if a.only and d["id"]!={"performance":"hr-performance-dev","quality":"hr-data-quality-dev"}[a.only]:
            continue
        found=by_name(known,d["name"],"DataSetId")
        if found and found!=d["id"]:
            print("Dataset manuel préservé, aucune action :",d["name"])
            continue
        t=g.get_table(DatabaseName=CFG["database"],Name=d["view"])["Table"]
        obj=dataset(account,owner,arn,d,t)
        key=dict(AwsAccountId=account,DataSetId=d["id"])
        old=optional(q.describe_data_set,**key).get("DataSet")
        print(d["name"],d["view"],d["columns"],"champs","existant" if old else "à créer")
        if old:
            if not present:
                raise ValueError("Source du dataset absente.")
            check_dataset(old,obj)
            previous=latest(q,key)
            if previous:
                report(previous)
        jobs.append((obj,bool(old)))
    if not jobs:
        print("Aucun dataset à gérer.")
        return
    if not a.apply:
        print("Simulation terminée. Aucun appel de création.")
        return
    if not present:
        result=q.create_data_source(**src)
        if result.get("Arn")!=arn:
            raise RuntimeError("ARN inattendu. Vérifier la source créée.")
    wait_source(q,sk,a.timeout)
    for payload,exists in jobs:
        process(q,payload,exists,a.refresh,a.timeout)
    print("Contrôle SPICE terminé.")


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"Arrêt : {exc}\nVérifier le plan avant reprise. Aucune suppression automatique.")
