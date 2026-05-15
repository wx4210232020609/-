import os
import uuid
from PIL import Image

MAX_THUMB_SIZE = (800, 800)


def allowed_file(filename, allowed_extensions):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions


def save_upload(file, upload_folder, allowed_extensions):
    if not file or not allowed_file(file.filename, allowed_extensions):
        return None, '不支持的文件格式'

    ext = file.filename.rsplit('.', 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(upload_folder, filename)

    img = Image.open(file)
    img.thumbnail(MAX_THUMB_SIZE)
    img.save(filepath, quality=85)

    return f'/static/uploads/{filename}', None


def delete_upload(filepath_relative, upload_folder):
    if not filepath_relative:
        return
    full_path = os.path.join(upload_folder, os.path.basename(filepath_relative))
    if os.path.exists(full_path):
        os.remove(full_path)
