from io import BytesIO

from PIL import Image as PilImage
from ultralytics import YOLO

MODEL_NAME = "yolo11n.pt"     # swap for a custom-trained .pt later
MIN_CONFIDENCE = 0.25         # ignore detections YOLO is less sure about

# Loaded once when the server starts, then reused for every request
model = YOLO(MODEL_NAME)


def matches_prompt(class_name: str, prompt: str | None) -> bool:
    if not prompt:
        return True           # no prompt: keep every detection
    prompt = prompt.lower().strip()
    # "person" matches "person"; "a person walking" also matches "person"
    return prompt in class_name or class_name in prompt


def detect(image_bytes: bytes, prompt: str | None) -> list[dict]:
    picture = PilImage.open(BytesIO(image_bytes)).convert("RGB")
    result = model.predict(picture, conf=MIN_CONFIDENCE, verbose=False)[0]  # type: ignore[index]  # returns a list unless stream=True

    detections = []
    for box in result.boxes: #  type: ignore
        class_name = result.names[int(box.cls)] # type: ignore
        if not matches_prompt(class_name, prompt):
            continue

        x1, y1, x2, y2 = box.xyxy[0].tolist()
        detections.append({
            "class_name": class_name,
            "confidence": round(float(box.conf), 3),
            "geometry": {"type": "bbox", "x": x1, "y": y1, "width": x2 - x1, "height": y2 - y1},
        })
    return detections