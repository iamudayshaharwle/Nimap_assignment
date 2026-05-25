# AI-Powered Financial Document Management System

This project implements the assignment as a FastAPI backend for financial document management with JWT authentication, RBAC, document upload/search, and a RAG pipeline.

## Features

- User registration and login with JWT tokens
- Password hashing
- Role-based access control
- Admin, Analyst, Auditor, and Client roles
- Document upload with metadata
- Metadata search by company name and document type
- PDF extraction with `PyPDFLoader`
- Chunking with `RecursiveCharacterTextSplitter`
- Embeddings with `SentenceTransformer('all-MiniLM-L6-v2')`
- ChromaDB vector storage for document chunks
- Semantic search using ChromaDB's built-in top-k retrieval

## Project Structure

```text
app/
  main.py
  auth.py
  config.py
  database.py
  models.py
  permissions.py
  schemas.py
  routers/
    auth.py
    documents.py
    rag.py
    roles.py
  services/
    rag_service.py
uploads/
requirements.txt
README.md
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open the API docs:

```text
http://127.0.0.1:8000/docs
```

The app uses SQLite by default so it runs immediately:

```text
sqlite:///./financial_documents.db
```


## Authentication APIs

### Register

```http
POST /auth/register
```

```json
{
  "name": "Uday",
  "email": "uday@gmail.com",
  "password": "123456"
}
```

The first registered user is assigned `Admin`. Later users are assigned `Client`.

### Login

```http
POST /auth/login
```

```json
{
  "email": "uday@gmail.com",
  "password": "123456"
}
```

Response:

```json
{
  "access_token": "jwt_token_here",
  "token_type": "bearer"
}
```

Use the token as:

```text
Authorization: Bearer jwt_token_here
```

## Document APIs

### Upload Document

```http
POST /documents/upload
```

Form fields:

- `title`
- `company_name`
- `document_type`
- `file`

### Get All Documents

```http
GET /documents
```

### Get Document By ID

```http
GET /documents/{document_id}
```

### Delete Document

```http
DELETE /documents/{document_id}
```

Deletes the file, metadata record, and stored chunks.

### Search by Metadata

```http
GET /documents/search?company_name=tcs
GET /documents/search?document_type=invoice
```

## RBAC APIs

### Create Role

```http
POST /roles/create
```

```json
{
  "role_name": "Admin"
}
```

### Assign Role

```http
POST /users/assign-role
```

```json
{
  "user_id": 1,
  "role": "Admin"
}
```

### Get User Roles

```http
GET /users/{id}/roles
```

### Get Permissions

```http
GET /users/{id}/permissions
```

## RAG APIs

### Index Document

```http
POST /rag/index-document
```

```json
{
  "document_id": 1
}
```

Pipeline:

```text
PDF Document -> PyPDFLoader -> RecursiveCharacterTextSplitter -> SentenceTransformer Embeddings -> ChromaDB
```

### Remove Embeddings

```http
DELETE /rag/remove-document/{id}
```

### Semantic Search

```http
POST /rag/search
```

```json
{
  "query": "financial risk related to high debt ratio",
  "top_k": 5
}
```

Search pipeline:

```text
User Query -> SentenceTransformer Query Embedding -> ChromaDB query(n_results=5) -> Top 5 Chunks
```

### Context Retrieval

```http
GET /rag/context/{document_id}
```

## Permissions

| Role | Permissions |
| --- | --- |
| Admin | Full access |
| Analyst | Upload, edit, read, index/search RAG |
| Auditor | Review/read/search |
| Client | View/search only |

## Notes

- SQLAlchemy stores users, roles, document metadata, and file paths.
- ChromaDB stores vector embeddings and chunk text in `chroma_db/`.
- The embedding model is `SentenceTransformer('all-MiniLM-L6-v2')`.
- PDFs are loaded with LangChain `PyPDFLoader`; text files are read directly for demo convenience.
- The RAG search is intentionally simple: ChromaDB retrieves the top 5 matching chunks using its built-in `query` function.
