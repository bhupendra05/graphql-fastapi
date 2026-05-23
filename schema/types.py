import strawberry
from datetime import datetime
from typing import Optional


@strawberry.type
class UserType:
    id: int
    username: str
    email: str
    posts: list["PostType"]


@strawberry.type
class PostType:
    id: int
    title: str
    content: Optional[str]
    created_at: datetime
    author: UserType


@strawberry.input
class CreateUserInput:
    username: str
    email: str


@strawberry.input
class UpdateUserInput:
    username: Optional[str] = None
    email: Optional[str] = None


@strawberry.input
class CreatePostInput:
    title: str
    content: Optional[str]
    author_id: int


@strawberry.input
class UpdatePostInput:
    title: Optional[str] = None
    content: Optional[str] = None


@strawberry.type
class DeleteResult:
    success: bool
    message: str
