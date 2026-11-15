from datetime import date, timedelta

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import AccessCard, Booking, Membership, User, UserSession
from tests.conftest import csrf, login


# --- Шифрование и пароли ---
def test_password_is_hashed_bcrypt(app):
    u = User.query.filter_by(email="c1@t.t").one()
    assert u.password_hash.startswith("$2b$") and "Client1234" not in u.password_hash


def test_pii_encrypted_in_db_and_decrypted_in_orm(app):
    raw = db.session.execute(text("select phone, passport from users where email='c1@t.t'")).one()
    assert "+79001112233" not in raw[0] and "1234 567890" not in raw[1]
    assert raw[0].startswith("gAAAA")  # токен Fernet
    u = User.query.filter_by(email="c1@t.t").one()
    assert u.phone == "+79001112233" and u.passport == "1234 567890"


# --- CSRF ---
def test_post_without_csrf_rejected(client):
    r = client.post("/login", data={"email": "c1@t.t", "password": "Client1234"})
    assert r.status_code == 400


# --- Контроль доступа ---
def test_guest_redirected_from_cabinet(client):
    r = client.get("/cabinet/")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_client_cannot_open_admin_by_url(client):
    login(client, "c1@t.t", "Client1234")
    assert client.get("/admin/users").status_code == 403
    assert client.get("/admin/logs").status_code == 403
    assert client.get("/staff/checkin").status_code == 403


def test_staff_cannot_open_admin(client):
    login(client, "s@t.t", "Staff1234")
    assert client.get("/admin/users").status_code == 403
    assert client.get("/staff/classes").status_code == 200


def test_idor_cancel_foreign_booking(client, app):
    login(client, "c1@t.t", "Client1234")
    tok = csrf(client, "/schedule")
    client.post("/cabinet/book/1", data={"csrf_token": tok})
    b = Booking.query.one()
    client.post("/logout", data={"csrf_token": csrf(client, "/schedule")})
    # второй клиент пытается отменить чужую запись
    login(client, "c2@t.t", "Client1234")
    r = client.post(f"/cabinet/cancel/{b.id}", data={"csrf_token": csrf(client, "/schedule")})
    assert r.status_code == 403 and db.session.get(Booking, b.id).status == "booked"


def test_registration_cannot_set_admin_role(client):
    tok = csrf(client, "/register")
    client.post("/register", data={"email": "x@t.t", "full_name": "Хакер", "phone": "+79990001122",
                                   "password": "Passw0rd1", "role": "admin", "csrf_token": tok})
    assert User.query.filter_by(email="x@t.t").one().role == "client"


# --- Сессии и cookies ---
def test_session_cookie_flags(client):
    r = login(client, "c1@t.t", "Client1234")
    cookie = [h for h in r.headers.getlist("Set-Cookie") if h.startswith("session=")][-1]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie


def test_revoked_session_denied(client, app):
    login(client, "c1@t.t", "Client1234")
    assert client.get("/cabinet/").status_code == 200
    UserSession.query.update({"revoked": True})
    db.session.commit()
    assert client.get("/cabinet/").status_code == 302


def test_account_lockout_after_failed_logins(client):
    for _ in range(5):
        login(client, "c1@t.t", "wrong")
    r = login(client, "c1@t.t", "Client1234")
    assert "заблокирован" in r.get_data(as_text=True)


# --- XSS и SQL-инъекции ---
def test_xss_escaped_in_output(client, app):
    tok = csrf(client, "/register")
    client.post("/register", data={"email": "xss@t.t", "full_name": "<script>alert(1)</script>",
                                   "phone": "+79990001122", "password": "Passw0rd1", "csrf_token": tok})
    login(client, "a@t.t", "Admin1234")
    html = client.get("/admin/users").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html and "&lt;script&gt;" in html


def test_sql_injection_in_login(client):
    r = login(client, "' OR '1'='1' --", "x")
    assert "Неверный email или пароль" in r.get_data(as_text=True)


def test_security_headers(client):
    r = client.get("/")
    assert r.headers["X-Frame-Options"] == "DENY" and "default-src 'self'" in r.headers["Content-Security-Policy"]


# --- Заморозка абонемента и уникальность карт ---
def test_freeze_extends_membership(app):
    ms = Membership.query.one()
    end0 = ms.end_date
    ms.freeze(today=date.today())
    ms.unfreeze(today=date.today() + timedelta(days=5))
    assert ms.status == "active" and ms.end_date == end0 + timedelta(days=5) and ms.freeze_days_used == 5


def test_freeze_limit(app):
    ms = Membership.query.one()
    ms.freeze(today=date.today())
    ms.unfreeze(today=date.today() + timedelta(days=30))   # срезается лимитом 7
    assert ms.freeze_days_used == 7
    try:
        ms.freeze()
        assert False
    except ValueError:
        pass


def test_card_uid_unique_in_db(app):
    uid = User.query.filter_by(email="c1@t.t").one().id
    db.session.add(AccessCard(card_uid="AABBCCDD", user_id=uid)); db.session.commit()
    db.session.add(AccessCard(card_uid="AABBCCDD", user_id=uid))
    try:
        db.session.commit()
        assert False
    except IntegrityError:
        db.session.rollback()


def test_card_uid_format_check(app):
    uid = User.query.filter_by(email="c1@t.t").one().id
    db.session.add(AccessCard(card_uid="not-hex!", user_id=uid))
    try:
        db.session.commit()
        assert False
    except IntegrityError:
        db.session.rollback()
