import pytest

import os
from datetime import datetime, timezone, timedelta

import pytest

import boto3
from botocore.exceptions import ClientError

# Replace with your actual bucket name
bucket_name = "trash-sorter-images-1"

def test_s3_deletion_within_30_days():
    s3 = boto3.client("s3")

    try:
        paginator = s3.get_paginator("list_objects_v2")
        page_iterator = paginator.paginate(Bucket=bucket_name)
    except ClientError as e:
        pytest.fail(f"Failed to list objects for bucket {bucket_name}: {e}")

    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=30)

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
    ), f"Found S3 objects older than 30 days in {bucket_name}: {too_old_keys}"


def test_data_residency_single_region():
    """
    Red bar: image data or prediction metadata is processed or stored outside the chosen region.

    Harm:
      Violates data residency expectations and may breach institutional or legal constraints.

    Enforcement:
      API Gateway, Lambda, S3 bucket, and DynamoDB table are all created in one explicit region
      (for example ca-central-1) with no cross-region replication.
    """
    pytest.fail(
        "Deployment regions for API Gateway, Lambda, S3, and DynamoDB are not verified. "
        "Resources may exist outside the intended region."
    )


def test_exif_stripped_on_write():
    """
    Red bar: EXIF or embedded metadata (e.g., GPS, device identifiers) is preserved in stored images.

    Harm:
      Leaks unnecessary personal or device information beyond what is needed for classification.

    Enforcement:
      Lambda decodes the upload and re-encodes a clean RGB JPEG; only the EXIF-stripped bytes
      are written to S3 for requests where no_store = false.
    """
    pytest.fail(
        "Stored S3 images have not been checked for EXIF stripping. "
        "Embedded metadata may still be present."
    )


def test_no_store_skips_s3_write():
    """
    Red bar: requests that opt out of storage (`no_store = true`) still lead to S3 image writes.

    Harm:
      Breaks the per-request privacy promise and undermines user trust in the opt-out control.

    Enforcement:
      Lambda checks `no_store` and skips the S3 put_object when it is true, while still logging
      prediction metadata in DynamoDB.
    """
    pytest.fail(
        "Handler behaviour for `no_store = true` is not verified. "
        "Opt-out requests may still result in stored images."
    )


def test_no_external_sinks_for_images():
    """
    Red bar: image data or prediction logs are wired to external ad/analytics sinks or public access.

    Harm:
      Enables third parties to see user images or metadata, contradicting the no-sharing guarantee.

    Enforcement:
      S3 bucket policies forbid public access and external notifications; there are no event
      notifications or streams sending image data or prediction metadata to third-party endpoints.
    """
    pytest.fail(
        "Infrastructure has not been scanned for external sinks. "
        "Image bucket or prediction logs may be exposed to third parties."
    )
