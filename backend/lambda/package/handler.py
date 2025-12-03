import os
import json
import base64
import uuid
from io import BytesIO

import boto3
from PIL import Image

S3_BUCKET_NAME = os.environ.get("S3_BUCKET_NAME")
DDB_TABLE_NAME = os.environ.get("DDB_TABLE_NAME")
CONFIDENCE_THRESHOLD = float(os.environ.get("CONFIDENCE_THRESHOLD", "0.6"))

s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(DDB_TABLE_NAME)

# Globals for model
INTERPRETER = None
INPUT_DETAILS = None
OUTPUT_DETAILS = None
LABELS = None


def _load_model():
    """
    Lazily load the TFLite model and labels.
    Import numpy and tflite_runtime only after changing cwd so numpy
    doesn't think we're in its source directory.
    """
    global INTERPRETER, INPUT_DETAILS, OUTPUT_DETAILS, LABELS

    if INTERPRETER is not None:
        return

    # Move out of /var/task (where the numpy source tree lives)
    os.chdir("/tmp")

    # Import heavy deps only now
    import numpy as np  # noqa: F401
    from tflite_runtime.interpreter import Interpreter

    model_path = os.path.join("/var/task", "model.tflite")
    INTERPRETER = Interpreter(model_path=model_path)
    INTERPRETER.allocate_tensors()

    INPUT_DETAILS = INTERPRETER.get_input_details()
    OUTPUT_DETAILS = INTERPRETER.get_output_details()

    labels_path = os.path.join("/var/task", "labels.txt")
    with open(labels_path, "r") as f:
        LABELS = [line.strip() for line in f.readlines()]


def _predict(image_bytes: bytes):
    """Run the TFLite model on the given image bytes."""
    global LABELS, INTERPRETER, INPUT_DETAILS, OUTPUT_DETAILS

    _load_model()

    import numpy as np  # local import, after cwd change

    img = Image.open(BytesIO(image_bytes)).convert("RGB")

    # Use the model's expected input shape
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
    # Parse body from API Gateway or direct test
    body = event.get("body")
    if isinstance(body, str):
        body = json.loads(body)

    image_b64 = body.get("image_base64")
    if not image_b64:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": "image_base64 is required"})
        }

    image_bytes = base64.b64decode(image_b64)

    # Generate ID and S3 key
    item_id = str(uuid.uuid4())
    s3_key = f"uploads/{item_id}.jpg"

    # Put image in S3
    s3.put_object(Bucket=S3_BUCKET_NAME, Key=s3_key, Body=image_bytes)

    # Run prediction
    label, confidence = _predict(image_bytes)

    flagged_low_conf = confidence < CONFIDENCE_THRESHOLD

    # Log to DynamoDB
    table.put_item(
        Item={
            "id": item_id,
            "label": label,
            "confidence": confidence,
            "flagged_low_conf": flagged_low_conf,
            "s3_key": s3_key,
        }
    )

    return {
        "statusCode": 200,
        "body": json.dumps(
            {
                "id": item_id,
                "label": label,
                "confidence": confidence,
                "flagged_low_conf": flagged_low_conf,
            }
        ),
    }
