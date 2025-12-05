# Trash Sorter – Capstone Project  
An end-to-end ML system that classifies uploaded images as **trash**, **recycle**, or **compost** using a TensorFlow Lite model running on **AWS Lambda**.  
The system stores image bytes and metadata for **≤ 30 days**, flags **low-confidence** predictions, and exposes a simple browser-based UI for testing.

**Primary stakeholders**  
- Municipal and institutional sustainability teams wanting clearer guidance and reduced contamination.  
- General users seeking quick feedback without privacy risk.

**Empty chair**  
- The privacy-sensitive user whose photo may reveal background details. Their needs shaped strict EXIF stripping, minimal telemetry, and short (≤30-day) retention.

## 1. Overview

- **Backend (AWS Lambda)**  
  Performs image classification, strips EXIF, writes metadata to DynamoDB, and stores images in S3 (unless `no_store` is enabled).

- **Frontend (Static HTML/JS)**  
  Lets users upload images and view classification results in real time.

- **Deployment Script (Infrastructure)**  
  A single script that provisions:
  - S3 bucket with 30-day lifecycle
  - DynamoDB table
  - Lambda IAM role
  - Lambda function
  - Lambda code package upload

## 2. Prerequisites

Before deploying or running tests, install and configure the following:

### Required tools

- Python 3.9
- pip  
- AWS CLI  
- Git Bash (Windows recommended)  
- Optional: Virtual environment

### Configure AWS credentials

```bash
aws configure
```

Make sure the region matches where you want to deploy (for example, ca-central-1).

```psql
AWS Access Key ID: ****
AWS Secret Access Key: ****
Default region name: ca-central-1
Default output format: json
```
## 3. Environment Configuration

The backend and all red-bar tests read configuration values from a `.env` file.  
These values are **not secrets** but define which AWS resources your code should talk to.

Start by creating your own `.env` from the template:

```bash
cp .env.example .env
```

Fill in the fields in the file, then install support for reading .env files:

```bash
pip install python-dotenv
```

# 4. Backend Deployment

The backend (Lambda + S3 + DynamoDB + IAM role) is deployed using a single script:

```bash
chmod +x scripts/deploy_backend.sh
./scripts/deploy_backend.sh
```

This command performs the full setup:
- Builds lambda-package.zip with dependencies
- Creates (or reuses) your S3 bucket
- Applies the 30-day lifecycle deletion policy
- Creates (or reuses) your DynamoDB table with id and timestamp
- Creates the IAM execution role for Lambda
- Deploys your Lambda function and uploads the TFLite model
- Outputs all deployed resource names for reference

When it completes successfully, you will see output similar to:

```bash
Lambda:   trash-sorter-classify
Bucket:   trash-sorter-images-1
Table:    TrashSorterPredictions
```

This confirms that the backend is ready and your classifier endpoint is live.

# 5. Smoke Test (Single Request)

The smoke test verifies that your deployed backend is reachable and functioning by sending one known trash image to the `/classify` endpoint.  
It checks that the API responds with:

- HTTP 200  
- A valid JSON body containing at least `label`, `confidence`, and `id`  

### 5.1 Prerequisite  
Ensure your `.env` file includes your deployed `TRASH_API_URL`:

### 5.2 Running the Smoke Test
Run this from the repository root:

```bash
chmod +x scripts/smoke_test.sh
./scripts/smoke_test.sh
```

### 5.3 Expected Output
You should see

```bash
HTTP status: 200
Response body: { ... }
```

## 6. Demo Suite (End-to-End Verification)

The demo suite sends every curated image in `tests/` to your **live API endpoint** and verifies that the backend behaves correctly across all expected scenarios.

### 6.1 Categories Tested

| Folder | Expected Behavior |
|--------|-------------------|
| `tests/images_trash/` | Label should contain “trash”; `flagged_low_conf = false` |
| `tests/images_recycle/` | Label should contain “recycle”; `flagged_low_conf = false` |
| `tests/images_compost/` | Label should contain “compost”; `flagged_low_conf = false` |
| `tests/images_low_confidence/` | Any label allowed, but **must** have `flagged_low_conf = true` |
| `tests/images_failing_large_image/` | Request must fail safely (non-200 or `{ "error": ... }`) |

This suite acts as an end-to-end demonstration that your deployed Lambda, threshold logic, and failure behavior all work as designed.

### 6.2 Run the Demo Suite

Install the one required dependency:

```bash
pip install requests
```

Run the suite:

```bash
py -3 scripts/demo_suite.py
```

or:

```bash
python scripts/demo_suite.py
```

## 7. Frontend Setup

The frontend is a lightweight static HTML/JS client that interacts with your deployed Lambda classifier.

### 7.1 Running Locally

From the repository root:

```bash
cd frontend
python -m http.server 8000
```

Navigate to:

`http://localhost:8000`

### 7.2 Configure the API Endpoint

Configure your backend endpoint in `frontend/app.js`:

```bash
const API_URL = "YOUR-LAMBDA-FUNCTION-URL";
```

The UI supports:
- Selecting an image
- Uploading it to the classifier
- Showing label + confidence
- Displaying a clear warning state when `flagged_low_conf = true`

## 8. Red-Bar Tests

The red-bar suite enforces the system’s core guarantees:  
idempotent uploads, correct metadata behavior, EXIF stripping, low-confidence handling, retention boundaries, and safe failure modes.

All tests tied to implemented backend behavior now **pass** (green).  
Tests tied to future work — documentation checks, DR runbooks, export rules — remain **red on purpose**.

### 8.1 Install Dependencies

```bash
pip install pytest python-dotenv boto3 Pillow
```

### 8.2 Run All Red-Bar Tests

```bash
python -m pytest tests/redbar
```

Green tests confirm the system’s functional guarantees.
Red tests mark future operational and documentation tasks.

## 9. Innovation & Stretch Work

This project includes optional stretch goals beyond the base requirements; see `docs/innovation.md` for a concise overview of all innovation items explored.