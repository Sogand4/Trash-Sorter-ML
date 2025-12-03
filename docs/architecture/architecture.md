# Architecture

This document describes the high-level architecture of the Trash Sorter ML Web App and how data flows through the system.

---

## 1. Architecture Diagram

![architecture diagram](architecture.png)

## 2. Main Components

### User Browser
- Sends image uploads.
- Receives classification results.
- Shows low-confidence warnings when the model is unsure.

### Static Frontend
- Runs on `localhost` during development; can be deployed on S3 or Amplify Hosting.
- Sends `POST /api/v1/classify` requests with multipart image data.
- Renders the UI for recommended bin or low-confidence fallback.

### API Gateway
- Public HTTPS entry point to the backend.
- Forwards incoming requests to the Lambda inference function.
- Enforces request size limits and basic validation.

### Lambda (TF Lite Inference)
- Loads the Teachable Machine TF Lite model at startup.
- Performs prediction and computes probabilities for `trash`, `recycle`, and `compost`.
- Determines the highest-confidence label and confidence score.
- Always:
  - De-identifies the image (strips EXIF) and writes it to S3.
  - Logs prediction metadata to DynamoDB, including `flagged_low_conf`.
- If `confidence < 0.6`:
  - Sets `flagged = true` in the API response.

### S3 (Image Storage)
- Stores all uploaded, de-identified images used for inference.
- Enforced with a 30-day lifecycle deletion policy.
- Bucket is private and region-specific.

### DynamoDB (Prediction Logs)
- Stores lightweight metadata:
  - `request_id`
  - `label`
  - `confidence`
  - `flagged_low_conf`
  - `timestamp`
  - `processed_region`
- Does not store raw image bytes.

### CloudWatch
- Captures logs and metrics for:
  - Latency
  - Error rate
  - S3 retention verification
- Used by red-bar tests and monitoring.

---

## 3. Data Flow

1. User selects an image and submits it from the browser.
2. Frontend sends a `POST /api/v1/classify` request (multipart with `image` and optional `region`).
3. API Gateway forwards the request to Lambda.
4. Lambda:
   - Runs inference using the TF Lite model.
   - Computes probabilities for `trash`, `recycle`, and `compost`.
   - Selects the label with the highest probability.
   - Calculates the confidence score.
5. Lambda de-identifies the image and stores it in S3 (all requests).
6. Lambda writes a prediction metadata record to DynamoDB, including whether the prediction is low-confidence (`flagged_low_conf`).
7. Lambda returns `label`, `confidence`, and `flagged` (true if low-confidence) to the frontend.  
8. CloudWatch stores logs and metrics for monitoring and red-bar tests.

### Frontend Behavior
- When `flagged = false`: highlight the recommended bin.
- When `flagged = true`: show a fallback message advising the user to check local waste signage.

---

## 4. Key Design Choices and Trade-offs

### Serverless Inference (Lambda + TF Lite)
- Minimizes operational overhead and cost.
- Cold starts are acceptable due to small model size.
- Simplifies deployment and aligns with capstone constraints.

### Single-Region Deployment
- All components (API Gateway, Lambda, S3, DynamoDB) live in the same region (e.g., `ca-central-1`).
- Simplifies data residency compliance and auditing.
- Region outage is an accepted capstone trade-off.

### Low-Confidence Handling and 30-Day Retention
- Uses a fixed confidence threshold of `0.6`.
- All images are stored for up to 30 days with EXIF stripped.
- Low-confidence predictions are:
  - Flagged in the response (`flagged = true`) so the UI can avoid strong recommendations.
  - Logged in DynamoDB (`flagged_low_conf = true`) so they can be easily surfaced for offline analysis and retraining.
- This design balances privacy (hard 30-day cap, de-identification) with the need to debug and improve the model over time.