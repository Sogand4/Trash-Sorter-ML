# Guardrails and Clause → Control → Test

This document lists the key promises (clauses) we make about the Trash Sorter system, how we enforce them (controls), and how we verify them (red-bar tests). It also notes the guardrails that ensure the implementation cannot silently drift away from the promises.

---

## 1. Clause → Control → Test table

| Clause (Promise) | Control (Implementation) | Guardrail | Red-bar test |
| --- | --- | --- | --- |
| 1. User images are deleted within 24 hours | All low-confidence images are written to a dedicated S3 bucket that has a lifecycle rule with `Expiration = 1 day` on all objects. | No other service writes images outside this bucket. Bucket is private and has no cross-region replication or public access. | `test_s3_deletion()` creates a test object, simulates time past 24 hours, and checks that the count of objects older than 24h is zero (using either a mock or a real test bucket). |
| 2. All images are stored and processed only in the chosen region | API Gateway, Lambda, S3 image bucket, and DynamoDB table are all created in the same AWS region (for example `ca-central-1`). There is no cross-region replication. | Infrastructure code disallows creation of these resources in any other region. Manual configs are documented and kept minimal. | `test_data_residency()` inspects the configured region of Lambda, S3, and DynamoDB via AWS SDK (or mocks) and fails if any of them differ from the expected region. |
| 3. Only low-confidence images are temporarily retained for model improvement | Lambda only calls `PutObject` on S3 when `confidence < 0.6`. For `confidence >= 0.6` it returns a response but does not write to S3. | The Lambda role has permission to write only into the low confidence bucket. No other Lambda or service has `s3:PutObject` on that bucket. | `test_confidence_filter()` sends a batch of synthetic high-confidence requests through the Lambda handler and verifies that no new S3 objects are created in the low-confidence bucket. |
| 4. Users are not given strong bin recommendations when the model is unsure | When `flagged = true` in the API response, the frontend does not highlight a bin and instead shows a message asking the user to check local signage. | UI contract: frontend treats `flagged = true` as an instruction to show fallback messaging only, not a recommendation. | `test_ui_flagged_behavior()` is a frontend-level test (or manual test note) that asserts flagged responses render the fallback text and no bin highlight. |
| 5. Uploaded images are not shared with external ad or analytics systems | No ad or external analytics SDKs are wired to the image bucket or prediction logs. Only internal services (Lambda, admins) can access S3. | Bucket policy forbids public access and event notifications to external sinks. Project README explicitly states images are not used for advertising. | `test_no_external_sinks()` is a static check on infrastructure configuration or code that scans for any event notifications, public policies, or external webhooks attached to the image bucket. |

---

## 2. Implemented guardrails (summary)

These are the key guardrails that back the clauses.

1. **Region guardrail**  
   - Single-region stack per deployment.  
   - No cross-region replication.  
   - Region checks in `test_data_residency()`.

2. **Retention guardrail**  
   - 24-hour lifecycle rule on the low-confidence S3 bucket.  
   - No other buckets receive images from this app.

3. **Confidence guardrail**  
   - Fixed threshold at `0.6` for runtime inference.  
   - S3 writes are only triggered when `confidence < 0.6`.  
   - Frontend uses `flagged` to disable strong recommendations.

4. **Access guardrail**  
   - Least-privilege IAM policies for Lambda.  
   - No public read on any buckets.  
   - No ad or external analytics integrations.

5. **Ethics guardrail**  
   - Ethics ledger tracks decisions like 24-hour retention and low-confidence behavior.  
   - Ethics debt tracks planned changes (for example, per-user opt-out of storage).