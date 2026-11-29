from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, Field, AfterValidator
from typing import Annotated, Literal



def assume_utc(value: datetime) ->datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value

UtcDatetime = Annotated[datetime, AfterValidator(assume_utc)]

class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = ""

class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    description: str
    created_at: UtcDatetime
    
HEX_COLOR = r"^#[0-9A-Fa-f]{6}$"
class LabelClassCreate(BaseModel):
    name:str = Field(min_length=1, max_length=100)
    color: str = Field(pattern=HEX_COLOR)


class LabelClassUpdate(BaseModel):
    # PATCH: send only what changes, so every field is optional
    name: str | None = Field(default=None, min_length=1, max_length=100)
    color: str | None = Field(default=None, pattern=HEX_COLOR)


class LabelClassOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    name: str
    color: str


class DatasetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class DatasetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    name: str
    created_at: UtcDatetime

ImageStatus = Literal["unlabeled", "in_progress", "reviewed"]

class ImageOut(BaseModel):
    id: str
    dataset_id: str
    file_name: str
    width: int
    height: int
    url: str
    status: ImageStatus
    annotation_count: int
    created_at: UtcDatetime


class ImageStatusUpdate(BaseModel):
    status: ImageStatus


class BBoxGeometry(BaseModel):
    type: Literal["bbox"]
    x: float
    y: float
    width: float
    height: float




class PolygonGeometry(BaseModel):
    type: Literal["polygon"]
    points: list[tuple[float, float]] = Field(min_length=3)


class MaskRle(BaseModel):   # run length encoding
    size: tuple[int, int]      # [height, width]
    counts: list[int]


class MaskGeometry(BaseModel):
    type: Literal["mask"]
    rle: MaskRle

Geometry = Annotated[BBoxGeometry | PolygonGeometry | MaskGeometry, Field(discriminator="type")]

# ---- Annotation: the frontend sends and receives the same shape ----

class AnnotationIn(BaseModel):
    id: str = Field(min_length=1, max_length=36)
    image_id: str
    class_id: str
    geometry: Geometry
    source: Literal["human", "ai"]
    confidence: float | None = Field(default=None, ge=0, le=1) #greater than equal to or less than equal to
    status: Literal["pending", "accepted"]
    created_at: UtcDatetime
    updated_at: UtcDatetime


class AnnotationOut(AnnotationIn):
    model_config = ConfigDict(from_attributes=True)


class AnnotationsSave(BaseModel):
    annotations: list[AnnotationIn]


class PredictionRequest(BaseModel):
    class_id: str
    prompt: str | None = None
    exemplars: list[BBoxGeometry] = []