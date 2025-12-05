# Ethics Debt Ledger

This ledger tracks ethical risks related to temporary storage, region residency,
responsible ML behavior, and any future monetization paths. Items tied to
unimplemented product features (exports, DR runbooks) are marked accordingly.

**Resolved** — The risk has been fully addressed through implemented code, documented controls, and passing tests. No further action needed.

**Mitigated** — The risk is meaningfully reduced through documentation, guardrails, architectural choices, or partial controls, but the solution is not fully implemented or enforceable in code. Some residual risk remains.

**Open** — The risk is acknowledged and a fix is planned, but no implementation exists yet. Tests may reference future behavior, but the actual mitigation is not present.

**Rejected** — The risk arises only under a design path we intentionally chose not to pursue. We explicitly decided not to implement the feature (for ethical or scope reasons), so the risk does not apply.

**Not applicable** — The item concerns offline evaluation or non-production workflows that do not affect the running system. It is tracked for completeness but requires no mitigation.


| Date       | Stakeholder             | Description                                                                                 | Owner      | Planned Fix / Status                                           | Test Path | **Status** |
|------------|-------------------------|---------------------------------------------------------------------------------------------|------------|----------------------------------------------------------------|-----------|------------|
| 2025-03-01 | All users               | Background details in images may expose personal environments during 30-day retention.      | Developer  | EXIF stripping + opt-out implemented; maintain 30-day TTL.     | `tests/redbar/test_privacy_and_residency.py::test_s3_deletion_within_30_days` | **Resolved** |
| 2025-03-01 | Privacy-sensitive users | Need a user-facing way to avoid storage entirely.                                           | Developer  | `no_store=true` fully implemented in Lambda.                   | `tests/redbar/test_privacy_and_residency.py::test_no_store_skips_s3_write` | **Resolved** |
| 2025-03-01 | All users               | If EXIF were retained, it could leak GPS/device data.                                       | Developer  | EXIF stripping implemented; part of hashing pipeline.          | `tests/redbar/test_privacy_and_residency.py::test_exif_stripped_on_write` | **Resolved** |
| 2025-03-01 | General users           | Personalized ads could pressure future telemetry collection or external sharing.           | Developer  | Keep ads generic; prohibit external sinks.                     | `tests/redbar/test_privacy_and_residency.py::test_no_external_sinks_for_images` | **Resolved** |
| 2025-03-01 | International users     | Cross-region routing would violate residency guarantees.                                    | Developer  | Enforce region-local S3 and DynamoDB; no replication.          | `tests/redbar/test_privacy_and_residency.py::test_data_residency_single_region` | **Resolved** |
| 2025-03-01 | Aggregate export users  | Small groups (<20) could be re-identifying in future exports.                               | Developer  | Exports not implemented; debt tracked for future version.      | `tests/redbar/test_monetization_and_export.py::test_export_k_anonymity_threshold` | **Open** |
| 2025-03-01 | All users               | Schema creep could make future exports/logs more identifying.                               | Developer  | Freeze schema; require privacy review for new fields.          | `tests/redbar/test_monetization_and_export.py::test_export_schema_is_stable_and_minimal` | **Mitigated** |
| 2025-03-01 | All users               | DR restore could reintroduce >30-day images.                                                | Developer  | Require lifecycle reapplication post-restore (future doc).     | `tests/redbar/test_operations_telemetry_cost.py::test_dr_retention_30_days_referenced` | **Open** |
| 2025-03-01 | All users               | DR restore could break idempotency (hash → object mapping).                                 | Developer  | Add DR checklist verifying request_id → S3/DDB mapping.        | `tests/redbar/test_idempotency_and_reliability.py::test_dr_retry_idempotency_preserved`| **Mitigated** |
| 2025-03-01 | Model fairness          | Backgrounds/lighting could shift confidence distribution.                                   | Developer  | Monitor offline accuracy; model update pipeline TBD.           | Offline analysis only | **Not applicable** |
| 2025-03-02 | All users               | Dynamic thresholds would reduce auditability / reproducibility.                             | Developer  | Rejected; fixed threshold per region.                          | `tests/redbar/test_model_behaviour_and_ux.py::test_confidence_threshold_env_respected`| **Rejected** |
| 2025-03-02 | All users               | Auto-retraining on user images could create privacy risk.                                   | Developer  | Rejected; no retention >30 days; no auto-retrain.              | Design decision; no automated test | **Rejected** |
| 2025-03-02 | End-users               | Timeout ambiguity: system might appear “frozen”.                                            | Developer  | Implemented degraded-mode UI with transparent fallback.        | `tests/redbar/test_model_behaviour_and_ux.py::test_timeout_degraded_mode_copy`| **Resolved** |
| 2025-03-02 | All users               | Large images could cause Lambda overrun or fail unpredictably.                              | Developer  | TODO: Enforce safe rejection of oversized images in Lambda; tracked via failing demo suite case. | `scripts/demo_suite.py` | **Open** |
| 2025-03-02 | General users           | Idempotency loss could leak when retries create duplicates.                                 | Developer  | Hash-based keys implemented; EXIF stripped first; overwrites. | `tests/redbar/test_idempotency_and_reliability.py::test_retry_single_image_one_object` | **Resolved** |
| 2025-03-02 | All users               | Metadata inconsistency across retries could confuse audits.                                 | Developer  | Single source of truth in Dynamo; overwrite full item.         | `tests/redbar/test_idempotency_and_reliability.py::test_metadata_stability_on_retry` | **Resolved** |
| 2025-03-02 | Operators               | No clear DR safe-degrade path could lead to half-broken behavior during outages.            | Developer  | Future DR runbook to describe disabling `/classify` safely.    | `tests/redbar/test_idempotency_and_reliability.py::test_dr_degrade_safely_documented`| **Open** |
| 2025-03-02 | Operators & auditors    | Missing request_id in logs would make retries untraceable.                                  | Developer  | Structured logging with `id` field implemented.                | `tests/redbar/test_idempotency_and_reliability.py::test_logs_include_request_id` | **Resolved** |
