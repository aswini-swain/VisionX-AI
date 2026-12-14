"""Image helpers for VisionX AI: validate, load, resize and encode images."""

import base64
import io

from PIL import Image, ImageOps

# Rules for what we accept
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
MAX_FILE_SIZE_MB = 10
MAX_DIMENSION = 1568  # longest side in pixels after resizing


def validate_upload(uploaded_file):
    """Check an uploaded file. Returns (is_valid, error_message)."""
    if uploaded_file is None:
        return False, "Please upload an image first."

    # 1. Check the file extension (the part after the last dot)
    name = uploaded_file.name
    extension = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if extension not in ALLOWED_EXTENSIONS:
        return False, "Unsupported format. Please upload a JPG, JPEG, PNG or WEBP image."

    # 2. Check the file size
    size_mb = uploaded_file.size / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        return False, f"Image is too large ({size_mb:.1f} MB). Maximum is {MAX_FILE_SIZE_MB} MB."

    # 3. Check that it is a real, readable image (not a renamed text file)
    try:
        Image.open(uploaded_file).verify()
    except Exception:
        return False, "This file could not be read as an image. It may be corrupted."
    finally:
        uploaded_file.seek(0)  # rewind so the file can be read again later

    return True, ""


def load_image(uploaded_file):
    """Open the uploaded file as a Pillow image, with correct orientation."""
    uploaded_file.seek(0)
    image = Image.open(uploaded_file)
    image = ImageOps.exif_transpose(image)  # fixes sideways phone photos
    uploaded_file.seek(0)
    return image


def get_image_info(uploaded_file, image):
    """Collect details to show on the preview card."""
    width, height = image.size
    return {
        "name": uploaded_file.name,
        "width": width,
        "height": height,
        "format": (image.format or uploaded_file.name.rsplit(".", 1)[-1]).upper(),
        "size_kb": round(uploaded_file.size / 1024, 1),
    }


def resize_image(image, max_dimension=MAX_DIMENSION):
    """Shrink the image if its longest side is bigger than max_dimension."""
    resized = image.copy()  # never change the original
    resized.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)
    return resized


def image_to_base64(image):
    """Convert a Pillow image into a base64 data URL string for the API."""
    rgb_image = image.convert("RGB")  # JPEG cannot store transparency
    buffer = io.BytesIO()  # an in-memory "virtual file"
    rgb_image.save(buffer, format="JPEG", quality=90)
    encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return f"data:image/jpeg;base64,{encoded}"