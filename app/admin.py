import re

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from .extensions import db
from .models import AccessCard, AuditLog, ROLES, User, UserSession
from .security import hash_password, log_action, roles_required

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?\d{10,15}$")


def _password_ok(p: str) -> bool:
    return len(p) >= 8 and any(c.isdigit() for c in p) and any(c.isalpha() for c in p)

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/users")
@roles_required("admin")
def users():
    return render_template("admin_users.html", users=User.query.order_by(User.id.desc()).limit(200).all(),
                           roles=ROLES)


@bp.route("/users/<int:uid>/role", methods=["POST"])
@roles_required("admin")
def set_role(uid):
    u = db.session.get(User, uid) or abort(404)
    role = request.form.get("role")
    if role not in ROLES:
        abort(400)
    u.role = role
    UserSession.query.filter_by(user_id=u.id).update({"revoked": True})
    db.session.commit()
    log_action("role_change", f"user {uid} -> {role}")
    return redirect(url_for("admin.users"))


@bp.route("/users/<int:uid>/toggle", methods=["POST"])
@roles_required("admin")
def toggle(uid):
    u = db.session.get(User, uid) or abort(404)
    u.is_active_flag = not u.is_active_flag
    if not u.is_active_flag:
        UserSession.query.filter_by(user_id=u.id).update({"revoked": True})
    db.session.commit()
    log_action("user_toggle", f"user {uid} active={u.is_active_flag}")
    return redirect(url_for("admin.users"))


@bp.route("/users/create", methods=["GET", "POST"])
@roles_required("admin")
def create_user():
    if request.method == "POST":
        f = request.form
        email = f.get("email", "").strip().lower()
        full_name = f.get("full_name", "").strip()
        phone = re.sub(r"[ ()-]", "", f.get("phone", ""))
        password = f.get("password", "")
        role = f.get("role", "client")
        err = None
        if not EMAIL_RE.match(email) or len(email) > 120:
            err = "Некорректный email"
        elif not (2 <= len(full_name) <= 120):
            err = "Укажите ФИО"
        elif phone and not PHONE_RE.match(phone):
            err = "Некорректный телефон"
        elif not _password_ok(password):
            err = "Пароль: минимум 8 символов, буквы и цифры"
        elif role not in ROLES:
            err = "Некорректная роль"
        elif User.query.filter_by(email=email).first():
            err = "Email уже зарегистрирован"
        if err:
            flash(err, "error")
            users = User.query.order_by(User.id.desc()).limit(200).all()
            return render_template("admin_users.html", users=users, roles=ROLES)
        u = User(email=email, full_name=full_name, phone=phone or None,
                 password_hash=hash_password(password), role=role)
        db.session.add(u)
        db.session.commit()
        log_action("user_create", f"user {u.id} {email} role={role}")
        flash("Пользователь создан", "ok")
        return redirect(url_for("admin.users"))
    return redirect(url_for("admin.users"))


@bp.route("/cards", methods=["GET", "POST"])
@roles_required("admin")
def cards():
    if request.method == "POST":
        uid = request.form.get("card_uid", "").strip().upper()
        try:
            user_id = int(request.form.get("user_id", ""))
        except ValueError:
            flash("Укажите ID клиента", "error")
            return redirect(url_for("admin.cards"))
        try:
            db.session.add(AccessCard(card_uid=uid, user_id=user_id))
            db.session.commit()
            log_action("card_issue", uid)
            flash("Карта выдана", "ok")
        except IntegrityError:
            db.session.rollback()
            log_action("card_duplicate", uid)
            flash("Карта с таким ID уже существует или данные некорректны", "error")
        return redirect(url_for("admin.cards"))
    q = request.args.get("q", "").strip()
    cards_query = AccessCard.query
    if q:
        cards_query = cards_query.filter(AccessCard.card_uid.ilike(f"%{q}%"))
    cards = cards_query.order_by(AccessCard.id.desc()).limit(100).all()
    return render_template("admin_cards.html", cards=cards, q=q)


@bp.route("/logs")
@roles_required("admin")
def logs():
    return render_template("admin_logs.html",
                           logs=AuditLog.query.order_by(AuditLog.id.desc()).limit(200).all())
