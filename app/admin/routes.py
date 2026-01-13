from flask import render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from functools import wraps
from app.admin import admin_bp
from app.models import User, Lab, LabSession, LabRequest, CheckIn, ActivityLog, AppBlocklist, HelpRequest
from app import db
from datetime import date


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "admin":
            flash("Admin access required.", "danger")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


@admin_bp.route("/dashboard")
@login_required
@admin_required
def dashboard():
    total_labs = Lab.query.count()
    total_users = User.query.count()
    pending_requests = LabRequest.query.filter_by(status="pending").count()
    active_checkins = CheckIn.query.filter_by(is_active=True).count()
    today_sessions = LabSession.query.filter_by(date=date.today()).count()
    recent_logs = ActivityLog.query.order_by(ActivityLog.timestamp.desc()).limit(10).all()
    return render_template(
        "admin/dashboard.html",
        total_labs=total_labs,
        total_users=total_users,
        pending_requests=pending_requests,
        active_checkins=active_checkins,
        today_sessions=today_sessions,
        recent_logs=recent_logs,
    )


# ---- Labs ----
@admin_bp.route("/labs")
@login_required
@admin_required
def labs():
    labs = Lab.query.all()
    tutors = User.query.filter_by(role="tutor").all()
    return render_template("admin/labs.html", labs=labs, tutors=tutors)


@admin_bp.route("/labs/create", methods=["POST"])
@login_required
@admin_required
def create_lab():
    name = request.form.get("name")
    location = request.form.get("location")
    capacity = request.form.get("capacity", 30)
    tutor_id = request.form.get("tutor_id") or None
    lab = Lab(name=name, location=location, capacity=int(capacity), tutor_id=tutor_id)
    db.session.add(lab)
    db.session.commit()
    flash(f"Lab '{name}' created successfully.", "success")
    return redirect(url_for("admin.labs"))


@admin_bp.route("/labs/<int:lab_id>/edit", methods=["POST"])
@login_required
@admin_required
def edit_lab(lab_id):
    lab = Lab.query.get_or_404(lab_id)
    lab.name = request.form.get("name", lab.name)
    lab.location = request.form.get("location", lab.location)
    lab.capacity = int(request.form.get("capacity", lab.capacity))
    lab.tutor_id = request.form.get("tutor_id") or None
    db.session.commit()
    flash("Lab updated.", "success")
    return redirect(url_for("admin.labs"))


@admin_bp.route("/labs/<int:lab_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_lab(lab_id):
    lab = Lab.query.get_or_404(lab_id)
    db.session.delete(lab)
    db.session.commit()
    flash("Lab deleted.", "info")
    return redirect(url_for("admin.labs"))


# ---- Users ----
@admin_bp.route("/users")
@login_required
@admin_required
def users():
    all_users = User.query.order_by(User.role).all()
    return render_template("admin/users.html", users=all_users)


@admin_bp.route("/users/create", methods=["POST"])
@login_required
@admin_required
def create_user():
    name = request.form.get("name")
    email = request.form.get("email").strip().lower()
    student_id = request.form.get("student_id") or None
    role = request.form.get("role", "student")
    password = request.form.get("password", "password123")
    if User.query.filter_by(email=email).first():
        flash("Email already exists.", "danger")
        return redirect(url_for("admin.users"))
    user = User(name=name, email=email, student_id=student_id, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    flash(f"User '{name}' created.", "success")
    return redirect(url_for("admin.users"))


@admin_bp.route("/users/<int:user_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("Cannot delete yourself.", "danger")
        return redirect(url_for("admin.users"))
    db.session.delete(user)
    db.session.commit()
    flash("User deleted.", "info")
    return redirect(url_for("admin.users"))


# ---- Lab Requests ----
@admin_bp.route("/requests")
@login_required
@admin_required
def requests_view():
    reqs = LabRequest.query.order_by(LabRequest.created_at.desc()).all()
    return render_template("admin/requests.html", requests=reqs)


@admin_bp.route("/requests/<int:req_id>/approve", methods=["POST"])
@login_required
@admin_required
def approve_request(req_id):
    req = LabRequest.query.get_or_404(req_id)
    req.status = "approved"
    req.admin_note = request.form.get("note", "")
    db.session.commit()
    flash("Request approved.", "success")
    return redirect(url_for("admin.requests_view"))


@admin_bp.route("/requests/<int:req_id>/reject", methods=["POST"])
@login_required
@admin_required
def reject_request(req_id):
    req = LabRequest.query.get_or_404(req_id)
    req.status = "rejected"
    req.admin_note = request.form.get("note", "")
    db.session.commit()
    flash("Request rejected.", "info")
    return redirect(url_for("admin.requests_view"))


# ---- Blocklist ----
@admin_bp.route("/blocklist")
@login_required
@admin_required
def blocklist():
    labs = Lab.query.all()
    entries = AppBlocklist.query.order_by(AppBlocklist.lab_id).all()
    return render_template("admin/blocklist.html", labs=labs, entries=entries)


@admin_bp.route("/blocklist/add", methods=["POST"])
@login_required
@admin_required
def add_blocklist():
    lab_id = request.form.get("lab_id")
    app_name = request.form.get("app_name", "").strip()
    if app_name and lab_id:
        entry = AppBlocklist(lab_id=int(lab_id), app_name=app_name)
        db.session.add(entry)
        db.session.commit()
        flash(f"'{app_name}' added to blocklist.", "success")
    return redirect(url_for("admin.blocklist"))


@admin_bp.route("/blocklist/<int:entry_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_blocklist(entry_id):
    entry = AppBlocklist.query.get_or_404(entry_id)
    db.session.delete(entry)
    db.session.commit()
    flash("Entry removed.", "info")
    return redirect(url_for("admin.blocklist"))


# ---- Logs ----
@admin_bp.route("/logs")
@login_required
@admin_required
def logs():
    log_type = request.args.get("type", "")
    query = ActivityLog.query.order_by(ActivityLog.timestamp.desc())
    if log_type:
        query = query.filter_by(log_type=log_type)
    all_logs = query.limit(200).all()
    help_reqs = HelpRequest.query.order_by(HelpRequest.timestamp.desc()).limit(50).all()
    return render_template("admin/logs.html", logs=all_logs, help_reqs=help_reqs, log_type=log_type)
