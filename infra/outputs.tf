output "lambda_function_name" {
  value = aws_lambda_function.auditor.function_name
}

output "reports_bucket" {
  value = module.reports_bucket.id
}

output "untagged_test_bucket" {
  value = aws_s3_bucket.untagged_test.bucket
}