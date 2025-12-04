# Guardrails and Clause → Control → Test

This document is the central index of the **promises (clauses)**, the **controls** that enforce them, and the **tests** that keep the
implementation from silently drifting.

## 1. Privacy and Residency Guardrails

| # | Clause (Promise) | Control (Implementation) | Guardrail | Red-bar test |
|---|------------------|--------------------------|-----------|--------------|
| 1 | **Images are retained for at most 30 days** | All uploaded images with `no_store = false` are stored in a single region-local S3 bucket with a lifecycle rule `Expiration = 30 days` on all objects. | No other Lambda or service has permissions to write image bytes to any other bucket. Bucket is private and has no cross-region replication or public access enabled. | `test_s3_deletion_within_30_days` lists objects in the image bucket and fails if any object’s `LastModified` is more than 30 days old. |
| 2 | **Images never leave the chosen region** | API Gateway, Lambda, S3 image bucket, and DynamoDB table are all created in the same AWS region (for example `ca-central-1`). There is no cross-region replication on S3 or DynamoDB. | Infra code (or manual setup notes) requires an explicit region per stack and forbids multi-region replication or global tables. | `test_data_residency_single_region` uses AWS SDKs to read the configured region of Lambda, S3, and DynamoDB and fails if any differ from the expected region. |
| 3 | **Stored images are de-identified by stripping EXIF/embedded metadata** | The Lambda handler decodes the image with Pillow, re-encodes it as a clean RGB JPEG, and writes that buffer to S3. EXIF and other embedded metadata from the original upload are not preserved. | Only the EXIF-stripped bytes are written to S3. No code path writes the original raw upload bytes directly. | `test_exif_stripped_on_write` uploads an image with synthetic EXIF (for example a fake GPS tag) and asserts that the stored S3 object no longer contains that EXIF block. |
| 4 | **Users can opt out of image storage per request** | The JSON body accepts a boolean `no_store`. When `no_store = true`, the handler skips the S3 `put_object` call and only stores prediction metadata in DynamoDB. | S3 write logic is guarded solely by the `no_store` flag (and future kill switch), so there is no side path that ignores the opt-out. | `test_no_store_skips_s3_write` calls the handler with `no_store = true` and asserts that no new object is created while a DynamoDB record still exists. |
| 5 | **Uploaded images are not shared with external ad or analytics systems** | No ad or external analytics SDKs are wired to the image bucket or prediction logs. IAM policies only grant Lambda and admins access to the S3 bucket and DynamoDB table. | S3 bucket policy forbids public access and event notifications to external sinks. There are no S3 event rules or Kinesis streams pointing to third-party endpoints. | `test_no_external_sinks_for_images` is a static check on IaC / config that fails if the image bucket is public or wired to external destinations. |

---

## 2. Model Behaviour and UX Guardrails

| # | Clause (Promise) | Control (Implementation) | Guardrail | Red-bar test |
|---|------------------|--------------------------|-----------|--------------|
| 6 | **Low-confidence predictions are explicitly flagged** | Lambda computes `flagged_low_conf = (confidence < CONFIDENCE_THRESHOLD)` where `CONFIDENCE_THRESHOLD` is an environment variable (default `0.6`). It writes `flagged_low_conf` and `confidence` into DynamoDB and returns `flagged_low_conf` in the API response body. | Single code path for predictions. Threshold is defined once in config, not duplicated in multiple places. | `test_low_confidence_flagging_persisted` uses a fake model output to assert that low-confidence predictions are stored with `flagged_low_conf = true` and high-confidence predictions with `flagged_low_conf = false`. |
| 7 | **Frontend does not show strong bin recommendations when the model is unsure** | When `flagged_low_conf = true`, the frontend shows a conservative message such as “We are not confident enough… check local signage” and does not highlight any bin label. When `flagged_low_conf = false`, it shows the recommended bin with confidence percentage. | UI contract: `flagged_low_conf` is treated as “uncertain”. No client-side logic is allowed to override this into a strong recommendation state. | `test_ui_flagged_behavior_contract` (frontend test or manual QA script) feeds a mocked response with `flagged_low_conf = true` and asserts that no bin highlight is rendered and the fallback text is visible. |
| 8 | **On backend timeout or degraded health, the app avoids unsafe recommendations** | The frontend uses `fetchWithTimeout` and treats `AbortError` as a degraded mode. When a timeout occurs, it shows a multi-line message explaining that the service is unavailable and instructs users to check local signage instead of guessing. | No attempt to “guess” a bin on client side when the model response is missing or timed out. | `test_timeout_degraded_mode_copy` feeds a forced `AbortError` from `fetchWithTimeout` and asserts that the degraded mode message is rendered and no bin is recommended. |
| 9 | **Threshold changes are auditable and region-scoped** | `CONFIDENCE_THRESHOLD` is set via environment variable on the Lambda function and documented in ADR-002. Each region stack sets its own value explicitly. | No code path hardcodes a different threshold. Changing the threshold requires either a redeploy or an env change that can be captured in infra history. | `test_confidence_threshold_env_respected` sets a temporary env var (for example `0.8`), invokes the handler with a 0.7 confidence mock, and asserts that `flagged_low_conf` is `true` under the new threshold. |

---

## 3. Idempotency and Reliability Guardrails

| # | Clause (Promise) | Control (Implementation) | Guardrail | Red-bar test |
|---|------------------|--------------------------|-----------|--------------|
| 10 | **Retries with the same image do not create duplicate S3 objects or metadata rows** | Lambda computes `request_id = sha256(image_bytes)` and uses it as the DynamoDB partition key (`id`) and as part of the S3 key (`uploads/{request_id}.jpg`). `put_item` with the same key overwrites the existing item. | Same image bytes always map to the same `request_id`, so retries overwrite the same S3 object and DynamoDB record rather than creating duplicates. | `test_retry_single_image_one_object` calls the handler twice with identical bytes and asserts there is exactly one S3 object and one DynamoDB item for that `request_id`. |
| 11 | **Metadata remains consistent across retries** | All fields (`label`, `confidence`, `flagged_low_conf`, `s3_key`, `no_store`) are written by the same Lambda handler in one `put_item`. Retries re-run the same logic for the same `request_id`. | There are no alternative writers to the DynamoDB table that could produce conflicting rows for the same `id`. | `test_metadata_stability_on_retry` injects two different fake model outputs for the same `request_id` and asserts that the final DynamoDB record matches the last successful write and remains self-consistent. |
| 12 | **Partial outages degrade safely rather than corrupting data** | DR / operations runbooks describe a safe-degradation mode: temporarily disable `/classify` or return a stable error JSON, and avoid partial writes when core dependencies (S3, DynamoDB) are unhealthy. | Operators are instructed not to keep serving “best effort” classifications during known partial outages, to avoid half-written S3 or DynamoDB data. | `test_dr_degrade_safely_documented` asserts that the DR runbook explicitly documents safe degradation steps rather than ad-hoc behaviour. |

---

## 4. Monetization and Export Guardrails

| # | Clause (Promise) | Control (Implementation) | Guardrail | Red-bar test |
|---|------------------|--------------------------|-----------|--------------|
| 13 | **Paid reports are aggregate-only and anonymized** | The export job queries DynamoDB and generates weekly aggregates only. It drops all IDs, `request_id`s, and S3 keys, and emits fields like `week_start`, `label_stats`, `low_conf_rate`, `sample_size`. | No raw images, per-request rows, or identifiers appear in the export payload. | `test_export_is_aggregate_only` inspects the export JSON and fails if any IDs, S3 keys, or image references are present. |
| 14 | **All exported groups meet k-anonymity ≥ 20** | Export generator enforces `k ≥ 20` by dropping or merging any group with fewer than 20 samples before export. | Prevents tiny groups that could be re-identified using side information. | `test_export_k_anonymity_threshold` fails if any exported group has `sample_size < 20`. |
| 15 | **Export schema stays minimal and privacy-reviewed** | Export schema is explicit and versioned. Adding new fields requires an explicit change and review. | Avoids “schema creep” that could slowly leak more information over time. | `test_export_schema_is_stable_and_minimal` compares the export schema to the approved list of fields and fails if anything new appears. |
| 16 | **Free-tier ads never touch images or classification metadata** | Ads, if present, are generic page-level content. There is no SDK or callback wired to S3 or DynamoDB. | Monetization cannot evolve into image-level profiling without breaking tests and docs. | `test_no_external_sinks_for_images` plus any telemetry schema tests ensure no new ad-related sinks are attached to image or metadata streams. |

---

## 5. Operations, Telemetry, and Cost Guardrails

| # | Clause (Promise) | Control (Implementation) | Guardrail | Red-bar test |
|---|------------------|--------------------------|-----------|--------------|
| 17 | **SLOs and alert thresholds are documented and measurable** | SLOs for p95 latency, availability, low-confidence rate, and retention are defined in the SLOs and Telemetry docs. CloudWatch metrics and simple scripts are used to measure them. | Operators know which metrics matter and what “good enough” looks like. | `test_slo_definitions_exist` asserts that SLOs and their metrics are documented and that the telemetry matrix lists how to compute each one. |
| 18 | **Cost remains predictable under expected loads** | Lambda memory and timeout are fixed, concurrency is capped, and S3 image size is bounded by client-side and server-side validations (for example max 5 MB). Cost model doc uses these bounds. | Prevents unbounded surprise costs from huge images or unbounded concurrency. | `test_s3_max_image_size_enforced` asserts that images above the configured size are rejected, and `test_concurrency_cap_defined` checks that Lambda has a reserved concurrency setting. |
| 19 | **After DR restore, the 30-day retention promise still holds** | DR runbook requires re-applying the 30-day lifecycle rule and running a retention check after restoring any bucket from backup or recreating it. | Ensures that disaster recovery cannot accidentally turn off the privacy promise. | `test_dr_retention_30_days_referenced` asserts that the DR docs explicitly mention re-applying and verifying the 30-day lifecycle rule. |

