# Idempotency Plan  
Trash Sorter ML Web App

The system must avoid duplicate S3 uploads and inconsistent metadata when clients retry.  
All images are stored for **30 days**; low-confidence predictions are additionally flagged.

---

## 1. Where Idempotency Matters

- S3 writes for image storage (all images)  
- Writing prediction metadata into DynamoDB  
- Logging for request path and model output  
- Retrying the `/classify` endpoint due to timeouts or transient errors  

---

## 2. Request ID Strategy

We treat the DynamoDB primary key `id` as the **request_id**.

- The backend computes:

```text
  request_id = sha256(image_bytes)
```

This value is used as:
- `id` in DynamoDB
- Part of the S3 key
- `request_id` field in logs and API responses

There is no separate `request_id` column in DynamoDB; `id` is the canonical request identifier.

S3 key pattern

`uploads/{request_id}.jpg`

DynamoDB item (simplified)

```json
{
  "id": "<request_id>",
  "timestamp": 1700000000000,
  "label": "trash",
  "confidence": 0.98,
  "flagged_low_conf": false,
  "s3_key": "uploads/<request_id>.jpg"
}
```

---

# 3. Behaviour Rules

### 3.1 Same request ID + same image
- S3 upload overwrites the object (fine: images identical)  
- Metadata remains correct  
- Only one logical image stored  

### 3.2 Same request ID + Lambda timeout
- Retry → same request_id → safe overwrite  
- No double storage  
- Logs correlated under same ID  

### 3.3 New request ID
- Treated as a fresh classification  
- New S3 key and metadata  
- New logs  

---

# 4. Low-Confidence Metadata Handling

- All images stored 30 days  
- Only low-confidence ones receive metadata flag:

x-amz-meta-low-confidence: "true"


Idempotency ensures:
- On retry, metadata does not get duplicated  
- If initial attempt wrote metadata and retry overwrites object, metadata is preserved  

---

# 5. Clause → Control → Test Mapping

| Clause | Control | Test |
|--------|---------|------|
| Retries must not duplicate images | request_id → S3 key | `test_retry_single_image_one_object` |
| Metadata must remain consistent | overwrite-safe PutObject | `test_metadata_stability_on_retry` |
| Logs must correlate retries | request_id in structured logs | `test_logs_include_request_id` |

---

# 6. Known Limitations

- No server-side caching of responses  
- “Overwrite-safe” behaviour assumes identical images on retry (client resubmits same file)  
- No long-term idempotency store  

---

# 7. Future Work

- Add idempotency middleware  
- Cache classification results for short time windows  