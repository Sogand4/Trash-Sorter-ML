import requests
import pytest

import os
from datetime import datetime, timezone, timedelta
import base64
import json
from io import BytesIO
import hashlib

import pytest

import boto3
from botocore.exceptions import ClientError
from PIL import Image
from dotenv import load_dotenv

load_dotenv()

S3_BUCKET_NAME = os.getenv("TRASH_S3_BUCKET_NAME", "trash-sorter-images-1")
DDB_TABLE_NAME = os.getenv("TRASH_DDB_TABLE_NAME", "trash_sorter_predictions")
LAMBDA_FUNCTION_NAME = os.getenv("TRASH_LAMBDA_FUNCTION_NAME")
TRASH_API_URL = os.getenv("TRASH_API_URL")

ENV_REGION = os.getenv("TRASH_AWS_REGION") or os.getenv("AWS_REGION")
session = boto3.session.Session(region_name=ENV_REGION)
DEFAULT_REGION = session.region_name or "ca-central-1"

def test_s3_deletion_within_30_days():
    """
    Red bar: user images remain in the S3 image bucket longer than 30 days.

    Harm:
      Expands the surveillance surface and contradicts the promised retention policy.

    Enforcement:
      Single S3 image bucket with a lifecycle rule that expires all objects in ≤ 30 days.
    """
    s3 = boto3.client("s3")

    try:
        paginator = s3.get_paginator("list_objects_v2")
        page_iterator = paginator.paginate(Bucket=S3_BUCKET_NAME)
    except ClientError as e:
        pytest.fail(f"Failed to list objects for bucket {S3_BUCKET_NAME}: {e}")

    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=30)

    too_old_keys: list[str] = []

    for page in page_iterator:
        contents = page.get("Contents", [])
        for obj in contents:
            last_modified = obj["LastModified"]
            key = obj["Key"]
            if last_modified < cutoff:
                too_old_keys.append(key)

    assert (
        len(too_old_keys) == 0
    ), f"Found S3 objects older than 30 days in {S3_BUCKET_NAME}: {too_old_keys}"


def test_data_residency_single_region():
    """
    Red bar: image data or prediction metadata is processed or stored outside the chosen region.

    Harm:
      Violates data residency expectations and may breach institutional or legal constraints.

    Enforcement:
      API Gateway, Lambda, S3 bucket, and DynamoDB table are all created in one explicit region
      (for example ca-central-1) with no cross-region replication.
    """
    s3 = boto3.client("s3")
    loc = s3.get_bucket_location(Bucket=S3_BUCKET_NAME)
    bucket_region = loc.get("LocationConstraint") or "us-east-1"

    ddb = boto3.client("dynamodb")
    table_desc = ddb.describe_table(TableName=DDB_TABLE_NAME)
    table_arn = table_desc["Table"]["TableArn"]
    table_region = table_arn.split(":")[3]

    regions = {bucket_region, table_region}

    if LAMBDA_FUNCTION_NAME:
        lam = boto3.client("lambda")
        fn = lam.get_function(FunctionName=LAMBDA_FUNCTION_NAME)
        fn_arn = fn["Configuration"]["FunctionArn"]
        fn_region = fn_arn.split(":")[3]
        regions.add(fn_region)

    assert (
        len(regions) == 1 and DEFAULT_REGION in regions
    ), f"Core resources are not all in the same expected region: found {regions}, expected {DEFAULT_REGION}"

def _classify_via_api(image_bytes: bytes, no_store: bool) -> dict:
    """
    Call the /classify API Gateway endpoint with the given image and no_store flag.
    Uses TRASH_API_URL from the .env file.
    """
    if not TRASH_API_URL:
        pytest.skip("TRASH_API_URL not set; cannot call classify API.")

    payload = {
        "image_base64": base64.b64encode(image_bytes).decode("ascii"),
        "no_store": no_store,
    }

    resp = requests.post(TRASH_API_URL, json=payload, timeout=15)
    assert (
        resp.status_code == 200
    ), f"Expected 200 from classify API, got {resp.status_code}: {resp.text}"

    try:
        return resp.json()
    except Exception as e:  # noqa: BLE001
        pytest.fail(f"Failed to parse JSON from classify API: {e}, body={resp.text}")

def _make_image_with_exif() -> bytes:
    """
    Helper: build a tiny JPEG with EXIF in-memory.
    """
    img = Image.new("RGB", (10, 10), color="red")
    buf = BytesIO()

    exif_dict = {271: "CameraBrand", 272: "CameraModel"}
    exif_bytes = Image.Exif()
    for k, v in exif_dict.items():
        exif_bytes[k] = v
    img.save(buf, format="JPEG", exif=exif_bytes.tobytes())
    return buf.getvalue()


def _load_exif_from_bytes(jpeg_bytes: bytes):
    img = Image.open(BytesIO(jpeg_bytes))
    exif = img.getexif()

    return dict(exif.items()) if exif else {}


def test_exif_stripped_on_write():
    """
    Red bar: EXIF or embedded metadata (e.g., GPS, device identifiers) is preserved in stored images.

    Harm:
      Leaks unnecessary personal or device information beyond what is needed for classification.

    Enforcement:
      Backend decodes the upload and re-encodes a clean RGB JPEG; only the EXIF-stripped bytes
      are written to S3 for requests where no_store = false.
    """
    original_bytes = _make_image_with_exif()
    original_exif = _load_exif_from_bytes(original_bytes)
    assert original_exif, "Test image unexpectedly has no EXIF; test setup is broken."

    resp = _classify_via_api(original_bytes, no_store=False)
    
    request_id = resp.get("id")
    assert request_id, f"Classify API did not return an 'id' field: {resp}"
    s3_key = f"uploads/{request_id}.jpg"

    s3 = boto3.client("s3")
    try:
        obj = s3.get_object(Bucket=S3_BUCKET_NAME, Key=s3_key)
    except ClientError as e:
        code = e.response["Error"]["Code"]
        pytest.fail(
            f"Expected image in S3 at {S3_BUCKET_NAME}/{s3_key} after classify API call, "
            f"but got {code}. Check that Lambda's S3_BUCKET_NAME matches TRASH_S3_BUCKET_NAME "
            f"and that it uses the 'uploads/<id>.jpg' key pattern."
        )

    stored_bytes = obj["Body"].read()
    stored_exif = _load_exif_from_bytes(stored_bytes)

    assert (
        not stored_exif
    ), f"Stored image in {S3_BUCKET_NAME}/{s3_key} still has EXIF: {stored_exif}"

def test_no_store_skips_s3_write():
    """
    Red bar: requests that opt out of storage (`no_store = true`) still lead to S3 image writes.

    Harm:
      Breaks the per-request privacy promise and undermines user trust in the opt-out control.

    Enforcement:
      Lambda checks `no_store` and skips the S3 put_object when it is true, while still logging
      prediction metadata in DynamoDB.
    """
    if not LAMBDA_FUNCTION_NAME:
        pytest.skip("LAMBDA_FUNCTION_NAME not set; cannot run no_store integration test.")

    img = Image.new("RGB", (10, 10), color="blue")
    buf = BytesIO()
    img.save(buf, format="JPEG")
    image_bytes = buf.getvalue()

    request_id = hashlib.sha256(image_bytes).hexdigest()
    s3_key = f"uploads/{request_id}.jpg"

    lam = boto3.client("lambda")
    payload = {
        "body": json.dumps(
            {
                "image_base64": base64.b64encode(image_bytes).decode("ascii"),
                "no_store": True,
            }
        )
    }
    response = lam.invoke(
        FunctionName=LAMBDA_FUNCTION_NAME,
        InvocationType="RequestResponse",
        Payload=json.dumps(payload),
    )
    if response.get("FunctionError"):
        pytest.fail(f"Lambda invocation failed: {response['FunctionError']}")

    s3 = boto3.client("s3")

    with pytest.raises(ClientError) as excinfo:
        s3.get_object(Bucket=S3_BUCKET_NAME, Key=s3_key)

    err_code = excinfo.value.response["Error"]["Code"]
    assert err_code in {
        "NoSuchKey",
        "404",
    }, f"Expected no object for no_store=True, but got error code {err_code}"


def test_no_external_sinks_for_images():
    """
    Red bar: image data or prediction logs are wired to external ad/analytics sinks or public access.

    Harm:
      Enables third parties to see user images or metadata, contradicting the no-sharing guarantee.

    Enforcement:
      S3 bucket policies forbid public access and event notifications; there are no event
      notifications or streams sending image data or prediction metadata to third-party endpoints.
    """
    s3 = boto3.client("s3")

    try:
        acl = s3.get_bucket_acl(Bucket=S3_BUCKET_NAME)
    except ClientError as e:
        pytest.fail(f"Failed to get ACL for bucket {S3_BUCKET_NAME}: {e}")

    grants = acl.get("Grants", [])
    public_grants = [
        g
        for g in grants
        if g.get("Grantee", {}).get("URI", "").endswith("/AllUsers")
        or g.get("Grantee", {}).get("URI", "").endswith("/AuthenticatedUsers")
    ]
    assert (
        not public_grants
    ), f"Bucket {S3_BUCKET_NAME} appears to have public ACL grants: {public_grants}"

    notif = s3.get_bucket_notification_configuration(Bucket=S3_BUCKET_NAME)

    has_notifications = any(
        notif.get(k) for k in ("TopicConfigurations", "QueueConfigurations", "LambdaFunctionConfigurations")
    )
    assert (
        not has_notifications
    ), f"Bucket {S3_BUCKET_NAME} has event notifications configured: {notif}"