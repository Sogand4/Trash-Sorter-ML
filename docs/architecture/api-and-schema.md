# API and Schema Documentation

## 1. Base URL

In deployment the API is served through AWS API Gateway. Example production endpoint:

```
POST https://<api-id>.execute-api.<region>.amazonaws.com/api/v1/classify
```

The "region" in the host determines where data is processed and stored.

## 2. Endpoint: POST /api/v1/classify

Classifies an uploaded waste item into one of three classes: `trash`, `recycle`, or `compost`.

- If model confidence < 0.6 the item is flagged and no bin is recommended.

### 2.1 Request Format

- Method: `POST /classify` (or `/api/v1/classify`, depending on API Gateway config)
- Content-Type: `application/json`

#### JSON body

| Field         | Type     | Required | Description |
|--------------|----------|----------|-------------|
| `image_base64` | string   | Yes      | Base64-encoded JPEG/PNG image bytes (no data URL prefix) |
| `no_store`     | boolean  | No       | If `true`, the backend will **not** store the image in S3 (opt-out of storage) |

#### Example

```bash
curl -X POST "$API_URL" \
  -H "Content-Type: application/json" \
  -d '{
    "image_base64": "<base64-encoded-image>",
    "no_store": true
  }'
```

### 2.2 Successful Response (200)

Example:

```json
{
  "id": "c1f3a6b21d4e4b1a9e74123456789abc",
  "timestamp": 1730576096000,
  "label": "recycle",
  "confidence": 0.87,
  "flagged_low_conf": false,
  "no_store": false
}
```

Field definitions:

| Field              | Type    | Description                                               |
| ------------------ | ------- | --------------------------------------------------------- |
| `id`               | string  | Deterministic identifier, SHA-256 hash of the image bytes |
| `timestamp`        | number  | Server-side timestamp in **milliseconds since epoch**     |
| `label`            | string  | Predicted class: `trash`, `recycle`, or `compost`         |
| `confidence`       | number  | Highest model probability (0.0–1.0)                       |
| `flagged_low_conf` | boolean | `true` if `confidence < 0.6`                              |
| `no_store`         | boolean | `true` if the request opted out of S3 storage             |

### 2.3 Low-Confidence (flagged) Response

Example:

```json
{
  "id": "6b8d2df19cc94af38ef7abc123009988",
  "timestamp": 1730576096000,
  "label": "trash",
  "confidence": 0.42,
  "flagged_low_conf": true,
  "no_store": false
}
```

Behavior for low-confidence responses:

- The model still returns its best guess, but sets flagged_low_conf = true. But, the frontend should not highlight a bin when flagged_low_conf = true; it should advise the user to check local signage.
- If no_store is false (default), the image is stored in S3 for up to 30 days. If no_store is true, the image is not stored, but the prediction metadata is still logged in DynamoDB.

### 2.4 Error Responses

| HTTP | Condition                                     | Example Response |
|------|-----------------------------------------------|------------------|
| 400  | Missing `image_base64` field in the JSON body | See example below |
| 415  | Unsupported media type *(not yet implemented)* | See example below |
| 500  | Internal error (inference failure) *(not yet implemented as structured JSON)* | See example below |

400 – Missing Image

```json
{
  "error": "image_base64 is required"
}
```

415 – Unsupported Media Type (design placeholder)

```json
{
  "error": "File type not supported",
  "supported": ["jpg", "jpeg", "png"],
  "code": "UNSUPPORTED_MEDIA_TYPE"
}
```

500 – Internal Error (design placeholder)

```json
{
  "error": "Model inference failed",
  "code": "INTERNAL_SERVER_ERROR"
}
```

Notes:

The 415 and 500 structured JSON examples are design placeholders for future work and are not emitted by the current Lambda handler.

## 3. Data Schemas

The backend stores two forms of data:

1. Raw image bytes in S3 (only for requests where `no_store=false`).
2. Prediction metadata in DynamoDB for all requests.

### 3.1 S3 Image Storage Schema

- **Bucket name:** configured via the `S3_BUCKET_NAME` environment variable.
- **Object key format:** `uploads/<id>.jpg` where `<id>` is the SHA-256 hash of
  the image bytes.

Current behavior:

- Objects are only written when `no_store` is **false** (or omitted).
- The handler does **not** attach custom S3 metadata such as `id`, `label`,
  or `confidence`. Those values live only in DynamoDB.
- The stored image is the EXIF-stripped RGB re-encoding produced by the Lambda.
- Retention is enforced by a 30-day S3 lifecycle rule on the bucket.
- If `no_store = true`, no S3 object is created for that image.
- De-identification: images are re-encoded and stored without EXIF or embedded metadata. No user identifiers are stored.

### 3.2 DynamoDB Prediction Log Schema

- **Table name:** `trash_sorter_predictions`
- **Partition key:** `id` (string, SHA-256 hash of the image bytes)

Item schema:

| Field             | Type    | Description |
|-------------------|---------|-------------|
| `id`              | string  | Unique image identifier (SHA-256 hash of the image bytes) |
| `timestamp`       | number  | Milliseconds since epoch (for efficient range queries) |
| `label`           | string  | Predicted class |
| `confidence`      | number  | Model confidence |
| `flagged_low_conf` | boolean | `true` if below the confidence threshold (e.g., 0.6) |
| `s3_key`          | string or null | S3 object key if stored, or `null` when `no_store=true` |
| `no_store`        | boolean | `true` if the request opted out of S3 storage |

Example item:

```json
{
  "id": "6b8d2df19cc94af38ef7abc123009988",
  "timestamp": 1730576096000,
  "label": "trash",
  "confidence": 0.42,
  "flagged_low_conf": true,
  "s3_key": "uploads/6b8d2df19cc94af38ef7abc123009988.jpg",
  "no_store": false
}
```

## 4. Notes for Clients & Developers

- Requests where `no_store` is **false** (or omitted) store images in S3 for up
  to 30 days; requests with `no_store = true` do not create any S3 objects.
- DynamoDB metadata does not contain raw image bytes.
- All timestamps returned by the API (for example, the `timestamp` field in
  responses and the `timestamp` field in DynamoDB) are **milliseconds since
  UNIX epoch**, represented as numbers.
- For data residency and latency, keep API Gateway, Lambda, S3, and DynamoDB in
  the same AWS region.
- Internally, anonymized aggregate stats may be computed from DynamoDB
  metadata for optional weekly insights; no raw images or per-user identifiers
  are exposed in those reports.

## 5. Future Extensions (non-breaking)

- Add `model_version` or versioning field to DynamoDB for auditability.
- Support localized rules per municipality.
- Add an optional `/feedback` endpoint for supervised corrections.
