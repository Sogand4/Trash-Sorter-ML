#!/usr/bin/env bash
set -euo pipefail

# From-scratch deploy script for Trash Sorter backend.
# Prereqs:
#   * aws CLI configured (aws configure)
#   * Permission to create S3, DynamoDB, IAM roles, and Lambda
#
# Usage (from repo root):
#   ./scripts/deploy_backend.sh
#

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LAMBDA_DIR="${REPO_ROOT}/backend/lambda"
cd "${LAMBDA_DIR}"

AWS_REGION="${AWS_REGION:-ca-central-1}"
ACCOUNT_ID="$(aws sts get-caller-identity --query Account --output text)"

# Resource names (can be overridden via env vars)
BUCKET_NAME="${IMAGE_BUCKET_NAME:-trash-sorter-images-1}"
TABLE_NAME="${PREDICTIONS_TABLE_NAME:-TrashSorterPredictions}"
LAMBDA_NAME="${LAMBDA_NAME:-trash-sorter-classify}"
LAMBDA_ROLE_NAME="${LAMBDA_ROLE_NAME:-trash-sorter-lambda-role}"
ZIP_FILE="lambda-package.zip"

echo "Region:        ${AWS_REGION}"
echo "Account ID:    ${ACCOUNT_ID}"
echo "Bucket:        ${BUCKET_NAME}"
echo "DynamoDB:      ${TABLE_NAME}"
echo "Lambda:        ${LAMBDA_NAME}"
echo "Lambda Role:   ${LAMBDA_ROLE_NAME}"
echo

# Create S3 bucket (if needed) and set 30-day lifecycle
echo "==> Ensuring S3 bucket exists..."

if ! aws s3api head-bucket --bucket "${BUCKET_NAME}" 2>/dev/null; then
  if [ "${AWS_REGION}" = "us-east-1" ]; then
    aws s3api create-bucket \
      --bucket "${BUCKET_NAME}" \
      --region "${AWS_REGION}"
  else
    aws s3api create-bucket \
      --bucket "${BUCKET_NAME}" \
      --region "${AWS_REGION}" \
      --create-bucket-configuration "LocationConstraint=${AWS_REGION}"
  fi
  echo "Created bucket ${BUCKET_NAME}"
else
  echo "Bucket ${BUCKET_NAME} already exists."
fi

echo "==> Applying 30-day lifecycle rule to bucket..."
aws s3api put-bucket-lifecycle-configuration \
  --bucket "${BUCKET_NAME}" \
  --lifecycle-configuration '{
    "Rules": [
      {
        "ID": "DeleteObjectsAfter30Days",
        "Status": "Enabled",
        "Filter": { "Prefix": "" },
        "Expiration": { "Days": 30 }
      }
    ]
  }'

# Create DynamoDB table (if needed)
echo "==> Ensuring DynamoDB table exists..."
if ! aws dynamodb describe-table \
  --table-name "${TABLE_NAME}" \
  --region "${AWS_REGION}" >/dev/null 2>&1; then

  aws dynamodb create-table \
    --table-name "${TABLE_NAME}" \
    --attribute-definitions AttributeName=id,AttributeType=S \
    --key-schema AttributeName=id,KeyType=HASH \
    --billing-mode PAY_PER_REQUEST \
    --region "${AWS_REGION}"

  echo "Created DynamoDB table ${TABLE_NAME}, waiting for ACTIVE..."
  aws dynamodb wait table-exists \
    --table-name "${TABLE_NAME}" \
    --region "${AWS_REGION}"
else
  echo "Table ${TABLE_NAME} already exists."
fi

# 3) Create IAM role for Lambda (if needed)
echo "==> Ensuring IAM role exists..."
ROLE_ARN="arn:aws:iam::${ACCOUNT_ID}:role/${LAMBDA_ROLE_NAME}"

if ! aws iam get-role --role-name "${LAMBDA_ROLE_NAME}" >/dev/null 2>&1; then
  aws iam create-role \
    --role-name "${LAMBDA_ROLE_NAME}" \
    --assume-role-policy-document '{
      "Version": "2012-10-17",
      "Statement": [
        {
          "Effect": "Allow",
          "Principal": { "Service": "lambda.amazonaws.com" },
          "Action": "sts:AssumeRole"
        }
      ]
    }'
  echo "Created IAM role ${LAMBDA_ROLE_NAME}"

  aws iam attach-role-policy \
    --role-name "${LAMBDA_ROLE_NAME}" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole

  # Inline policy: allow S3 + DynamoDB access
  aws iam put-role-policy \
    --role-name "${LAMBDA_ROLE_NAME}" \
    --policy-name "trash-sorter-access" \
    --policy-document "{
      \"Version\": \"2012-10-17\",
      \"Statement\": [
        {
          \"Effect\": \"Allow\",
          \"Action\": [
            \"s3:PutObject\",
            \"s3:GetObject\",
            \"s3:ListBucket\"
          ],
          \"Resource\": [
            \"arn:aws:s3:::${BUCKET_NAME}\",
            \"arn:aws:s3:::${BUCKET_NAME}/*\"
          ]
        },
        {
          \"Effect\": \"Allow\",
          \"Action\": [
            \"dynamodb:PutItem\",
            \"dynamodb:DescribeTable\"
          ],
          \"Resource\": \"arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/${TABLE_NAME}\"
        }
      ]
    }"
else
  echo "IAM role ${LAMBDA_ROLE_NAME} already exists."
fi

# 4) Build Lambda zip
echo "==> Building Lambda package..."
rm -f "${ZIP_FILE}"

# Try native zip first (e.g., on Linux), otherwise fall back to Python zipfile on Windows
if command -v zip >/dev/null 2>&1; then
  # Zip dependencies so they land at root of the zip
  if [ -d "package" ]; then
    pushd package >/dev/null
    zip -r "../${ZIP_FILE}" . >/dev/null
    popd >/dev/null
  fi

  # Add our own code + model + labels at root of the zip
  zip -j "${ZIP_FILE}" handler.py model.tflite labels.txt requirements.txt >/dev/null
else
  # Fallback: use Python's zipfile module via Windows launcher (py -3)
  py -3 << 'EOF'
import os
import zipfile

zip_name = "lambda-package.zip"
root_files = ["handler.py", "model.tflite", "labels.txt", "requirements.txt"]
package_dir = "package"

with zipfile.ZipFile(zip_name, "w", zipfile.ZIP_DEFLATED) as zf:
    # Add dependencies: contents of package/ at zip root
    if os.path.isdir(package_dir):
        for folder, _, filenames in os.walk(package_dir):
            for name in filenames:
                full_path = os.path.join(folder, name)
                # arcname trims off the leading "package/" so deps live at /var/task
                arcname = os.path.relpath(full_path, package_dir)
                zf.write(full_path, arcname)

    # Add our own code + model + labels at root
    for f in root_files:
        if os.path.exists(f):
            zf.write(f, os.path.basename(f))
EOF
fi

echo "Created ${ZIP_FILE}"

# Create or update Lambda function
echo "==> Deploying Lambda function..."
if aws lambda get-function \
  --function-name "${LAMBDA_NAME}" \
  --region "${AWS_REGION}" >/dev/null 2>&1; then

  echo "Lambda ${LAMBDA_NAME} exists, updating code..."
  aws lambda update-function-code \
    --function-name "${LAMBDA_NAME}" \
    --zip-file "fileb://${ZIP_FILE}" \
    --region "${AWS_REGION}" >/dev/null
else
# Sets confidence threshold to 0.99 for demonstration purposes
  echo "Lambda ${LAMBDA_NAME} does not exist, creating..."
  aws lambda create-function \
    --function-name "${LAMBDA_NAME}" \
    --runtime python3.11 \
    --role "${ROLE_ARN}" \
    --handler handler.lambda_handler \
    --timeout 25 \
    --memory-size 128 \
    --zip-file "fileb://${ZIP_FILE}" \
    --environment "Variables={S3_BUCKET_NAME=${BUCKET_NAME},DDB_TABLE_NAME=${TABLE_NAME},CONFIDENCE_THRESHOLD=0.99}" \
    --region "${AWS_REGION}" >/dev/null
fi

echo "==> Done."
echo "Lambda:   ${LAMBDA_NAME}"
echo "Bucket:   ${BUCKET_NAME}"
echo "Table:    ${TABLE_NAME}"