"""GraphQL Mutation resolvers — Create, Update, Delete with input validation."""
import strawberry
from strawberry.types import Info
from sqlalchemy.orm import Session
from db.models import User as UserModel, Post as PostModel
from schema.types import UserType, PostType, CreateUserInput, UpdateUserInput
from schema.types import CreatePostInput, UpdatePostInput, DeleteResult
from schema.queries import db_user_to_type, db_post_to_type


@strawberry.type
class Mutation:
    # ----- User mutations -----

    @strawberry.mutation
    def create_user(self, info: Info, input: CreateUserInput) -> UserType:
        """Create a new user. Validates uniqueness of username and email."""
        db: Session = info.context["db"]

        # Validate uniqueness
        if db.query(UserModel).filter(UserModel.username == input.username).first():
            raise ValueError(f"Username '{input.username}' already taken")
        if db.query(UserModel).filter(UserModel.email == input.email).first():
            raise ValueError(f"Email '{input.email}' already registered")

        user = UserModel(username=input.username, email=input.email)
        db.add(user)
        db.commit()
        db.refresh(user)

        return UserType(id=user.id, username=user.username, email=user.email, posts=[])

    @strawberry.mutation
    def update_user(self, info: Info, id: int, input: UpdateUserInput) -> UserType:
        """Update an existing user's fields."""
        db: Session = info.context["db"]
        user = db.query(UserModel).filter(UserModel.id == id).first()
        if not user:
            raise ValueError(f"User {id} not found")

        if input.username is not None:
            if db.query(UserModel).filter(
                UserModel.username == input.username, UserModel.id != id
            ).first():
                raise ValueError(f"Username '{input.username}' already taken")
            user.username = input.username

        if input.email is not None:
            if db.query(UserModel).filter(
                UserModel.email == input.email, UserModel.id != id
            ).first():
                raise ValueError(f"Email '{input.email}' already registered")
            user.email = input.email

        db.commit()
        db.refresh(user)
        return db_user_to_type(user, db)

    @strawberry.mutation
    def delete_user(self, info: Info, id: int) -> DeleteResult:
        """Delete a user and all their posts."""
        db: Session = info.context["db"]
        user = db.query(UserModel).filter(UserModel.id == id).first()
        if not user:
            return DeleteResult(success=False, message=f"User {id} not found")

        # Delete user's posts first
        db.query(PostModel).filter(PostModel.author_id == id).delete()
        db.delete(user)
        db.commit()
        return DeleteResult(success=True, message=f"User {id} and their posts deleted")

    # ----- Post mutations -----

    @strawberry.mutation
    def create_post(self, info: Info, input: CreatePostInput) -> PostType:
        """Create a new post for an existing user."""
        db: Session = info.context["db"]

        author = db.query(UserModel).filter(UserModel.id == input.author_id).first()
        if not author:
            raise ValueError(f"User {input.author_id} not found")

        if not input.title.strip():
            raise ValueError("Post title cannot be empty")

        post = PostModel(
            title=input.title.strip(),
            content=input.content,
            author_id=input.author_id,
        )
        db.add(post)
        db.commit()
        db.refresh(post)

        return db_post_to_type(post, author)

    @strawberry.mutation
    def update_post(self, info: Info, id: int, input: UpdatePostInput) -> PostType:
        """Update an existing post."""
        db: Session = info.context["db"]
        post = db.query(PostModel).filter(PostModel.id == id).first()
        if not post:
            raise ValueError(f"Post {id} not found")

        if input.title is not None:
            if not input.title.strip():
                raise ValueError("Post title cannot be empty")
            post.title = input.title.strip()

        if input.content is not None:
            post.content = input.content

        db.commit()
        db.refresh(post)

        author = db.query(UserModel).filter(UserModel.id == post.author_id).first()
        return db_post_to_type(post, author)

    @strawberry.mutation
    def delete_post(self, info: Info, id: int) -> DeleteResult:
        """Delete a post by ID."""
        db: Session = info.context["db"]
        post = db.query(PostModel).filter(PostModel.id == id).first()
        if not post:
            return DeleteResult(success=False, message=f"Post {id} not found")

        db.delete(post)
        db.commit()
        return DeleteResult(success=True, message=f"Post {id} deleted")
