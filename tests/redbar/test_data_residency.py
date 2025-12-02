"""
Red-bar test: all core resources must live in the same AWS region.
"""

import os
import pytest
from botocore.exceptions import ClientError
import boto3

# Replace with your actual names
bucket_name = "trash-sorter-images-1"
lambda_name = "trash-sorter-classify"
table_name = "TrashSorterPredictions"

def test_data_residency_regions_match():
    session = boto3.session.Session()

    target_region = session.region_name
    lambda_client = session.client("lambda", region_name=target_region)
    s3_client = session.client("s3")
    ddb_client = session.client("dynamodb", region_name=target_region)
    
    # --- Lambda Region Check ---
    try:
        fn_config = lambda_client.get_function_configuration(FunctionName=lambda_name)
        lambda_region = lambda_client.meta.region_name
    except ClientError as e:
        pytest.fail(f"Could not retrieve Lambda '{lambda_name}': {e}")
        
    # --- S3 Region Check ---
    try:
        bucket_location = s3_client.get_bucket_location(Bucket=bucket_name)
        s3_region = bucket_location.get("LocationConstraint") 
        if s3_region is None and target_region == "us-east-1":
            s3_region = "us-east-1"
        elif s3_region is None:
             pytest.fail("S3 bucket location is None, but target is not us-east-1. Check configuration.")
    except ClientError as e:
        pytest.fail(f"Could not retrieve S3 bucket location for '{bucket_name}': {e}")
        
    # --- DynamoDB Region Check ---
    try:
        table_desc = ddb_client.describe_table(TableName=table_name)
        ddb_region = ddb_client.meta.region_name
    except ClientError as e:
        pytest.fail(f"Could not retrieve DynamoDB table '{table_name}': {e}")

    # 4. Final Assertion
    regions = {lambda_region, s3_region, ddb_region}

    assert (
        len(regions) == 1 and target_region in regions
    ), f"Region mismatch: expected {target_region}, got {regions}"