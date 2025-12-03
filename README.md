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

### 4. Smoke test (single request)

The smoke test script sends one known trash image to the backend and checks that the API responds with a 200 and a JSON body containing a `label`.

It uses `tests/images_trash/trash1.png` and the `TRASH_API_URL` you configure.

1. Make sure `.env` in the repo root has your classify endpoint, following the .env.example guide.

2. From the repo root in Git Bash:

```bash
chmod +x scripts/smoke_test.sh
./scripts/smoke_test.sh
```

### 5. Demo Suite (all curated test images)

The demo suite sends **every curated image** in the repo to the classifier API and verifies expected behavior for each category.

#### Categories checked

| Folder | Expected behavior |
|--------|-------------------|
| `tests/images_trash/` | Label contains “trash”, `flagged_low_conf == false` |
| `tests/images_recycle/` | Label contains “recycle”, `flagged_low_conf == false` |
| `tests/images_compost/` | Label contains “compost”, `flagged_low_conf == false` |
| `tests/images_low_confidence/` | Any label allowed, **must** have `flagged_low_conf == true` |
| `tests/images_failing_large_image/` | Request expected to fail safely (non-200 or `{"error": ...}`) |

This suite provides clear demo evidence that the model, the low-confidence guardrail, and the safe-failure logic all work as intended.

---

#### Prerequisites

Install the only client dependency once:

```bash
pip install requests
```

Run the full demo suite

From the repo root:

```bash
py -3 scripts/demo_suite.py
```

or:

```bash
python3 scripts/demo_suite.py
```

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

See ./docs/innovation.md for information on how this project explored beyond the baseline required.