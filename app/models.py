from datetime import datetime, date, timedelta

from flask_login import UserMixin
from sqlalchemy import CheckConstraint, UniqueConstraint

from .extensions import db, login_manager
from .security import EncryptedString

ROLES = ("client", "staff", "admin")


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(100), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(EncryptedString)          # шифруется
    passport = db.Column(EncryptedString)       # шифруется
    role = db.Column(db.String(10), nullable=False, default="client")
    is_active_flag = db.Column(db.Boolean, nullable=False, default=True)
    failed_logins = db.Column(db.Integer, nullable=False, default=0)
    locked_until = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (CheckConstraint("role in ('client','staff','admin')",
                                      name="ck_users_role"),)

    @property
    def is_active(self):
        return self.is_active_flag


class UserSession(db.Model):
    """Серверная запись о сессии: позволяет принудительно завершить сессию."""
    __tablename__ = "user_sessions"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    token = db.Column(db.String(64), unique=True, nullable=False)
    ip = db.Column(db.String(45))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    revoked = db.Column(db.Boolean, nullable=False, default=False)


class Plan(db.Model):
    __tablename__ = "plans"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(60), nullable=False)
    days = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    max_freeze_days = db.Column(db.Integer, nullable=False, default=0)


class Membership(db.Model):
    __tablename__ = "memberships"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    plan_id = db.Column(db.Integer, db.ForeignKey("plans.id"), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(10), nullable=False, default="active")  # active/frozen/expired
    frozen_from = db.Column(db.Date)
    freeze_days_used = db.Column(db.Integer, nullable=False, default=0)
    plan = db.relationship("Plan")
    user = db.relationship("User")
    __table_args__ = (CheckConstraint("status in ('active','frozen','expired')",
                                      name="ck_membership_status"),)

    def freeze(self, today=None):
        today = today or date.today()
        if self.status != "active":
            raise ValueError("Заморозить можно только действующий абонемент")
        if self.freeze_days_used >= self.plan.max_freeze_days:
            raise ValueError("Лимит дней заморозки исчерпан")
        self.status, self.frozen_from = "frozen", today

    def unfreeze(self, today=None):
        today = today or date.today()
        if self.status != "frozen":
            raise ValueError("Абонемент не заморожен")
        left = self.plan.max_freeze_days - self.freeze_days_used
        days = max(0, min((today - self.frozen_from).days, left))
        self.freeze_days_used += days
        self.end_date = self.end_date + timedelta(days=days)
        self.status, self.frozen_from = "active", None


class AccessCard(db.Model):
    __tablename__ = "access_cards"
    id = db.Column(db.Integer, primary_key=True)
    card_uid = db.Column(db.String(16), nullable=False, unique=True)  # уникальность на уровне БД
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    status = db.Column(db.String(10), nullable=False, default="active")  # active/blocked
    issued_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship("User")
    __table_args__ = (
        CheckConstraint("card_uid ~ '^[0-9A-F]{8,16}$'", name="ck_card_uid_format"),
        CheckConstraint("status in ('active','blocked')", name="ck_card_status"),
    )


class GroupClass(db.Model):
    __tablename__ = "group_classes"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(80), nullable=False)
    trainer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    hall = db.Column(db.String(30), nullable=False)
    starts_at = db.Column(db.DateTime, nullable=False, index=True)
    duration_min = db.Column(db.Integer, nullable=False, default=60)
    capacity = db.Column(db.Integer, nullable=False, default=15)
    trainer = db.relationship("User")
    __table_args__ = (CheckConstraint("capacity > 0", name="ck_class_capacity"),)


class Booking(db.Model):
    __tablename__ = "bookings"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    class_id = db.Column(db.Integer, db.ForeignKey("group_classes.id"), nullable=False, index=True)
    status = db.Column(db.String(10), nullable=False, default="booked")  # booked/cancelled/attended
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship("User")
    group_class = db.relationship("GroupClass")
    __table_args__ = (UniqueConstraint("user_id", "class_id", name="uq_booking_user_class"),)


class Visit(db.Model):
    """Проходы по картам доступа."""
    __tablename__ = "visits"
    id = db.Column(db.Integer, primary_key=True)
    card_id = db.Column(db.Integer, db.ForeignKey("access_cards.id"), nullable=False, index=True)
    entered_at = db.Column(db.DateTime, nullable=False, index=True)
    result = db.Column(db.String(20), nullable=False)  # ok / denied_*


class AuditLog(db.Model):
    __tablename__ = "audit_log"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    action = db.Column(db.String(40), nullable=False, index=True)
    ip = db.Column(db.String(45))
    details = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)


@login_manager.user_loader
def load_user(uid):
    from flask import session
    user = db.session.get(User, int(uid))
    token = session.get("sid")
    if user is None or not user.is_active_flag or not token:
        return None
    s = UserSession.query.filter_by(token=token, user_id=user.id, revoked=False).first()
    return user if s else None
