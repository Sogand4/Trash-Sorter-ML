import pytest


def test_export_is_aggregate_only():
    """
    Red bar: paid reports include per-request rows, identifiers, or image references.

    Harm:
      Turns the 'aggregate insights' product into a quasi-tracking feed that could be
      re-linked to individuals or specific uploads.

    Enforcement:
      Export job only emits weekly aggregate stats (e.g., week_start, label_stats,
      low_conf_rate, sample_size) with no IDs, hashes, or S3 keys.
    """
    pytest.fail(
        "Export payload has not been checked for per-request details. "
        "Reports may contain IDs, hashes, or image references."
    )


def test_export_k_anonymity_threshold():
    """
    Red bar: exports include groups with sample_size < 20.

    Harm:
      Small groups increase the risk of re-identification using side information
      about who used the system when.

    Enforcement:
      Export generator enforces k ≥ 20 by dropping or merging any group with
      fewer than 20 samples before export.
    """
    pytest.fail(
        "k-anonymity of export groups is not verified. "
        "Reports may include groups smaller than 20."
    )


def test_export_schema_is_stable_and_minimal():
    """
    Red bar: export schema gradually grows to include more invasive fields.

    Harm:
      'Schema creep' can silently increase the privacy risk of exports over time.

    Enforcement:
      Export schema is explicitly versioned; only a minimal, privacy-reviewed set
      of fields is allowed in the payload.
    """
    pytest.fail(
        "Export schema is not checked against an approved minimal field list. "
        "New, potentially invasive fields may have been added."
    )
