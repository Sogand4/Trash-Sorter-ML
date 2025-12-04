import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

HANDLER_PATH = REPO_ROOT / "backend" / "lambda" / "handler.py"
FRONTEND_APP_PATH = REPO_ROOT / "frontend" / "app.js"


def _read_file(path: Path) -> str:
    assert path.exists(), f"Expected file at {path}, but it does not exist."
    return path.read_text(encoding="utf-8")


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
    handler_src = _read_file(HANDLER_PATH)

    assert "CONFIDENCE_THRESHOLD = float(os.environ.get(" in handler_src, (
        "Handler does not appear to derive CONFIDENCE_THRESHOLD from environment; "
        "low-confidence behaviour may not follow the configured threshold."
    )

    assert "flagged_low_conf = confidence < CONFIDENCE_THRESHOLD" in handler_src, (
        "Handler does not appear to compute flagged_low_conf from confidence and "
        "CONFIDENCE_THRESHOLD."
    )

    assert '"flagged_low_conf": flagged_low_conf' in handler_src, (
        "DynamoDB put_item does not appear to persist flagged_low_conf; "
        "low-confidence predictions may not be findable in metadata."
    )

    assert '"flagged_low_conf": flagged_low_conf,' in handler_src, (
        "API response body does not appear to include flagged_low_conf; "
        "clients may not know when a prediction is low-confidence."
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
    app_js = _read_file(FRONTEND_APP_PATH)

    assert "if (data.flagged_low_conf)" in app_js, (
        "Frontend does not appear to branch on data.flagged_low_conf; "
        "it may not treat low-confidence responses differently."
    )

    assert (
        "We are not confident enough to recommend a bin for this item." in app_js
    ), (
        "Frontend low-confidence branch does not appear to show conservative fallback copy; "
        "users may not be clearly told the model is unsure."
    )

    flagged_block_match = re.search(
        r"if \(data\.flagged_low_conf\)[\s\S]+?else", app_js
    )
    assert flagged_block_match, (
        "Could not locate the flagged_low_conf if/else block in app.js; "
        "UI contract cannot be verified."
    )
    flagged_block = flagged_block_match.group(0)

    assert "Recommended bin:" not in flagged_block, (
        "The low-confidence branch in the UI appears to include 'Recommended bin:' "
        "which would look like a strong recommendation despite low confidence."
    )

    assert "Recommended bin:" in app_js, (
        "Frontend does not appear to label a bin recommendation at all; "
        "contract about strong recommendation vs fallback cannot be enforced."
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
    app_js = _read_file(FRONTEND_APP_PATH)

    assert "function fetchWithTimeout" in app_js, (
        "fetchWithTimeout helper is missing; frontend may not have a clear timeout path."
    )
    assert (
        'err && err.name === "AbortError"' in app_js
    ), "Frontend does not appear to handle AbortError explicitly."

    assert (
        "The classification service is currently slow or unavailable (request timed out)." in app_js
    ), (
        "AbortError branch does not set explicit degraded-mode status text; "
        "users may not be clearly warned about timeouts."
    )

    degraded_lines = [
        "Degraded mode:",
        "The cloud-based model did not respond within the configured timeout.",
        "the app does not recommend a bin in this situation.",
    ]
    for line in degraded_lines:
        assert line in app_js, (
            f"Expected degraded-mode copy line {line!r} to appear in AbortError "
            "handler, but it was missing."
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
    handler_src = _read_file(HANDLER_PATH)

    assert (
        'CONFIDENCE_THRESHOLD = float(os.environ.get("CONFIDENCE_THRESHOLD", "0.6"))'
        in handler_src
    ), (
        "Handler does not appear to read CONFIDENCE_THRESHOLD from the environment with "
        'a default of "0.6"; threshold tuning may not behave as documented.'
    )

    assert "confidence < CONFIDENCE_THRESHOLD" in handler_src, (
        "Handler does not appear to use CONFIDENCE_THRESHOLD in its low-confidence logic."
    )

    low_conf_checks_with_literal = [
        line
        for line in handler_src.splitlines()
        if "flagged_low_conf" in line and "0.6" in line
    ]
    assert (
        not low_conf_checks_with_literal
    ), "Low-confidence flagging appears to use a hard-coded 0.6 instead of CONFIDENCE_THRESHOLD."
