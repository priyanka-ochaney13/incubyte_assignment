from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.user import User


class AuthService:
    def __init__(self, db: Session):
        self.db = db

    def register(self, name: str, email: str, password: str) -> User:
        normalized_email = email.strip().lower()
        user = User(
            name=name.strip(),
            email=normalized_email,
            password_hash=hash_password(password),
            role="user",
        )

        self.db.add(user)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ValueError("Email already registered") from exc

        self.db.refresh(user)
        return user

    def authenticate(self, email: str, password: str) -> User | None:
        normalized_email = email.strip().lower()
        user = (
            self.db.query(User)
            .filter(User.email == normalized_email)
            .one_or_none()
        )
        if user is None:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return user
