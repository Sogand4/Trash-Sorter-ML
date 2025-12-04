# Ethics Debt Ledger

This ledger tracks ethical risks introduced by temporary storage,
region residency, ads, and aggregate-insights monetization.

| Date       | Stakeholder                | Description                                                                                                   | Owner      | Planned Fix                                                    | Test Path |
|------------|----------------------------|---------------------------------------------------------------------------------------------------------------|------------|----------------------------------------------------------------|----------|
| 2025-03-01 | General users              | Ads could pressure future versions to use classification metadata for personalization.                       | Developer  | Keep ads generic; enforce no external sinks.                  | `tests/redbar/test_no_external_sinks.py` |
| 2025-03-01 | Privacy-sensitive users    | 30-day storage may still expose home/office backgrounds.                                                     | Developer  | Maintain strict 30-day TTL per region; future opt-out flag.   | `tests/redbar/test_s3_deletion_within_30_days.py` |
| 2025-03-01 | International users        | Future deployments risk cross-region routing unless buckets remain region-bound.                             | Developer  | Enforce per-region data stores; verify residency.             | `tests/redbar/test_data_residency_single_region.py` |
| 2025-03-01 | Casual app users           | Aggregate exports could re-identify behavior if buckets < 20 or include fine timestamps.                     | Developer  | Weekly-only batches; k ≥ 20; drop IDs and day-level times.    | `tests/redbar/test_export_k_anonymity_threshold.py` |
| 2025-03-01 | All users                  | No way to opt out of 30-day storage.                                                                         | Developer  | Add `no_store=true` flag; skip S3 write.                      | `tests/redbar/test_opt_out_flag.py` |
| 2025-03-01 | Model fairness             | Background/lighting bias may inflate low-confidence in specific scenarios.                                   | Developer  | Monitor offline class accuracy; improve model ethically.       | Offline notebook |
| 2025-03-01 | All users                  | Monetization may pressure collecting new telemetry fields (location, device).                                | Developer  | Freeze schema; require privacy review for new fields.         | `tests/redbar/test_schema_validation.py` |
| 2025-03-01 | All users                  | DR restore could resurrect images older than 30 days, breaking privacy promises.                             | Developer  | Require post-restore reapplication of 30-day lifecycle rule.  | `tests/redbar/test_dr_retention_rule_documented.py` |
| 2025-03-01 | General public             | DR restore may break idempotency, causing duplicates and inconsistent logs.                                  | Developer  | Validate request_id mapping after DR.                         | `tests/redbar/test_dr_idempotency_after_restore.py` |
