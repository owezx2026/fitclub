import os

os.environ["SECRET_KEY"] = "test-secret"
os.environ["DATABASE_URL"] = "postgresql+psycopg2://fitclub:fitclub@localhost:5432/fitclub_test"
os.environ["COOKIE_SECURE"] = "0"
from cryptography.fernet import Fernet
os.environ["FIELD_ENCRYPTION_KEY"] = Fernet.generate_key().decode()

import re
import pytest
from datetime import datetime, timedelta, date

from app import create_app
from app.config import Config
from app.extensions import db
from app.models import GroupClass, Membership, Plan, User
from app.security import hash_password


class TestConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = True


@pytest.fixture()
def app():
    app = create_app(TestConfig)

    @app.before_request
    def _fresh_request_state():
        # фикстура держит один app-контекст на весь тест, поэтому g живёт дольше
        # одного запроса; в боевом режиме у каждого запроса свой контекст
        from flask import g
        g.pop("csrf_token", None)
        g.pop("_login_user", None)

    with app.app_context():
        db.drop_all()
        db.create_all()
        plan = Plan(name="Месяц", days=30, price=2500, max_freeze_days=7)
        db.session.add(plan)
        users = {
            "admin": User(email="a@t.t", full_name="Адм", role="admin", password_hash=hash_password("Admin1234")),
            "staff": User(email="s@t.t", full_name="Тренер", role="staff", password_hash=hash_password("Staff1234")),
            "c1": User(email="c1@t.t", full_name="Клиент 1", role="client", phone="+79001112233",
                       passport="1234 567890", password_hash=hash_password("Client1234")),
            "c2": User(email="c2@t.t", full_name="Клиент 2", role="client", password_hash=hash_password("Client1234")),
        }
        db.session.add_all(users.values())
        db.session.flush()
        db.session.add(GroupClass(title="Йога", hall="Зал 1", trainer_id=users["staff"].id,
                                  starts_at=datetime.now() + timedelta(days=1), capacity=1))
        db.session.add(Membership(user_id=users["c1"].id, plan_id=plan.id, start_date=date.today(),
                                  end_date=date.today() + timedelta(days=30)))
        db.session.commit()
        yield app


@pytest.fixture()
def client(app):
    return app.test_client()


def csrf(client, url):
    html = client.get(url).get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def login(client, email, password):
    tok = csrf(client, "/login")
    return client.post("/login", data={"email": email, "password": password, "csrf_token": tok})
