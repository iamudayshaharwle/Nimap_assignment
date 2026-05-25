from pathlib import Path

import chromadb
from chromadb import Collection
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Document


settings = get_settings()


class RagService:
    def __init__(self) -> None:
        self._embedding_model: SentenceTransformer | None = None
        settings.chroma_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(settings.chroma_dir))
        self._collection = self._client.get_or_create_collection(
            name="financial_document_chunks",
            metadata={"hnsw:space": "cosine"},
        )

    @property
    def collection(self) -> Collection:
        return self._collection

    def extract_text(self, file_path: str) -> str:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Document file not found: {file_path}")

        if path.suffix.lower() == ".pdf":
            pages = PyPDFLoader(str(path)).load()
            return "\n\n".join(page.page_content for page in pages)

        return path.read_text(encoding="utf-8", errors="ignore")

    def chunk_text(self, text: str) -> list[str]:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        return splitter.split_text(text.strip()) if text.strip() else []

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if self._embedding_model is None:
            self._embedding_model = SentenceTransformer(settings.embedding_model_name)
        vectors = self._embedding_model.encode(texts, normalize_embeddings=True)
        return [vector.tolist() for vector in vectors]

    def index_document(self, db: Session, document: Document) -> int:
        text = self.extract_text(document.file_path)
        chunks = self.chunk_text(text)
        embeddings = self.embed_texts(chunks)

        self.remove_document_embeddings(db, document.id)
        if not chunks:
            return 0

        ids = [self._chunk_id(document.id, index) for index in range(len(chunks))]
        metadatas = [
            {
                "document_id": document.id,
                "chunk_index": index,
                "document_title": document.title,
                "company_name": document.company_name,
                "document_type": document.document_type,
            }
            for index in range(len(chunks))
        ]
        self.collection.add(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        return len(chunks)

    def remove_document_embeddings(self, db: Session, document_id: int) -> int:
        existing = self.collection.get(where={"document_id": document_id})
        ids = existing.get("ids", [])
        if ids:
            self.collection.delete(ids=ids)
        return len(ids)

    def semantic_search(
        self,
        db: Session,
        query: str,
        top_k: int = 5,
        document_id: int | None = None,
    ) -> list[dict]:
        query_embedding = self.embed_texts([query])[0]
        where = {"document_id": document_id} if document_id is not None else None

        # ChromaDB directly returns the top_k most similar chunks.
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        return self._format_chroma_results(results)

    def get_context(self, db: Session, document_id: int) -> list[dict]:
        results = self.collection.get(
            where={"document_id": document_id},
            include=["documents", "metadatas"],
        )
        context = []
        for text, metadata in zip(results.get("documents", []), results.get("metadatas", [])):
            context.append(self._chunk_output(text=text, metadata=metadata, score=1.0))
        return sorted(context, key=lambda item: item["chunk_index"])

    def _format_chroma_results(self, results: dict) -> list[dict]:
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]
        formatted = []
        for text, metadata, distance in zip(documents, metadatas, distances):
            score = 1.0 - float(distance)
            formatted.append(self._chunk_output(text=text, metadata=metadata, score=score))
        return formatted

    @staticmethod
    def _chunk_id(document_id: int, chunk_index: int) -> str:
        return f"document-{document_id}-chunk-{chunk_index}"

    @staticmethod
    def _chunk_output(text: str, metadata: dict, score: float) -> dict:
        return {
            "document_id": int(metadata["document_id"]),
            "chunk_index": int(metadata["chunk_index"]),
            "score": float(score),
            "text": text,
            "document_title": metadata.get("document_title"),
            "company_name": metadata.get("company_name"),
            "document_type": metadata.get("document_type"),
        }


rag_service = RagService()
