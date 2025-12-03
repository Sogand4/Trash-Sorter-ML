# Idempotency Plan  
Trash Sorter ML Web App

The system must avoid duplicate S3 uploads and inconsistent metadata when clients retry.  
All images are stored for **30 days**; low-confidence images are additionally flagged.

---

# 1. Where Idempotency Matters

- S3 writes for image storage (all images)  
- Adding metadata for low-confidence images  
- Logging for both request path and model output  
- Retrying classify endpoint due to timeouts  

---

# 2. Request ID Strategy

Each classification action receives a **UUIDv4 request_id** generated in the frontend:

X-Request-ID: 88521276-e4be-4c1d-a35c-e2d126419d78


Lambda uses request_id for:
- S3 object key:  
  `images/{date}/{request_id}.jpg`
- Logging correlation  
- Ensuring retries update the same object (overwrite-safe)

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