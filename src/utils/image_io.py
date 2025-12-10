"""Image I/O utilities."""

import os
import uuid
from werkzeug.utils import secure_filename
from flask import request


ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}


def allowed_file(filename: str) -> bool:
    """Check if file extension is allowed."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def save_reference_image(file, upload_dir: str = None) -> str:
    """Save an uploaded reference image and return its ID."""
    if upload_dir is None:
        # Get absolute path to static/reference directory
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        upload_dir = os.path.join(base_dir, "static", "reference")
    
    if file and allowed_file(file.filename):
        os.makedirs(upload_dir, exist_ok=True)
        
        # Generate unique filename
        file_id = f"ref_{uuid.uuid4().hex[:8]}"
        extension = file.filename.rsplit(".", 1)[1].lower()
        filename = f"{file_id}.{extension}"
        
        filepath = os.path.join(upload_dir, filename)
        file.save(filepath)
        
        return file_id
    raise ValueError("Invalid file type or no file provided")

