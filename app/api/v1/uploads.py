import os
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.api.deps import current_user
from app.config import settings
from app.db.models import User

router = APIRouter(prefix="/upload", tags=["uploads"])

ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


@router.post("")
async def upload_image(
    file: UploadFile = File(...), user: User = Depends(current_user)
):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXT:
        ext = ".jpg"
    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(413, "Файл больше 10 МБ")
    os.makedirs(settings.upload_dir, exist_ok=True)
    filename = uuid.uuid4().hex + ext
    filepath = os.path.join(settings.upload_dir, filename)
    with open(filepath, "wb") as f:
        f.write(content)
    return {"url": "/static/uploads/" + filename}
