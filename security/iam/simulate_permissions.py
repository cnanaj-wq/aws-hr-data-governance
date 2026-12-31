"""Simulation IAM uniquement. HR_BUCKET et AWS_ACCOUNT_ID sont requis."""
import json
import os
import re
from pathlib import Path

import boto3


def main():
    bucket = os.environ.get("HR_BUCKET", "")
    account = os.environ.get("AWS_ACCOUNT_ID", "")
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", bucket):
        raise SystemExit("Vérifier HR_BUCKET")
    if not re.fullmatch(r"[0-9]{12}", account):
        raise SystemExit("Vérifier AWS_ACCOUNT_ID")
    if boto3.client("sts").get_caller_identity()["Account"] != account:
        raise SystemExit("Compte actif inattendu")
    iam = boto3.client("iam")
    role = os.getenv("HR_ROLE", "aws-quicksight-service-role-v0")
    arn = iam.get_role(RoleName=role)["Role"]["Arn"]
    txt = Path(__file__).with_name("quicksight_hr_s3_readonly.json").read_text("utf-8-sig")
    if "__HR_BUCKET__" not in txt:
        raise SystemExit("Modèle IAM attendu")
    policy = json.loads(txt.replace("__HR_BUCKET__", bucket))
    tests = [
        ("GetBucketLocation", "", None, True),
        ("ListBucket", "", "data/", True),
        ("ListBucket", "", "private/", False),
        ("GetObject", "/data/salary-data.csv", None, True),
        ("PutObject", "/data/salary-data.csv", None, False),
        ("DeleteObject", "/data/salary-data.csv", None, False),
        ("GetObject", "/data/autre.csv", None, False),
    ]
    failed = 0
    for action, path, prefix, expected in tests:
        request = dict(PolicySourceArn=arn, PolicyInputList=[json.dumps(policy)],
                       ActionNames=["s3:" + action], ResourceArns=["arn:aws:s3:::" + bucket + path])
        if prefix:
            request["ContextEntries"] = [dict(ContextKeyName="s3:prefix",
                                               ContextKeyValues=[prefix], ContextKeyType="string")]
        result = iam.simulate_principal_policy(**request)["EvaluationResults"][0]
        decision = result["EvalDecision"]
        passed = decision == "allowed" if expected else decision in ("implicitDeny", "explicitDeny")
        failed += int(not passed)
        print("PASS" if passed else "FAIL", action, path or prefix or "bucket", decision)
    if failed:
        raise SystemExit("Revoir les autorisations du rôle et la politique proposée.")


if __name__ == "__main__":
    main()
