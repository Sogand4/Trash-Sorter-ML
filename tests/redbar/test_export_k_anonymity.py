import pytest


def test_export_is_aggregate_only():
    """
    Red bar: paid exports may contain raw or quasi-identifiable data
    (e.g., image references, hashed IDs, or fine-grained timestamps).

    Harm:
      Partners could reconstruct individual user behaviour or link reports
      back to specific people, violating privacy expectations and our
      monetization guardrails.

    Enforcement:
      The export generator must only emit:
        - weekly aggregates
        - category-level counts and rates
        - sample size per aggregate
      and must NOT include:
        - raw images or image URLs
        - hashed IDs or user identifiers
        - per-request rows
        - timestamps more precise than day-level
    """
    pytest.fail(
        "Export generator is not verified as aggregate-only. "
        "Ensure no images, IDs, or fine-grained timestamps appear in paid reports."
    )


def test_export_k_anonymity_threshold():
    """
    Red bar: paid exports may include very small groups (e.g., 1–5 items),
    making it easier to re-identify individuals with side information.

    Harm:
      Even without explicit identifiers, very small buckets can leak
      behavioural information about specific users or locations.

    Enforcement:
      The export generator must enforce k-anonymity >= 20 by:
        - dropping or merging any group with fewer than 20 samples
        - never emitting stats for tiny categories
    """
    pytest.fail(
        "k-anonymity is not enforced for exports. "
        "Add a check that no exported group has size < 20."
    )


def test_export_schema_is_stable_and_minimal():
    """
    Red bar: the export schema might grow over time (extra fields, IDs, or
    timestamps) without guardrails, accidentally leaking more detail than
    intended.

    Harm:
      Future changes to the export format could introduce identifiers or
      over-detailed telemetry that partners should never receive.

    Enforcement:
      The export schema must be explicitly defined and documented, for example:
        - week_start
        - label_stats (per-category counts / percentages)
        - low_conf_rate
        - sample_size
      and new fields must go through a privacy review.
    """
    pytest.fail(
        "Export schema is not locked down or documented. "
        "Define a minimal schema and ensure changes require privacy review."
    )

def test_export_respects_region_residency():
    """
    Red bar: paid exports are generated from data outside the deployment
    region, or mix data from multiple regions without clear separation.

    Harm:
      Cross-region aggregation can violate data residency expectations and
      confuse customers about what population their reports describe.

    Enforcement:
      The export generator must:
        - run in the same AWS region as the deployment
        - tag each export with its region
        - only include records from that region in a given report
    """
    pytest.fail(
        "Export region residency is not enforced or documented. "
        "Ensure exports are generated per-region and tagged with their "
        "AWS region, with no cross-region mixing."
    )