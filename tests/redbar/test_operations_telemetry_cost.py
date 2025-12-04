import pytest


def test_slo_definitions_exist():
    """
    Red bar: SLOs and their corresponding metrics are not documented.

    Harm:
      Operators lack a shared understanding of what 'good enough' looks like and
      cannot tell when the service is out of bounds.

    Enforcement:
      SLOs for latency, availability, low-confidence rate, and retention are defined
      in documentation along with how to measure them.
    """
    pytest.fail(
        "SLO and telemetry definitions are not verified. "
        "The relationship between metrics and promises may be unclear."
    )


def test_s3_max_image_size_enforced():
    """
    Red bar: extremely large images can be uploaded and stored without bounds.

    Harm:
      Increases cost unpredictably and may cause performance issues in Lambda.

    Enforcement:
      Frontend and/or backend enforce a maximum image size (e.g., 5 MB) and reject
      uploads that exceed this limit.
    """
    pytest.fail(
        "Maximum image size limits are not verified. "
        "The system may accept arbitrarily large uploads."
    )


def test_concurrency_cap_defined():
    """
    Red bar: Lambda is allowed to scale without a concurrency cap.

    Harm:
      Sudden traffic bursts could create runaway cost or resource exhaustion.

    Enforcement:
      Lambda function has a reserved concurrency or similar limit configured to
      bound concurrent executions.
    """
    pytest.fail(
        "Lambda concurrency limits are not verified. "
        "The function may scale without an upper bound."
    )


def test_dr_retention_30_days_referenced():
    """
    Red bar: disaster recovery docs ignore the 30-day retention promise.

    Harm:
      After restore, lifecycle rules may be missing and images might persist
      indefinitely without anyone noticing.

    Enforcement:
      DR runbook explicitly requires re-applying the 30-day lifecycle rule and
      re-running a retention check after any restore or bucket recreation.
    """
    pytest.fail(
        "DR documentation has not been checked for the 30-day retention requirement. "
        "Recovery procedures may omit re-applying lifecycle policies."
    )
