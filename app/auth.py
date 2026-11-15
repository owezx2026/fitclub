import re
import secrets
from datetime import datetime, timedelta

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from .extensions import db
from .models import User, UserSession
from .security import check_password, client_ip, hash_password, log_action

bp = Blueprint("auth", __name__)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?\d{10,15}$")


def _password_ok(p: str) -> bool:
    return len(p) >= 8 and any(c.isdigit() for c in p) and any(c.isalpha() for c in p)


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        f = request.form
        email = f.get("email", "").strip().lower()
        name = f.get("full_name", "").strip()
        phone = re.sub(r"[ ()-]", "", f.get("phone", ""))
        passport = f.get("passport", "").strip()
        pw = f.get("password", "")
        err = None
        if not EMAIL_RE.match(email) or len(email) > 120:
            err = "Некорректный email"
        elif not (2 <= len(name) <= 120):
            err = "Укажите ФИО"
        elif not PHONE_RE.match(phone):
            err = "Некорректный телефон"
        elif not _password_ok(pw):
            err = "Пароль: минимум 8 символов, буквы и цифры"
        elif User.query.filter_by(email=email).first():
            err = "Email уже зарегистрирован"
        if err:
            flash(err, "error")
        else:
            # роль клиента назначается только сервером, из формы не читается
            u = User(email=email, full_name=name, phone=phone, passport=passport or None,
                     password_hash=hash_password(pw), role="client")
            db.session.add(u)
            db.session.commit()
            log_action("register", email, user_id=u.id)
            flash("Регистрация выполнена, войдите", "ok")
            return redirect(url_for("auth.login"))
    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        pw = request.form.get("password", "")
        u = User.query.filter_by(email=email).first()
        now = datetime.utcnow()
        if u and u.locked_until and u.locked_until > now:
            log_action("login_locked", email, user_id=u.id)
            flash("Аккаунт временно заблокирован из-за неудачных попыток входа", "error")
        elif u and u.is_active_flag and check_password(pw, u.password_hash):
            u.failed_logins, u.locked_until = 0, None
            tok = secrets.token_hex(32)
            db.session.add(UserSession(user_id=u.id, token=tok, ip=client_ip()))
            db.session.commit()
            session.clear()
            session["sid"] = tok
            session.permanent = True
            login_user(u)
            log_action("login_ok", email, user_id=u.id)
            return redirect(url_for("client.cabinet") if u.role == "client"
                            else url_for("staff.classes") if u.role == "staff"
                            else url_for("admin.users"))
        else:
            if u:
                u.failed_logins += 1
                if u.failed_logins >= current_app.config["MAX_FAILED_LOGINS"]:
                    u.locked_until = now + timedelta(minutes=current_app.config["LOCK_MINUTES"])
                    u.failed_logins = 0
                db.session.commit()
            log_action("login_fail", email, user_id=u.id if u else None)
            flash("Неверный email или пароль", "error")  # одно сообщение для обоих случаев
    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    tok = session.get("sid")
    UserSession.query.filter_by(token=tok).update({"revoked": True})
    db.session.commit()
    log_action("logout")
    logout_user()
    session.clear()
    return redirect(url_for("public.index"))
