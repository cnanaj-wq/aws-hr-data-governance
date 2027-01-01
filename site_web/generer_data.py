"""Génère data.js, les vignettes et l'empreinte des médias du site GitHub Pages.

    python site_web/generer_data.py            data.js et site_web/medias.json
    python site_web/generer_data.py --images   refait aussi les vignettes (Pillow requis)

Sources : le relevé des captures, le dictionnaire catalog/champs.csv, le jeu de test
de tests/test_lab.py et les suites de tests du dépôt. Les totaux sont recoupés avant écriture.
"""
import ast
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
SUITES = (
    ("Catalogue, SQL et gouvernance", ("tests/test_lab.py", "tests/test_gouvernance_rh.py")),
    ("Site et captures", ("tests/test_site.py",)),
    ("Glue et dépendances", ("glue_vues/tests_vues.py",)),
    ("QuickSight SPICE", ("quick_spice/tests.py",)),
    ("Sécurité de publication", ("tests/test_publication_rh.py",)),
)
MEDIAS = ("img/*.png", "img/*.jpg", "img/captures/*.webp", "img/captures/en/*.webp", "video/*.jpg", "video/*.mp4")


def verifier(r):
    """Recoupe le relevé : une faute de saisie doit arrêter la génération."""
    t = r["totaux"]
    assert t["brut"] - t["deductions"] == t["net"], "brut - déductions différent du net"
    assert t["conformes"] + t["anomalies"] == t["lignes"], "lignes non classées"
    for d in r["departements"]:
        assert d["brut"] - d["deductions"] == d["net"], d["nom"]
    for cle in ("tranches_brut", "tranches_age"):
        assert sum(n for _, n in r[cle]) == t["lignes"], cle
    assert [d["lignes"] for d in r["datasets"]] == [t["lignes"], t["departements"]]


def jeu_de_test():
    """Lit les sept lignes et leur code attendu dans tests/test_lab.py."""
    arbre = ast.parse((RACINE / "tests/test_lab.py").read_text("utf-8"))
    for n in ast.walk(arbre):
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "data":
            return [list(x) for x in ast.literal_eval(n.value)]
    raise ValueError("jeu de test introuvable")


def donnees():
    r = json.loads((RACINE / "site_web/releve_captures.json").read_text("utf-8"))
    verifier(r)
    with (RACINE / "catalog/champs.csv").open(encoding="utf-8-sig", newline="") as f:
        r["champs"] = [[c["champ"], c["type_glue"], c["classification"], c["definition"]] for c in csv.DictReader(f)]
    r["jeu_test"] = jeu_de_test()
    r["suites"] = [[nom, sum(len(re.findall(r"^\s+def test_", (RACINE / f).read_text("utf-8"), re.M)) for f in fichiers)]
                   for nom, fichiers in SUITES]
    return r


def rendu():
    return "// Généré par site_web/generer_data.py : ne pas modifier à la main.\nwindow.DONNEES_RH = " \
        + json.dumps(donnees(), ensure_ascii=False, indent=1) + ";\n"


def empreintes():
    return {p.relative_to(RACINE).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for motif in MEDIAS for p in sorted(RACINE.glob(motif))}


def vignettes():
    from PIL import Image
    for langue in ("", "en"):
        for p in sorted((RACINE / "docs/dashboard" / langue).glob("*.png")):
            im = Image.open(p).convert("RGB")
            im.resize((1400, round(im.height * 1400 / im.width)), Image.LANCZOS).save(
                RACINE / "img/captures" / langue / (p.stem + ".webp"), quality=90, method=6)


if __name__ == "__main__":
    if "--images" in sys.argv:
        vignettes()
    (RACINE / "data.js").write_text(rendu(), encoding="utf-8", newline="\n")
    (RACINE / "site_web/medias.json").write_text(json.dumps(empreintes(), indent=1) + "\n", encoding="utf-8", newline="\n")
    print("data.js et site_web/medias.json à jour")
