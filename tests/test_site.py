import json
import re
import unittest
from decimal import Decimal
from pathlib import Path

from site_web.generer_data import RACINE, donnees, empreintes, rendu


class Site(unittest.TestCase):
    def test_donnees_a_jour(self):
        """data.js correspond aux sources et le relevé se recoupe."""
        self.assertEqual((RACINE / "data.js").read_text("utf-8"), rendu())

    def test_medias_relus(self):
        """Une image ou une vidéo modifiée doit être relue puis enregistrée."""
        attendu = json.loads((RACINE / "site_web/medias.json").read_text("utf-8"))
        self.assertEqual(attendu, empreintes())

    def test_liens_internes(self):
        for page in ("index.html", "video.html"):
            html = (RACINE / page).read_text("utf-8")
            for url in re.findall(r'(?:href|src|poster|data-plein)="([^"]+)"', html):
                if not re.match(r"https?:|#|data:|\./$", url):
                    with self.subTest(page=page, url=url):
                        self.assertTrue((RACINE / url).is_file())

    def test_taux_consolide(self):
        """Le jeu de test donne 28,57 %, et non la moyenne simple des taux."""
        codes = [x[-1] for x in donnees()["jeu_test"]]
        taux = Decimal(100 * codes.count("OK")) / len(codes)
        self.assertEqual(taux.quantize(Decimal("0.01")), Decimal("28.57"))
        self.assertEqual(sorted(set(codes)), ["DQ01", "DQ02", "DQ03", "DQ04", "DQ05", "OK"])
