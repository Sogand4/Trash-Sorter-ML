# Trash Classifier – Capstone Project  
End-to-end system for classifying images as “trash” or “recycling” using a TensorFlow Lite model on AWS Lambda, with S3 + DynamoDB storage and a simple frontend demo.

---

## 1. Overview

This project includes:

- **Backend (AWS Lambda)**  
  Receives an image (base64), stores it in S3, runs a TFLite model, logs results in DynamoDB, and returns prediction JSON.

- **Frontend (Static HTML/JS)**  
  Lets a user upload an image and sends it to the backend API.

- **Infrastructure**  
  S3 bucket for images, DynamoDB table for prediction logs, and a Lambda Function URL or API Gateway endpoint.

All code required to run the system is included in this repository.

## 2. Backend Setup (Lambda)

Lambda uses **Python 3.9**, so your local machine must also package dependencies using Python 3.9.

### 2.1. Environment Variables (Required)

Configure these in AWS Lambda → Configuration → Environment Variables:

| Key | Value |
|----|--------|
| `S3_BUCKET_NAME` | Your bucket name |
| `DDB_TABLE_NAME` | Your DynamoDB table |
| `CONFIDENCE_THRESHOLD` | Recommended: `0.99` |

Nothing is hardcoded inside `handler.py`.

---

## 3. Deploying the Lambda

### 3.1. Create Python 3.9 Virtual Environment

```bash
cd backend/lambda
python3.9 -m venv venv39
source venv39/bin/activate
pip install --upgrade pip
```

### 3.1. Install Dependencies into package/

```bash
mkdir -p package
pip install --only-binary=:all: -r requirements.txt -t package
```

### 3.2. Copy Source Files Into package/

```bash
cp handler.py model.tflite labels.txt package/
```

### 3.3 Zip the Final Lambda Package

```bash
cd package
zip -r ../lambda-package.zip .
cd ..
```

### 3.4 Lambda Settings

Upload lambda-package.zip to Lambda (Code tab → Upload from .zip).Lambda Settings
Runtime: Python 3.9
Architecture: x86_64
Handler: handler.lambda_handler
Memory: 128 MB
Timeout: 25 seconds

## 4. AWS Resources

### 4.1. S3 Bucket (Images)

Create an S3 bucket to store uploaded images: "trash-classifier-images-<unique>"


Images will be saved under: uploads/<uuid>.jpg

### 4.2. DynamoDB Table (Prediction Logs)

Create a DynamoDB table to store predictions.

**Table name**  
`TrashClassifierPredictions`

**Keys**  
- Partition key: `id` — Type **String**  
- Sort key: `timestamp` — Type **Number**

**Example stored item:**

```json
{
  "id": "7c308294-0329-4105-877f-687f7433953b",
  "timestamp": 1764570607283,
  "label": "0 Trash",
  "confidence": 0.9999538660049438,
  "flagged_low_conf": false,
  "s3_key": "uploads/7c308294-0329-4105-877f-687f7433953b.jpg"
}
```

Lambda writes data using put_item.

## 5. Frontend Setup

### 5.1. Set API URL
Edit `frontend/app.js`:

```js
const API_URL = "https://YOUR-LAMBDA-OR-API-GATEWAY-URL";
```

Use either your Lambda Function URL or API Gateway URL.

6.2. Run Locally

```bash
cd frontend
python -m http.server 8000
```

Open:

```bash
http://localhost:8000
```

Upload an image and click “Send to API”.

## 6. Red-bar Tests

## Red-bar tests

Red-bar tests encode the system’s critical policies (deletion, residency, confidence handling, and external sinks).

They live in:

- `tests/redbar/test_s3_deletion_policy.py`
- `tests/redbar/test_data_residency_policy.py`
- `tests/redbar/test_confidence_filter_policy.py`
- `tests/redbar/test_no_external_sinks_policy.py`
- `tests/redbar/test_ui_flagged_behavior.md` (manual UI scenario)

To run the automated red-bar tests:

```bash
python -m pytest tests/redbar