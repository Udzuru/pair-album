from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.db.models import User
from app.db.session import get_db
from app.schemas.album import (
    AlbumCreate, AlbumDetail, AlbumListItem, AlbumUpdate, InvitePayload, MemberInfo,
)
from app.services import album_service

router = APIRouter(prefix="/albums", tags=["albums"])


@router.get("", response_model=list[AlbumListItem])
async def list_albums(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    return await album_service.list_albums_for_user(db, user.id)


@router.post("", response_model=AlbumDetail)
async def create_album(
    data: AlbumCreate, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
):
    try:
        album = await album_service.create_album(db, data.title, user)
    except album_service.PlanLimitExceeded as e:
        raise HTTPException(403, str(e))
    import json
    return AlbumDetail(
        id=str(album.id),
        title=album.title,
        owner_id=str(album.owner_id),
        owner_username=user.username,
        pages_json=json.dumps(album.pages_json),
        created_at=album.created_at.isoformat(),
        updated_at=album.updated_at.isoformat(),
    )


@router.get("/{album_id}", response_model=AlbumDetail)
async def get_album(
    album_id: str, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
):
    album = await album_service.get_album_for_user(db, album_id, user.id)
    if not album:
        raise HTTPException(404, "Альбом не найден или нет доступа")
    import json
    owner = await db.get(User, album.owner_id)
    return AlbumDetail(
        id=str(album.id),
        title=album.title,
        owner_id=str(album.owner_id),
        owner_username=owner.username if owner else "?",
        pages_json=json.dumps(album.pages_json),
        created_at=album.created_at.isoformat(),
        updated_at=album.updated_at.isoformat(),
    )


@router.put("/{album_id}")
async def save_album(
    album_id: str, data: AlbumUpdate,
    user: User = Depends(current_user), db: AsyncSession = Depends(get_db),
):
    ok = await album_service.save_album_pages(db, album_id, user.id, data.pages_json)
    if not ok:
        raise HTTPException(404, "Нет доступа или неверный формат")
    return {"status": "saved"}


@router.delete("/{album_id}")
async def delete_album(
    album_id: str, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
):
    ok = await album_service.delete_album(db, album_id, user.id)
    if not ok:
        raise HTTPException(404, "Нет прав или альбом не найден")
    return {"status": "deleted"}


@router.get("/{album_id}/members")
async def list_members(
    album_id: str, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)
):
    album = await album_service.get_album_for_user(db, album_id, user.id)
    if not album:
        raise HTTPException(404, "Нет доступа")
    members = await album_service.get_members(db, album_id)
    return {"members": members, "owner_id": str(album.owner_id)}


@router.post("/{album_id}/members")
async def invite_member(
    album_id: str, data: InvitePayload,
    user: User = Depends(current_user), db: AsyncSession = Depends(get_db),
):
    album = await album_service.get_album_for_user(db, album_id, user.id)
    if not album:
        raise HTTPException(404, "Нет доступа")
    target = await album_service.find_user(db, data.query)
    if not target:
        raise HTTPException(404, "Пользователь не найден (пусть зарегистрируется)")
    if target.id == user.id:
        raise HTTPException(400, "Вы уже участник")
    added = await album_service.add_member(db, album_id, target.id)
    if not added:
        raise HTTPException(409, "Пользователь уже в альбоме")
    return {"status": "invited", "user": {"id": str(target.id), "username": target.username}}


@router.delete("/{album_id}/members/{target_id}")
async def remove_member(
    album_id: str, target_id: str,
    user: User = Depends(current_user), db: AsyncSession = Depends(get_db),
):
    result = await album_service.remove_member(db, album_id, target_id, user.id)
    if result == "not_found":
        raise HTTPException(404, "Не найдено")
    if result == "forbidden":
        raise HTTPException(403, "Нельзя удалить этого участника")
    return {"status": result}
