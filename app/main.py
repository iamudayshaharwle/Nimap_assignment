from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, SessionLocal, engine
from app.models import Role
from app.permissions import DEFAULT_ROLES
from app.routers import auth, documents, rag, roles


app = FastAPI(
    title="AI-Powered Financial Document Management System",
    description="FastAPI backend with JWT auth, RBAC, document APIs, and a RAG pipeline.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)
    seed_roles()


def seed_roles() -> None:
    db = SessionLocal()
    try:
        for role_name in DEFAULT_ROLES:
            exists = db.query(Role).filter(Role.role_name == role_name).first()
            if not exists:
                db.add(Role(role_name=role_name))
        db.commit()
    finally:
        db.close()


@app.get("/")
def health_check():
    return {"status": "ok", "service": "financial-document-management"}


app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(roles.router)
app.include_router(rag.router)
