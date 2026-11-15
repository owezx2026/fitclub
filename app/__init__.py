from flask import Flask, render_template

from .config import Config
from .extensions import db, login_manager, csrf


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from .auth import bp as auth_bp
    from .public import bp as public_bp
    from .client import bp as client_bp
    from .staff import bp as staff_bp
    from .admin import bp as admin_bp
    for b in (auth_bp, public_bp, client_bp, staff_bp, admin_bp):
        app.register_blueprint(b)

    labels = {"booked": "записан", "attended": "посетил", "cancelled": "отменено",
              "ok": "проход разрешён", "denied_unknown": "карта не найдена",
              "denied_blocked": "карта заблокирована", "denied_no_membership": "нет действующего абонемента",
              "active": "действует", "blocked": "заблокирована"}
    app.jinja_env.filters["ru"] = lambda v: labels.get(v, v)

    @app.after_request
    def headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self'"
        return resp

    @app.errorhandler(403)
    def e403(e):
        return render_template("error.html", code=403, text="Доступ запрещён"), 403

    @app.errorhandler(404)
    def e404(e):
        return render_template("error.html", code=404, text="Страница не найдена"), 404

    return app
