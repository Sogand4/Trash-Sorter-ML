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
