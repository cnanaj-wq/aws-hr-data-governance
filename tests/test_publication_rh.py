import unittest
from tools.verifier_index_rh import controle


class PublicationRH(unittest.TestCase):
    def test_compte(self):
        for path in ("config.py", "quick_spice/tests.py", "glue_vues/tests_vues.py"):
            with self.subTest(path=path):
                self.assertTrue(controle(path, b"account=" + b"7" * 12))

    def test_bucket(self):
        for prefix in (b"arn:aws:s3:::", b"s3://"):
            with self.subTest(prefix=prefix):
                self.assertTrue(controle("iam.json", prefix + b"exemple-rh/data/"))

    def test_modele(self):
        self.assertIsNone(controle("iam.json", b"arn:aws:s3:::__HR_BUCKET__/data/"))

    def test_csv(self):
        self.assertTrue(controle("salary-data.csv", b"test"))
        self.assertTrue(controle("catalog/champs.csv", b"colonnes,inattendues"))

    def test_captures_fictives(self):
        from pathlib import Path
        from tools.verifier_index_rh import CAPTURES
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(len(CAPTURES), 6)
        for path in CAPTURES:
            data = (root / path).read_bytes()
            self.assertIsNone(controle(path, data))
            self.assertTrue(controle(path, data + b"x"))
            self.assertTrue(controle("capture.webp", data))
            self.assertIn("](" + path + ")", (root / "README.md").read_text("utf-8"))
