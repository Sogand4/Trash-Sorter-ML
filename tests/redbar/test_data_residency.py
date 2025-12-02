"""
Red-bar test: all core resources must live in the same AWS region.

For the capstone, we just check that the configured region matches what AWS
reports for a few key resources.

Environment variables (optional):
  TARGET_REGION = expected region (e.g. ca-central-1)
  LAMBDA_FUNCTION_NAME = name of the inference Lambda
  LOW_CONF_BUCKET_NAME = name of the low-confidence S3 bucket
  DDB_TABLE_NAME = name of the DynamoDB predictions table
"""

import os

import pytest

try:
    import boto3  # type: ignore
except ImportError:  # pragma: no cover
    boto3 = None


@pytest.mark.skipif(boto3 is None, reason="boto3 not installed; skipping AWS red-bar test")
def test_data_residency_regions_match():
    target_region = os.getenv("TARGET_REGION")
    if not target_region:
        pytest.skip("TARGET_REGION not set; skipping region consistency check")

    lambda_name = os.getenv("LAMBDA_FUNCTION_NAME")
    bucket_name = os.getenv("LOW_CONF_BUCKET_NAME")
    table_name = os.getenv("DDB_TABLE_NAME")

    if not (lambda_name and bucket_name and table_name):
        pytest.skip("Core resource names not set; skipping region consistency check")

    session = boto3.session.Session()
    lambda_client = session.client("lambda", region_name=target_region)
    s3_client = session.client("s3")
    ddb_client = session.client("dynamodb", region_name=target_region)

    # Lambda region check (we assume we are talking to the correct region client)
    fn_config = lambda_client.get_function_configuration(FunctionName=lambda_name)
    lambda_region = lambda_client.meta.region_name

    # S3 region check
    bucket_location = s3_client.get_bucket_location(Bucket=bucket_name)
    # For some regions, 'LocationConstraint' can be None meaning us-east-1
    s3_region = bucket_location.get("LocationConstraint") or "us-east-1"

    # DynamoDB region check
    table = ddb_client.describe_table(TableName=table_name)
    ddb_region = ddb_client.meta.region_name

    regions = {lambda_region, s3_region, ddb_region}
    assert (
        len(regions) == 1 and target_region in regions
    ), f"Region mismatch: expected {target_region}, got {regions}"
