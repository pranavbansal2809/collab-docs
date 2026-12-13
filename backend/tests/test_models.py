import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Document,
    DocumentPermission,
    DocumentSnapshot,
    DocumentUpdate,
    PermissionRole,
    User,
)


async def test_create_user_document_and_permissions(db_session: AsyncSession) -> None:
    """Verify relational creation, foreign keys, and role relationships."""
    owner = User(
        username="alice",
        email="alice@example.com",
        password_hash="argon2id$placeholder_hash",
    )
    collaborator = User(
        username="bob",
        email="bob@example.com",
        password_hash="argon2id$placeholder_hash",
    )
    db_session.add_all([owner, collaborator])
    await db_session.flush()

    doc = Document(title="Distributed Architecture Notes", owner_id=owner.id)
    db_session.add(doc)
    await db_session.flush()

    perm = DocumentPermission(
        document_id=doc.id,
        user_id=collaborator.id,
        permission=PermissionRole.EDITOR.value,
    )
    db_session.add(perm)
    await db_session.flush()

    result = await db_session.execute(
        select(DocumentPermission).where(DocumentPermission.document_id == doc.id)
    )
    fetched_perm = result.scalar_one()

    assert fetched_perm.user_id == collaborator.id
    assert fetched_perm.permission == "editor"


async def test_duplicate_permission_rejected_by_unique_constraint(
    db_session: AsyncSession,
) -> None:
    """Verify database enforces unique (document_id, user_id) ACL entries."""
    owner = User(username="carol", email="carol@example.com", password_hash="hash")
    guest = User(username="dave", email="dave@example.com", password_hash="hash")
    db_session.add_all([owner, guest])
    await db_session.flush()

    doc = Document(title="Spec", owner_id=owner.id)
    db_session.add(doc)
    await db_session.flush()

    db_session.add(
        DocumentPermission(document_id=doc.id, user_id=guest.id, permission="viewer")
    )
    await db_session.flush()

    db_session.add(
        DocumentPermission(document_id=doc.id, user_id=guest.id, permission="editor")
    )
    with pytest.raises(IntegrityError):
        await db_session.flush()


async def test_crdt_binary_updates_and_snapshots(db_session: AsyncSession) -> None:
    """Verify BYTEA binary CRDT deltas and snapshot watermark storage."""
    owner = User(username="eve", email="eve@example.com", password_hash="hash")
    db_session.add(owner)
    await db_session.flush()

    doc = Document(title="CRDT Binary Test", owner_id=owner.id)
    db_session.add(doc)
    await db_session.flush()

    u1 = DocumentUpdate(document_id=doc.id, update_data=b"\x01\x02\x03\x04")
    u2 = DocumentUpdate(document_id=doc.id, update_data=b"\x05\x06\x07\x08")
    db_session.add_all([u1, u2])
    await db_session.flush()

    snapshot = DocumentSnapshot(
        document_id=doc.id,
        last_update_id=u2.id,
        snapshot_data=b"\xaa\xbb\xcc\xdd",
    )
    db_session.add(snapshot)
    await db_session.flush()

    assert u2.id > u1.id
    assert snapshot.last_update_id == u2.id
    assert snapshot.snapshot_data == b"\xaa\xbb\xcc\xdd"