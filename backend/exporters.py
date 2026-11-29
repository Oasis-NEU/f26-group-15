from datetime import datetime, timezone

# ---- Geometry helpers (boxes and polygons) ----

def polygon_bounds(points: list) -> tuple[float, float, float, float]:
    xs = []
    ys = []
    for x, y in points:
        xs.append(x)
        ys.append(y)
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)


def polygon_area(points: list) -> float:
    # Shoelace formula: walk the outline, adding up cross products
    total = 0.0
    for i in range(len(points)):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % len(points)]   # % wraps the last point back to the first
        total += x1 * y2 - x2 * y1
    return abs(total) / 2


def geometry_bounds(geometry: dict) -> tuple[float, float, float, float]:
    if geometry["type"] == "bbox":
        return geometry["x"], geometry["y"], geometry["width"], geometry["height"]
    return polygon_bounds(geometry["points"])


def geometry_area(geometry: dict) -> float:
    if geometry["type"] == "bbox":
        return geometry["width"] * geometry["height"]
    return polygon_area(geometry["points"])


# ---- COCO ----

def to_coco(images: list, classes: list, annotations: list) -> dict:
    # COCO uses numbers, not our string ids: 1, 2, 3... in order
    category_ids = {}
    categories = []
    for index, label_class in enumerate(classes):
        category_ids[label_class.id] = index + 1
        categories.append({"id": index + 1, "name": label_class.name, "supercategory": "none"})

    image_ids = {}
    coco_images = []
    for index, image in enumerate(images):
        image_ids[image.id] = index + 1
        coco_images.append({"id": index + 1, "file_name": image.file_name, "width": image.width, "height": image.height})

    coco_annotations = []
    for annotation in annotations:
        geometry = annotation.geometry
        if geometry["type"] == "mask":
            continue   # the UI has no mask tool yet

        x, y, width, height = geometry_bounds(geometry)
        segmentation = []
        if geometry["type"] == "polygon":
            flat_points = []
            for px, py in geometry["points"]:
                flat_points.append(round(px, 2))
                flat_points.append(round(py, 2))
            segmentation = [flat_points]

        item = {
            "id": len(coco_annotations) + 1,
            "image_id": image_ids[annotation.image_id],
            "category_id": category_ids[annotation.class_id],
            "bbox": [round(x, 2), round(y, 2), round(width, 2), round(height, 2)],
            "area": round(geometry_area(geometry), 2),
            "segmentation": segmentation,
            "iscrowd": 0,
        }
        if annotation.source == "ai":
            item["score"] = annotation.confidence
        coco_annotations.append(item)

    return {
        "info": {"description": "Exported from LabelAI", "date_created": datetime.now(timezone.utc).isoformat()},
        "images": coco_images,
        "categories": categories,
        "annotations": coco_annotations,
    }


# ---- YOLO ----
def to_yolo_text(images: list, classes: list, annotations: list) -> str:
    class_index = {}
    names = []
    for index, label_class in enumerate(classes):
        class_index[label_class.id] = index     # YOLO counts from 0
        names.append(label_class.name)

    sections = ["### classes.txt\n" + "\n".join(names) + "\n"]

    for image in images:
        lines = []
        for annotation in annotations:
            if annotation.image_id != image.id:
                continue
            geometry = annotation.geometry
            index = class_index[annotation.class_id]

            if geometry["type"] == "bbox":
                x, y, width, height = geometry_bounds(geometry)
                center_x = (x + width / 2) / image.width
                center_y = (y + height / 2) / image.height
                lines.append(f"{index} {center_x:.6f} {center_y:.6f} {width / image.width:.6f} {height / image.height:.6f}")
            elif geometry["type"] == "polygon":
                parts = [str(index)]
                for px, py in geometry["points"]:
                    parts.append(f"{px / image.width:.6f}")
                    parts.append(f"{py / image.height:.6f}")
                lines.append(" ".join(parts))

        stem = image.file_name.rsplit(".", 1)[0]        # "scan_01.png" → "scan_01"
        body = "\n".join(lines) + ("\n" if lines else "")
        sections.append(f"### labels/{stem}.txt\n{body}")

    return "\n".join(sections)


