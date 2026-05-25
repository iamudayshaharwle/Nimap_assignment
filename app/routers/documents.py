import shutil
from pathlib import Path
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Document, User
from app.permissions import require_permission
from app.schemas import DocumentOut
from app.services.rag_service import rag_service


router = APIRouter(prefix="/documents", tags=["Documents"])
settings = get_settings()


@router.post("/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
def upload_document(
    current_user: Annotated[User, Depends(require_permission("documents:upload"))],
    db: Annotated[Session, Depends(get_db)],
    title: str = Form(...),
    company_name: str = Form(...),
    document_type: str = Form(...),
    file: UploadFile = File(...),
):
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(file.filename or "document").name
    stored_name = f"{uuid4().hex}_{safe_name}"
    file_path = settings.upload_dir / stored_name

    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    document = Document(
        title=title,
        company_name=company_name,
        document_type=document_type,
        uploaded_by=current_user.id,
        file_path=str(file_path),
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


@router.get("", response_model=list[DocumentOut])
def get_documents(
    _: Annotated[User, Depends(require_permission("documents:read"))],
    db: Annotated[Session, Depends(get_db)],
):
    return db.query(Document).order_by(Document.created_at.desc()).all()


@router.get("/search", response_model=list[DocumentOut])
def search_documents(
    _: Annotated[User, Depends(require_permission("documents:read"))],
    db: Annotated[Session, Depends(get_db)],
    company_name: str | None = Query(default=None),
    document_type: str | None = Query(default=None),
):
    query = db.query(Document)
    if company_name:
        query = query.filter(Document.company_name.ilike(f"%{company_name}%"))
    if document_type:
        query = query.filter(Document.document_type.ilike(f"%{document_type}%"))
    return query.order_by(Document.created_at.desc()).all()


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: int,
    _: Annotated[User, Depends(require_permission("documents:read"))],
    db: Annotated[Session, Depends(get_db)],
):
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return document


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: int,
    _: Annotated[User, Depends(require_permission("documents:delete"))],
    db: Annotated[Session, Depends(get_db)],
):
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    file_path = Path(document.file_path)
    rag_service.remove_document_embeddings(db, document_id)
    db.delete(document)
    db.commit()

    if file_path.exists():
        file_path.unlink()
