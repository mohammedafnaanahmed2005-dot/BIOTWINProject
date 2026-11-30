"""Password hashing, user authentication, and explicit consent checks."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.config import CONSENT_VERSION
from src.database.models import ConsentRecord, Profile, User

PBKDF2_ITERATIONS = 200_000


def hash_password(password: str) -> str:
    """Hash a password with a random 16-byte salt using PBKDF2-HMAC-SHA256."""
    if not password or len(password) < 6:
        raise ValueError("Password must be at least 6 characters long.")
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Constant-time verification of a password against a stored PBKDF2 hash."""
    try:
        scheme, iter_str, salt, expected_hex = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations)
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


def register_user(
    session: Session,
    email: str,
    username: str,
    password: str,
    accepted_consent: bool = False,
    is_demo: bool = False,
) -> User:
    """Register a new user with profile and initial consent record."""
    clean_email = email.strip().lower()
    if "@" not in clean_email or "." not in clean_email:
        raise ValueError("Please provide a valid email address.")
    clean_username = username.strip()
    if len(clean_username) < 2:
        raise ValueError("Username must be at least 2 characters.")

    existing = session.scalar(select(User).where(User.email == clean_email))
    if existing is not None:
        raise ValueError("An account with this email already exists.")

    user = User(
        email=clean_email,
        username=clean_username,
        password_hash=hash_password(password),
        is_demo=is_demo,
    )
    session.add(user)
    session.flush()

    profile = Profile(
        user_id=user.id,
        full_name=clean_username,
        age=32,
        biological_sex="Not specified",
        height_cm=172.0,
        weight_kg=70.0,
        activity_level="Moderate",
    )
    session.add(profile)

    if accepted_consent:
        record_consent(session, user.id, "wellness_platform_terms", True)
        record_consent(session, user.id, "health_data_processing", True)

    return user


def authenticate_user(session: Session, email: str, password: str) -> Optional[User]:
    """Authenticate a user by email and password."""
    clean_email = email.strip().lower()
    user = session.scalar(select(User).where(User.email == clean_email))
    if user is None:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def record_consent(
    session: Session,
    user_id: int,
    consent_type: str,
    accepted: bool,
    version: str = CONSENT_VERSION,
) -> ConsentRecord:
    """Persist an explicit consent event for a user."""
    rec = ConsentRecord(
        user_id=user_id,
        consent_type=consent_type,
        accepted=accepted,
        version=version,
    )
    session.add(rec)
    session.flush()
    return rec


def has_required_consents(session: Session, user_id: int) -> bool:
    """Check whether the user's latest consent records accept required terms."""
    required_types = ("wellness_platform_terms", "health_data_processing")
    for ctype in required_types:
        latest = session.scalar(
            select(ConsentRecord)
            .where(ConsentRecord.user_id == user_id, ConsentRecord.consent_type == ctype)
            .order_by(ConsentRecord.timestamp.desc(), ConsentRecord.id.desc())
        )
        if latest is None or not latest.accepted:
            return False
    return True
