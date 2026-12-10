import json
import logging
import os
from datetime import datetime, timezone

import boto3 
from botocore.exceptions import ClientError

logger = logging.getLogger() 
logger.setLevel(logging.INFO)

ACTIVE_EC2_STATES = ["pending", "running", "stopping", "stopped"]

def get_required_tags() -> list[str]:
    raw = os.environ.get("REQUIRED_TAGS", "Owner, Environment")
    return [tag.strip() for tag in raw.split(",") if tag.strip()]

def tags_to_dict(tag_list: list[dict]) -> dict[str, str]:
    return {tag["Key"]: tag["Value"] for tag in tag_list}

def missing_tags(tags: dict[str, str], required: list[str]) -> list[str]:
    return [key for key in required if not tags.get(key)]

def audit_s3_buckets(s3, required: list[str]) -> list[dict]:
    findings = []
    for bucket in s3.list_buckets()["Buckets"]:
        name = bucket["Name"]
        try:
            tag_list = s3.get_bucket_tagging(Bucket=name)["TagSet"]
        except ClientError as err:
            code = err.response["Error"]["Code"]
            if code == "NoSuchTagSet":
                tag_list = []
            else:
                logger.warning("Skipping bucket %s: %s", name, code)
                continue

        missing = missing_tags(tags_to_dict(tag_list), required)
        if missing:
            findings.append({
                "type": "s3_bucket",
                "id": name,
                "missing": missing
            })
    return findings

def audit_ec2_instances(ec2, required: list[str]) -> list[dict]:
    findings = []
    paginator = ec2.get_paginator("describe_instances")
    pages = paginator.paginate(
        Filters=[{"Name": "instance-state-name", "Values": ACTIVE_EC2_STATES}]
    )
    for page in pages:
        for reservation in page["Reservations"]:
            for instance in reservation["Instances"]:
                tags = tags_to_dict(instance.get("Tags", []))
                missing = missing_tags(tags, required)
                if missing:
                    findings.append({
                        "type": "ec2_instance",
                        "id": instance["InstanceId"],
                        "name": tags.get("Name", ""),
                        "missing": missing
                    })
    return findings

def build_report(findings: list[dict], required: list[str], now: datetime) -> dict:
    return {
        "generated_at": now.isoformat(),
        "required_tags": required,
        "finding_count": len(findings),
        "findings": findings
    }

def write_report(s3, bucket: str, report: dict, now: datetime) -> str:
    key = f"reports/{now:%Y/%m/%d}/tag_audit-{now:%Y%m%dT%H%M%SZ}.json"
    s3.put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps(report, indent=2),
        ContentType="application/json"
    )
    return key

def lambda_handler(event, context):
    required = get_required_tags()
    now = datetime.now(timezone.utc)
    s3 = boto3.client("s3")
    ec2 = boto3.client("ec2")

    findings = audit_s3_buckets(s3, required) + audit_ec2_instances(ec2, required)
    report = build_report(findings, required, now)

    bucket = os.environ.get("REPORT_BUCKET")
    key = write_report(s3, bucket, report, now) if bucket else None

    logger.info("Found %d resources missing tags; report: %s", len(findings), key)
    return {"finding_count": len(findings), "report_key": key}

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    result = lambda_handler({}, None)
    print(json.dumps(result, indent=2))

