from datetime import datetime

from flask import Blueprint, render_template

from .models import GroupClass, Plan

bp = Blueprint("public", __name__)


@bp.route("/")
def index():
    return render_template("index.html")


@bp.route("/schedule")
def schedule():
    classes = (GroupClass.query.filter(GroupClass.starts_at >= datetime.now())
               .order_by(GroupClass.starts_at).limit(50).all())
    return render_template("schedule.html", classes=classes)


@bp.route("/plans")
def plans():
    return render_template("plans.html", plans=Plan.query.order_by(Plan.price).all())
