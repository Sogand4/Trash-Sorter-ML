# Trust Model

This document defines who and what is trusted in the Trash Sorter ML Web App, how sensitive data flows through the system, and what threats are mitigated by the design.

---

## 1. Actors

### End User
- Uploads an image of a waste item through the browser.
- Expects quick feedback and strong privacy guarantees.
- Does not require an account and is not authenticated.

### Frontend (Static Web App)
- Runs as a static web app (localhost during development, S3 or Amplify Hosting in deployment).
- Only communicates with the backend through HTTPS.
- Does not store images or sensitive data locally.

### Backend Services
- **API Gateway**: Public entry point for `/classify`.
- **Lambda (TF Lite inference)**: Performs classification, computes confidence, determines if the image should be flagged.
- **S3 (Image storage)**: Stores all de-identified images for up to 30 days under a region-specific bucket.
- **DynamoDB (Prediction logs)**: Stores prediction metadata only (no raw images).
- **CloudWatch**: Stores logs and metrics for monitoring and red-bar tests.

### Administrator / Maintainer
- Has IAM-based access to AWS resources.
- May access S3 for offline retraining (only low-confidence images).
- Responsible for audits, lifecycle configuration, and monitoring.

---

## 2. Assets

### Sensitive Assets
- **Uploaded images**  
  May contain personal identifiers in the background (faces, locations, reflections).
- **Prediction metadata**  
  Includes timestamps, confidence, labels.

### System Assets
- **TF Lite model file (model.tflite)**
- **Lambda environment configuration**
- **IAM roles and permissions**
- **Logs and CloudWatch metrics**

These assets require protection against unauthorized access, cross-region leakage, and excessive retention.

---

## 3. Trust Boundaries

### 3.1 User Device → AWS Boundary
- Communication occurs over HTTPS.
- The user is untrusted; uploaded images may contain arbitrary data.
- The system must sanitize input and enforce region residency.

### 3.2 Between AWS Managed Services
The following are inside a trusted AWS account boundary:
- API Gateway  
- Lambda  
- DynamoDB  
- S3  
- CloudWatch  

IAM roles and policies restrict:
- Lambda can only write images to the designated S3 bucket.
- No service can replicate buckets or tables across regions.
- No external services (ads, analytics, third parties) can see image data.

### 3.3 Administrator Boundary
- Admins can read logs and examine low-confidence images.
- Admin access is protected via AWS IAM.
- Admin privileges are not available to end users.

---

## 4. Data Flow (Summary)

1. User uploads an image through the frontend.
2. API Gateway forwards the request to Lambda.
3. Lambda:
   - Loads TF Lite model
   - Performs inference
   - Computes confidence
   - De-identifies the image and writes it to S3
   - Logs prediction metadata to DynamoDB, including whether the prediction is low-confidence (`flagged_low_conf`)
   - Sets `flagged = true` in the response when confidence is below the threshold
4. Lambda logs prediction metadata to DynamoDB (no image bytes).
5. CloudWatch stores logs/metrics.
6. S3 lifecycle rules delete all stored images automatically after 30 days.

---

## 5. Threats and Mitigations

### Threat: Data Residency Violation
**Risk:** Images or logs stored outside the user's region.  
**Mitigation:**  
- All components deployed in a single region only  
- No cross-region replication  
- Red-bar test validates all resource regions  

### Threat: Over-Retention of Images
**Risk:** Personal images stored for longer than needed.  
**Mitigation:**  
- S3 lifecycle rule deletes all objects after 30 days.  
- Telemetry alerts if any object exceeds the 30-day retention window.  
- De-identification ensures no EXIF or embedded metadata is stored with images.

### Threat: Unauthorized Access to Images
**Risk:** Access by untrusted systems or third parties.  
**Mitigation:**  
- S3 bucket is private  
- IAM restricts access to the Lambda role and admins  
- No external analytics, ad systems, or third-party sinks

### Threat: Model Misclassification in Ambiguous Cases
**Risk:** Incorrect bin recommendations due to tricky items.  
**Mitigation:**  
- Conservative fallback: when flagged, system does *not* recommend any bin  
- UI prompts user to check local signage  
- Offline retraining uses flagged images

### Threat: IAM Misconfiguration or Privilege Escalation
**Risk:** Lambda or other components gain unintended permissions.  
**Mitigation:**  
- Least-privilege IAM roles  
- No hardcoded credentials  
- All image writes restricted to a single bucket

---

## 6. Summary of Trust Model

- Only Lambda and administrators may see uploaded images. Admin review workflows focus on low-confidence (`flagged_low_conf`) samples.
- All image storage stays within a single AWS region.
- No image persists beyond 30 days.
- Logs and prediction metadata never contain raw image bytes.
- Defensive fallback prevents giving wrong bin recommendations during low-confidence classification.

