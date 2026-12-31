import base64
import csv
import json
import re
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / "local" / "vues"
DB = "human_resources"
SOURCE = "salary_data"
VIEWS = ("vw_salary_data_quality", "vw_department_performance")


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


def backup(label, data):
    LOCAL.mkdir(parents=True, exist_ok=True)
    name = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    file = LOCAL / f"{label}-{name}.json"
    with file.open("x", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, default=str, indent=2)
    print("Trace locale", file)


def config():
    cfg = read("catalog/gouvernance_rh.json")
    docs = read("glue_vues/vues.json")
    with (ROOT / "catalog/champs.csv").open(encoding="utf-8-sig", newline="") as f:
        source = [r["champ"].lower() for r in csv.DictReader(f)]
    if len(source) != 13 or set(source) != set(cfg["termes"]):
        raise ValueError("Dictionnaire source incohérent")
    for v, count in zip(VIEWS, (24,28)):
        d = docs[v]
        if len(d["champs"]) != count or not d["nom"].strip() or not d["description"].strip():
            raise ValueError(v)
        for key,(term,desc) in d["champs"].items():
            if term.startswith("@"):
                term = cfg["termes"][term[1:]]
            if not term.strip() or not 1 <= len(desc.strip()) <= 255:
                raise ValueError(key)
            d["champs"][key] = (term,desc)
    return cfg, docs, source


def connect(args):
    import boto3
    from botocore.config import Config
    session = boto3.Session(profile_name=args.profile, region_name=args.region)
    account = session.client("sts").get_caller_identity()["Account"]
    namespace = f"arn:aws:glue:{args.region}:{account}"
    print("Cible", namespace, DB)
    if args.apply and args.account != account:
        raise ValueError("Confirmer le compte AWS avec --account suivi du numéro attendu.")
    return session.client("glue", config=Config(retries={"mode":"standard","max_attempts":5})),namespace


def args_common(p):
    p.add_argument("--region",default="us-east-1")
    p.add_argument("--profile")
    p.add_argument("--apply",action="store_true")
    p.add_argument("--account",help="Numéro de compte attendu en écriture")


def tables(g,docs,source):
    out = {}
    for n in (SOURCE,*VIEWS):
        t = g.get_table(DatabaseName=DB,Name=n)["Table"]
        expected = source if n == SOURCE else list(docs[n]["champs"])
        typ = "EXTERNAL_TABLE" if n == SOURCE else "VIRTUAL_VIEW"
        actual = [c["Name"] for c in t["StorageDescriptor"]["Columns"]]
        if t["TableType"] != typ or t.get("TargetTable") or actual != expected:
            raise ValueError(f"{n} : type ou ordre des colonnes inattendu. Reçu {actual}")
        out[n] = t
    return out


def deployed_sql(t):
    raw = t.get("ViewOriginalText","").strip()
    match = re.fullmatch(r"/\*\s*Presto View:\s*([A-Za-z0-9+/=]+)\s*\*/",raw)
    if not match or t.get("ViewDefinition"):
        raise ValueError("Vue Athena classique attendue. Encodage inconnu, arrêt sans modification.")
    return json.loads(base64.b64decode(match[1]))["originalSql"]
