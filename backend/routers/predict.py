from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from auth import get_user_id
from database import get_db
from detector import detect

from models import new_id, utc_now
from routers.classes import get_class_or_404
from routers.datasets import get_dataset_or_404
from routers.images import get_image_or_404

from schemas import PredictionRequest, AnnotationOut
from storage import read_file

router = APIRouter(tags=["predict"])

@router.post("/images/{image_id}/predict", response_model=list[AnnotationOut])
def predict(image_id: str, body: PredictionRequest, db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    image = get_image_or_404(db, image_id, user_id)
    label_class = get_class_or_404(db, body.class_id, user_id)

    dataset = get_dataset_or_404(db, image.dataset_id, user_id)

    if label_class.project_id != dataset.project_id:
        raise HTTPException(status_code=400, detail="That label class is not in this image's project.")

    image_bytes = read_file(image.storage_path)
    # What to look for: the typed prompt, or else the class name ("nucleus")
    text = body.prompt.strip() if body.prompt and body.prompt.strip() else label_class.name
    exemplars = []
    for box in body.exemplars:
        exemplars.append((box.x, box.y, box.x + box.width, box.y + box.height))   # x, y, w, h → x1, y1, x2, y2

    detections = detect(image_bytes, text, exemplars)
       
    
    now = utc_now()
    suggestions = []
    for detection in detections:
        suggestion = AnnotationOut.model_validate({
            "id": new_id(),
            "image_id": image_id,
            "class_id": body.class_id,
            "geometry": detection["geometry"],
            "source": "ai",
            "confidence": detection["confidence"],
            "status": "pending",
            "created_at": now,
            "updated_at": now,
        })
        suggestions.append(suggestion)
    return suggestions

