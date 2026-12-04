from fastapi import APIRouter

from app.api.v1 import albums, auth, billing, oauth, uploads

router = APIRouter(prefix="/api/v1")
router.include_router(auth.router)
router.include_router(oauth.router)
router.include_router(albums.router)
router.include_router(billing.router)
router.include_router(uploads.router)


@router.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "pair-album"}
