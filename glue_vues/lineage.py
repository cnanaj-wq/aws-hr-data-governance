"""Lineage déclaré depuis les définitions Athena, sans exécuter de requête de paie."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import sys
import uuid
from urllib.parse import urlparse
import sqlglot
from sqlglot import exp
from sqlglot.lineage import lineage
from commun import (DB, ROOT, SOURCE, VIEWS, LOCAL, args_common, config, connect,
                    deployed_sql, tables, backup)

PRODUCER = "urn:aws-hr-data-governance:glue-vues:1"
FACETS = "https://openlineage.io/spec/facets/"


def local_sql(v):
    path = ROOT / "sql" / dict(zip(VIEWS,("01_detail.sql","02_performance.sql")))[v]
    return path.read_text(encoding="utf-8-sig")


def parse(sql, parent, fields):
    expr = sqlglot.parse_one(sql, dialect="trino")
    query = expr.expression if isinstance(expr,exp.Create) else expr
    if not isinstance(query,exp.Select):
        raise ValueError("SELECT attendu")
    ctes = {c.alias.lower() for c in query.find_all(exp.CTE)}
    inputs = [t for t in query.find_all(exp.Table) if t.db or t.name.lower() not in ctes]
    if len(inputs)!=1 or inputs[0].name.lower()!=parent or inputs[0].db.lower() not in ("",DB) or inputs[0].catalog.lower() not in ("","awsdatacatalog"):
        raise ValueError("Parent SQL inattendu pour "+parent)
    schema = dict.fromkeys(fields,"VARCHAR")
    if parent == SOURCE:
        schema["$path"] = "VARCHAR"
    inputs[0].set("catalog",None)
    inputs[0].set("db",exp.to_identifier(DB))
    nodes = lineage(None,query,schema={DB:{parent:schema}},dialect="trino")
    mapping = {}
    for key,node in nodes.items():
        key = key.strip('"').lower()
        leaves = {n.name.split(".")[-1].strip('"').lower() for n in node.walk()
                  if not n.downstream and isinstance(n.expression,exp.Table)}
        if leaves-set(schema) or (not leaves and key!="nb_lignes_controlees"):
            raise ValueError(f"Dépendance non résolue {key} {leaves}")
        mapping[key] = sorted(leaves)
    return mapping


def mappings(docs,source,ts=None):
    results = {}
    for v,parent,cols in [(VIEWS[0],SOURCE,source),(VIEWS[1],VIEWS[0],list(docs[VIEWS[0]]["champs"]))]:
        mapping = parse(local_sql(v),parent,cols)
        if set(mapping) != set(docs[v]["champs"]):
            raise ValueError("Dictionnaire différent du SQL local : "+v)
        if ts:
            live = parse(deployed_sql(ts[v]),parent,cols)
            if mapping != live:
                raise ValueError("Dépendances SQL locales et déployées différentes : "+v)
        results[v] = mapping
    return results


def dataset(ns,n):
    return dict(namespace=ns,name=f"table/{DB}/{n}")


def facet(version,typ,fields):
    return dict(_producer=PRODUCER,_schemaURL=FACETS+version+"/"+typ+"DatasetFacet.json",fields=fields)


def events(ns,ts,maps):
    loc = urlparse(ts[SOURCE]["StorageDescriptor"]["Location"])
    if loc.scheme!="s3" or not loc.netloc or not loc.path.strip("/"):
        raise ValueError("Préfixe source S3 non reconnu")
    src = dict(namespace="s3://"+loc.netloc,name=loc.path)
    result = []
    for n in (SOURCE,*VIEWS):
        dst = dataset(ns,n)
        columns = ts[n]["StorageDescriptor"]["Columns"]
        facets = {"schema":facet("1-1-1","Schema",[dict(name=c["Name"],type=c["Type"]) for c in columns])}
        if n in maps:
            fields = {}
            for k,parents in maps[n].items():
                links = [dict(src,field=f) for f in parents if f!="$path"]
                if links:
                    fields[k] = dict(inputFields=links)
            facets["columnLineage"] = facet("1-2-0","ColumnLineage",fields)
        result.append(dict(producer=PRODUCER,
            schemaURL="https://openlineage.io/spec/2-0-2/OpenLineage.json#/definitions/RunEvent",
            job=dict(namespace=ns+":rh.documentation",name=DB+".dependances_declarees."+n),
            inputs=[src],outputs=[dict(dst,facets=facets)]))
        src = dst
    return result


def publish(g,items,path,force=False):
    sent = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for item in items:
        key = item["job"]["namespace"]+"/"+item["job"]["name"]
        digest = hashlib.sha256(json.dumps(item,sort_keys=True).encode()).hexdigest()
        previous = sent.get(key,{})
        if not force and previous.get("digest")==digest:
            if previous.get("status")!="accepted":
                raise ValueError("Envoi précédent incertain. Vérifier le graphe avant --renvoyer.")
            print("Déjà accepté selon le journal local",key)
            continue
        ev = dict(item,eventType="COMPLETE",eventTime=datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),
                  run={"runId":str(uuid.uuid4())})
        payload = json.dumps(ev)
        if len(payload.encode())>300000:
            raise ValueError("Événement trop grand")
        def persist(status):
            sent[key] = dict(status=status,digest=digest,event=ev)
            path.parent.mkdir(parents=True,exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(sent,indent=2),encoding="utf-8")
            tmp.replace(path)
        persist("pending")
        g.post_lineage_event(Event=payload)
        persist("accepted")
        print("Accepté",key,ev["run"]["runId"])


def verify(g,items):
    cache = {}
    def get(i):
        if i not in cache:
            cache[i] = g.get_lineage_node(Identifier=i)
        return cache[i]
    def sid(x):
        return x["namespace"]+(":" if x["namespace"].startswith("arn:") else "")+x["name"]
    missing = []
    for ev in items:
        src,dest = sid(ev["inputs"][0]),sid(ev["outputs"][0])
        node = get(dest)
        direct = [get(x["Id"]) for x in node.get("UpstreamNodes",[])]
        parents = direct+[get(x["Id"]) for job in direct for x in job.get("UpstreamNodes",[])]
        found = any(x.get("SourceIdentifier","").rstrip("/")==src.rstrip("/") for x in parents)
        print("OK" if found else "À confirmer",src,"->",dest)
        if not found:
            missing.append(dest)
    if missing:
        raise ValueError("Graphe incomplet ou encore en propagation. Refaire --verifier.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    args_common(p)
    p.add_argument("--local",action="store_true")
    p.add_argument("--verifier",action="store_true")
    p.add_argument("--renvoyer",action="store_true")
    a = p.parse_args()
    if sum((a.verifier,a.local,a.apply))>1 or (a.renvoyer and not a.apply):
        p.error("Choisir un seul mode. --renvoyer nécessite --apply.")
    cfg,docs,source = config()
    if a.local:
        maps = mappings(docs,source)
        for v,m in maps.items():
            print(v,len(m),"colonnes")
            for k,parents in m.items():
                print(k,"<-",", ".join(parents) or "COUNT(*)")
        return
    g,ns = connect(a)
    ts = tables(g,docs,source)
    items = events(ns,ts,mappings(docs,source,ts))
    if a.verifier:
        verify(g,items)
        return
    for item in items:
        print(item["inputs"][0],"->",item["outputs"][0]["name"])
    if a.apply:
        publish(g,items,LOCAL/"journal-lineage.json",a.renvoyer)
    else:
        backup("plan-lineage",items)
        print("Simulation, aucun événement envoyé.")


if __name__=="__main__":
    try:
        main()
    except Exception as e:
        sys.exit(f"Arrêt : {e}")
