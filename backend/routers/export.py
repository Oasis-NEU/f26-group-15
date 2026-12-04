import json
from typing import Literal

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from auth import get_user_id
from database import get_db
from exporters import to_coco, to_yolo_text
from models import Annotation, Image, LabelClass
from routers.datasets import get_dataset_or_404
from routers.images import to_image_out
from schemas import AnnotationOut, LabelClassOut

router = APIRouter(tags=["export"])


@router.get("/datasets/{dataset_id}/export")
def export_dataset(dataset_id: str, format: Literal["coco", "yolo", "json"], db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    dataset = get_dataset_or_404(db, dataset_id, user_id)

    class_query = select(LabelClass).where(LabelClass.project_id == dataset.project_id).order_by(LabelClass.created_at)
    classes = db.scalars(class_query).all()

    image_query = select(Image).where(Image.dataset_id == dataset_id).order_by(Image.created_at)
    images = db.scalars(image_query).all()

    image_ids = []

    for img in images:
        image_ids.append(img.id)
    
        # Only accepted annotations belong in a dataset; pending suggestions are skipped
    annotation_query = (
        select(Annotation)
        .where(Annotation.image_id.in_(image_ids), Annotation.status == "accepted")
        .order_by(Annotation.created_at)
    )


    annotations = db.scalars(annotation_query).all()

    if format == "coco":
        content = json.dumps(to_coco(images, classes, annotations), indent=2)
        return Response(content=content, media_type="application/json")

    if format == "yolo":
        return Response(content=to_yolo_text(images, classes, annotations), media_type="text/plain")

    

# format == "json": our own schema, grouped by image
    classes_data = []
    for label_class in classes:
        classes_data.append(LabelClassOut.model_validate(label_class).model_dump(mode="json"))

    images_data = []
    for image in images:
        image_data = to_image_out(image).model_dump(mode="json")
        image_data["annotations"] = []
        for annotation in annotations:
            if annotation.image_id == image.id:
                image_data["annotations"].append(AnnotationOut.model_validate(annotation).model_dump(mode="json"))
        images_data.append(image_data)

    content = json.dumps({"format": "labelai/v1", "classes": classes_data, "images": images_data}, indent=2)
    return Response(content=content, media_type="application/json")

