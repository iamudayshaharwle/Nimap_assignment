from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RoleCreate(BaseModel):
    role_name: str = Field(min_length=1, max_length=80)


class RoleOut(BaseModel):
    id: int
    role_name: str

    model_config = {"from_attributes": True}


class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    roles: list[RoleOut] = []

    model_config = {"from_attributes": True}


class AssignRoleRequest(BaseModel):
    user_id: int
    role: str


class PermissionsOut(BaseModel):
    user_id: int
    roles: list[str]
    permissions: list[str]


class DocumentOut(BaseModel):
    id: int
    title: str
    company_name: str
    document_type: str
    uploaded_by: int
    created_at: datetime
    file_path: str

    model_config = {"from_attributes": True}


class DocumentSearchParams(BaseModel):
    company_name: Optional[str] = None
    document_type: Optional[str] = None


class IndexDocumentRequest(BaseModel):
    document_id: int


class IndexDocumentResponse(BaseModel):
    document_id: int
    chunks_indexed: int


class RagSearchRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=10)
    document_id: Optional[int] = None


class RagChunkOut(BaseModel):
    document_id: int
    chunk_index: int
    score: float
    text: str
    document_title: Optional[str] = None
    company_name: Optional[str] = None
    document_type: Optional[str] = None


class RagSearchResponse(BaseModel):
    query: str
    results: list[RagChunkOut]
