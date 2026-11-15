"""Механизмы защиты: шифрование полей, хеширование паролей, роли, аудит."""
from functools import wraps

import bcrypt
from cryptography.fernet import Fernet, InvalidToken
from flask import abort, current_app, request
from flask_login import current_user
from sqlalchemy.types import Text, TypeDecorator

from .extensions import db


def hash_password(password: str) -> str:
    # bcrypt сам генерирует соль и кладёт её в хеш
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12)).decode()


def check_password(password: str, pw_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), pw_hash.encode())
    except ValueError:
        return False


_fernet = None


def fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        _fernet = Fernet(current_app.config["FIELD_ENCRYPTION_KEY"].encode())
    return _fernet


class EncryptedString(TypeDecorator):
    """Шифрует значение перед записью в PostgreSQL и расшифровывает при чтении."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return fernet().encrypt(value.encode()).decode()

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        try:
            return fernet().decrypt(value.encode()).decode()
        except InvalidToken:
            return "[ошибка расшифровки]"


def roles_required(*roles):
    def deco(fn):
        @wraps(fn)
        def wrapper(*a, **kw):
            if not current_user.is_authenticated:
                return current_app.login_manager.unauthorized()
            if current_user.role not in roles:
                log_action("access_denied", f"{request.method} {request.path}")
                abort(403)
            return fn(*a, **kw)
        return wrapper
    return deco


def client_ip() -> str:
    return request.remote_addr or "-"


def log_action(action: str, details: str = "", user_id=None):
    from .models import AuditLog
    uid = user_id if user_id is not None else (
        current_user.id if current_user.is_authenticated else None)
    db.session.add(AuditLog(user_id=uid, action=action, ip=client_ip(),
                            details=details[:500]))
    db.session.commit()
