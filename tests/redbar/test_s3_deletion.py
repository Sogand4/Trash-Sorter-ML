"""
Red-bar test: images must not be retained longer than 24 hours.

This is an integration-style red-bar test that talks to a *real* S3 bucket.

Requirements to run:

- boto3 installed
- aws cli installed and setup with credentials that have access to the S3 bucket

If there are any objects older than 24 hours, this test FAILS.
"""

import os
from datetime import datetime, timezone, timedelta

import pytest

import boto3
from botocore.exceptions import ClientError

# Replace with your actual bucket name
bucket_name = "trash-sorter-images-1"

def test_s3_deletion_no_objects_older_than_24h():
    s3 = boto3.client("s3")

    try:
        paginator = s3.get_paginator("list_objects_v2")
        page_iterator = paginator.paginate(Bucket=bucket_name)
    except ClientError as e:
        pytest.fail(f"Failed to list objects for bucket {bucket_name}: {e}")

    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=24)

    too_old_keys: list[str] = []

    for page in page_iterator:
        contents = page.get("Contents", [])
        for obj in contents:
            last_modified = obj["LastModified"]
            key = obj["Key"]
            if last_modified < cutoff:
                too_old_keys.append(key)

    assert (
        len(too_old_keys) == 0
    ), f"Found S3 objects older than 24h in {bucket_name}: {too_old_keys}"