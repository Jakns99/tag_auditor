from botocore.exceptions import ClientError
from tag_auditor.handler import audit_s3_buckets, missing_tags, tags_to_dict

REQUIRED = ["Owner", "Environment"]

def test_tags_to_dict():
    tags = [{"Key": "Owner", "Value": "jake"}]
    assert tags_to_dict(tags) == {"Owner": "jake"}

def test_missing_tags_flags_absent_and_empty_values():
    tags = {"Owner": "jake", "Environment": ""}
    assert missing_tags(tags, REQUIRED) == ["Environment"]

def test_missing_tags_all_present():
    tags = {"Owner": "jake", "Environment": "dev"}
    assert missing_tags(tags, REQUIRED) == []

class FakeS3:
    def list_buckets(self):
        return {"Buckets": [{"Name": "tagged"}, {"Name": "untagged"}]}

    def get_bucket_tagging(self, Bucket):
        if Bucket == "tagged":
            return {
                "TagSet": [
                    {"Key": "Owner", "Value": "jake"},
                    {"Key": "Environment", "Value": "dev"}
                ]
            }
        error = {"Error": {"Code": "NoSuchTagSet", "Message": "no tags"}}
        raise ClientError(error, "GetBucketTagging")

def test_audit_s3_flags_only_untagged_bucket():
    findings = audit_s3_buckets(FakeS3(), REQUIRED)
    assert findings == [
        {
            "type": "s3_bucket",
            "id": "untagged",
            "missing": ["Owner", "Environment"]
        }
    ]