"""Crée un thème privé versionné sans changer une analyse existante."""
import argparse, hashlib, json, time, sys
from generer import build,OUT

ACTIONS = ("ListThemeVersions UpdateThemeAlias DescribeThemeAlias UpdateThemePermissions "
           "DeleteThemeAlias DeleteTheme ListThemeAliases DescribeTheme CreateThemeAlias "
           "UpdateTheme DescribeThemePermissions").split()


def payload(account,arn,base,config):
    suffix=hashlib.sha256(json.dumps([config,base,arn],sort_keys=True).encode()).hexdigest()[:10]
    return dict(AwsAccountId=account, ThemeId="paie-rh-"+suffix, Name="Paie RH · "+suffix,
                BaseThemeId=base,Configuration=config,
                Permissions=[dict(Principal=arn,Actions=["quicksight:"+s for s in ACTIONS])])


def main():
    import boto3
    from botocore.exceptions import ClientError
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--region",default="us-east-1")
    p.add_argument("--profile")
    p.add_argument("--user")
    p.add_argument("--base",default="CLASSIC")
    p.add_argument("--account")
    p.add_argument("--apply",action="store_true")
    args=p.parse_args()
    build()
    session=boto3.Session(profile_name=args.profile,region_name=args.region)
    acct=session.client("sts").get_caller_identity()["Account"]
    q=session.client("quicksight")
    print("Compte",acct,args.region)
    if args.apply and (args.account!=acct or not args.user):
        raise ValueError("Vérifier --account et --user avant création")
    def pages(call,key,**kwargs):
        while True:
            result=call(AwsAccountId=acct,**kwargs)
            yield from result.get(key,[])
            if not result.get("NextToken"):
                return
            kwargs["NextToken"]=result["NextToken"]
    bases=[r["ThemeId"] for r in pages(q.list_themes,"ThemeSummaryList",Type="QUICKSIGHT")]
    print("Thèmes de base disponibles",bases)
    if not args.user:
        for u in pages(q.list_users,"UserList",Namespace="default"):
            print(u["UserName"],u["Role"])
        return
    if args.base not in bases:
        raise ValueError("Choisir un ID de la liste avec --base")
    u=q.describe_user(AwsAccountId=acct,Namespace="default",UserName=args.user)["User"]
    if not u.get('Active') or u["Role"] not in ('ADMIN','AUTHOR','ADMIN_PRO','AUTHOR_PRO'):
        raise ValueError("Auteur ou administrateur actif requis")
    cfg=json.loads((OUT/"quicksight.json").read_text(encoding="utf-8"))
    data=payload(acct,u["Arn"],args.base,cfg)
    key=dict(AwsAccountId=acct,ThemeId=data["ThemeId"])
    print("Thème",data["Name"])
    try:
        old=q.describe_theme(**key)["Theme"]
    except ClientError as err:
        if err.response["Error"]["Code"]!="ResourceNotFoundException":
            raise
    else:
        print("Déjà présent, aucune modification.",old.get("Version",{}).get("Status"))
        return
    if not args.apply:
        print("Simulation terminée. Aucun thème créé.")
        return
    q.create_theme(**data)
    for _ in range(24):
        time.sleep(3)
        try:
            v=q.describe_theme(**key)["Theme"]["Version"]
        except ClientError as e:
            if e.response["Error"]["Code"]!="ResourceNotFoundException":
                raise
            continue
        if v["Status"].endswith("SUCCESSFUL"):
            print("Créé. Dans l’analyse, ouvrir Edit > Themes et appliquer le thème.")
            return
        if v["Status"].endswith("FAILED"):
            raise RuntimeError(v.get("Errors",v["Status"]))
    raise TimeoutError("Création non confirmée. Vérifier la console avant tout nouvel essai.")


if __name__=="__main__":
    try:
        main()
    except Exception as e:
        sys.exit(str(e))
