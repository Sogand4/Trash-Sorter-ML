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
- Determines the highest-confidence label.
- If `confidence < 0.6`:
  - Sets `flagged = true`
  - Writes the de-identified image to S3
- Logs prediction metadata (not the image) to DynamoDB.

### S3 (Low-Confidence Images)
- Stores only the images associated with low-confidence predictions.
- Enforced with a 24-hour lifecycle deletion policy.
- Bucket is private and region-specific.

### DynamoDB (Prediction Logs)
- Stores lightweight metadata:
  - `request_id`
  - `label`
  - `confidence`
  - `flagged`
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
5. If `confidence >= 0.6`:
   - Returns `label`, `confidence`, and `flagged = false`.
   - Does **not** store the image.
6. If `confidence < 0.6`:
   - Stores the de-identified image in S3.
   - Writes a prediction metadata record to DynamoDB.
   - Returns `label`, `confidence`, and `flagged = true`.
7. CloudWatch stores logs and metrics for monitoring and red-bar tests.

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

### Low-Confidence Handling and 24-Hour Retention
- Uses a fixed confidence threshold of `0.6`.
- Only low-confidence images are stored, and only for 24 hours.
- Conservative fallback ensures no recommended bin for ambiguous cases.
- Flagged images can be reviewed offline for model retraining and fairness evaluation.
