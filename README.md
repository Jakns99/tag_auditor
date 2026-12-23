# Tag Auditor

A scheduled AWS Lambda function that finds S3 buckets and EC2 instances missing required tags (`Owner`, `Environment`) and writes a JSON compliance report to S3. All infrastructure is managed with Terraform.

## Architecture

```
EventBridge (daily) -> Lambda (Python 3.13, boto3) -> JSON report in S3
                                                   -> CloudWatch Logs
```

## Design Choices
- **Remote state** in S3 with native lockfile locking, bootstrapped by separate config
- **Partial backend config** so the account ID stays out of git (`backend.hcl` is ignored)
- **Reusable secure_bucket module**: versioning, encryption, public access block
- **Least-privilege IAM**: writes limited to one S3 prefix, logs to one log group,
  invocation to one EventBridge rule.
- **Provider default_tags** apply Project and ManagedBy to everything in `infra/`
- **Testable Python**: pure tag logic is separated from AWS calls and unit tested with pytest and fake S3 client.

## Usage

    cd bootstrap
    terraform init && terraform apply
    cd ../infra
    copy backend.hcl.example backend.hcl    # Replace ACCOUNT_ID with yours
    terraform init -backend-config="backend.hcl"
    terraform apply
    aws lambda invoke --function-name tag-auditor-dev response.json

## Tests

    python -m pip install -e ".[dev]"
    pytest -v