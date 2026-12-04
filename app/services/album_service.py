import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Album, AlbumMember, User


class PlanLimitExceeded(Exception):
    """Пользователь превысил лимит тарифа Free."""
    pass


async def create_album(db: AsyncSession, title: str, owner: User) -> Album:
    # Лимит: Free — только 1 альбом
    if owner.plan == "free":
        result = await db.execute(
            select(func.count(AlbumMember.album_id)).where(AlbumMember.user_id == owner.id)
        )
        count = result.scalar() or 0
        if count >= 1:
            raise PlanLimitExceeded("На тарифе Free доступен только 1 альбом. Оформите Pro для безлимита.")

    album = Album(title=title.strip() or "Новый альбом", owner_id=owner.id)
    db.add(album)
    await db.flush()
    db.add(AlbumMember(album_id=album.id, user_id=owner.id, role="owner"))
    await db.commit()
    await db.refresh(album)
    return album


async def list_albums_for_user(db: AsyncSession, user_id: uuid.UUID) -> list[dict]:
    member_count_sq = (
        select(func.count(AlbumMember.user_id))
        .where(AlbumMember.album_id == Album.id)
        .correlate(Album)
        .scalar_subquery()
    )
    stmt = (
        select(Album, User.username, member_count_sq.label("member_count"))
        .join(AlbumMember, AlbumMember.album_id == Album.id)
        .join(User, User.id == Album.owner_id)
        .where(AlbumMember.user_id == user_id)
        .order_by(Album.updated_at.desc())
    )
    result = await db.execute(stmt)
    return [
        {
            "id": str(album.id),
            "title": album.title,
            "owner_id": str(album.owner_id),
            "owner_username": owner_username,
            "member_count": member_count,
            "created_at": album.created_at.isoformat(),
            "updated_at": album.updated_at.isoformat(),
        }
        for album, owner_username, member_count in result.all()
    ]


async def get_album_for_user(db: AsyncSession, album_id: str, user_id: uuid.UUID) -> Album | None:
    try:
        aid = uuid.UUID(album_id)
    except (ValueError, TypeError):
        return None
    stmt = (
        select(Album)
        .join(AlbumMember, AlbumMember.album_id == Album.id)
        .where(Album.id == aid, AlbumMember.user_id == user_id)
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def save_album_pages(db: AsyncSession, album_id: str, user_id: uuid.UUID, pages_json: str) -> bool:
    import json
    try:
        pages = json.loads(pages_json)
    except json.JSONDecodeError:
        return False
    album = await get_album_for_user(db, album_id, user_id)
    if not album:
        return False
    album.pages_json = pages
    await db.commit()
    return True


async def delete_album(db: AsyncSession, album_id: str, user_id: uuid.UUID) -> bool:
    try:
        aid = uuid.UUID(album_id)
    except (ValueError, TypeError):
        return False
    result = await db.execute(select(Album).where(Album.id == aid, Album.owner_id == user_id))
    album = result.scalar_one_or_none()
    if not album:
        return False
    await db.delete(album)
    await db.commit()
    return True


async def find_user(db: AsyncSession, query: str) -> User | None:
    q = query.strip()
    stmt = select(User).where((User.username == q.lower()) | (User.id == _try_uuid(q)))
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


def _try_uuid(s: str) -> uuid.UUID:
    try:
        return uuid.UUID(s)
    except (ValueError, TypeError):
        return uuid.UUID(int=0)


async def add_member(db: AsyncSession, album_id: str, user_id: uuid.UUID) -> bool:
    try:
        aid = uuid.UUID(album_id)
    except (ValueError, TypeError):
        return False
    existing = await db.execute(
        select(AlbumMember).where(AlbumMember.album_id == aid, AlbumMember.user_id == user_id)
    )
    if existing.scalar_one_or_none():
        return False
    db.add(AlbumMember(album_id=aid, user_id=user_id, role="editor"))
    await db.commit()
    return True


async def get_members(db: AsyncSession, album_id: str) -> list[dict]:
    try:
        aid = uuid.UUID(album_id)
    except (ValueError, TypeError):
        return []
    stmt = (
        select(AlbumMember, User.username)
        .join(User, User.id == AlbumMember.user_id)
        .where(AlbumMember.album_id == aid)
        .order_by(AlbumMember.joined_at)
    )
    result = await db.execute(stmt)
    return [
        {
            "user_id": str(m.user_id),
            "username": username,
            "role": m.role,
            "joined_at": m.joined_at.isoformat(),
        }
        for m, username in result.all()
    ]


async def remove_member(db: AsyncSession, album_id: str, target_id: str, requester_id: uuid.UUID) -> str:
    try:
        aid = uuid.UUID(album_id)
        tid = uuid.UUID(target_id)
    except (ValueError, TypeError):
        return "not_found"
    album = await db.get(Album, aid)
    if not album:
        return "not_found"
    is_owner = album.owner_id == requester_id
    is_self = requester_id == tid
    if not is_owner and not is_self:
        return "forbidden"
    if tid == album.owner_id:
        return "forbidden"
    stmt = select(AlbumMember).where(AlbumMember.album_id == aid, AlbumMember.user_id == tid)
    result = await db.execute(stmt)
    member = result.scalar_one_or_none()
    if not member:
        return "not_found"
    await db.delete(member)
    await db.commit()
    return "left" if is_self else "removed"
