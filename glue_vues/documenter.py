"""Contexte métier Glue ou commentaires techniques, en deux passages séparés."""
import argparse
import copy
import json
import sys
import time
from commun import DB, VIEWS, args_common, backup, config, connect, deployed_sql, tables


def find(g, key, method, **kw):
    found = {}
    while True:
        page = method(**kw)
        for r in page["Items"]:
            n = r["Name"]
            if n in key:
                if n in found and found[n]["Id"] != r["Id"]:
                    raise ValueError("Objet ambigu : "+n)
                found[n] = r
        if not page.get("NextToken"):
            return found
        kw["NextToken"] = page["NextToken"]


def business(g, ns, cfg, docs):
    gloss = cfg["glossaire"]
    form = cfg["formulaire"]
    group = find(g,{gloss},g.list_glossaries).get(gloss)
    formtype = find(g,{form},g.list_form_types).get(form)
    if not group or not formtype:
        raise ValueError("Installer le glossaire et le formulaire source avec gouvernance_rh.py.")
    labels = {term for v in VIEWS for term,_ in docs[v]["champs"].values()}
    terms = find(g,labels,g.list_glossary_terms,GlossaryIdentifier=group["Id"])
    existing = {v for v in cfg["termes"].values()}
    if not existing.issubset(terms):
        raise ValueError("Termes source absents. Vérifier la gouvernance de salary_data.")
    plan, state, created = [], {"terms":terms.copy()}, set()
    for v in VIEWS:
        arn = f"{ns}:table/{DB}/{v}"
        a = g.get_asset(Identifier=arn)
        if "columns" not in a.get("IterableForms",{}):
            raise ValueError(f"{v} : colonnes non exposées par GetAsset.")
        state[v] = {"asset":a,"items":[]}
        d = docs[v]
        patch = {k:x for k,x in [("Name",d["nom"]),("Description",d["description"])] if a.get(k)!=x}
        if patch:
            conflict = any(a.get(k) and a[k]!=v for k in patch)
            plan.append(("update_asset",v,dict(Identifier=arn,**patch),conflict))
        names = list(d["champs"])
        base = dict(AssetIdentifier=arn,IterableFormName="columns")
        for i in range(0,len(names),5):
            page = g.batch_get_iterable_forms(**base,ItemIdentifiers=names[i:i+5])
            if page.get("Errors") or sorted(x["ItemName"] for x in page["Items"]) != sorted(names[i:i+5]):
                raise ValueError(f"Lecture incomplète {v} : {page.get('Errors')}")
            for item in page["Items"]:
                state[v]["items"].append(item)
                k = item["ItemName"]
                dest = dict(base,ItemIdentifier=k)
                term,desc = d["champs"][k]
                label = v+"."+k
                if term not in terms and term not in created:
                    plan.append(("create_glossary_term",term,dict(GlossaryIdentifier=group["Id"],
                                 Name=term,ShortDescription=desc),False))
                    created.add(term)
                if term not in terms or terms[term]["Id"] not in item.get("GlossaryTerms",[]):
                    plan.append(("associate_glossary_terms",label,dict(dest,term=term),False))
                content = dict(domaine=cfg["domaine"],classification="Restreint",
                               definition=desc,partitionKey="Non applicable — vue logique Athena")
                old = item.get("Attachments",{}).get("gouvernanceRH")
                if old and old["FormTypeId"] != formtype["Id"]:
                    raise ValueError("Autre formulaire sous gouvernanceRH : "+label)
                if not old or json.loads(old["Content"])!=content:
                    plan.append(("put_attachment",label,dict(dest,AttachmentName="gouvernanceRH",
                        FormTypeIdentifier=formtype["Id"],Content=json.dumps(content,ensure_ascii=False)),bool(old)))
    return plan,state


def comments(g,ts,docs):
    fields = g.meta.service_model.operation_model("UpdateTable").input_shape.members["TableInput"].members
    plan = []
    for v in VIEWS:
        t = ts[v]
        deployed_sql(t)
        if not t.get("VersionId") or t.get("IsMultiDialectView") or t.get("FederatedTable"):
            raise ValueError("Type ou version non pris en charge : "+v)
        inp = copy.deepcopy({k:x for k,x in t.items() if k in fields})
        conflicts, names = [], []
        for c in inp["StorageDescriptor"]["Columns"]:
            n = c["Name"]
            desc = docs[v]["champs"][n][1]
            if c.get("Comment") != desc:
                if c.get("Comment"):
                    conflicts.append(n)
                names.append(n)
                c["Comment"] = desc
        if names:
            plan.append(("update_table",v+" "+str(names)+" conflits="+str(conflicts),
                         dict(DatabaseName=DB,VersionId=t["VersionId"],SkipArchive=False,TableInput=inp),bool(conflicts)))
    return plan,{v:ts[v] for v in VIEWS}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    args_common(p)
    p.add_argument("--commentaires",action="store_true")
    p.add_argument("--remplacer",action="store_true")
    args = p.parse_args()
    cfg,docs,source = config()
    g,ns = connect(args)
    def inspect():
        ts = tables(g,docs,source)
        return comments(g,ts,docs) if args.commentaires else business(g,ns,cfg,docs)
    plan,state = inspect()
    for op,name,_,conflict in plan:
        print("CONFLIT" if conflict else "+",op,name)
    print(len(plan),"opération(s)", "pour les commentaires" if args.commentaires else "pour le contexte métier")
    if not plan:
        print("Deux vues contrôlées, 52 colonnes conformes au périmètre choisi.")
        return
    if not args.apply:
        print("Simulation, aucune écriture AWS.")
        return
    if any(x[3] for x in plan) and not args.remplacer:
        raise ValueError("Conflits protégés. Examiner le plan avant --remplacer.")
    backup("avant-documentation",state)
    terms = state.get("terms",{}).copy()
    for op,name,params,_ in plan:
        kw = params.copy()
        if op == "associate_glossary_terms":
            kw["GlossaryTermIdentifiers"] = [terms[kw.pop("term")]["Id"]]
        if op == "update_table":
            v = kw["TableInput"]["Name"]
            if g.get_table(DatabaseName=DB,Name=v)["Table"]["VersionId"]!=kw["VersionId"]:
                raise ValueError("Version modifiée : "+v)
        res = getattr(g,op)(**kw)
        if op == "create_glossary_term":
            terms[name]=res
        if op == "update_table":
            new = g.get_table(DatabaseName=DB,Name=v)["Table"]
            for key in ("ViewOriginalText","ViewExpandedText","Parameters","TableType"):
                if new.get(key)!=state[v].get(key):
                    raise ValueError("Contrôler la vue après mise à jour : "+v+" "+key)
        print("Effectué",op,name)
    time.sleep(2)
    if inspect()[0]:
        raise ValueError("Relecture non conforme. Attendre la propagation et refaire la simulation.")
    print("Relecture conforme sur 52 colonnes.")


if __name__=="__main__":
    try:
        main()
    except Exception as e:
        sys.exit(f"Arrêt : {e}. Après une écriture, refaire le plan avant toute reprise.")
