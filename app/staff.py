from datetime import datetime

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from .extensions import db
from .models import AccessCard, Booking, GroupClass, Membership, User, Visit
from .security import log_action, roles_required

bp = Blueprint("staff", __name__, url_prefix="/staff")


@bp.route("/classes", methods=["GET", "POST"])
@roles_required("staff", "admin")
def classes():
    if request.method == "POST":
        f = request.form
        try:
            starts = datetime.strptime(f["starts_at"], "%Y-%m-%dT%H:%M")
            cap, dur = int(f["capacity"]), int(f["duration_min"])
            title, hall = f["title"].strip(), f["hall"].strip()
            if not (title and hall and 1 <= cap <= 100 and 15 <= dur <= 240):
                raise ValueError
        except (KeyError, ValueError):
            flash("Проверьте поля формы", "error")
        else:
            db.session.add(GroupClass(title=title, hall=hall, starts_at=starts, capacity=cap,
                                      duration_min=dur, trainer_id=current_user.id))
            db.session.commit()
            log_action("class_create", title)
            flash("Занятие добавлено", "ok")
        return redirect(url_for("staff.classes"))
    q = GroupClass.query
    if current_user.role == "staff":
        q = q.filter_by(trainer_id=current_user.id)
    items = q.order_by(GroupClass.starts_at.desc()).limit(50).all()
    return render_template("staff_classes.html", classes=items)


@bp.route("/class/<int:class_id>")
@roles_required("staff", "admin")
def class_roster(class_id):
    gc = db.session.get(GroupClass, class_id) or abort(404)
    if current_user.role == "staff" and gc.trainer_id != current_user.id:
        abort(403)
    rows = Booking.query.filter_by(class_id=gc.id).filter(Booking.status != "cancelled").all()
    return render_template("roster.html", gc=gc, rows=rows)


@bp.route("/checkin", methods=["GET", "POST"])
@roles_required("staff", "admin")
def checkin():
    result = None
    card = None
    if request.method == "POST":
        uid = request.form.get("card_uid", "").strip().upper()
        card = AccessCard.query.filter_by(card_uid=uid).first()
        if not card:
            result = "denied_unknown"
        elif card.status != "active":
            result = "denied_blocked"
        else:
            ms = (Membership.query.filter_by(user_id=card.user_id, status="active")
                  .order_by(Membership.end_date.desc()).first())
            result = "ok" if ms and ms.end_date >= datetime.now().date() else "denied_no_membership"
        if card:
            db.session.add(Visit(card_id=card.id, entered_at=datetime.now(), result=result))
            db.session.commit()
        log_action("checkin", f"{uid}:{result}")
    return render_template("checkin.html", result=result, card=card)
