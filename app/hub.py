from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from .extensions import db
from .models import Item
from .utils import current_user, login_required, save_photo

bp = Blueprint("hub", __name__)
MODULES = {"notices": ("Notice board", "megaphone"), "events": ("Events", "calendar-event"),
           "courses": ("Courses", "journal-bookmark")}


@bp.app_context_processor
def inject():
    return dict(modules=MODULES)


@bp.route("/campus/<kind>", methods=["GET", "POST"])
@login_required
def module(kind):
    admin = current_user().role == "admin"
    if kind not in MODULES and not (kind == "inbox" and admin):
        abort(404)
    if request.method == "POST":
        if not admin:
            abort(403)
        if request.form.get("delete"):
            item = Item.query.filter_by(id=request.form["delete"], kind=kind).first_or_404()
            db.session.delete(item)
        else:
            title, body = request.form.get("title", "").strip(), request.form.get("body", "").strip()
            if title and body:
                db.session.add(Item(kind=kind, title=title[:150], body=body))
            else:
                flash("Enter both a title and details.", "danger")
        db.session.commit()
        return redirect(url_for("hub.module", kind=kind))
    items = Item.query.filter_by(kind=kind).order_by(Item.id.desc()).all()
    return render_template("module.html", kind=kind, items=items, admin=admin,
                           name=MODULES.get(kind, ("Contact inbox",))[0])


@bp.route("/account", methods=["GET", "POST"])
@login_required
def account():
    u = current_user()
    target, field = (u.student, "profile_photo") if u.student else (u, "photo")
    if request.method == "POST":
        old = getattr(target, field)
        name, err = save_photo(request.files.get("photo"), old)
        if err:
            flash(err, "danger")
        elif name != old:
            setattr(target, field, name)
            db.session.commit()
            flash("Profile picture updated.", "success")
        return redirect(url_for("hub.account"))
    return render_template("account.html", photo=getattr(target, field))
