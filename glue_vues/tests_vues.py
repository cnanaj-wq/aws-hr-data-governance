"""Tests hors ligne, aucune identité AWS requise."""
import base64
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import Mock

import boto3
from botocore.validate import validate_parameters
from commun import config, SOURCE, VIEWS, DB
import lineage as lin
import documenter as doc

NS = "arn:aws:glue:us-east-1:123456789012"


def view(sql):
    data = base64.b64encode(json.dumps(dict(originalSql=sql)).encode()).decode()
    return "/* Presto View: "+data+" */"


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg,cls.docs,cls.source = config()
        cls.client=boto3.client("glue",region_name="us-east-1",aws_access_key_id="offline",
                                aws_secret_access_key="offline")
        cls.ts = {}
        for v in (SOURCE,*VIEWS):
            fields = cls.source if v==SOURCE else cls.docs[v]["champs"]
            sd = dict(Columns=[dict(Name=n,Type="string") for n in fields])
            t = dict(Name=v,DatabaseName=DB,TableType="VIRTUAL_VIEW",VersionId="0",StorageDescriptor=sd)
            if v==SOURCE:
                sd["Location"]="s3://test-bucket/data/"
                t["TableType"]="EXTERNAL_TABLE"
            else:
                t["ViewOriginalText"]=view(lin.local_sql(v))
            cls.ts[v]=t
        cls.maps=lin.mappings(cls.docs,cls.source,cls.ts)
        cls.events=lin.events(NS,cls.ts,cls.maps)

    def test_colonnes(self):
        self.assertEqual(list(map(len,self.maps.values())),[24,28])
        self.assertEqual(self.maps[VIEWS[0]]["code_dq"],["deduction","grosspay","netpay"])
        self.assertEqual(self.maps[VIEWS[1]]["taux_conformite_pct"],["flag_conforme"])
        self.assertEqual(sum(len(x["outputs"][0]["facets"]["columnLineage"]["fields"]) for x in self.events[1:]),50)

    def test_parent(self):
        with self.assertRaises(ValueError):
            lin.parse("select * from autre.table","salary_data",self.source)

    def test_native(self):
        plan,_=doc.comments(self.client,self.ts,self.docs)
        self.assertEqual(len(plan),2)
        for _,v,params,_ in plan:
            validate_parameters(params,self.client.meta.service_model.operation_model("UpdateTable").input_shape)
            t=params["TableInput"]
            self.assertEqual(t["ViewOriginalText"],self.ts[t["Name"]]["ViewOriginalText"])
            self.assertTrue(all(c["Comment"] for c in t["StorageDescriptor"]["Columns"]))

    def test_metier(self):
        g=Mock()
        g.list_form_types.return_value=dict(Items=[dict(Name=self.cfg["formulaire"],Id="form")])
        g.list_glossaries.return_value=dict(Items=[dict(Name=self.cfg["glossaire"],Id="gloss")])
        g.list_glossary_terms.return_value=dict(Items=[dict(Name=x,Id="id"+str(i)) for i,x in enumerate(self.cfg["termes"].values())])
        g.get_asset.return_value=dict(IterableForms={"columns":{}})
        g.batch_get_iterable_forms.side_effect=lambda **kw:dict(Items=[dict(ItemName=x) for x in kw["ItemIdentifiers"]])
        plan,_=doc.business(g,NS,self.cfg,self.docs)
        self.assertEqual(len(plan),144)
        for op,name,params,_ in plan:
            if "term" in params:
                params.pop("term")
                params["GlossaryTermIdentifiers"]=["identifier"]
            model=self.client.meta.service_model.operation_model(self.client.meta.method_to_api_mapping[op])
            validate_parameters(params,model.input_shape)
        self.assertFalse(g.update_asset.called)

    def test_rejeu(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            g=Mock()
            journal=Path(tmp)/"test.json"
            lin.publish(g,self.events,journal)
            lin.publish(g,self.events,journal)
            self.assertEqual(g.post_lineage_event.call_count,3)
            for call in g.post_lineage_event.call_args_list:
                validate_parameters(call.kwargs,self.client.meta.service_model.operation_model("PostLineageEvent").input_shape)
                self.assertEqual(json.loads(call.kwargs["Event"])["eventType"],"COMPLETE")

    def test_incertain(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            g=Mock()
            journal=Path(tmp)/"test.json"
            g.post_lineage_event.side_effect=TimeoutError()
            with self.assertRaises(TimeoutError):
                lin.publish(g,self.events,journal)
            with self.assertRaises(ValueError):
                lin.publish(g,self.events,journal)
            self.assertEqual(g.post_lineage_event.call_count,1)

    def test_graphe(self):
        nodes={}
        prev="s3://test-bucket/data/"
        nodes[prev]={"SourceIdentifier":prev}
        for v in (SOURCE,*VIEWS):
            key=NS+":table/"+DB+"/"+v
            nodes[key]={"SourceIdentifier":key,"UpstreamNodes":[{"Id":v}]}
            nodes[v]={"UpstreamNodes":[{"Id":prev}]}
            prev=key
        g=Mock()
        g.get_lineage_node.side_effect=lambda Identifier:nodes[Identifier]
        with redirect_stdout(StringIO()):
            lin.verify(g,self.events)
            nodes[prev]["UpstreamNodes"]=[]
            with self.assertRaises(ValueError):
                lin.verify(g,self.events)


if __name__=="__main__":
    unittest.main(verbosity=2)
