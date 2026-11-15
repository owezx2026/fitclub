from datetime import date, datetime, timedelta

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from .extensions import db
from .models import Booking, GroupClass, Membership, Plan
from .security import log_action, roles_required

bp = Blueprint("client", __name__, url_prefix="/cabinet")


def _current_membership():
    return (Membership.query.filter(Membership.user_id == current_user.id,
                                    Membership.status.in_(("active", "frozen")))
            .order_by(Membership.end_date.desc()).first())


@bp.route("/")
@roles_required("client")
def cabinet():
    ms = _current_membership()
    bookings = (Booking.query.filter_by(user_id=current_user.id)
                .join(GroupClass).order_by(GroupClass.starts_at.desc()).limit(20).all())
    return render_template("cabinet.html", ms=ms, bookings=bookings, plans=Plan.query.all())


@bp.route("/buy/<int:plan_id>", methods=["POST"])
@roles_required("client")
def buy(plan_id):
    plan = db.session.get(Plan, plan_id) or abort(404)
    if _current_membership():
        flash("У вас уже есть действующий абонемент", "error")
    else:
        db.session.add(Membership(user_id=current_user.id, plan_id=plan.id,
                                  start_date=date.today(),
                                  end_date=date.today() + timedelta(days=plan.days)))
        db.session.commit()
        log_action("membership_buy", plan.name)
        flash("Абонемент оформлен", "ok")
    return redirect(url_for("client.cabinet"))


@bp.route("/freeze", methods=["POST"])
@roles_required("client")
def freeze():
    ms = _current_membership() or abort(404)
    try:
        ms.freeze()
        db.session.commit()
        log_action("membership_freeze", str(ms.id))
        flash("Абонемент заморожен", "ok")
    except ValueError as e:
        flash(str(e), "error")
    return redirect(url_for("client.cabinet"))


@bp.route("/unfreeze", methods=["POST"])
@roles_required("client")
def unfreeze():
    ms = _current_membership() or abort(404)
    try:
        ms.unfreeze()
        db.session.commit()
        log_action("membership_unfreeze", str(ms.id))
        flash("Заморозка снята, срок продлён", "ok")
    except ValueError as e:
        flash(str(e), "error")
    return redirect(url_for("client.cabinet"))


@bp.route("/book/<int:class_id>", methods=["POST"])
@roles_required("client")
def book(class_id):
    gc = db.session.get(GroupClass, class_id) or abort(404)
    ms = _current_membership()
    taken = Booking.query.filter_by(class_id=gc.id, status="booked").count()
    if not ms or ms.status != "active" or ms.end_date < gc.starts_at.date():
        flash("Нужен действующий (не замороженный) абонемент", "error")
    elif gc.starts_at < datetime.now():
        flash("Занятие уже прошло", "error")
    elif taken >= gc.capacity:
        flash("Мест нет", "error")
    elif Booking.query.filter_by(user_id=current_user.id, class_id=gc.id).first():
        flash("Вы уже записаны", "error")
    else:
        db.session.add(Booking(user_id=current_user.id, class_id=gc.id))
        db.session.commit()
        log_action("booking_create", str(gc.id))
        flash("Вы записаны", "ok")
    return redirect(url_for("client.cabinet"))


@bp.route("/cancel/<int:booking_id>", methods=["POST"])
@roles_required("client")
def cancel(booking_id):
    b = db.session.get(Booking, booking_id) or abort(404)
    if b.user_id != current_user.id:       # защита от обращения к чужим объектам (IDOR)
        log_action("idor_attempt", f"booking {booking_id}")
        abort(403)
    b.status = "cancelled"
    db.session.commit()
    log_action("booking_cancel", str(b.id))
    return redirect(url_for("client.cabinet"))
