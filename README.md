# Trash Sorter – Capstone Project  
End-to-end ML system that classifies uploaded images as **trash**, **recycle**, or **compost** using a TensorFlow Lite model deployed on AWS Lambda.  
All predictions and images are stored for **30 days** in S3 and DynamoDB, with low-confidence items flagged for UI warning.

---

## 1. Overview

This repository contains:

- **Backend (AWS Lambda)**  
  Classifies images, stores them in S3, writes prediction logs to DynamoDB.

- **Frontend (Static HTML/JS)**  
  Upload an image from the browser and view model results.

- **Infrastructure (Deploy Script)**  
  A single script that sets up:
  - S3 bucket with 30-day lifecycle  
  - DynamoDB table  
  - IAM role  
  - Lambda function  
  - Lambda code upload  

---

## 2. Prerequisites

You must have:

- **AWS CLI** installed  
- **Git Bash** on Windows (recommended for running the script)
- AWS credentials configured:

```bash
aws configure
```

## 3. Backend Deployment (One-Command Setup)

The backend is deployed using the script:

```bash
scripts/deploy_backend.sh
```

### 3.1 Make the script executable

Run this in Git Bash:

```bash
chmod +x scripts/deploy_backend.sh
```

### 3.2 Deploy everything

```bash
./scripts/deploy_backend.sh
```

The script automatically:

Creates (or reuses) the S3 bucket

Applies the 30-day deletion lifecycle rule

Creates (or reuses) the DynamoDB table

Creates (or reuses) the Lambda IAM role

Builds lambda-package.zip

Uploads and updates your Lambda function code

After completion, the console will print:
s
```bash
Lambda:   trash-sorter-classify
Bucket:   trash-sorter-images-1
Table:    TrashSorterPredictions
```

## 4. Backend Environment Variables

The deployment script automatically sets the required Lambda environment variables:

| Variable | Purpose |
|---------|----------|
| `IMAGE_BUCKET_NAME` | Where uploaded images are stored |
| `PREDICTIONS_TABLE_NAME` | DynamoDB table for prediction logs |

You do **not** need to configure these manually.

An `.env.example` file is included for local smoke tests (optional).

---

## 5. Smoke Test (Optional, Recommended)

After deploying the backend, you can verify the Lambda works before opening the UI.

### 5.1 Run the smoke test script

From the project root in **Git Bash**:

```bash
chmod +x scripts/smoke_test.sh
./scripts/smoke_test.sh
```

This script:

Sends a sample image to your Lambda Function URL

Checks for a valid JSON prediction

Confirms the backend is reachable and healthy

If successful, the script prints a clear pass message.

### 6. Frontend Setup

To run the frontend locally:

```bash
cd frontend
python -m http.server 8000
```

Visit:

```bash
http://localhost:8000
```

Configure your backend endpoint in frontend/app.js:

```bash
const API_URL = "YOUR-LAMBDA-FUNCTION-URL";
```

Upload any image to view the predicted classification and confidence score.

### 7. Red-Bar Tests

Critical policies (deletion, residency, confidence handling, and no external sinks) are captured under:

```bash
tests/redbar/
  test_s3_deletion_policy.py
  test_data_residency_policy.py
  test_confidence_filter_policy.py
  test_no_external_sinks_policy.py
  test_ui_flagged_behavior.md   # manual scenario
```

Run automated red-bar tests:

```bash
python -m pytest tests/redbar
```