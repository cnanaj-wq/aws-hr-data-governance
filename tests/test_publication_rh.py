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
