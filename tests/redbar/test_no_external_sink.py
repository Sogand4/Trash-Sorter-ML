"""
Red-bar test: image bucket must not be wired to external sinks (e.g., ad systems).

For the capstone, this is a simple static check that:
- There are no bucket notifications configured, OR
- If there are, they are limited to internal services we control.

In a real system, we would parse IaC templates (CloudFormation/Terraform).
Here we keep it small and demonstrative.
"""

import os

import pytest

try:
    import boto3  # type: ignore
except ImportError:  # pragma: no cover
    boto3 = None


@pytest.mark.skipif(boto3 is None, reason="boto3 not installed; skipping AWS red-bar test")
def test_no_external_notifications_on_image_bucket():
    bucket_name = os.getenv("LOW_CONF_BUCKET_NAME")
    if not bucket_name:
        pytest.skip("LOW_CONF_BUCKET_NAME not set; skipping notification check")

    s3 = boto3.client("s3")

    # Note: The exact API for notifications differs slightly by SDK/version.
    # For illustration, we call get_bucket_notification_configuration.
    cfg = s3.get_bucket_notification_configuration(Bucket=bucket_name)

    # If there are any configured notifications, we assert they are empty or internal-only.
    # For this capstone, simplest rule: no notifications at all.
    # (Adjust this if you later add internal-only pipelines.)
    has_notifications = any(
        key in cfg and cfg[key] for key in ["TopicConfigurations", "QueueConfigurations", "LambdaFunctionConfigurations"]
    )

    assert (
        not has_notifications
    ), f"Bucket {bucket_name} has notifications configured; ensure no external sinks are used for images."
