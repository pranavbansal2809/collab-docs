from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserResponse


class ConflictError(Exception):
    """Raised when a unique account constraint (email or username) already exists."""


class AuthenticationError(Exception):
    """Raised when login credentials are invalid."""


async def register_user(db: AsyncSession, payload: RegisterRequest) -> UserResponse:
    """Register a new user after checking for duplicate email or username."""
    normalized_email = payload.email.strip().lower()
    normalized_username = payload.username.strip()

    existing_stmt = select(User).where(
        or_(User.email == normalized_email, User.username == normalized_username)
    )
    existing = (await db.execute(existing_stmt)).scalar_one_or_none()
    if existing is not None:
        raise ConflictError("A user with that email or username already exists.")

    user = User(
        username=normalized_username,
        email=normalized_email,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    await db.flush()
    return UserResponse.model_validate(user)


async def login_user(db: AsyncSession, payload: LoginRequest) -> TokenResponse:
    """Authenticate credentials and issue a signed JWT access token."""
    normalized_email = payload.email.strip().lower()
    stmt = select(User).where(User.email == normalized_email)
    user = (await db.execute(stmt)).scalar_one_or_none()

    if user is None or not verify_password(payload.password, user.password_hash):
        raise AuthenticationError("Invalid email or password.")

    token, expires_in = create_access_token(user.id)
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )