# API and Schema Documentation

This document defines the public API exposed by the Trash Sorter ML Web App and the data schemas used by backend services. It enables any client or developer to interact with the system or extend it without inspecting the implementation.

---

## 1. Base URL

In deployment the API is served through AWS API Gateway. Example production endpoint:

```
POST https://<api-id>.execute-api.<region>.amazonaws.com/api/v1/classify
```

For local development use:

```
POST http://localhost:8000/api/v1/classify
```

---

## 2. Endpoint: POST /api/v1/classify

Classifies an uploaded waste item into one of three classes: `trash`, `recycle`, or `compost`.

- If model confidence < 0.6 the item is flagged and no bin is recommended.

### 2.1 Request Format

- Method: `POST /api/v1/classify`
- Content-Type: `multipart/form-data`

#### Form fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `image` | File (JPEG/PNG) | Yes | The waste item image to classify |
| `region` | String | No | Optional hint specifying intended region (e.g., `"ca-central-1"`) |

#### Example

```bash
curl -X POST "http://localhost:8000/api/v1/classify" \
  -F "image=@bottle.jpg" \
  -F "region=ca-central-1"
```

### 2.2 Successful Response (200)

Example:

```json
{
  "label": "recycle",
  "confidence": 0.87,
  "flagged": false,
  "request_id": "c1f3a6b2-1d4e-4b1a-9e74-123456789abc",
  "processed_region": "ca-central-1",
  "timestamp": "2025-03-01T12:34:56Z"
}
```

Field definitions:

| Field | Type | Description |
|-------|------|-------------|
| `label` | string | Predicted class: `trash`, `recycle`, or `compost` |
| `confidence` | number | Highest model probability (0.0–1.0) |
| `flagged` | boolean | `true` if confidence < 0.6 |
| `request_id` | string (UUID) | Unique request identifier |
| `processed_region` | string | AWS region used for inference |
| `timestamp` | string (ISO-8601) | Server-side timestamp in UTC |

### 2.3 Low-Confidence (flagged) Response

Example:

```json
{
  "label": "trash",
  "confidence": 0.42,
  "flagged": true,
  "request_id": "6b8d2df1-9cc9-4af3-8ef7-abc123009988",
  "processed_region": "ca-central-1",
  "timestamp": "2025-03-01T12:34:56Z"
}
```

Behavior for low-confidence responses:

- The image is stored in S3 for up to 30 days (same as all requests).
- The response is flagged, and the frontend does not recommend a bin; UI should instruct the user to check local signage.

### 2.4 Error Responses

| HTTP | Condition | Example Response |
|------|-----------|------------------|
| 400 | Missing image | See example below |
| 415 | Unsupported media type | See example below |
| 500 | Internal error (inference failure) | See example below |

400 – Missing Image

```json
{
  "error": "No image provided",
  "code": "BAD_REQUEST"
}
```

415 – Unsupported Media Type

```json
{
  "error": "File type not supported",
  "supported": ["jpg", "jpeg", "png"],
  "code": "UNSUPPORTED_MEDIA_TYPE"
}
```

500 – Internal Error

```json
{
  "error": "Model inference failed",
  "code": "INTERNAL_SERVER_ERROR"
}
```

---

## 3. Data Schemas

The backend stores two forms of data:

1. Raw image bytes (for all requests) — stored temporarily in S3.
2. Prediction metadata in DynamoDB.

### 3.1 S3 Image Storage Schema

- **Bucket pattern:** `trash-sorter-images-<region>`
- **Object key format:** `uploads/<id>.jpg` where `id` is the SHA-256 hash of the image bytes

Object metadata stored with each object:

| Metadata Key | Example | Description |
|--------------|---------|-------------|
| `request_id` | `c1f3a6b2...` | Unique request identifier |
| `label` | `recycle` | Predicted class |
| `confidence` | `0.6` | Model confidence (string form in S3 metadata) |
| `timestamp` | `2025-03-01T12:34:56Z` | When the object was stored (UTC) |

- Retention: S3 lifecycle rules delete objects after **30 days**.
- De-identification: only raw pixel data is stored; EXIF and other metadata are stripped. No user identifiers are stored.

### 3.2 DynamoDB Prediction Log Schema

- **Table name:** `trash_sorter_predictions`
- **Partition key:** `request_id` (string)

Item schema:

| Field | Type | Description |
|-------|------|-------------|
| `id` | string | Unique image identifier (SHA-256 hash of the image bytes) |
| `label` | string | Predicted class |
| `confidence` | number | Model confidence |
| `flagged_low_conf` | boolean | `true` if below the confidence threshold (e.g., 0.6) |
| `timestamp` | string | ISO 8601 server time (UTC) |
| `processed_region` | string | AWS region used for inference |

Example item:

```json
{
  "request_id": "6b8d2df1-9cc9-4af3-8ef7-abc123009988",
  "label": "trash",
  "confidence": 0.42,
  "flagged_low_conf": true,
  "timestamp": "2025-03-01T12:34:56Z",
  "processed_region": "ca-central-1"
}
```

---

## 4. Notes for Clients & Developers

- All requests store images in S3 for up to 30 days; low-confidence requests are additionally flagged in both the API response (`flagged`) and the prediction log (`flagged_low_conf`).
- DynamoDB metadata does not contain raw image bytes.
- All timestamps are UTC ISO-8601.
- Clients should treat `flagged = true` as “check signage instead of automatic recommendation.”
- For data residency and latency, keep API Gateway, Lambda, S3, and DynamoDB in the same AWS region.
- Internally, anonymized aggregate stats may be computed from DynamoDB metadata for optional weekly insights; no raw images or per-user identifiers are exposed in those reports.

## 5. Future Extensions (non-breaking)

- Add user opt-out parameter: `no_store=true`.
- Add `model_version` or versioning field to DynamoDB for auditability.
- Support localized rules per municipality.
- Add an optional `/feedback` endpoint for supervised corrections.
