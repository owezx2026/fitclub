from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from .extensions import db
from .models import AccessCard, AuditLog, ROLES, User, UserSession
from .security import log_action, roles_required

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
    return render_template("admin_cards.html", cards=AccessCard.query.order_by(AccessCard.id.desc()).limit(100).all())


@bp.route("/logs")
@roles_required("admin")
def logs():
    return render_template("admin_logs.html",
                           logs=AuditLog.query.order_by(AuditLog.id.desc()).limit(200).all())
