from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class DocumentCreate(BaseModel):
    title: str = Field(default="Untitled Document", min_length=1, max_length=255)


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    owner_id: uuid.UUID
    role: Literal["owner", "editor", "viewer"]
    created_at: datetime
    updated_at: datetime


class ShareDocumentRequest(BaseModel):
    email: EmailStr
    permission: Literal["editor", "viewer"]


class ShareDocumentResponse(BaseModel):
    document_id: uuid.UUID
    user_id: uuid.UUID
    email: str
    permission: Literal["editor", "viewer"]