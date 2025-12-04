# Idempotency Plan

The system must avoid duplicate S3 uploads and inconsistent metadata when
clients retry.

For requests with `no_store = false`, stored images are kept for **30 days**
under a lifecycle rule. Low-confidence predictions are additionally flagged in
DynamoDB. Requests with `no_store = true` skip S3 storage entirely but still
log prediction metadata.

## 1. Where Idempotency Matters

- S3 writes for image storage (all images)  
- Writing prediction metadata into DynamoDB  
- Logging for request path and model output  
- Retrying the `/classify` endpoint due to timeouts or transient errors  

## 2. Request ID Strategy

We treat the DynamoDB primary key `id` as the **request_id**.

- The backend computes:

```text
  request_id = sha256(normalized_image_bytes)
```

where normalized_image_bytes are the EXIF-stripped, re-encoded bytes that
Lambda writes to S3.

This value is used as:
- `id` in DynamoDB
- Part of the S3 key (`uploads/{request_id}.jpg`)
- `id` field in logs and API responses

## 3. Behavior Rules

### 3.1 Same image bytes (same request_id)
- The backend decodes and normalizes the uploaded file, strips EXIF, and
  computes `request_id = sha256(normalized_image_bytes)`.
- Same visual image → same normalized bytes → same `request_id`.
- S3 key `uploads/{request_id}.jpg` is identical across retries.
- `PutObject` overwrites the same S3 object, avoiding duplicates.
- DynamoDB `put_item` overwrites the same item (`id = request_id`), ensuring consistent metadata.
- All logs for retries contain the same `request_id`, making them traceable as one logical request.

---

### 3.2 Same image, first attempt fails or times out
- Client retries with the same file.
- Backend performs the same normalization and hashing and recomputes the same `request_id`.
- S3 and DynamoDB overwrite the initial partially written attempt.
- System preserves a single logical image and a consistent record even across multiple failed attempts.

---

### 3.3 Different image bytes
- Different bytes → different hash → different `request_id`.
- New S3 key, new DynamoDB item, new logs.
- Completely separate classification request.

## 4. Low-Confidence Handling

- All images are stored for **30 days** regardless of confidence.
- Low-confidence predictions are stored with `flagged_low_conf = true` in DynamoDB.
- Idempotent behavior ensures:
  - Retries overwrite the same DynamoDB row (same `id`).
  - Confidence flag remains consistent.
  - No duplicate flagged entries.
  - No divergence in metadata across retries.

## 5. Clause → Control → Test Mapping

| Clause | Control | Test |
|--------|---------|------|
| Retries must not duplicate images | `id = sha256(image_bytes)` creates stable S3 key | `test_retry_single_image_one_object` |
| Metadata must remain consistent | DynamoDB item keyed by `id = request_id` overwrites on retry | `test_metadata_stability_on_retry` |
| Logs must correlate retries | `id = request_id` included in logs and responses | `test_logs_include_request_id` |s

## 6. Known Limitations

- The system re-runs the ML model on every request, even if the uploaded image
  is identical to one processed earlier. Idempotency ensures storage stability,
  but there is no short-term prediction cache.

- Retries are correlated through a stable `request_id`, but logs are not yet
  shipped to a centralized log aggregator. All logs remain within CloudWatch.