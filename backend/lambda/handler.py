import os
import json
import base64
from io import BytesIO
from decimal import Decimal
import time
import hashlib
import logging

import boto3
from PIL import Image

S3_BUCKET_NAME = os.environ.get("S3_BUCKET_NAME")
DDB_TABLE_NAME = os.environ.get("DDB_TABLE_NAME")
CONFIDENCE_THRESHOLD = float(os.environ.get("CONFIDENCE_THRESHOLD", "0.6"))

s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(DDB_TABLE_NAME)

logger = logging.getLogger()
logger.setLevel(logging.INFO)

INTERPRETER = None
INPUT_DETAILS = None
OUTPUT_DETAILS = None
LABELS = None


def _load_model():
    global INTERPRETER, INPUT_DETAILS, OUTPUT_DETAILS, LABELS

    if INTERPRETER is not None:
        return

    os.chdir("/tmp")

    import numpy as np
    from tflite_runtime.interpreter import Interpreter

    model_path = os.path.join("/var/task", "model.tflite")
    INTERPRETER = Interpreter(model_path=model_path)
    INTERPRETER.allocate_tensors()

    INPUT_DETAILS = INTERPRETER.get_input_details()
    OUTPUT_DETAILS = INTERPRETER.get_output_details()

    labels_path = os.path.join("/var/task", "labels.txt")
    with open(labels_path, "r") as f:
        LABELS = [line.strip() for line in f.readlines()]

def strip_exif(image_bytes: bytes) -> bytes:
    with Image.open(BytesIO(image_bytes)) as img:
        rgb = img.convert("RGB")
        buf = BytesIO()

        rgb.save(buf, format="JPEG")
        return buf.getvalue()

def _predict(image_bytes: bytes):
    global LABELS, INTERPRETER, INPUT_DETAILS, OUTPUT_DETAILS

    _load_model()

    import numpy as np

    img = Image.open(BytesIO(image_bytes)).convert("RGB")

    height = INPUT_DETAILS[0]["shape"][1]
    width = INPUT_DETAILS[0]["shape"][2]
    img = img.resize((width, height))

    img_array = np.asarray(img, dtype=np.float32) / 255.0
    img_array = np.expand_dims(img_array, axis=0)

    INTERPRETER.set_tensor(INPUT_DETAILS[0]["index"], img_array)
    INTERPRETER.invoke()
    predictions = INTERPRETER.get_tensor(OUTPUT_DETAILS[0]["index"])[0]

    best_idx = int(np.argmax(predictions))
    confidence = float(predictions[best_idx])
    label = LABELS[best_idx] if LABELS and best_idx < len(LABELS) else str(best_idx)

    return label, confidence


def lambda_handler(event, context):
    body = event.get("body")
    if isinstance(body, str):
        body = json.loads(body)

    image_b64 = body.get("image_base64")
    if not image_b64:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": "image_base64 is required"})
        }

    # opt-out flag
    no_store = bool(body.get("no_store", False))

    image_bytes_original = base64.b64decode(image_b64)
    image_bytes = strip_exif(image_bytes_original)

    # hashing preserves idempotency
    request_id = hashlib.sha256(image_bytes).hexdigest()
    s3_key = f"uploads/{request_id}.jpg"

    if not no_store:
        s3.put_object(Bucket=S3_BUCKET_NAME, Key=s3_key, Body=image_bytes)

    label, confidence = _predict(image_bytes)
    flagged_low_conf = confidence < CONFIDENCE_THRESHOLD

    ts_num = int(time.time() * 1000)
    ts_ddb = Decimal(str(ts_num))

    table.put_item(
        Item={
            "id": request_id,
            "timestamp": ts_ddb,
            "label": label,
            "confidence": Decimal(str(confidence)),
            "flagged_low_conf": flagged_low_conf,
            "s3_key": None if no_store else s3_key,
            "no_store": no_store,
        }
    )

    logger.info(json.dumps({
        "event": "classification_stored",
        "id": request_id,
        "s3_key": None if no_store else s3_key,
        "label": label,
        "confidence": confidence,
        "flagged_low_conf": flagged_low_conf,
        "no_store": no_store,
        "timestamp_ms": ts_num,
    }))

    return {
        "statusCode": 200,
        "body": json.dumps(
            {
                "id": request_id,
                "timestamp": ts_num,
                "label": label,
                "confidence": confidence,
                "flagged_low_conf": flagged_low_conf,
                "no_store": no_store,
            }
        ),
    }
