#!/usr/bin/env bash
set -euo pipefail

# Single-file smoke test for Trash Sorter backend.
# Sends ONE sample image as JSON: {"image_base64": "..."} which matches lambda_handler.
#
# Usage (from repo root in Git Bash):
#   cp .env.example .env   # then set TRASH_API_URL
#   chmod +x scripts/smoke_test.sh
#   ./scripts/smoke_test.sh

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"

# Load .env if present
if [ -f ".env" ]; then
  # shellcheck disable=SC2046
  export $(grep -v '^#' .env | xargs)
fi

if [ -z "${TRASH_API_URL:-}" ]; then
  echo "ERROR: TRASH_API_URL is not set."
  echo "       Copy .env.example to .env and set TRASH_API_URL to your classify endpoint."
  exit 1
fi

# Adjust this to one real image you have
SAMPLE_IMAGE="tests/images_trash/trash1.png"

if [ ! -f "${SAMPLE_IMAGE}" ]; then
  echo "ERROR: sample image not found at ${SAMPLE_IMAGE}"
  echo "       Update SAMPLE_IMAGE in scripts/smoke_test.sh to point to a real demo image."
  exit 1
fi

echo "==> Smoke test: sending ${SAMPLE_IMAGE} to ${TRASH_API_URL}"

TMP_RESPONSE="$(mktemp)"
TMP_JSON="$(mktemp)"

# Base64 encode image (strip newlines)
IMAGE_B64="$(base64 "${SAMPLE_IMAGE}" | tr -d '\n')"

# Write JSON payload to a temp file so we do not hit Windows arg length limits
printf '{"image_base64":"%s"}' "${IMAGE_B64}" > "${TMP_JSON}"

HTTP_CODE=$(curl -s -o "${TMP_RESPONSE}" -w "%{http_code}" \
  -X POST \
  -H "Content-Type: application/json" \
  --data "@${TMP_JSON}" \
  "${TRASH_API_URL}")

echo "HTTP status: ${HTTP_CODE}"
echo "Response body:"
cat "${TMP_RESPONSE}"
echo

rm -f "${TMP_JSON}"

if [ "${HTTP_CODE}" != "200" ]; then
  echo "SMOKE TEST: FAIL (non-200 HTTP status)"
  rm -f "${TMP_RESPONSE}"
  exit 1
fi

# Light sanity check: look for label in JSON
if grep -qi '"label"' "${TMP_RESPONSE}"; then
  echo "SMOKE TEST: PASS (classification field present)"
  rm -f "${TMP_RESPONSE}"
  exit 0
else
  echo "SMOKE TEST: FAIL (no 'label' field in response JSON)"
  rm -f "${TMP_RESPONSE}"
  exit 1
fi
