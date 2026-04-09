from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.security import basic_auth
from app.db.session import get_db


def get_db_session(db: Session = Depends(get_db)) -> Session:
    return db


def auth_user(user: str = Depends(basic_auth)) -> str:
    return user
