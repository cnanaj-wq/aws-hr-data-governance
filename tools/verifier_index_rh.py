"""Contrôle local de l'index Git. Aucun contenu de fichier dans les messages."""
from pathlib import PurePosixPath
import csv
import io
import re
import subprocess
import sys

def git(*args):
    return subprocess.check_output(["git", *args])

def controle(nom, contenu):
    p = PurePosixPath(nom.lower())
    if p.name == ".env" or p.name.startswith(".env.") and p.name != ".env.example":
        return "configuration privée"
    if set(p.parts) & {"data", "local", ".aws", "exports", "spice", "athena-query-results", ".venv"}:
        return "dossier privé"
    if p.name == "credentials" or ".tfstate" in p.name:
        return "fichier privé"
    if nom == "catalog/champs.csv":
        rows = list(csv.reader(io.StringIO(contenu.decode("utf-8-sig"))))
        if (len(rows) != 14 or rows[0] != ["champ","type_glue","classification","definition"]
                or any(len(row)!=4 for row in rows)):
            return "dictionnaire inattendu"
    elif p.suffix in ".csv .tsv .xlsx .xls .xlsm .parquet .zip .gz .pem .key .tfvars .sqlite .log .duckdb .pfx .pdf .png .webp .jpg .pbix".split():
        return "format à examiner"
    if re.search(rb"(?:AKIA|ASIA)[A-Z0-9]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|(?i:empid,na" rb"me,gender,dateofbirth,age,joindate)",contenu):
        return "signature sensible"
    if not contenu.strip() and p.name != "__init__.py":
        return "vide"

def main():
    tracked = [n.decode() for n in git("ls-files","-z").split(b"\0") if n]
    erreurs = 0
    for nom in tracked:
        try:
            raison = controle(nom, git("show", ":"+nom))
        except (ValueError, csv.Error, subprocess.CalledProcessError):
            raison = "lecture impossible"
        if raison:
            print("REVOIR", repr(nom), raison)
            erreurs += 1
    print(len(tracked), "fichiers indexés,", erreurs, "alertes")
    return int(bool(erreurs) or not tracked)

if __name__ == "__main__":
    sys.exit(main())
