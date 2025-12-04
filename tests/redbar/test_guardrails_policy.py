import pytest


def test_s3_deletion_within_30_days():
    """
    Red bar: user images remain in the S3 image bucket longer than 30 days.

    Harm:
      Expands the surveillance surface and contradicts the promised retention policy.

    Enforcement:
      Single S3 image bucket with a lifecycle rule that expires all objects in ≤ 30 days.
    """
    pytest.fail(
        "S3 lifecycle policy for image bucket is not verified. "
        "Images may be retained longer than 30 days."
    )


def test_data_residency_single_region():
    """
    Red bar: images or prediction logs are created in more than one AWS region.

    Harm:
      Data residency promises are broken and regional regulators may be violated.

    Enforcement:
      All of API Gateway / Lambda / S3 / DynamoDB created in the same region
      with no cross-region replication.
    """
    pytest.fail(
        "Deployment region for Lambda, S3, and DynamoDB is not enforced or checked. "
        "Data may leak into multiple regions."
    )


def test_low_confidence_flagging_persisted():
    """
    Red bar: low-confidence predictions are not flagged in storage.

    Harm:
      Harder to review or retrain on uncertain cases; UI and analytics cannot
      reliably detect low-confidence predictions.

    Enforcement:
      Lambda writes a boolean 'flagged_low_conf' field plus 'confidence' into
      every DynamoDB prediction record.
    """
    pytest.fail(
        "Low-confidence predictions may not be persisted with 'flagged_low_conf'. "
        "Review and retraining pipeline is not enforceable."
    )


def test_ui_flagged_behavior_contract():
    """
    Red bar: UI presents a strong bin recommendation even when the backend
    marks 'flagged_low_conf = true'.

    Harm:
      Users are nudged into over-trusting an uncertain model prediction.

    Enforcement:
      Frontend treats 'flagged_low_conf = true' as an 'uncertain' state and
      shows fallback guidance like 'Check local signage' instead of highlighting a bin.
    """
    pytest.fail(
        "Frontend behavior for flagged_low_conf responses is not locked down. "
        "Uncertain predictions may still appear as strong recommendations."
    )


def test_no_external_sinks_for_images():
    """
    Red bar: uploaded images or prediction logs are sent to external ad or
    analytics systems.

    Harm:
      Users' trash photos can be repurposed for advertising or profiling.

    Enforcement:
      No public S3 access, no cross-account replication, and no bucket
      notifications or webhooks to external analytics / ad endpoints.
    """
    pytest.fail(
        "Image bucket and prediction logs may be wired to external sinks. "
        "There is no enforced check that advertising/analytics exports are disabled."
    )
