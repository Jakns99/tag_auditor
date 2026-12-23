data "archive_file" "auditor" {
  type        = "zip"
  source_dir  = "${path.module}/../src/tag_auditor"
  output_path = "${path.module}/build/tag_auditor.zip"
  excludes    = ["__pycache__"]
}

resource "aws_cloudwatch_log_group" "auditor" {
  # Logs expire after 14 days
  name              = "/aws/lambda/${local.name_prefix}"
  retention_in_days = 14
  tags              = local.common_tags
}

resource "aws_lambda_function" "auditor" {
  function_name    = local.name_prefix
  role             = aws_iam_role.auditor.arn
  runtime          = "python3.13"
  handler          = "handler.lambda_handler"
  filename         = data.archive_file.auditor.output_path
  source_code_hash = data.archive_file.auditor.output_base64sha256
  timeout          = 60
  memory_size      = 128

  environment {
    variables = {
      REQUIRED_TAGS = join(",", var.required_tags)
      REPORT_BUCKET = module.reports_bucket.id
    }
  }

  tags       = local.common_tags
  depends_on = [aws_iam_role_policy.auditor, aws_cloudwatch_log_group.auditor]
}