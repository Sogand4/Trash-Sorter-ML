# Innovation

## Some Beyond-Baseline Enhancements

This project includes several meaningful improvements beyond the baseline requirements:

- **SHA-256 hashing for idempotent storage and de-identification**  
  Each uploaded image is hashed, and the hash becomes both the S3 key and the DynamoDB primary key.  
  This ensures:
  - Retries do not create duplicate S3 objects or DynamoDB records.  
  - Storage keys are deterministic and collision-resistant.  
  - Images are de-identified because no user filename or user metadata is ever stored.

- **30-day retention in S3 via lifecycle policy**  
  All images are stored for 30 days for auditing and evaluation, then automatically expired by S3.  
  No long-term accumulation, no manual cleanup, and storage remains predictable.

- **Structured classification metadata in DynamoDB**  
  Each classification stores:
  - id (the SHA-256 hash)  
  - timestamp  
  - predicted label  
  - confidence  
  - flagged_low_conf  
  - s3_key  
  This creates a clean, de-identified audit trail.

- **Low-confidence suppression**  
  The backend marks predictions below the confidence threshold using `flagged_low_conf`, and the frontend hides the bin recommendation when this flag is true. This prevents misleading results and maintains responsible, conservative behavior.

- **Privacy-respecting logging**  
  Logs contain only:
  - the hashed id  
  - the S3 key derived from the hash  
  - label  
  - confidence  
  - flagged_low_conf  
  - timestamp  
  No raw image data, user filenames, or personal identifiers are logged.

- **Automated demo suite for reliability and correctness**  
  A lightweight, repeatable demo suite tests the full end-to-end path using a fixed set of sample images.  
  This verifies:
  - model execution and correct classification across trash, recycle, and compost categories  
  - correct low-confidence suppression using the `flagged_low_conf` field  
  - enforcement of the image size guardrail through safe rejection of oversized uploads

- **EXIF stripping for every uploaded image**  
  All images are re-encoded to a clean RGB JPEG before hashing or storage.  
  This removes GPS, device identifiers, and all embedded metadata.

- **Opt-in / Opt-out storage (`no_store`)**  
  Users can opt out of having their images stored.  
  When `no_store = true`, no S3 write occurs and the DynamoDB record sets `s3_key = null`.

These enhancements work together to provide idempotency, de-identification, predictable storage behavior, and responsible ML output.

# Innovation: Graceful Degradation Under Cloud Latency

Building on these enhancements, the project further introduces a **graceful degradation mechanism** that addresses cloud latency and partial outages in a production-oriented way.

Instead of assuming that the AWS Lambda inference service is always fast and available, the frontend implements:

1. A **bounded timeout** around the classify request.  
2. An **AbortController** that cancels the request if it exceeds this limit.  
3. A clear **degraded mode** when the timeout triggers:
   - No bin recommendation is shown.
   - The UI communicates that the cloud inference service is temporarily slow or unreachable.
   - The user is guided to check local waste signage or guidelines instead.

This ensures the application fails honestly and transparently rather than hanging indefinitely or fabricating a prediction when the cloud backend is unhealthy.

## Innovation in Context

### 1. Implements a Real, Production-Grade Reliability Pattern

Cloud systems fail in partial and unpredictable ways. Any individual component (Lambda, S3, DynamoDB, API Gateway) can exhibit temporary issues such as:

- Lambda cold starts  
- Regional throttling  
- Network jitter or packet loss  
- S3 latency  
- API Gateway transient timeouts

This project adopts the cloud architecture pattern of **graceful degradation**. Instead of locking up the UI or misrepresenting the system state, the app:

- Detects cloud latency proactively  
- Cancels stuck requests  
- Continues functioning in a degraded but usable state  
- Preserves user trust  

Thus, this is an improvement over the baseline architecture.

### 2. Aligns Infrastructure Reliability With Responsible ML Behavior

The system already implements two responsible ML behaviors:

1. **Low-confidence suppression**  
   The classifier avoids giving recommendations when confidence is below a threshold.

2. **30-day retention with de-identification**  
   Images are retained for auditing, education, and system evaluation, but are stored only by hashed identifiers.

The new degraded-mode behavior extends responsible ML principles to infrastructure reliability:

- When the model is unsure → do not recommend a bin.  
- When the infrastructure is unstable or slow → also do not recommend a bin.  
- At no point does the system fabricate certainty.  
- The user is always informed about the reason no recommendation is shown.  

This produces a consistent, principled experience where both ML uncertainty and cloud uncertainty are handled symmetrically.

### 3. Explicitly Addresses Cloud Latency and Failure Modes

The system now acknowledges realistic cloud failure conditions that a naive implementation would ignore:

- **Latency risk**: Lambda startup delays could cause long response times.  
- **Availability risk**: Temporary outages could cause API calls to hang.  
- **User experience risk**: Without a timeout, users could be stuck waiting indefinitely with no feedback.  

The frontend wraps the classification request in a timeout. If the request exceeds the timeout, the controller aborts it, and the application switches into a clearly labeled degraded mode. This avoids confusing UX and provides deterministic behavior during cloud instability.

## Design Details

### Timeout and Abort Logic

The frontend uses an AbortController and an explicit timeout to cancel the classify request. This prevents infinite waiting and forces the system to surface degraded-mode UI instead of leaving the user stuck.

### Degraded Mode Behavior

When the system detects a timeout:

- No classification is shown  
- The UI states that the cloud service is temporarily unavailable  
- The user is directed to local waste guidelines  
- No guesses or fallback predictions are made  

This behavior ensures:
- Transparency  
- Predictability  
- High trust  
- No misleading recommendations