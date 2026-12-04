from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from auth import get_user_id
from database import get_db
from models import Project
from schemas import ProjectCreate, ProjectOut

router = APIRouter(prefix="/projects", tags=["projects"])

def get_project_or404(db: Session, project_id: str, user_id: str) -> Project:
    project = db.get(Project, project_id)
    # Someone else's project gets the same 404 as a missing one, so ids don't leak
    if project is None or project.owner_id != user_id:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


@router.get("", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    query = select(Project).where(Project.owner_id == user_id).order_by(Project.created_at.desc())
    return db.scalars(query).all()


@router.post("", response_model=ProjectOut)
def create_project(body: ProjectCreate, db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    project = Project(name=body.name, description=body.description, owner_id=user_id)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: str, db:Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    return get_project_or404(db, project_id, user_id)


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    project = get_project_or404(db, project_id, user_id)

    for dataset in project.datasets:
        db.delete(dataset)

    db.flush()
    
    db.delete(project)
    db.commit()
