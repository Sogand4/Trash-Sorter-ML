import pytest


def test_storage_kill_switch():
    """
    Red bar: there is no way to quickly stop new image writes if storage or
    cost anomalies appear.

    Harm:
      Continued ingestion during an incident can rapidly increase S3 cost.

    Enforcement:
      A documented storage kill switch (config flag, IAM change, or Lambda
      guard) that blocks new writes while serving best-effort responses.
    """
    pytest.fail(
        "No storage kill switch is defined or documented. "
        "There is no fast way to halt image writes during a cost incident."
    )


def test_model_safe_mode_enabled():
    """
    Red bar: the system has no 'safe mode' behavior when the model becomes
    unstable (e.g., missing file, load failure, corrupt weights).

    Harm:
      Users receive inconsistent or obviously wrong classifications, or the
      Lambda crashes repeatedly.

    Enforcement:
      On model load/health failure, the backend returns a safe degraded
      response (e.g., error + guidance) instead of hard crashing.
    """
    pytest.fail(
        "Model safe mode is not implemented. "
        "Model load failures may crash requests instead of degrading gracefully."
    )


def test_low_confidence_spike_triggers_safe_state():
    """
    Red bar: even after detecting a spike in low-confidence predictions, the
    system continues serving confident-looking recommendations.

    Harm:
      Sustained model drift can mislead users and increase manual review cost.

    Enforcement:
      When low-confidence percentage crosses a threshold, the system enters a
      'safe' mode (e.g., toned-down UI, stronger 'check signage' messaging,
      or temporary pause).
    """
    pytest.fail(
        "Low-confidence spikes do not transition the system into a safe state. "
        "Drift conditions may continue without mitigation."
    )
