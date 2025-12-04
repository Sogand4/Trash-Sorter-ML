import pytest


def test_retry_single_image_one_object():
    """
    Red bar: retrying the same image upload creates multiple S3 objects or DynamoDB rows.

    Harm:
      Inflates storage and metadata, complicates audits, and weakens the idempotency guarantee.

    Enforcement:
      Lambda derives request_id = sha256(image_bytes), uses it as the S3 key suffix and
      as the DynamoDB partition key so that retries overwrite instead of duplicating.
    """
    pytest.fail(
        "Idempotent behaviour for repeated uploads of the same image is not verified. "
        "Retries may create duplicate S3 objects or DynamoDB items."
    )


def test_metadata_stability_on_retry():
    """
    Red bar: metadata for a given request_id becomes inconsistent across retries.

    Harm:
      Makes it unclear which label/confidence pair is authoritative and complicates
      offline analysis or auditing.

    Enforcement:
      All metadata for a prediction (label, confidence, flagged_low_conf, s3_key, no_store)
      is written by the same Lambda handler, and retries overwrite the full item consistently.
    """
    pytest.fail(
        "Stability of prediction metadata on retry is not verified. "
        "A single request_id may end up with conflicting or partial metadata."
    )


def test_dr_degrade_safely_documented():
    """
    Red bar: disaster recovery and operations docs do not describe a safe degradation mode.

    Harm:
      During partial outages, operators may keep serving half-broken behaviour, leading to
      partial writes, corrupted logs, or misleading responses.

    Enforcement:
      DR / operations runbooks explicitly describe how to disable /classify, return stable
      error JSON, and avoid partial writes when core dependencies are unhealthy.
    """
    pytest.fail(
        "Safe degradation behaviour is not documented or tested. "
        "Operators may improvise during outages and violate reliability guarantees."
    )
