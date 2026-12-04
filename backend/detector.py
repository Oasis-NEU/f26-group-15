from io import BytesIO
from threading import Lock

import numpy as np
from PIL import Image as PilImage
from ultralytics import YOLOE

# YOLOE is open-vocabulary: it finds whatever text you give it ("nucleus", "cell"),
# not only the 80 everyday classes yolo11n was trained on
MODEL_NAME = "yoloe-11s-seg.pt"   # swap for a custom-trained .pt later
MIN_CONFIDENCE = 0.25             # ignore detections YOLO is less sure about

# Loaded once when the server starts, then reused for every request
model = YOLOE(MODEL_NAME)

# set_classes changes the shared model, so two requests must not run at the same time
model_lock = Lock()


def detect(image_bytes: bytes, text: str, exemplars: list[tuple[float, float, float, float]]) -> list[dict]:
    # exemplars: boxes the user drew as (x1, y1, x2, y2) in image pixels
    picture = PilImage.open(BytesIO(image_bytes)).convert("RGB")

    with model_lock:
        if exemplars:
            # "Find more like these": the example boxes are the prompt, all one class (0)
            prompts = {"bboxes": np.array(exemplars), "cls": np.zeros(len(exemplars), dtype=int)}
            result = model.predict(picture, visual_prompts=prompts, conf=MIN_CONFIDENCE, verbose=False)[0]  # type: ignore[index]
        else:
            model.set_classes([text])    # look for this one thing
            result = model.predict(picture, conf=MIN_CONFIDENCE, verbose=False)[0]  # type: ignore[index]  # returns a list unless stream=True

    detections = []
    for box in result.boxes: #  type: ignore
        x1, y1, x2, y2 = box.xyxy[0].tolist()
        detections.append({
            "confidence": round(float(box.conf), 3),
            "geometry": {"type": "bbox", "x": x1, "y": y1, "width": x2 - x1, "height": y2 - y1},
        })
    return detections
