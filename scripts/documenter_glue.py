"""Depuis la racine du lab : python scripts/documenter_glue.py [--apply]."""
import argparse
import csv
import re
import sys
from copy import deepcopy
from pathlib import Path

import boto3
from botocore.exceptions import BotoCoreError, ClientError

DB, TABLE = "human_resources", "salary_data"


def lire_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as src:
        reader = csv.DictReader(src)
        if reader.fieldnames != ["champ", "type_glue", "classification", "definition"]:
            raise ValueError("En-tête attendu : champ,type_glue,classification,definition")
        champs = {}
        for r in reader:
            if None in r or not all(v and v.strip() for v in r.values()):
                raise ValueError(f"Ligne CSV {reader.line_num} incomplète ou mal délimitée.")
            nom = r["champ"].strip().lower()
            texte = r["definition"].strip()
            if nom in champs or not re.fullmatch(r"[ -\ud7ff\ue000-\ufffd\t]{1,255}", texte):
                raise ValueError(f"{nom} : doublon ou définition invalide (1 à 255 caractères).")
            champs[nom] = (r["type_glue"].strip().lower(), texte)
    if len(champs) != 13:
        raise ValueError(f"13 champs attendus, {len(champs)} trouvés.")
    return champs


def synchroniser(client, champs, apply=False, remplacer=False):
    cible = dict(DatabaseName=DB, Name=TABLE)
    table = client.get_table(**cible)["Table"]
    if table.get("TableType") != "EXTERNAL_TABLE" or table.get("TargetTable") or table.get("FederatedTable"):
        raise ValueError("La cible doit être une table externe Glue standard.")
    version = table.get("VersionId")
    sd = table["StorageDescriptor"]
    print(f"{DB}.{TABLE} | version {version} | {sd.get('Location')}")
    schema = [(c["Name"].lower(), c["Type"].lower()) for c in sd["Columns"]]
    if schema != [(nom, val[0]) for nom, val in champs.items()]:
        raise ValueError("Écart de nom, type ou ordre entre Glue et le dictionnaire.")
    # GetTable renvoie aussi des attributs de lecture seule, exclus de TableInput.
    modele = client.meta.service_model.operation_model("UpdateTable")
    admis = modele.input_shape.members["TableInput"].members
    payload = {k: deepcopy(v) for k, v in table.items() if k in admis}
    modifications = 0
    conflits = []
    for c in payload["StorageDescriptor"]["Columns"]:
        nom = c["Name"].lower()
        ancien, nouveau = c.get("Comment", ""), champs[nom][1]
        if ancien == nouveau:
            continue
        if ancien.strip():
            conflits.append(nom)
        print(f"{nom} : {ancien!r} -> {nouveau!r}")
        c["Comment"] = nouveau
        modifications += 1
    if not modifications:
        print("13/13 commentaires conformes. Aucune écriture.")
        return
    print(f"{modifications} commentaire(s) à modifier.")
    if conflits and not remplacer:
        print("Commentaires existants différents : " + ", ".join(conflits))
        if apply:
            raise ValueError("Aucune écriture. Après revue, ajouter --remplacer pour les remplacer.")
    if not apply:
        print("Simulation terminée. Aucune écriture.")
        return
    if not version:
        raise ValueError("Version Glue indisponible. Aucune écriture.")
    client.update_table(DatabaseName=DB, TableInput=payload, VersionId=version, SkipArchive=False)
    print(f"Mise à jour envoyée. Version précédente : {version}. Vérification en cours.")
    apres = client.get_table(**cible)["Table"]
    if apres["StorageDescriptor"]["Columns"] != payload["StorageDescriptor"]["Columns"]:
        raise ValueError("Écriture effectuée mais relecture différente. Vérifier la version dans Glue.")
    print(f"13/13 commentaires vérifiés. Version Glue : {apres.get('VersionId')}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--region", default="us-east-1")
    p.add_argument("--profile", help="Profil AWS local facultatif")
    p.add_argument("--apply", action="store_true", help="Écrire dans Glue")
    p.add_argument("--remplacer", action="store_true", help="Autoriser le remplacement des commentaires non vides")
    args = p.parse_args()
    try:
        dictionnaire = lire_csv(Path("catalog/champs.csv"))
        aws = boto3.Session(profile_name=args.profile, region_name=args.region)
        synchroniser(aws.client("glue"), dictionnaire, args.apply, args.remplacer)
    except (ValueError, KeyError, OSError, csv.Error, BotoCoreError, ClientError) as err:
        sys.exit(f"Erreur : {err}")
