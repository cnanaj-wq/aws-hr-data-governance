"""Contrôle local de l'index Git. Aucun contenu de fichier dans les messages."""
from pathlib import PurePosixPath
import hashlib
import csv
import io
import json
import re
import subprocess
import sys

# Seules les captures fictives relues sont autorisées : six en français, six en anglais.
CAPTURES = {
    "docs/dashboard/01-executive-overview.png": "b72d405a1f4092881bda8ad2131c345ac151e2a33fd6ac0df50de7a9f67d1796",
    "docs/dashboard/02-payroll-analytics.png": "2304af64f60d9d10a8efee65cbcd630a51c7a6a465885a2e4e9c5538d17c0127",
    "docs/dashboard/03-workforce-analytics.png": "6f916d97b6859bd889025c2fd95f8f7ad938c2aad90e0c243a588cc252193f55",
    "docs/dashboard/04-data-quality.png": "debc40555f370c52fcb4141674c4b7cf145fe743219cd19ae89dbdaa5eaf17ef",
    "docs/dashboard/05-investigation.png": "a1316bbfaa4dcae0784d8e8f185e939084c892570ff04730b91417cb4f810b51",
    "docs/dashboard/06-governance.png": "5ddd7de92430efa13844b70d57c172d19f07ad6eb42aba5ec7b17a613ee93095",
    "docs/dashboard/en/01-executive-overview.png": "5c6ed8672edbe823ac7f8f2644fe27edba4910eeedb2c631c15e65c1266af3f6",
    "docs/dashboard/en/02-payroll-analytics.png": "f3c63b9a0ed0aae0c524971fc78f06a86d7b40c223a28be56407387c00e77271",
    "docs/dashboard/en/03-workforce-analytics.png": "237dced436ba2ec96750c6803a4f890e42c4699e42df9aea3b4ab564f927a49f",
    "docs/dashboard/en/04-data-quality.png": "039989" "922785cf3c7668aa7aca080c4cb1b472332d26df19028d7457f46edbaf",
    "docs/dashboard/en/05-investigation.png": "7cc0d2cff9d564d4ad9c72f2bc244b37bf601629071af6b6c8dafbb03081ce78",
    "docs/dashboard/en/06-governance.png": "fdcd4747a50d3cc16b90d45772d9795dcdf37cde88e005ab63b4865dc147c521",
}

# Pages du site : contenu contrôlé comme du code.
PAGES = {"index.html", "video.html"}
# Médias du site : seuls ceux dont l'empreinte est enregistrée après relecture passent.
REGISTRE = "site_web/medias.json"
MEDIAS = re.compile(r"(?:img/[a-z-]+\.(?:png|jpg)|img/captures/(?:en/)?[a-z0-9-]+\.webp|video/[a-z-]+\.(?:jpg|mp4))")


def git(*args):
    return subprocess.check_output(["git", *args])

def controle(nom, contenu, medias=None):
    if nom in CAPTURES:
        if hashlib.sha256(contenu).hexdigest() != CAPTURES[nom]:
            return "capture modifiée à examiner"
        return None
    if MEDIAS.fullmatch(nom):
        if hashlib.sha256(contenu).hexdigest() != (medias or {}).get(nom):
            return "média non enregistré à relire"
        return None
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
    elif nom not in PAGES and p.suffix in ".csv .tsv .xlsx .xls .xlsm .parquet .zip .gz .pem .key .tfvars .sqlite .log .duckdb .pfx .pdf .pptx .docx .html .png .webp .jpg .jpeg .gif .mp4 .mov .webm .pbix".split():
        return "format à examiner"
    if re.search(rb"(?:AKIA|ASIA)[A-Z0-9]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|(?i:empid,na" rb"me,gender,dateofbirth,age,joindate)",contenu):
        return "signature sensible"
    # Exemptions exactes des seules valeurs fictives des deux suites hors ligne.
    fixtures = {
        "glue_vues/tests_vues.py": b"test-bucket",
        "quick_spice/tests.py": b"example",
    }
    if nom in fixtures:
        contenu = contenu.replace(b"s3://" + fixtures[nom] + b"/", b"__S3_TEST__/")
        contenu = contenu.replace(b"123456" + b"789012", b"__COMPTE_TEST__")
    if re.search(rb"(?<![0-9])[0-9]{12}(?![0-9])", contenu):
        return "identifiant numérique à douze chiffres à examiner"
    if re.search(rb"(?:arn:aws:s3:::|s3://)[a-z0-9][a-z0-9.-]{2,62}(?=[/\"'\s]|$)", contenu):
        return "nom de bucket S3 en clair"
    if re.search(rb"(?i)\b[a-z0-9-]+-athena-[0-9a-f]{12,}\b", contenu):
        return "nom de bucket Athena à examiner"
    if not contenu.strip() and p.name not in ("__init__.py", ".nojekyll"):
        return "vide"

def main():
    tracked = [n.decode() for n in git("ls-files","-z").split(b"\0") if n]
    medias = json.loads(git("show", ":" + REGISTRE)) if REGISTRE in tracked else {}
    erreurs = 0
    for nom in tracked:
        try:
            raison = controle(nom, git("show", ":"+nom), medias)
        except (ValueError, csv.Error, subprocess.CalledProcessError):
            raison = "lecture impossible"
        if raison:
            print("REVOIR", repr(nom), raison)
            erreurs += 1
    print(len(tracked), "fichiers indexés,", erreurs, "alertes")
    return int(bool(erreurs) or not tracked)

if __name__ == "__main__":
    sys.exit(main())
