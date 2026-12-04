from io import BytesIO
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from PIL import Image as PilImage
from sqlalchemy import select
from sqlalchemy.orm import Session
from auth import get_user_id
from database import get_db
from models import Image, new_id
from routers.datasets import get_dataset_or_404
from schemas import ImageOut, ImageStatusUpdate
from storage import get_file_url, save_file, delete_file    


router = APIRouter(tags=["images"])

ALLOWED_TYPES = {"image/png": "png", "image/jpeg": "jpg"} 



def read_image_size(data: bytes) -> tuple[int, int]:
        with PilImage.open(BytesIO(data)) as picture:
            return picture.width, picture.height

def count_accepted(image: Image) -> int:
    count = 0
    for annotation in image.annotations:
        if annotation.status == "accepted":
            count += 1
    return count

def to_image_out(image: Image) -> ImageOut:
    return ImageOut(
        id=image.id,
        dataset_id=image.dataset_id,
        file_name=image.file_name,
        width=image.width,
        height=image.height,
        url=get_file_url(image.storage_path), # type: ignore
        status=image.status, # type: ignore
        annotation_count=count_accepted(image),   # Step 6 counts accepted annotations # type: ignore
        created_at=image.created_at,
    )


def get_image_or_404(db: Session, image_id: str, user_id: str) -> Image:
    image = db.get(Image, image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="Image not found.")
    get_dataset_or_404(db, image.dataset_id, user_id)   # 404 if it's not the user's project
    return image


@router.get("/datasets/{dataset_id}/images", response_model=list[ImageOut])
def list_images(dataset_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    get_dataset_or_404(db, dataset_id, user_id)
    query = select(Image).where(Image.dataset_id == dataset_id).order_by(Image.created_at)
    results = []
    for image in db.scalars(query).all():
        results.append(to_image_out(image))
    return results

@router.post("/datasets/{dataset_id}/images", response_model=list[ImageOut])
def upload_images(dataset_id: str, files: list[UploadFile] = File(...), db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    get_dataset_or_404(db, dataset_id, user_id)

    # Loop 1: check every file before saving any
    for file in files:
        if file.content_type not in ALLOWED_TYPES:
            raise HTTPException(status_code=415, detail=f"{file.filename} is not a PNG or JPEG image.")

    # Loop 2: save each file to storage and add a row for it
    created = []
    for file in files:
        data = file.file.read()
        width, height = read_image_size(data)
        image_id = new_id()
        storage_path = f"{dataset_id}/{image_id}.{ALLOWED_TYPES[file.content_type]}" # type: ignore
        save_file(storage_path, data, file.content_type) # type: ignore

        image = Image(
            id=image_id,
            dataset_id=dataset_id,
            file_name=file.filename,
            width=width,
            height=height,
            storage_path=storage_path,
        )
        db.add(image)
        created.append(image)

    db.commit()

    results = []
    for image in created:
        db.refresh(image)
        results.append(to_image_out(image))
    return results

@router.get("/images/{image_id}", response_model=ImageOut)
def get_image(image_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    image = get_image_or_404(db, image_id, user_id)
    return to_image_out(image)


@router.patch("/images/{image_id}", response_model=ImageOut)
def update_image_status(image_id: str, body: ImageStatusUpdate, db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    image = get_image_or_404(db, image_id, user_id)
    image.status = body.status
    db.commit()
    db.refresh(image)

    return to_image_out(image)


@router.delete("/images/{image_id}", status_code=204)
def delete_image(image_id:str, db: Session = Depends(get_db), user_id: str = Depends(get_user_id)):
    image = get_image_or_404(db, image_id, user_id)
    storage_path = image.storage_path
    db.delete(image)
    db.commit()
    delete_file(storage_path)


