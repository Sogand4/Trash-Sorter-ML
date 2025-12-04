# Ethics Debt Ledger

This ledger tracks ethical trade-offs and emerging risks introduced through
temporary storage, low-confidence handling, region residency, ads, and the new
monetization path (aggregate insights subscription). Each entry records the
impacted stakeholder, the potential harm, the owner responsible for mitigation,
and the red-bar test that must block deployment if the promise is violated.

| Date       | Stakeholder                | Description                                                                                                                                                 | Owner      | Planned Fix                                                                                                   | Test Path |
|------------|----------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------|------------|---------------------------------------------------------------------------------------------------------------|-----------|
| 2025-03-01 | Empty chair: general users | Ads in the free tier could pressure future versions to access classification metadata or images to personalize ads.                                        | Developer  | Keep ads strictly generic; prohibit image-level or metadata-level ad targeting; document non-tracking rule.   | `tests/redbar/test_no_external_sinks.py` |
| 2025-03-01 | Privacy-sensitive users    | Stored images (even de-identified) may contain recognizable home/office backgrounds.                                                                        | Developer  | Maintain strict 30-day TTL on *each* region bucket; consider future opt-out flag (`no_store=true`).          | `tests/redbar/test_s3_deletion.py` |
| 2025-03-01 | International users        | Future regional deployments without region-scoped buckets could accidentally route images cross-region, violating residency expectations.                    | Developer  | Enforce **per-region S3 buckets**, no cross-region routing; validate in residency test.                       | `tests/redbar/test_data_residency.py` |
| 2025-03-01 | Empty chair: casual users  | If aggregate-insight exports include overly granular timestamps or small groups, partners could re-identify user behaviour patterns.                        | Developer  | Enforce k-anonymity ≥ 20; weekly-only aggregates; drop hashed IDs and day-level timestamps.                   | `tests/redbar/test_export_k_anonymity.py` |
| 2025-03-01 | Consumers                  | Users cannot opt out of temporary storage, even if uncomfortable with 30-day retention.                                                                     | Developer  | Add `no_store=true` request flag; skip S3 write when enabled.                                                  | `tests/redbar/test_opt_out_flag.py` |
| 2025-03-01 | Empty chair: fairness      | Model may perform worse on certain lighting/background conditions, disproportionately flagging some users’ images as low-confidence.                        | Developer  | Track weekly offline class accuracy; use anonymized flagged samples for offline improvement only.             | Offline evaluation notebook |
| 2025-03-01 | All users                  | Monetization pressure could push for collecting new telemetry fields (browser, device, location).                                                            | Developer  | Freeze ingestion schema; allow only minimal metadata; require privacy review for new fields or metrics.       | `tests/redbar/test_schema_validation.py` |

## Notes

- The empty-chair stakeholder for this project is **everyday waste-disposal users**, particularly those who rely on correct recycling guidance without sacrificing privacy.
- Region-level ethics are important: **30-day TTL must apply per bucket per region**, and no cross-region routing is allowed.
- This ledger must be updated whenever new monetization paths (ads, paid aggregate insights, partnerships) introduce additional ethical risk.
- All listed tests are red-bar tests: if any of them fail, deployment must be blocked until the underlying risk is understood and mitigated.