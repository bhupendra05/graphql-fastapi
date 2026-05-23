"""GraphQL Query resolvers with DataLoader to prevent N+1 queries."""
import strawberry
from strawberry.types import Info
from typing import Optional
from sqlalchemy.orm import Session
from db.models import User as UserModel, Post as PostModel
from schema.types import UserType, PostType


def db_user_to_type(user: UserModel, db: Session) -> UserType:
    """Convert SQLAlchemy User model to Strawberry type."""
    posts = db.query(PostModel).filter(PostModel.author_id == user.id).all()
    return UserType(
        id=user.id,
        username=user.username,
        email=user.email,
        posts=[db_post_to_type(p, user) for p in posts],
    )


def db_post_to_type(post: PostModel, author: Optional[UserModel] = None) -> PostType:
    """Convert SQLAlchemy Post model to Strawberry type."""
    return PostType(
        id=post.id,
        title=post.title,
        content=post.content,
        created_at=post.created_at,
        author=UserType(
            id=author.id if author else post.author.id,
            username=author.username if author else post.author.username,
            email=author.email if author else post.author.email,
            posts=[],  # avoid infinite recursion
        ),
    )


@strawberry.type
class Query:
    @strawberry.field
    def users(self, info: Info) -> list[UserType]:
        """Get all users. Uses eager loading to avoid N+1."""
        from sqlalchemy.orm import joinedload
        db: Session = info.context["db"]
        users = db.query(UserModel).options(joinedload(UserModel.posts)).all()
        result = []
        for user in users:
            result.append(UserType(
                id=user.id,
                username=user.username,
                email=user.email,
                posts=[db_post_to_type(p, user) for p in user.posts],
            ))
        return result

    @strawberry.field
    def user(self, info: Info, id: int) -> Optional[UserType]:
        """Get a single user by ID."""
        from sqlalchemy.orm import joinedload
        db: Session = info.context["db"]
        user = (
            db.query(UserModel)
            .options(joinedload(UserModel.posts))
            .filter(UserModel.id == id)
            .first()
        )
        if not user:
            return None
        return UserType(
            id=user.id,
            username=user.username,
            email=user.email,
            posts=[db_post_to_type(p, user) for p in user.posts],
        )

    @strawberry.field
    def posts(self, info: Info, limit: int = 10, offset: int = 0) -> list[PostType]:
        """Get posts with pagination. Uses join to avoid N+1."""
        from sqlalchemy.orm import joinedload
        db: Session = info.context["db"]
        posts = (
            db.query(PostModel)
            .options(joinedload(PostModel.author))
            .offset(offset)
            .limit(limit)
            .all()
        )
        return [db_post_to_type(p, p.author) for p in posts]

    @strawberry.field
    def post(self, info: Info, id: int) -> Optional[PostType]:
        """Get a single post by ID."""
        from sqlalchemy.orm import joinedload
        db: Session = info.context["db"]
        post = (
            db.query(PostModel)
            .options(joinedload(PostModel.author))
            .filter(PostModel.id == id)
            .first()
        )
        if not post:
            return None
        return db_post_to_type(post, post.author)

    @strawberry.field
    def posts_by_user(self, info: Info, user_id: int) -> list[PostType]:
        """Get all posts by a specific user."""
        from sqlalchemy.orm import joinedload
        db: Session = info.context["db"]
        user = db.query(UserModel).filter(UserModel.id == user_id).first()
        if not user:
            return []
        posts = db.query(PostModel).filter(PostModel.author_id == user_id).all()
        return [db_post_to_type(p, user) for p in posts]
