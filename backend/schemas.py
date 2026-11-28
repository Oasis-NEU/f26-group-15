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