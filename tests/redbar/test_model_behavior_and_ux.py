import pytest


def test_low_confidence_flagging_persisted():
    """
    Red bar: low-confidence predictions are not explicitly flagged in metadata and responses.

    Harm:
      Makes it difficult to find ambiguous cases for review and increases the risk of
      confidently wrong guidance.

    Enforcement:
      Lambda computes `flagged_low_conf = (confidence < CONFIDENCE_THRESHOLD)` and stores it
      in DynamoDB and returns it in the API response.
    """
    pytest.fail(
        "Low-confidence flagging is not verified end-to-end. "
        "`flagged_low_conf` may be missing or incorrect in logs and responses."
    )


def test_ui_flagged_behavior_contract():
    """
    Red bar: frontend still highlights a bin or shows a strong recommendation when flagged_low_conf = true.

    Harm:
      Misleads users by presenting an uncertain prediction as if it were reliable.

    Enforcement:
      The UI treats `flagged_low_conf = true` as an 'uncertain' state and shows fallback copy
      (e.g., check local signage) without highlighting a bin.
    """
    pytest.fail(
        "UI behaviour for flagged_low_conf responses is not verified. "
        "The interface may still present strong bin recommendations when the model is unsure."
    )


def test_timeout_degraded_mode_copy():
    """
    Red bar: on backend timeout, the UI silently fails or guesses a bin instead of entering degraded mode.

    Harm:
      Encourages users to rely on stale or missing model results without clear warning.

    Enforcement:
      Frontend uses fetchWithTimeout, treats AbortError as degraded mode, and shows explicit
      fallback messaging with no bin recommendation.
    """
    pytest.fail(
        "Frontend degraded-mode behaviour on classification timeout is not verified. "
        "Users may not be clearly warned when the backend is unavailable."
    )


def test_confidence_threshold_env_respected():
    """
    Red bar: runtime confidence threshold diverges from the configured environment variable.

    Harm:
      Makes it impossible to reason about when predictions are considered low-confidence,
      undermining audits and regional policy differences.

    Enforcement:
      Lambda uses CONFIDENCE_THRESHOLD from its environment, and all low-confidence logic
      is derived from that single value.
    """
    pytest.fail(
        "Handler does not have a verified dependency on CONFIDENCE_THRESHOLD. "
        "Threshold changes may not affect low-confidence behaviour as expected."
    )
