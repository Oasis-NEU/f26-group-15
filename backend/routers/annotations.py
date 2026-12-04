from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, delete

from sqlalchemy.orm import Session

from auth import get_user_id
from database import get_db
from models import Annotation, LabelClass
from routers.images import get_image_or_404
from routers.datasets import get_dataset_or_404
from schemas import AnnotationOut, AnnotationsSave 

router = APIRouter(tags=["annotations"])


@router.get("/images/{image_id}/annotations", response_model= list[AnnotationOut])
def list_annotations(image_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    get_image_or_404(db, image_id, user_id)
    query = select(Annotation).where(Annotation.image_id == image_id).order_by(Annotation.created_at)
    return db.scalars(query).all()


 

@router.put("/images/{image_id}/annotations", response_model=list[AnnotationOut])
def save_annotations(image_id: str, body: AnnotationsSave, db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    image = get_image_or_404(db, image_id, user_id)

    # Every class_id must belong to this image's project
    dataset = get_dataset_or_404(db, image.dataset_id, user_id)
    class_query = select(LabelClass.id).where(LabelClass.project_id == dataset.project_id)
    valid_class_ids = set(db.scalars(class_query).all())
    for item in body.annotations:
        if item.class_id not in valid_class_ids:
            raise HTTPException(status_code=400, detail="An annotation uses a label class that is not in this project.")

    # Replace the whole set: delete the old rows, insert the new list (one transaction)
    db.execute(delete(Annotation).where(Annotation.image_id == image_id))

    saved = []
    for item in body.annotations:
        annotation = Annotation(
            id=item.id,
            image_id=image_id,                       # from the URL, not the body
            class_id=item.class_id,
            geometry=item.geometry.model_dump(),     # Pydantic object → plain dict for the JSON column
            source=item.source,
            confidence=item.confidence,
            status=item.status,
            created_at=item.created_at,
            updated_at=item.updated_at,
        )
        db.add(annotation)
        saved.append(annotation)

    # The first save with labels moves the image from "unlabeled" to "in_progress"
    if image.status == "unlabeled" and len(body.annotations) > 0:
        image.status = "in_progress"

    db.commit()
    return saved

