from typing import Literal
import uuid

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document, DocumentPermission
from app.models.user import User
from app.schemas.document import (
    DocumentCreate,
    DocumentResponse,
    ShareDocumentRequest,
    ShareDocumentResponse,
)

EffectiveRole = Literal["owner", "editor", "viewer"]


class DocumentNotFoundError(Exception):
    """Raised when a document does not exist or has been deleted."""


class ForbiddenDocumentError(Exception):
    """Raised when a user lacks required permissions for a document."""


class TargetUserNotFoundError(Exception):
    """Raised when sharing with an unregistered user email."""


async def get_user_document_role(
    db: AsyncSession,
    document_id: uuid.UUID,
    user_id: uuid.UUID,
) -> EffectiveRole:
    """
    Resolve a user's effective role on a document.
    Raises DocumentNotFoundError if the document does not exist, or
    ForbiddenDocumentError if the user is neither owner nor permitted collaborator.
    """
    doc_stmt = select(Document).where(
        Document.id == document_id,
        Document.is_deleted.is_(False),
    )
    doc = (await db.execute(doc_stmt)).scalar_one_or_none()
    if doc is None:
        raise DocumentNotFoundError("Document not found.")

    if doc.owner_id == user_id:
        return "owner"

    perm_stmt = select(DocumentPermission).where(
        DocumentPermission.document_id == document_id,
        DocumentPermission.user_id == user_id,
    )
    perm = (await db.execute(perm_stmt)).scalar_one_or_none()
    if perm is None:
        raise ForbiddenDocumentError("You do not have access to this document.")

    if perm.permission == "editor":
        return "editor"
    return "viewer"


async def create_document(
    db: AsyncSession,
    owner: User,
    payload: DocumentCreate,
) -> DocumentResponse:
    """Create a new document owned by the authenticated user."""
    doc = Document(title=payload.title.strip(), owner_id=owner.id)
    db.add(doc)
    await db.flush()
    return DocumentResponse(
        id=doc.id,
        title=doc.title,
        owner_id=doc.owner_id,
        role="owner",
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


async def list_documents_for_user(
    db: AsyncSession,
    user: User,
) -> list[DocumentResponse]:
    """Return all non-deleted documents owned by or shared with the user."""
    stmt = (
        select(Document, DocumentPermission.permission)
        .outerjoin(
            DocumentPermission,
            (DocumentPermission.document_id == Document.id)
            & (DocumentPermission.user_id == user.id),
        )
        .where(
            Document.is_deleted.is_(False),
            or_(
                Document.owner_id == user.id,
                DocumentPermission.user_id == user.id,
            ),
        )
        .order_by(Document.updated_at.desc())
    )
    rows = (await db.execute(stmt)).all()

    results: list[DocumentResponse] = []
    for doc, perm_role in rows:
        role: EffectiveRole = (
            "owner"
            if doc.owner_id == user.id
            else ("editor" if perm_role == "editor" else "viewer")
        )
        results.append(
            DocumentResponse(
                id=doc.id,
                title=doc.title,
                owner_id=doc.owner_id,
                role=role,
                created_at=doc.created_at,
                updated_at=doc.updated_at,
            )
        )
    return results


async def get_document_with_role(
    db: AsyncSession,
    document_id: uuid.UUID,
    user: User,
) -> DocumentResponse:
    """Fetch a single document if the user has owner, editor, or viewer access."""
    role = await get_user_document_role(db, document_id, user.id)
    doc_stmt = select(Document).where(Document.id == document_id)
    doc = (await db.execute(doc_stmt)).scalar_one()
    return DocumentResponse(
        id=doc.id,
        title=doc.title,
        owner_id=doc.owner_id,
        role=role,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


async def share_document(
    db: AsyncSession,
    document_id: uuid.UUID,
    actor: User,
    payload: ShareDocumentRequest,
) -> ShareDocumentResponse:
    """Grant or update editor/viewer permission. Only the document owner may share."""
    role = await get_user_document_role(db, document_id, actor.id)
    if role != "owner":
        raise ForbiddenDocumentError("Only the document owner can share this document.")

    target_email = payload.email.strip().lower()
    target_user = (
        await db.execute(select(User).where(User.email == target_email))
    ).scalar_one_or_none()
    if target_user is None:
        raise TargetUserNotFoundError("Target user does not exist.")

    doc = (
        await db.execute(select(Document).where(Document.id == document_id))
    ).scalar_one()
    if target_user.id == doc.owner_id:
        raise ForbiddenDocumentError("Document owner already has full access.")

    existing_perm = (
        await db.execute(
            select(DocumentPermission).where(
                DocumentPermission.document_id == document_id,
                DocumentPermission.user_id == target_user.id,
            )
        )
    ).scalar_one_or_none()

    if existing_perm is None:
        perm = DocumentPermission(
            document_id=document_id,
            user_id=target_user.id,
            permission=payload.permission,
        )
        db.add(perm)
    else:
        existing_perm.permission = payload.permission

    await db.flush()
    return ShareDocumentResponse(
        document_id=document_id,
        user_id=target_user.id,
        email=target_user.email,
        permission=payload.permission,
    )