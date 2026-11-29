from fastapi import Depends, FastAPI
from sqlalchemy.orm import Session
from sqlalchemy import text
from database import get_db
import models 
from database import Base, engine
from routers import projects, classes, datasets, images, annotations, predict, export
from fastapi.middleware.cors import CORSMiddleware
from config import FRONTEND_ORIGIN
Base.metadata.create_all(bind=engine)

from auth import get_current_user
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_methods=["*"],
    allow_headers=["*"]
)
protected = [Depends(get_current_user)]

app.include_router(projects.router, dependencies=protected)
app.include_router(classes.router, dependencies=protected)
app.include_router(datasets.router, dependencies=protected)
app.include_router(images.router, dependencies=protected)
app.include_router(annotations.router, dependencies=protected)
app.include_router(predict.router, dependencies=protected)
app.include_router(export.router, dependencies=protected)


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status" : "ok",
             "database": "connected"}
