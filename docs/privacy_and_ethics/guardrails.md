# Guardrails and Clause → Control → Test

This document lists the key promises (clauses) we make about the Trash Sorter system, how we enforce them (controls), and how we verify them (red-bar tests). It also notes the guardrails that ensure the implementation cannot silently drift away from the promises.

The current design is:

- All images are stored **for at most 30 days** in a single S3 bucket (for debugging, audit, and potential retraining).
- Low-confidence predictions are **flagged** (in DynamoDB and API responses) so they can be easily found and reviewed.
- The frontend treats flagged predictions as “uncertain” and avoids strong recommendations.

---

## 1. Clause → Control → Test table

| Clause (Promise) | Control (Implementation) | Guardrail | Red-bar test |
| --- | --- | --- | --- |
| **1. User images are deleted within 30 days** | All uploaded images are stored in a single S3 image bucket that has a lifecycle rule with `Expiration = 30 days` on all objects. No separate “hidden” buckets. | No other service or Lambda function has permission to write images to a different bucket. Bucket is private and has no cross-region replication or public access. | `test_s3_deletion_within_30_days` lists objects in the image bucket and fails if any object’s `LastModified` is more than 30 days old. |
| **2. All images are stored and processed only in the chosen region** | API Gateway, Lambda, S3 image bucket, and DynamoDB table are all created in the same AWS region (for example `ca-central-1`). There is no cross-region replication. | Infrastructure code (or manual setup notes) specifies a single region per deployment and avoids region defaults that might silently drift. | `test_data_residency_single_region` calls AWS SDKs to read the configured region of Lambda, S3, and DynamoDB and fails if any differ from the expected region. |
| **3. Low-confidence predictions are explicitly flagged for review and retraining** | The Lambda handler computes `flagged_low_conf = (confidence < 0.6)` and writes it into DynamoDB (for example `flagged_low_conf` boolean attribute), along with `confidence`, `label`, and `s3_key`. | Single source of truth: all prediction logs go through this Lambda path. No other writer can bypass the `flagged_low_conf` logic. Threshold is defined in config (env var) rather than hardcoded in multiple places. | `test_low_confidence_flagging_persisted` uses a fake inference result (e.g., confidence 0.3 vs 0.9), monkeypatches the DynamoDB table, and asserts that `flagged_low_conf` is `True` for low-confidence and `False` for high-confidence predictions. |
| **4. Users are not given strong bin recommendations when the model is unsure** | When `confidence < 0.6`, the API response sets `flagged = true` and the frontend shows fallback messaging (e.g., “Check local signage”) instead of highlighting a bin. | UI contract: `flagged = true` is treated as “uncertain” and must not be overridden by client-side logic or styling that looks like a strong recommendation. | `test_ui_flagged_behavior_contract` (frontend/unit or manual test note) checks that flagged responses show fallback text and no bin highlight. |
| **5. Uploaded images are not shared with external ad or analytics systems** | No ad or external analytics SDKs are wired to the image bucket or prediction logs. Only internal services (Lambda, admins) can access S3 and DynamoDB. | S3 bucket policy forbids public access and event notifications to external sinks. README and design docs explicitly state that images are not used for advertising. | `test_no_external_sinks_for_images` is a static check on IaC / config that looks for public bucket policies, event notifications to external endpoints, or ad/analytics webhooks attached to the image bucket. |

---

## 2. Implemented guardrails (summary)

These are the key guardrails that back the clauses.

1. **Region guardrail**  
   - Single-region stack per deployment (e.g., `ca-central-1`).  
   - No cross-region replication configured on the S3 bucket or DynamoDB.  
   - `test_data_residency_single_region` asserts all core resources share the same region.

2. **Retention guardrail**  
   - 30-day lifecycle rule on the S3 image bucket; after 30 days, images are automatically deleted.  
   - All images used by the app flow through this single bucket; no side-channel buckets.  
   - `test_s3_deletion_within_30_days` enforces that there are no objects older than 30 days.

3. **Confidence / flagging guardrail**  
   - Fixed threshold at `0.6` (configurable via env var) for runtime inference.  
   - The Lambda handler computes `flagged_low_conf` and stores it in DynamoDB alongside `confidence`.  
   - The API response exposes `flagged` so the frontend can render “uncertain” states.  
   - `test_low_confidence_flagging_persisted` verifies that low-confidence predictions are flagged and high-confidence predictions are not.

4. **Access guardrail**  
   - Least-privilege IAM policies for Lambda: only the required `s3:*` and `dynamodb:*` actions on the specific bucket/table.  
   - No public read on any buckets; no cross-account access for external parties.  
   - No ad or external analytics integrations wired to image or prediction data.  
   - `test_no_external_sinks_for_images` ensures configs do not introduce external sinks.

5. **Ethics guardrail**  
   - Ethics ledger documents the decision to keep images up to 30 days for debugging and retraining, with low-confidence predictions explicitly flagged for review.  
   - Ethics debt notes potential future enhancements: per-user opt-out of retention, region-specific policy changes, and finer-grained retention for different confidence levels or content types.  
   - These commitments are backed by the tests above and by additional ethics-focused red bars in the repository.
