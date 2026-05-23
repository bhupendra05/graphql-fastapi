import strawberry
from fastapi import FastAPI, Depends
from strawberry.fastapi import GraphQLRouter
from sqlalchemy.orm import Session
from db import init_db, get_db
from schema.queries import Query
from schema.mutations import Mutation


def get_context(db: Session = Depends(get_db)):
    return {"db": db}


schema = strawberry.Schema(query=Query, mutation=Mutation)
graphql_app = GraphQLRouter(schema, context_getter=get_context)

app = FastAPI(title="GraphQL API with FastAPI + Strawberry")
app.include_router(graphql_app, prefix="/graphql")

# Seed database with sample data
@app.on_event("startup")
def startup():
    init_db()
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from db.models import User, Post

    engine = create_engine("sqlite:///./graphql.db", connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    if db.query(User).count() == 0:
        users = [
            User(username="alice", email="alice@example.com"),
            User(username="bob", email="bob@example.com"),
        ]
        db.add_all(users)
        db.flush()

        posts = [
            Post(title="Getting Started with GraphQL", content="GraphQL is a query language...", author_id=users[0].id),
            Post(title="FastAPI is Amazing", content="FastAPI provides automatic docs...", author_id=users[0].id),
            Post(title="SQLAlchemy Tips", content="Use joinedload to avoid N+1 queries...", author_id=users[1].id),
        ]
        db.add_all(posts)
        db.commit()
        print("Database seeded with sample data.")
    db.close()


@app.get("/")
def root():
    return {
        "graphql": "/graphql",
        "playground": "/graphql",
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
