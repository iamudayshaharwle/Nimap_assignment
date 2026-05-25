from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Document, User
from app.permissions import require_permission
from app.schemas import IndexDocumentRequest, IndexDocumentResponse, RagChunkOut, RagSearchRequest, RagSearchResponse
from app.services.rag_service import rag_service


router = APIRouter(prefix="/rag", tags=["RAG"])


@router.post("/index-document", response_model=IndexDocumentResponse)
def index_document(
    payload: IndexDocumentRequest,
    _: Annotated[User, Depends(require_permission("rag:index"))],
    db: Annotated[Session, Depends(get_db)],
):
    document = db.get(Document, payload.document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    chunks_indexed = rag_service.index_document(db, document)
    return IndexDocumentResponse(document_id=document.id, chunks_indexed=chunks_indexed)


@router.delete("/remove-document/{document_id}")
def remove_document_embeddings(
    document_id: int,
    _: Annotated[User, Depends(require_permission("rag:delete"))],
    db: Annotated[Session, Depends(get_db)],
):
    removed = rag_service.remove_document_embeddings(db, document_id)
    return {"document_id": document_id, "embeddings_removed": removed}


@router.post("/search", response_model=RagSearchResponse)
def semantic_search(
    payload: RagSearchRequest,
    _: Annotated[User, Depends(require_permission("rag:search"))],
    db: Annotated[Session, Depends(get_db)],
):
    results = rag_service.semantic_search(
        db=db,
        query=payload.query,
        top_k=payload.top_k,
        document_id=payload.document_id,
    )
    return RagSearchResponse(query=payload.query, results=results)


@router.get("/context/{document_id}", response_model=list[RagChunkOut])
def get_context(
    document_id: int,
    _: Annotated[User, Depends(require_permission("rag:search"))],
    db: Annotated[Session, Depends(get_db)],
):
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return rag_service.get_context(db, document_id)
