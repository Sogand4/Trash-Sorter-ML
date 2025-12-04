# Architecture

This document describes the high-level architecture of the Trash Sorter ML Web App and how data flows through the system.

## 1. Architecture Diagram

![architecture diagram](architecture.png)

## 2. Main Components

### User Browser
- Sends image uploads.
- Can optionally request **no storage** for the image (`no_store=true`).
- Receives classification results.
- Shows low-confidence warnings when the model is unsure.

### Static Frontend
- Runs on `localhost` during development; can be deployed on S3 or Amplify Hosting.
- Sends `POST /classify` requests with a JSON body that includes `image_base64` and an optional `no_store` flag.
- Renders the UI for the recommended bin or a low-confidence fallback, based on `flagged_low_conf` in the response.

### API Gateway
- Public HTTPS entry point to the backend.
- Forwards incoming requests to the Lambda inference function.
- Enforces request size limits and basic validation.

### Lambda (TF Lite Inference)
- Loads the Teachable Machine TF Lite model at startup.
- Performs prediction and computes probabilities for `trash`, `recycle`, and `compost`.
- Determines the highest-confidence label and confidence score.
- Always:
  - Logs prediction metadata to DynamoDB, including `flagged_low_conf` and `no_store`.
- Conditionally:
  - Decodes the uploaded image, normalizes it (RGB), and **re-encodes it without EXIF/embedded metadata**.
  - Writes the EXIF-stripped image bytes to S3 only when `no_store` is not set or is `false`.
    The S3 object key is derived from the SHA-256 hash of these normalized bytes.
- If `confidence < 0.6`:
  - Sets `flagged_low_conf = true` in the response body so the frontend can show a conservative fallback.

### S3 (Image Storage)
- Stores images used for inference **only** for requests that do not opt out
  (`no_store !== true`).
- Before storage, Lambda **re-encodes** the image and strips EXIF/embedded
  metadata so only pixel data is stored.
- Object keys follow the pattern `uploads/<id>.jpg` where `<id>` is the
  SHA-256 hash of the normalized (EXIF-stripped) image bytes.
- Enforced with a 30-day lifecycle deletion policy.
- Bucket is private and region-specific.

### DynamoDB (Prediction Logs)
- Stores lightweight metadata:
  - `id`
  - `label`
  - `confidence`
  - `flagged_low_conf`
  - `timestamp`
  - `s3_key`
  - `no_store`
- Does not store raw image bytes.

### CloudWatch
- Captures logs and metrics for:
  - Latency
  - Error rate
  - S3 retention verification
- Used by red-bar tests and monitoring.

## 3. Data Flow

1. User selects an image (and optionally checks “do not store my image”) and submits it from the browser.
2. Frontend sends a `POST /classify` request with a JSON body containing:
   - `image_base64`: base64-encoded image bytes
   - `no_store`: optional boolean
3. API Gateway forwards the request to Lambda.
4. Lambda:
   - Runs inference using the TF Lite model.
   - Computes probabilities for `trash`, `recycle`, and `compost`.
   - Selects the label with the highest probability.
   - Calculates the confidence score.
5. If `no_store` is not `true`, Lambda writes the EXIF-stripped image to S3
   under `uploads/<id>.jpg` (subject to a 30-day TTL).  
   If `no_store === true`, Lambda skips the S3 write.
6. Lambda writes a prediction metadata record to DynamoDB, including `id`, `confidence`, `flagged_low_conf`, `no_store`, and `s3_key` (or `null`).
7. Lambda returns a JSON body with `id`, `timestamp`, `label`, `confidence`, `flagged_low_conf`, and `no_store` to the frontend.  
8. CloudWatch stores logs and metrics for monitoring and red-bar tests.

### Frontend Behavior
- When `flagged_low_conf = false`: highlight the recommended bin.
- When `flagged_low_conf = true`: show a fallback message advising the user to check local waste signage instead of highlighting a bin.

## 4. Key Design Choices and Trade-offs

### Serverless Inference (Lambda + TF Lite)
- Minimizes operational overhead and cost.
- Cold starts are acceptable due to small model size.
- Simplifies deployment and aligns with capstone constraints.

### Single-Region Deployment
- All components (API Gateway, Lambda, S3, DynamoDB) live in the same region (e.g., `ca-central-1`).
- Simplifies data residency compliance and auditing.
- Region outage is an accepted capstone trade-off.

### Low-Confidence Handling, 30-Day Retention, and Opt-Out
- Uses a fixed confidence threshold of `0.6`.
- Before writing to S3, Lambda re-encodes the image and strips EXIF / embedded metadata so only pixel data is stored.
- Low-confidence predictions are:
  - Flagged in the response (`flagged = true`) so the UI can avoid strong recommendations.
  - Logged in DynamoDB (`flagged_low_conf = true`) so they can be easily surfaced for offline analysis and retraining.
- This design balances privacy (hard 30-day cap for stored images plus an explicit opt-out) with the need to debug and improve the model over time.