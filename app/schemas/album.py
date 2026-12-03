from pydantic import BaseModel, Field


class AlbumCreate(BaseModel):
    title: str = Field(default="Новый альбом", max_length=100)


class AlbumUpdate(BaseModel):
    pages_json: str


class InvitePayload(BaseModel):
    query: str


class AlbumListItem(BaseModel):
    id: str
    title: str
    owner_id: str
    owner_username: str
    member_count: int
    created_at: str
    updated_at: str


class AlbumDetail(BaseModel):
    id: str
    title: str
    owner_id: str
    owner_username: str
    pages_json: str
    created_at: str
    updated_at: str


class MemberInfo(BaseModel):
    user_id: str
    username: str
    role: str
    joined_at: str
