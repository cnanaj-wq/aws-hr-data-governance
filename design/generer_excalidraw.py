"""Génère les schémas Excalidraw du projet (modifiables sur excalidraw.com : Menu > Ouvrir).
python design/generer_excalidraw.py  ->  design/fil-du-projet.excalidraw, design/architecture.excalidraw
"""
import json
import random
from pathlib import Path

ICI = Path(__file__).parent
random.seed(20270101)
COUL = {"jaune": "#fff3bf", "bleu": "#d0ebff", "violet": "#e5dbff", "orange": "#ffe8cc", "vert": "#d3f9d8",
        "gris": "#e9ecef", "sarcelle": "#c3fae8", "rose": "#ffdeeb", "blanc": "#ffffff"}


class Schema:
    def __init__(self):
        self.el = []

    def _base(self, t, x, y, w, h, **k):
        e = {"id": f"{t[:3]}{len(self.el)}", "type": t, "x": x, "y": y, "width": w, "height": h, "angle": 0,
             "strokeColor": k.get("trait", "#1e1e1e"), "backgroundColor": k.get("fond", "transparent"),
             "fillStyle": "solid", "strokeWidth": k.get("epaisseur", 2), "strokeStyle": k.get("style", "solid"),
             "roughness": 1, "opacity": 100, "groupIds": [], "frameId": None, "roundness": k.get("arrondi"),
             "seed": random.randint(1, 2**31), "version": 1, "versionNonce": random.randint(1, 2**31),
             "isDeleted": False, "boundElements": [], "updated": 1, "link": None, "locked": False}
        self.el.append(e)
        return e

    def texte(self, x, y, w, h, txt, taille=20, conteneur=None, align="center", couleur="#1e1e1e"):
        # une ligne = un élément : rendu identique dans toutes les versions d'Excalidraw
        for i, ligne in enumerate(txt.split(chr(10))):
            if not ligne:
                continue
            e = self._base("text", x, y + i * taille * 1.25, w, taille * 1.25, trait=couleur)
            e.update({"text": ligne, "fontSize": taille, "fontFamily": 2, "textAlign": align,
                      "verticalAlign": "top", "containerId": None, "originalText": ligne,
                      "lineHeight": 1.25, "baseline": int(taille * 0.9), "autoResize": True})
        return e

    def boite(self, x, y, w, h, txt, fond="blanc", taille=18, style="solid", trait="#1e1e1e"):
        r = self._base("rectangle", x, y, w, h, fond=COUL.get(fond, fond), style=style, trait=trait, arrondi={"type": 3})
        lignes = txt.count("\n") + 1
        self.texte(x + 10, y + h / 2 - lignes * taille * 0.625, w - 20, lignes * taille * 1.25, txt, taille)
        return r

    def fleche(self, a, b, label=None, style="solid", vertical=False, montant=False):
        if montant:
            x1, y1 = a["x"] + a["width"] / 2, a["y"]
            x2, y2 = b["x"] + b["width"] / 2, b["y"] + b["height"]
        elif vertical:
            x1, y1 = a["x"] + a["width"] / 2, a["y"] + a["height"]
            x2, y2 = b["x"] + b["width"] / 2, b["y"]
        else:
            x1, y1 = a["x"] + a["width"], a["y"] + a["height"] / 2
            x2, y2 = b["x"], b["y"] + b["height"] / 2
        e = self._base("arrow", x1, y1, x2 - x1, y2 - y1, style=style)
        e.update({"points": [[0, 0], [x2 - x1, y2 - y1]], "lastCommittedPoint": None,
                  "startBinding": {"elementId": a["id"], "focus": 0, "gap": 6},
                  "endBinding": {"elementId": b["id"], "focus": 0, "gap": 6},
                  "startArrowhead": None, "endArrowhead": "arrow", "elbowed": False})
        a["boundElements"].append({"type": "arrow", "id": e["id"]})
        b["boundElements"].append({"type": "arrow", "id": e["id"]})
        if label:
            if x1 == x2 or vertical or montant:
                self.texte((x1 + x2) / 2 + 12, (y1 + y2) / 2 - 10, 200, 20, label, 14, align="left", couleur="#495057")
            else:
                self.texte((x1 + x2) / 2 - 110, (y1 + y2) / 2 - 26, 220, 20, label, 14, couleur="#495057")
        return e

    def ecrire(self, nom):
        doc = {"type": "excalidraw", "version": 2, "source": "https://excalidraw.com", "elements": self.el,
               "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None}, "files": {}}
        (ICI / f"{nom}.excalidraw").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------------------------------------------------------------- 1. Fil du projet (vue métier)
s = Schema()
s.texte(40, 20, 1400, 40, "Paie RH : du besoin métier à la correction", 32, align="left")
s.boite(40, 90, 2075, 70, "Question métier : la masse salariale est-elle juste avant le comité de direction, et d'où vient un écart ?", "jaune", 22, trait="#e8590c")
etapes = [
    ("1. LE BESOIN\n\n« Peut-on présenter\nces chiffres ? »\n\nUn écart total de 0\npeut en cacher 40", "jaune", "Acteurs : direction RH,\npaie, référent BI"),
    ("2. DÉCRIRE\n\n« Que signifie\nchaque champ ? »\n\n13 champs définis\n11 Restreint · 2 Interne", "bleu", "Outil : AWS Glue\n· scripts Python"),
    ("3. CONTRÔLER\n\n« Chaque ligne\nest-elle juste ? »\n\n5 règles, DQ01 à DQ05\n1 802 lignes contrôlées", "bleu", "Outil : Amazon Athena\n· vue détaillée"),
    ("4. AGRÉGER\n\n« La synthèse\ngarde-t-elle tout ? »\n\n154 départements\nvolumes rapprochés", "violet", "Outil : Amazon Athena\n· vue départementale"),
    ("5. RESTITUER\n\n« Où regarder\nen premier ? »\n\n6 écrans\n51 départements = 80 %", "orange", "Outil : QuickSight\n· datasets SPICE"),
    ("6. CORRIGER\n\n« Quelle donnée\nreprendre ? »\n\nCode, écart, fichier source\n0 dossier sur ce lot", "vert", "Outil : QuickSight\n· écran Investigation"),
]
prec = None
for i, (txt, fond, outil) in enumerate(etapes):
    x = 40 + i * 355
    b = s.boite(x, 210, 300, 270, txt, fond, 19)
    s.boite(x + 20, 505, 260, 64, outil, "gris", 15, "dashed", "#868e96")
    if prec:
        s.fleche(prec, b)
    prec = b
s.texte(40, 610, 800, 30, "Garanties de confiance", 22, align="left")
for i, g in enumerate(["Traçabilité\nchaque vue reliée à sa source\ndans le catalogue Glue",
                       "Accès\nun seul propriétaire,\nrapport non public",
                       "Rejouable\n35 tests hors ligne,\nsans compte AWS",
                       "Publication contrôlée\naucune donnée individuelle\ndans le dépôt"]):
    s.boite(40 + i * 525, 650, 500, 100, g, "gris", 16, "dashed", "#868e96")
s.ecrire("fil-du-projet")

# ---------------------------------------------------------------- 2. Architecture
a = Schema()
a.texte(40, 20, 1400, 40, "Architecture : Amazon S3 → Athena → SPICE → QuickSight", 32, align="left")
py = a.boite(40, 100, 330, 120, "Scripts Python\ncommentaires, glossaire,\nformulaires, dépendances", "gris", 17)
glue = a.boite(490, 100, 1240, 120, "Catalogue AWS Glue\n13 champs définis et classés · glossaire métier · dépendances déclarées entre la source et les vues", "violet", 18)
s3 = a.boite(40, 340, 330, 130, "Amazon S3\nfichier de paie CSV\n13 colonnes", "jaune", 18)
tab = a.boite(490, 340, 330, 130, "Athena · table externe\nsalary_data\nlecture du CSV", "bleu", 18)
det = a.boite(940, 340, 340, 130, "Athena · contrôles\nvw_salary_data_quality\n24 colonnes · 1 ligne par paie", "bleu", 18)
per = a.boite(1400, 340, 330, 130, "Athena · agrégation\nvw_department_performance\n28 colonnes · 1 ligne par dép.", "bleu", 17)
dsd = a.boite(940, 590, 340, 110, "SPICE · DS_HR_DETAIL\n1 802 lignes", "sarcelle", 18)
dsp = a.boite(1400, 590, 330, 110, "SPICE · DS_HR_PERFORMANCE\n154 lignes", "sarcelle", 18)
qs = a.boite(940, 810, 790, 110, "QuickSight · Paie RH V2\n6 écrans, de la vue d'ensemble à la gouvernance", "orange", 19)
web = a.boite(40, 810, 780, 110, "Site GitHub Pages\nsix captures relues, chiffres recoupés, règles à essayer", "vert", 18)
a.fleche(py, glue)
a.fleche(s3, tab)
a.fleche(tab, det)
a.fleche(det, per)
for b, x in ((tab, 655), (det, 1110), (per, 1565)):
    e = a._base("arrow", x, 220, 0, 120, style="dashed")
    e.update({"points": [[0, 0], [0, 120]], "lastCommittedPoint": None, "startBinding": None, "endBinding": None,
              "startArrowhead": None, "endArrowhead": "arrow", "elbowed": False})
a.texte(667, 265, 200, 20, "décrit", 15, align="left", couleur="#495057")
a.fleche(det, dsd, "import SPICE", vertical=True)
a.fleche(per, dsp, "import SPICE", vertical=True)
for x in (1110, 1565):
    e = a._base("arrow", x, 700, 0, 110)
    e.update({"points": [[0, 0], [0, 110]], "lastCommittedPoint": None, "startBinding": None, "endBinding": None,
              "startArrowhead": None, "endArrowhead": "arrow", "elbowed": False})
e = a._base("arrow", 940, 865, -120, 0, style="dashed")
e.update({"points": [[0, 0], [-120, 0]], "lastCommittedPoint": None, "startBinding": None, "endBinding": None,
          "startArrowhead": None, "endArrowhead": "arrow", "elbowed": False})
a.texte(822, 832, 116, 20, "captures", 15, couleur="#495057")
a.ecrire("architecture")
print("ok")
