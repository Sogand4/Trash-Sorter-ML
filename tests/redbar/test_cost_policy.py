import pytest


def test_concurrency_cap_defined():
    """
    Red bar: Lambda concurrency is unconstrained.

    Harm:
      Sudden traffic spikes can create unbounded parallel invocations and
      unexpected monthly bills.

    Enforcement:
      Reserved or maximum concurrency configured on the classification Lambda,
      with documented rationale in cost model.
    """
    pytest.fail(
        "Lambda concurrency cap is not defined or verified. "
        "Runaway parallel invocations could blow up monthly cost."
    )


def test_low_confidence_spike_threshold_configured():
    """
    Red bar: there is no configured threshold or alert when low-confidence
    predictions spike.

    Harm:
      A model drift scenario may silently increase manual review volume and
      cost with no early warning.

    Enforcement:
      Metric on percentage of low-confidence predictions with a documented
      spike threshold and alert.
    """
    pytest.fail(
        "No low-confidence spike threshold or alert is defined. "
        "Cost and review load can grow unchecked during model drift."
    )

def test_dynamodb_low_write_volume():
    """
    Red bar: DynamoDB metadata writes are not monitored or bounded.

    Harm:
      An unexpected loop or bug could create high write volume,
      leading to unnecessary on-demand DynamoDB charges.

    Enforcement:
      Monitor write request units on the metadata table with a defined
      threshold and alert to ensure write volume stays near zero.
    """
    pytest.fail(
        "DynamoDB write volume is not monitored or bounded. "
        "A bug could generate excessive write requests and create avoidable cost."
    )