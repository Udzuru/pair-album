from pydantic import BaseModel


class UserPublic(BaseModel):
    id: str
    username: str


class UserMe(BaseModel):
    id: str
    username: str
    plan: str
    is_admin: bool
