from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from auth import get_user_id
from database import get_db
from models import Dataset
from routers.projects import get_project_or404
from schemas import DatasetCreate, DatasetOut

router = APIRouter(tags=["datasets"])

def get_dataset_or_404(db: Session, dataset_id:str, user_id: str) ->Dataset:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found.")
    get_project_or404(db, dataset.project_id, user_id)   # 404 if it's not the user's project
    return dataset


@router.get("/projects/{project_id}/datasets", response_model= list[DatasetOut])
def list_dataset(project_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    get_project_or404(db, project_id, user_id)
    query = select(Dataset).where(Dataset.project_id == project_id).order_by(Dataset.created_at)
    return db.scalars(query).all()


@router.post("/projects/{project_id}/datasets", response_model=DatasetOut)
def create_dataset(project_id: str, body: DatasetCreate, db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    get_project_or404(db, project_id, user_id)
    dataset = Dataset(project_id=project_id, name= body.name)
    db.add(dataset)
    db.commit()
    db.refresh(dataset)
    return dataset


@router.get("/datasets/{dataset_id}", response_model=DatasetOut)
def get_dataset(dataset_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    return get_dataset_or_404(db, dataset_id, user_id)


@router.delete("/datasets/{dataset_id}", status_code=204)
def delete_datset(dataset_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    dataset = get_dataset_or_404(db, dataset_id, user_id)
    db.delete(dataset)
    db.commit()
