import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Float, Integer, String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base

def new_id():
    return str(uuid.uuid4())

def utc_now():
    return datetime.now(timezone.utc)


class Project(Base):
    __tablename__= "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    owner_id: Mapped[str] = mapped_column(String(36), index=True)   # Supabase user id (the token's "sub")
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    classes: Mapped[list["LabelClass"]] = relationship(cascade="all, delete-orphan")
    datasets: Mapped[list["Dataset"]] = relationship(cascade="all, delete-orphan")


class LabelClass(Base):
    __tablename__ = "label_classes"

    id: Mapped[str]= mapped_column(String(36), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"))
    name: Mapped[str] = mapped_column(String(100))
    color: Mapped[str] = mapped_column(String(7))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

class Dataset(Base):
    __tablename__ = "datasets"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"))
    name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    images: Mapped[list["Image"]] = relationship(cascade="all, delete-orphan")


class Image(Base):
    __tablename__ = "images"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    dataset_id: Mapped[str] = mapped_column(ForeignKey("datasets.id"))
    file_name: Mapped[str] = mapped_column(String(255))
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    storage_path: Mapped[str] = mapped_column(String(500))     # where the bytes live in the bucket
    status: Mapped[str] = mapped_column(String(20), default="unlabeled")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    annotations: Mapped[list["Annotation"]] = relationship(cascade="all, delete-orphan")

class Annotation(Base):
    __tablename__ = "annotations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)    # no default: the browser sends it
    image_id: Mapped[str] = mapped_column(ForeignKey("images.id"))
    class_id: Mapped[str] = mapped_column(ForeignKey("label_classes.id"))
    geometry: Mapped[dict] = mapped_column(JSON)
    source: Mapped[str] = mapped_column(String(10))                    # "human" or "ai"
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(10))                    # "pending" or "accepted"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))