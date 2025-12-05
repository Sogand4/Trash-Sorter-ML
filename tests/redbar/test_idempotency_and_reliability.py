import os
import json
import base64
import hashlib
from io import BytesIO
from pathlib import Path

import boto3
from boto3.dynamodb.conditions import Key
import pytest
from botocore.exceptions import ClientError
from decimal import Decimal
from dotenv import load_dotenv
from PIL import Image
import urllib.request
import urllib.error

load_dotenv()

REPO_ROOT = Path(__file__).resolve().parents[2]
HANDLER_PATH = REPO_ROOT / "backend" / "lambda" / "handler.py"

S3_BUCKET_NAME = os.getenv("TRASH_S3_BUCKET_NAME", "trash-sorter-images-1")
DDB_TABLE_NAME = os.getenv("TRASH_DDB_TABLE_NAME", "TrashSorterPredictions")
LAMBDA_FUNCTION_NAME = os.getenv("TRASH_LAMBDA_FUNCTION_NAME")
TRASH_API_URL = os.getenv("TRASH_API_URL")

ENV_REGION = os.getenv("TRASH_AWS_REGION") or os.getenv("AWS_REGION")
session = boto3.session.Session(region_name=ENV_REGION)
DEFAULT_REGION = session.region_name or "ca-central-1"

def _read_file(path: Path) -> str:
    assert path.exists(), f"Expected file at {path}, but it does not exist."
    return path.read_text(encoding="utf-8")


def _make_test_image_bytes() -> bytes:
    img = Image.new("RGB", (16, 16), (123, 222, 45))
    buf = BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def _classify_via_api(image_bytes: bytes, no_store: bool = False) -> dict:
    if not TRASH_API_URL:
        pytest.skip("TRASH_API_URL not set; cannot exercise end-to-end API.")
    payload = {
        "image_base64": base64.b64encode(image_bytes).decode("ascii"),
        "no_store": no_store,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        TRASH_API_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.URLError as e:
        pytest.fail(f"Failed to call classify API at {TRASH_API_URL}: {e}")
    try:
        parsed = json.loads(body)
    except json.JSONDecodeError as e:
        pytest.fail(f"Non-JSON response from classify API: {e}; body={body!r}")
    return parsed


def test_retry_single_image_one_object():
    """
    Red bar: retries for the same image create multiple stored objects instead of a
    single idempotent record.

    Harm:
      The same logical image would fan out into many S3 keys, inflating storage
      costs and breaking auditability of request_id → object mappings. Operators
      would not be able to reason about “one image = one object” when investigating
      incidents.

    Enforcement:
      The SHA-256 of the image bytes is used as a stable request_id and S3 prefix,
      and retries must still result in exactly one S3 object for that prefix.
    """
    img_bytes = _make_test_image_bytes()
    request_id = hashlib.sha256(img_bytes).hexdigest()
    s3_key_prefix = f"uploads/{request_id}"

    resp1 = _classify_via_api(img_bytes, no_store=False)
    resp2 = _classify_via_api(img_bytes, no_store=False)

    assert resp1.get("id") == request_id
    assert resp2.get("id") == request_id

    s3 = boto3.client("s3")
    paginator = s3.get_paginator("list_objects_v2")
    try:
        pages = paginator.paginate(Bucket=S3_BUCKET_NAME, Prefix=s3_key_prefix)
    except ClientError as e:
        pytest.fail(f"Failed to list objects in {S3_BUCKET_NAME}: {e}")

    keys = []
    for page in pages:
        for obj in page.get("Contents", []):
            keys.append(obj["Key"])

    assert keys, f"No S3 objects found for prefix {s3_key_prefix!r} after classify calls."

    unique_keys = sorted(set(keys))
    assert len(unique_keys) == 1, (
        f"Expected exactly one S3 object for prefix {s3_key_prefix!r}, "
        f"found {len(unique_keys)}: {unique_keys}"
    )
    key = unique_keys[0]
    assert key.startswith(s3_key_prefix), f"Unexpected key {key!r} for request_id {request_id!r}"

    ddb = boto3.resource("dynamodb")
    table = ddb.Table(DDB_TABLE_NAME)

    try:
        query_resp = table.query(
            KeyConditionExpression=Key("id").eq(request_id),
            Limit=10,
            ScanIndexForward=False,
        )
    except ClientError as e:
        pytest.fail(f"Failed to query DynamoDB for id={request_id!r}: {e}")

    items = query_resp.get("Items", [])
    assert items, f"No DynamoDB items found for id={request_id!r}"

    for it in items:
        assert it.get("id") == request_id
        assert "timestamp" in it
        assert isinstance(it["timestamp"], (int, float, Decimal))


def test_metadata_stability_on_retry():
    """
    Red bar: retries for the same image produce divergent classification metadata
    between API responses and DynamoDB records.

    Harm:
      If label, confidence, or low-confidence flags drift across retries or between
      the API and DynamoDB, audits and aggregate reports become unreliable. It
      becomes unclear which version of the truth to trust when investigating
      user complaints or export correctness.

    Enforcement:
      For a given request_id, the latest DynamoDB item must match the API’s
      returned label, confidence, flagged_low_conf, and storage behaviour
      (including s3_key when applicable).
    """
    img_bytes = _make_test_image_bytes()
    resp1 = _classify_via_api(img_bytes, no_store=False)
    resp2 = _classify_via_api(img_bytes, no_store=False)

    request_id = resp2.get("id")
    assert request_id, "API response did not include an id field."
    assert resp1.get("id") == resp2.get("id"), "Retries returned different ids for the same image."

    ddb = boto3.resource("dynamodb")
    table = ddb.Table(DDB_TABLE_NAME)

    try:
        query_resp = table.query(
            KeyConditionExpression=Key("id").eq(request_id),
            Limit=20,
            ScanIndexForward=False,
        )
    except ClientError as e:
        pytest.fail(f"Failed to query DynamoDB for id={request_id!r}: {e}")

    items = query_resp.get("Items", [])
    assert items, f"No DynamoDB items found for id={request_id!r}"

    latest = max(items, key=lambda it: int(it["timestamp"]))

    assert latest.get("id") == request_id
    assert "label" in latest
    assert "confidence" in latest
    assert "flagged_low_conf" in latest
    assert "no_store" in latest
    assert "s3_key" in latest

    assert latest["no_store"] is False
    assert isinstance(latest["label"], str)

    item_conf = float(latest["confidence"])
    api_conf = float(resp2["confidence"])
    assert item_conf == pytest.approx(api_conf, rel=1e-6), (
        f"Confidence in DynamoDB ({item_conf}) does not match API response ({api_conf})."
    )

    assert latest["flagged_low_conf"] == resp2["flagged_low_conf"], (
        f"flagged_low_conf in DynamoDB ({latest['flagged_low_conf']}) does not match "
        f"API response ({resp2['flagged_low_conf']})."
    )

    if not resp2["flagged_low_conf"]:
        assert isinstance(latest["s3_key"], str) and latest["s3_key"].startswith("uploads/"), (
            f"s3_key in DynamoDB is unexpected: {latest['s3_key']!r}"
        )

def test_dr_degrade_safely_documented():
    """
    Red bar: disaster recovery and operations docs do not describe a safe degradation mode.

    Harm:
      During partial outages, operators may keep serving half-broken behaviour, leading to
      partial writes, corrupted logs, or misleading responses.

    Enforcement:
      DR / operations runbooks explicitly describe how to disable /classify, return stable
      error JSON, and avoid partial writes when core dependencies are unhealthy.
    """
    pytest.fail(
        "Safe degradation behaviour is not documented or tested. "
        "Operators may improvise during outages and violate reliability guarantees."
    )

def test_logs_include_request_id():
    """
    Red bar: classification logs and responses do not consistently include request_id.

    Harm:
      Makes it impossible to correlate retries or trace a single logical image across
      S3, DynamoDB, and CloudWatch logs.

    Enforcement:
      Lambda includes the SHA-256-based request_id in structured logs and returns it
      in every successful API response.
    """
    src = _read_file(HANDLER_PATH)
    assert "logger = logging.getLogger()" in src, "Handler does not appear to configure a logger."
    assert '"id": request_id' in src, (
        "Handler logging does not appear to include the request_id field; "
        "retries may be hard to correlate in logs."
    )
    assert '"id": request_id,' in src, (
        "Handler response body does not appear to include id=request_id; "
        "clients may be unable to correlate responses with stored objects."
    )


def test_dr_retry_idempotency_preserved():
    """
    Red bar: disaster recovery procedures do not require verifying idempotency after restore.

    Harm:
      After restoring buckets or tables, retries of the same image may no longer map
      to the same S3 key or DynamoDB row, silently breaking idempotent behaviour.

    Enforcement:
      DR runbook explicitly calls out verification of the request_id → object and
      request_id → DynamoDB mapping as part of post-restore checks.
    """
    pytest.fail(
        "DR documentation does not appear to preserve idempotent behaviour. "
        "request_id mappings after restore may be inconsistent."
    )