import copy
import unittest
from unittest.mock import Mock,patch
from contextlib import redirect_stdout
from io import StringIO
import deploy as d
from botocore.validate import validate_parameters
from botocore.exceptions import ClientError

ACC="123456789012"
PREFIX=f"arn:aws:quicksight:us-east-1:{ACC}"
OWNER=PREFIX+":user/default/lab"
ARN=PREFIX+":datasource/athena-hr-dev"


def payload(n=0):
    cfg=d.CFG["datasets"][n]
    names=d.json.loads((d.BASE.parent/"glue_vues/vues.json").read_text(encoding="utf-8"))[cfg["view"]]["champs"]
    fields=[dict(Name=k,Type=["string","bigint","double","date","decimal(38,2)"][i%5]) for i,k in enumerate(names)]
    return d.dataset(ACC,OWNER,ARN,cfg,dict(Name=cfg["view"],TableType="VIRTUAL_VIEW",StorageDescriptor=dict(Columns=fields)))


class TestSpice(unittest.TestCase):
    def setUp(self):
        self.q=Mock()
        self.item=dict(IngestionId="initial",CreatedTime=1,IngestionStatus="COMPLETED",RowInfo=dict(RowsIngested=8,RowsDropped=0))
        self.q.describe_ingestion.return_value=dict(Ingestion=self.item)
        self.q.list_ingestions.return_value=dict(Ingestions=[self.item])
        self.obj=payload()

    def test_api(self):
        model=d.boto3.Session()._session.get_service_model("quicksight")
        for op,params in [("CreateDataSource",d.source(ACC,OWNER)),("CreateDataSet",self.obj),("CreateDataSet",payload(1))]:
            validate_parameters(params,model.operation_model(op).input_shape)
        self.assertEqual(self.obj["ImportMode"],"SPICE")
        self.assertEqual(len(payload(1)["PhysicalTableMap"]["athena-view"]["RelationalTable"]["InputColumns"]),24)

    def test_initial(self):
        self.q.create_data_set.return_value={"IngestionId":"initial"}
        d.process(self.q,self.obj,False,False,10)
        self.q.create_data_set.assert_called_once()
        self.q.create_ingestion.assert_not_called()

    def test_rejeu(self):
        d.process(self.q,self.obj,True,False,10)
        self.q.create_data_set.assert_not_called()
        self.q.create_ingestion.assert_not_called()

    def test_refresh(self):
        d.process(self.q,self.obj,True,True,10)
        self.q.create_ingestion.assert_called_once()

    def test_import_actif(self):
        self.q.list_ingestions.return_value=dict(Ingestions=[dict(self.item,IngestionStatus="RUNNING")])
        d.process(self.q,self.obj,True,True,10)
        self.q.create_ingestion.assert_not_called()

    def test_lignes_rejetees(self):
        self.item["RowInfo"]["RowsDropped"]=1
        with self.assertRaises(RuntimeError):
            d.process(self.q,self.obj,True,False,10)

    def test_derive(self):
        old=copy.deepcopy(self.obj)
        d.check_dataset(old,self.obj)
        old["PhysicalTableMap"]["athena-view"]["RelationalTable"]["InputColumns"].pop()
        with self.assertRaises(ValueError):
            d.check_dataset(old,self.obj)

    def test_access_denied(self):
        self.q.describe_data_set.side_effect=ClientError({"Error":{"Code":"AccessDeniedException"}},"DescribeDataSet")
        with self.assertRaises(ClientError):
            d.optional(self.q.describe_data_set)

    def test_source_manuelle(self):
        val=dict(Name="DS_ATHENA_HR_DEV",DataSourceId="id-console")
        self.assertEqual(d.by_name([val],val["Name"],"DataSourceId"),"id-console")
        with self.assertRaises(ValueError):
            d.by_name([val,dict(val,DataSourceId="autre")],val["Name"],"DataSourceId")

    def test_simulation(self):
        s=Mock()
        s.get_caller_identity.return_value=dict(Account=ACC)
        s.get_work_group.return_value=dict(WorkGroup=dict(Name="primary",State="ENABLED",Configuration=dict(ResultConfiguration=dict(OutputLocation="s3://example/results/"))))
        s.describe_user.return_value=dict(User=dict(Arn=OWNER,Active=True,Role="AUTHOR"))
        s.list_data_sources.return_value={"DataSources":[]}
        s.list_data_sets.return_value={"DataSetSummaries":[]}
        s.describe_data_source.return_value={}
        s.describe_data_set.return_value={}
        def get_table(Name,**kw):
            names=d.json.loads((d.BASE.parent/"glue_vues/vues.json").read_text(encoding="utf-8"))[Name]["champs"]
            return dict(Table=dict(TableType="VIRTUAL_VIEW",Name=Name,StorageDescriptor=dict(Columns=[dict(Name=k,Type="string") for k in names])))
        s.get_table.side_effect=get_table
        with patch.object(d.boto3,"Session") as session,patch.object(d.sys,"argv",["deploy.py","--user","lab"]):
            session.return_value.client.return_value=s
            d.main()
        s.create_data_source.assert_not_called()
        s.create_data_set.assert_not_called()
        self.assertEqual(s.get_table.call_count,2)


if __name__=="__main__":
    with redirect_stdout(StringIO()):
        unittest.main(verbosity=2)
