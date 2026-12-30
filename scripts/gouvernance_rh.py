"""Synchroniser le contexte métier Glue, depuis la racine du dépôt."""
import argparse
import csv
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

DB, TABLE = "human_resources", "salary_data"
ATT = "gouvernanceRH"
NA = "Non applicable — table non partitionnée"
SCHEMA = """structure %s {
    domaine: String
    classification: String
    definition: String
    partitionKey: String
}"""


def read_json(path):
    return Path(path).read_text(encoding="utf-8-sig")


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2, default=str)
        file.write("\n")


def required(value):
    if not isinstance(value, str) or value.strip().casefold() in ("", "null", "none", "n/a"):
        raise ValueError(f"Valeur absente ou invalide : {value!r}")
    return value.strip()


def load():
    cfg = json.loads(read_json("catalog/gouvernance_rh.json"))
    for key in ["glossaire", "formulaire", "domaine"]:
        cfg[key] = required(cfg[key])
    if not re.fullmatch("[A-Z][A-Za-z0-9_]{0,127}", cfg["formulaire"]):
        raise ValueError("Nom de formulaire incorrect")
    rows = {}
    with open("catalog/champs.csv", encoding="utf-8-sig", newline="") as src:
        for row in csv.DictReader(src):
            if None in row:
                raise ValueError("Séparateur CSV incorrect")
            key = required(row["champ"]).lower()
            if key in rows:
                raise ValueError("Champ en double : " + key)
            rows[key] = dict(type_glue=required(row["type_glue"]).lower(),
                             terme=required(cfg["termes"][key]),
                             domaine=cfg["domaine"], classification=required(row["classification"]),
                             definition=required(row["definition"]), partitionKey=NA)
    if len(rows) != 13 or set(rows) != set(cfg["termes"]) or len({r["terme"].casefold() for r in rows.values()}) != 13:
        raise ValueError("13 colonnes et 13 termes distincts attendus")
    return cfg, rows


def pages(method, **params):
    while True:
        response = method(**params)
        yield from response.get("Items", [])
        if not response.get("NextToken"):
            return
        params["NextToken"] = response["NextToken"]


def index(records, key="Name", *, names=None, source="colonnes"):
    """Limiter les contrôles d'unicité aux ressources gérées par le dépôt."""
    result = {}
    for item in records:
        if names is not None and item[key] not in names:
            continue
        if item[key] in result:
            previous = result[item[key]]
            if item.get("Id") and item == previous:
                continue
            raise ValueError(f"{source} : nom ambigu {item[key]!r} "
                             f"({previous.get('Id',previous.get('ItemId'))}, "
                             f"{item.get('Id',item.get('ItemId'))})")
        result[item[key]] = item
    return result


def inspect(glue, arn, cfg, rows):
    table = glue.get_table(DatabaseName=DB, Name=TABLE)["Table"]
    if table.get("TableType") != "EXTERNAL_TABLE" or table.get("PartitionKeys"):
        raise ValueError("Table externe non partitionnée attendue")
    cols = table["StorageDescriptor"]["Columns"]
    if [(c["Name"], c["Type"].lower()) for c in cols] != [(n, r["type_glue"]) for n, r in rows.items()]:
        raise ValueError("Schéma AWS différent du CSV")
    asset = glue.get_asset(Identifier=arn)
    if "columns" not in asset.get("IterableForms", {}):
        raise ValueError("Colonnes indisponibles dans GetAsset. Vérifier la découverte et les droits.")
    items = []
    for name in rows:
        result = glue.batch_get_iterable_forms(AssetIdentifier=arn, IterableFormName="columns",
                                               ItemIdentifiers=[name])
        if result.get("Errors"):
            raise ValueError(str(result["Errors"]))
        items.extend(result["Items"])
    columns = index(items, "ItemName")
    if set(columns) != set(rows):
        raise ValueError("Inventaire métier incomplet")
    glossary = index(pages(glue.list_glossaries), names={cfg["glossaire"]}, source="ListGlossaries").get(cfg["glossaire"])
    terms = index(pages(glue.list_glossary_terms, GlossaryIdentifier=glossary["Id"]),
                  names={r["terme"] for r in rows.values()}, source="ListGlossaryTerms") if glossary else {}
    form = index(pages(glue.list_form_types), names={cfg["formulaire"]}, source="ListFormTypes").get(cfg["formulaire"])
    if form:
        form = glue.get_form_type(Identifier=form["Id"])
        if form["Schema"].split() != (SCHEMA % cfg["formulaire"]).split():
            raise ValueError("Formulaire existant différent. Choisir un nouveau nom versionné.")
    return dict(asset=asset, columns=columns, glossary=glossary, terms=terms, form=form)


def sync(glue, arn, cfg, rows, state, business, apply=False, replace=False):
    changes, conflicts = [], []
    def plan(action, existing=False):
        changes.append(action)
        if existing and not replace:
            conflicts.append(action)

    asset = state["asset"]
    patch = {k: required(business[k]) for k in ("Name", "Description") if business[k] != asset.get(k)}
    if patch:
        plan("Table : " + ", ".join(patch), any(asset.get(k) for k in patch))
    glossary = state["glossary"]
    form = state["form"]
    if not glossary:
        plan("Créer le glossaire " + cfg["glossaire"])
    if not form:
        plan("Créer le formulaire " + cfg["formulaire"])
    jobs = []
    for name, row in rows.items():
        term = state["terms"].get(row["terme"])
        item = state["columns"][name]
        old = item.get("Attachments", {}).get(ATT)
        content = {k: row[k] for k in ("domaine", "classification", "definition", "partitionKey")}
        if old and (not form or old["FormTypeId"] != form["Id"]):
            raise ValueError("Autre formulaire déjà lié sous ce nom : " + name)
        update = not term or term.get("ShortDescription") != row["definition"]
        link = not term or term["Id"] not in item.get("GlossaryTerms", [])
        attach = not old or json.loads(old["Content"]) != content
        if update:
            plan(f"{name} : définition de {row['terme']} -> {row['definition']}", bool(term))
        if link:
            plan(f"{name} : associer {row['terme']}")
        if attach:
            plan(f"{name} : formulaire -> {content}", bool(old))
        jobs.append((name, row, term, content, update, link, attach))
    for action in changes:
        print(action)
    print(f"{len(changes)} opération(s) prévue(s)")
    if conflicts:
        print("Conflits protégés :", *conflicts, sep="\n")
    if not apply or not changes:
        return len(changes)
    if conflicts:
        raise ValueError("Aucune écriture. Examiner les différences avant --remplacer.")
    backup = Path("local") / datetime.now(timezone.utc).strftime("glue-rh-%Y%m%dT%H%M%S%fZ.json")
    save(backup, state)
    print("État avant écriture :", backup)
    if not glossary:
        glossary = glue.create_glossary(Name=cfg["glossaire"])
    if not form:
        form = glue.put_form_type(Name=cfg["formulaire"], Schema=SCHEMA % cfg["formulaire"])
    if patch:
        glue.update_asset(Identifier=arn, **patch)
    for name, row, term, content, update, link, attach in jobs:
        target = dict(AssetIdentifier=arn, IterableFormName="columns", ItemIdentifier=name)
        if not term:
            term = glue.create_glossary_term(GlossaryIdentifier=glossary["Id"], Name=row["terme"],
                                            ShortDescription=row["definition"])
        elif update:
            glue.update_glossary_term(Identifier=term["Id"], ShortDescription=row["definition"])
        if link:
            glue.associate_glossary_terms(**target, GlossaryTermIdentifiers=[term["Id"]])
        if attach:
            glue.put_attachment(**target, AttachmentName=ATT, FormTypeIdentifier=form["Id"],
                                Content=json.dumps(content, ensure_ascii=False))
        if link or attach or update:
            print("Traité :", name)
    return len(changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument("--profile")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--export", action="store_true")
    modes.add_argument("--apply", action="store_true")
    modes.add_argument("--local", action="store_true")
    parser.add_argument("--remplacer", action="store_true")
    args = parser.parse_args()
    cfg, rows = load()
    if args.local:
        for n, r in rows.items():
            print(n, r["classification"], r["terme"], cfg["formulaire"], r["partitionKey"], sep=" | ")
        return
    import boto3
    from botocore.config import Config
    session = boto3.Session(profile_name=args.profile, region_name=args.region)
    glue = session.client("glue", config=Config(retries={"mode":"standard","max_attempts":5}))
    if not hasattr(glue, "batch_get_iterable_forms"):
        raise ValueError("Mettre boto3 à jour")
    account = session.client("sts").get_caller_identity()["Account"]
    arn = f"arn:aws:glue:{args.region}:{account}:table/{DB}/{TABLE}"
    print("Cible :", arn)
    path = Path("catalog/table_rh.json")
    if args.export:
        current = glue.get_asset(Identifier=arn)
        save(path, {k: required(current[k]) for k in ("Name","Description")})
        print("Créé sans modification AWS :", path)
        return
    business = json.loads(read_json(path))
    for key in ("Name", "Description"):
        required(business[key])
    state = inspect(glue, arn, cfg, rows)
    count = sync(glue, arn, cfg, rows, state, business, args.apply, args.remplacer)
    if args.apply and count:
        after = inspect(glue, arn, cfg, rows)
        if sync(glue, arn, cfg, rows, after, business):
            raise ValueError("État non confirmé. Attendre la propagation puis relancer en simulation.")
    if not args.apply:
        print("Simulation sans écriture AWS")
    if args.apply or not count:
        print("13/13 associations et formulaires vérifiés")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        info = ("Relancer en simulation pour vérifier l’état AWS." if "--apply" in sys.argv
                else "Aucune écriture AWS.")
        sys.exit(f"Échec : {exc}. {info}")
