'''Contrôle du catalogue Glue en lecture seule. Exécuter depuis la racine.'''
import argparse
import csv
import json
import subprocess
from pathlib import Path

def dictionnaire():
    with Path("catalog/champs.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 13 or len({r["champ"] for r in rows}) != 13 or any(
        not all(r.values()) for r in rows
    ):
        raise ValueError("Dictionnaire incomplet ou champs dupliqués")
    return [(r["champ"], r["type_glue"]) for r in rows]

def verifier(columns):
    actuel = [(c["Name"].lower(), c["Type"].lower()) for c in columns]
    if actuel != dictionnaire():
        raise ValueError(f"Schéma Glue différent (noms, types ou ordre) : {actuel}")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--region", default="us-east-1")
    p.add_argument("--vues", action="store_true")
    args = p.parse_args()
    noms = ["salary_data"]
    if args.vues:
        noms += ["vw_salary_data_quality", "vw_department_performance"]
    for nom in noms:
        cmd = ["aws","glue","get-table","--database-name","human_resources",
               "--name",nom,"--region",args.region,"--output","json","--no-cli-pager"]
        obj = json.loads(subprocess.check_output(cmd))["Table"]
        if nom == "salary_data":
            verifier(obj["StorageDescriptor"]["Columns"])
            print("13 champs validés dans l'ordre du CSV")
        elif obj.get("TableType") != "VIRTUAL_VIEW":
            raise ValueError(f"{nom} devrait être une vue")
        print(nom, obj.get("TableType"))
