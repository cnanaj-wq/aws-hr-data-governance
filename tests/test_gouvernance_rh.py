import os
import unittest
from contextlib import redirect_stdout
from io import StringIO
from tempfile import TemporaryDirectory
from unittest.mock import Mock
from scripts import gouvernance_rh as rh


class TestsRH(unittest.TestCase):
    def setUp(self):
        self.cfg, self.rows = rh.load()
        self.g = Mock()
        self.asset = dict(Name="Paie",Description="Lab RH")
        self.state = dict(asset=self.asset, columns={n:{} for n in self.rows},
                          glossary=None, terms={}, form=None)
        self.g.create_glossary.return_value = {"Id":"g"}
        self.g.put_form_type.return_value = {"Id":"PaieRHV1"}
        self.g.create_glossary_term.side_effect = lambda **k: {"Id":k["Name"]}

    def run_sync(self, apply=False):
        with redirect_stdout(StringIO()):
            return rh.sync(self.g,"arn",self.cfg,self.rows,self.state,self.asset,apply)

    def test_simulation(self):
        self.assertEqual(self.run_sync(),41)
        self.assertFalse(self.g.mock_calls)

    def test_conflit(self):
        self.state["terms"]["Salaire brut"] = dict(Id="x",ShortDescription="Ancienne")
        with self.assertRaises(ValueError):
            self.run_sync(True)
        self.assertFalse(self.g.mock_calls)

    def test_rejeu(self):
        cwd = os.getcwd()
        with TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp)
                self.run_sync(True)
            finally:
                os.chdir(cwd)
        self.assertEqual(self.g.put_attachment.call_count,13)
        self.assertEqual(self.g.associate_glossary_terms.call_count,13)
        self.state.update(glossary={"Id":"g"}, form={"Id":"PaieRHV1"})
        for call in self.g.put_attachment.call_args_list:
            k = call.kwargs
            n = k["ItemIdentifier"]
            row = self.rows[n]
            term = row["terme"]
            self.state["terms"][term] = dict(Id=term,ShortDescription=row["definition"])
            self.state["columns"][n] = dict(GlossaryTerms=[term],Attachments={
                rh.ATT:dict(Content=k["Content"],FormTypeId=k["FormTypeIdentifier"])})
        self.g.reset_mock()
        self.assertEqual(self.run_sync(True),0)
        self.assertFalse(self.g.mock_calls)

    def test_partition(self):
        self.g.get_table.return_value = {"Table":{"TableType":"EXTERNAL_TABLE","PartitionKeys":[{"Name":"annee"}]}}
        with self.assertRaises(ValueError):
            rh.inspect(self.g,"arn",self.cfg,self.rows)

    def test_column_hors_perimetre(self):
        self.g.get_table.return_value = {"Table":{"TableType":"EXTERNAL_TABLE",
            "StorageDescriptor":{"Columns":[{"Name":n,"Type":r["type_glue"]} for n,r in self.rows.items()]}}}
        self.g.get_asset.return_value = dict(self.asset, IterableForms={"columns":{}})
        self.g.batch_get_iterable_forms.side_effect = lambda **kw: {"Items":[{"ItemName":kw["ItemIdentifiers"][0]}]}
        self.g.list_glossaries.return_value = {"Items":[]}
        self.g.list_form_types.side_effect = [
            {"Items":[{"Name":"Column","Id":"aaa"}],"NextToken":"page2"},
            {"Items":[{"Name":"Column","Id":"bbb"}]}]
        self.state = rh.inspect(self.g,"arn",self.cfg,self.rows)
        self.g.reset_mock()
        self.assertEqual(self.run_sync(),41)
        self.assertFalse(self.g.mock_calls)

    def test_conflit_reel(self):
        with self.assertRaisesRegex(ValueError,"ListFormTypes"):
            rh.index([{"Name":"PaieRHV1","Id":"a"},{"Name":"PaieRHV1","Id":"b"}],
                     names={"PaieRHV1"},source="ListFormTypes")

    def test_termes_hors_perimetre(self):
        self.assertEqual(rh.index([{"Name":"Column","Id":"a"},{"Name":"Column","Id":"b"},
                                   {"Name":"Paie","Id":"c"}],names={"Paie"}),
                         {"Paie":{"Name":"Paie","Id":"c"}})
