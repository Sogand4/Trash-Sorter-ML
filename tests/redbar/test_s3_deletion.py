"""
Red-bar test: images must not be retained longer than 24 hours.

This test is written so it can:
- Run against a real test bucket if AWS credentials + BUCKET_NAME are set, OR
- Be used as a logic example for the course (with mocks in the future).

Environment variables (optional):
  LOW_CONF_BUCKET_NAME = name of the low-confidence S3 bucket
"""

import os
from datetime import datetime, timezone, timedelta

import pytest

try:
    import boto3  # type: ignore
except ImportError:  # pragma: no cover
    boto3 = None


@pytest.mark.skipif(boto3 is None, reason="boto3 not installed; skipping AWS red-bar test")
def test_s3_deletion_no_objects_older_than_24h():
    bucket_name = os.getenv("LOW_CONF_BUCKET_NAME")
    if not bucket_name:
        pytest.skip("LOW_CONF_BUCKET_NAME not set; skipping real S3 check")

    s3 = boto3.client("s3")
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=24)

    # List objects in the configured bucket
    resp = s3.list_objects_v2(Bucket=bucket_name)

    # If bucket is empty, this test trivially passes
    contents = resp.get("Contents", [])
    too_old = []

    for obj in contents:
        last_modified = obj["LastModified"]
        if last_modified < cutoff:
            too_old.append(obj["Key"])

    assert (
        len(too_old) == 0
    ), f"Found S3 objects older than 24h in {bucket_name}: {too_old}"
