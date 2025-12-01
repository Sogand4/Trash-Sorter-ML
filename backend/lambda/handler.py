import os
import json
import base64
import uuid
import time
import io

import boto3
import numpy as np
from PIL import Image
import tflite_runtime.interpreter as tflite

s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")

BUCKET_NAME = os.environ["S3_BUCKET_NAME"]
TABLE_NAME = os.environ["DDB_TABLE_NAME"]
CONF_THRESHOLD = float(os.environ.get("CONFIDENCE_THRESHOLD", "0.6"))

table = dynamodb.Table(TABLE_NAME)

BASE_DIR = os.path.dirname(__file__)
MODEL_PATH = os.path.join(BASE_DIR, "model.tflite")
LABELS_PATH = os.path.join(BASE_DIR, "labels.txt")

with open(LABELS_PATH, "r") as f:
    LABELS = [line.strip() for line in f.readlines() if line.strip()]

interpreter = tflite.Interpreter(model_path=MODEL_PATH)
interpreter.allocate_tensors()
input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()

IMG_HEIGHT = input_details[0]["shape"][1]
IMG_WIDTH = input_details[0]["shape"][2]


def model_predict(image_bytes: bytes):
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    img = img.resize((IMG_WIDTH, IMG_HEIGHT))

    input_dtype = input_details[0]["dtype"]

    if input_dtype == np.float32:
        input_data = np.asarray(img, dtype=np.float32) / 255.0
    elif input_dtype == np.uint8:
        input_data = np.asarray(img, dtype=np.uint8)
    else:
        raise ValueError(f"Unsupported input dtype: {input_dtype}")

    input_data = np.expand_dims(input_data, axis=0)

    interpreter.set_tensor(input_details[0]["index"], input_data)
    interpreter.invoke()

    output_data = interpreter.get_tensor(output_details[0]["index"])[0]
    output_dtype = output_details[0]["dtype"]

    if output_dtype == np.uint8:
        scale, zero_point = output_details[0]["quantization"]
        probs = scale * (output_data.astype(np.float32) - zero_point)
    else:
        probs = output_data.astype(np.float32)

    class_index = int(np.argmax(probs))
    confidence = float(probs[class_index])
    label = LABELS[class_index]

    return label, confidence


def lambda_handler(event, context):
    try:
        body = event.get("body")
        if event.get("isBase64Encoded"):
            body = base64.b64decode(body).decode("utf-8")

        payload = json.loads(body)
        image_b64 = payload["image_base64"]
        image_bytes = base64.b64decode(image_b64)

        image_id = str(uuid.uuid4())
        object_key = f"uploads/{image_id}.jpg"

        s3.put_object(
            Bucket=BUCKET_NAME,
            Key=object_key,
            Body=image_bytes,
            ContentType="image/jpeg",
        )

        label, confidence = model_predict(image_bytes)
        flagged_low_conf = confidence < CONF_THRESHOLD

        now_ts = int(time.time())
        table.put_item(
            Item={
                "id": image_id,
                "timestamp": now_ts,
                "label": label,
                "confidence": confidence,
                "flagged_low_conf": flagged_low_conf,
                "s3_key": object_key,
            }
        )

        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
            },
            "body": json.dumps(
                {
                    "id": image_id,
                    "label": label,
                    "confidence": confidence,
                    "flagged_low_conf": flagged_low_conf,
                }
            ),
        }

    except Exception as e:
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
            },
            "body": json.dumps({"error": str(e)}),
        }
