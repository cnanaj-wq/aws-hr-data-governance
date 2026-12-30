import unittest
from pathlib import Path
import duckdb
from scripts.catalogue import dictionnaire, verifier

class Lab(unittest.TestCase):
    def test_schema(self):
        cols = [dict(Name=n, Type=t) for n,t in dictionnaire()]
        verifier(cols)
        with self.assertRaises(ValueError):
            verifier(cols[::-1])
        with self.assertRaises(ValueError):
            verifier(cols[:-1])

    def test_sql(self):
        db = duckdb.connect()
        self.addCleanup(db.close)
        db.execute("CREATE SCHEMA human_resources")
        fields = ", ".join(n+" "+dict(string="VARCHAR",int="INTEGER",double="DOUBLE")[t]
                           for n,t in dictionnaire())
        db.execute('CREATE TABLE human_resources.salary_data ('+fields+', "$path" VARCHAR)')
        data = [(None,None,None,"DQ01"),(None,None,80,"DQ02"),(100,None,80,"DQ03"),
                (100,20,None,"DQ04"),(100,20,79.98,"DQ05"),(100,20,79.99,"OK"),
                (100,20,80,"OK")]
        for i,(g,d,n,_) in enumerate(data):
            db.execute("INSERT INTO human_resources.salary_data(empid,grosspay,deduction,netpay,department) VALUES (?,?,?,?,?)",
                       [str(i),g,d,n,"A" if i<6 else None])
        for path in sorted(Path("sql").glob("*.sql")):
            result = db.execute(path.read_text(encoding="utf-8"))
        self.assertEqual(result.fetchone(), (7,7,2,5,5,"OK"))
        codes = db.execute("SELECT code_dq FROM human_resources.vw_salary_data_quality ORDER BY empid").fetchall()
        self.assertEqual(codes, [(x[-1],) for x in data])
        rates = db.execute("SELECT department,taux_conformite_pct FROM human_resources.vw_department_performance ORDER BY department").fetchall()
        self.assertEqual(rates,[("A",16.67),("Non renseigné",100.0)])
