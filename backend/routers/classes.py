from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from auth import get_user_id
from database import get_db
from models import LabelClass, Annotation
from routers.projects import get_project_or404
from schemas import LabelClassCreate, LabelClassOut, LabelClassUpdate


router = APIRouter(tags=["classes"])

def get_class_or_404(db: Session, class_id: str, user_id: str) -> LabelClass:
    label_class = db.get(LabelClass, class_id)
    if label_class is None:
        raise HTTPException(status_code=404, detail="Label class not Found")
    get_project_or404(db, label_class.project_id, user_id)   # 404 if it's not the user's project
    return label_class

@router.get("/projects/{project_id}/classes", response_model= list[LabelClassOut])
def list_class(project_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    get_project_or404(db, project_id, user_id)
    query = select(LabelClass).where(LabelClass.project_id == project_id).order_by(LabelClass.created_at)
    return db.scalars(query).all()


@router.post("/projects/{project_id}/classes", response_model=LabelClassOut)
def create_class(project_id: str, body: LabelClassCreate, db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    get_project_or404(db, project_id, user_id)
    label_class = LabelClass(project_id=project_id, name= body.name, color=body.color)
    db.add(label_class)
    db.commit()
    db.refresh(label_class)
    return label_class


@router.patch("/classes/{class_id}", response_model=LabelClassOut)
def update_class(class_id: str, body: LabelClassUpdate, db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    label_class = get_class_or_404(db, class_id, user_id)
    if body.name is not None:
        label_class.name = body.name
    if body.color is not None:
        label_class.color = body.color
    db.commit()
    db.refresh(label_class)
    return label_class


@router.delete("/classes/{class_id}", status_code=204)
def delete_class(class_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    label_class = get_class_or_404(db, class_id, user_id)
    in_use = db.scalars(select(Annotation).where(Annotation.class_id == class_id).limit(1)).first()
    if in_use:
        raise HTTPException(status_code=409, detail=" This class is used by an existing annotations")
    db.delete(label_class)
    db.commit()
