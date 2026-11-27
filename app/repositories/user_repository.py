from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.user import User


class UserAlreadyExistsError(Exception):
    pass


class UserRepository:
    def get_by_email(self, email: str) -> User | None:
        return db.session.scalar(select(User).where(User.email == email))

    def get_by_id(self, user_id: int) -> User | None:
        return db.session.get(User, user_id)

    def create(
        self,
        *,
        email: str,
        password: str,
        role: str,
    ) -> User:
        user = User(email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError as error:
            db.session.rollback()
            raise UserAlreadyExistsError from error
        return user
