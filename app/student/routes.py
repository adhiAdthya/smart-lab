from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from functools import wraps
from app.student import student_bp
from app.models import Lab, LabSession, LabRequest, CheckIn, HelpRequest
from app import db
from datetime import date, datetime


def student_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "student":
            flash("Student access required.", "danger")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


@student_bp.route("/dashboard")
@login_required
@student_required
def dashboard():
    upcoming_sessions = (
        LabSession.query.filter(LabSession.date >= date.today())
        .order_by(LabSession.date, LabSession.start_time)
        .limit(10)
        .all()
    )
    my_requests = (
        LabRequest.query.filter_by(student_id=current_user.id)
        .order_by(LabRequest.created_at.desc())
        .all()
    )
    active_checkin = CheckIn.query.filter_by(
        student_id=current_user.id, is_active=True
    ).first()
    return render_template(
        "student/dashboard.html",
        upcoming_sessions=upcoming_sessions,
        my_requests=my_requests,
        active_checkin=active_checkin,
    )


@student_bp.route("/request", methods=["GET", "POST"])
@login_required
@student_required
def request_lab():
    labs = Lab.query.all()
    if request.method == "POST":
        lab_id = request.form.get("lab_id")
        req_date = request.form.get("date")
        reason = request.form.get("reason", "").strip()
        if not reason:
            flash("Please provide a reason.", "warning")
            return redirect(url_for("student.request_lab"))
        existing = LabRequest.query.filter_by(
            student_id=current_user.id,
            lab_id=lab_id,
            requested_date=date.fromisoformat(req_date),
            status="pending",
        ).first()
        if existing:
            flash("You already have a pending request for this lab on that date.", "warning")
            return redirect(url_for("student.request_lab"))
        req = LabRequest(
            student_id=current_user.id,
            lab_id=int(lab_id),
            requested_date=date.fromisoformat(req_date),
            reason=reason,
        )
        db.session.add(req)
        db.session.commit()
        flash("Lab request submitted! The admin will review it shortly.", "success")
        return redirect(url_for("student.dashboard"))
    return render_template("student/request.html", labs=labs, today=date.today().isoformat())


@student_bp.route("/session/<int:checkin_id>")
@login_required
@student_required
def session_view(checkin_id):
    ci = CheckIn.query.get_or_404(checkin_id)
    if ci.student_id != current_user.id:
        flash("Not authorized.", "danger")
        return redirect(url_for("student.dashboard"))
    help_reqs = HelpRequest.query.filter_by(checkin_id=checkin_id).order_by(HelpRequest.timestamp.desc()).all()
    return render_template("student/session.html", checkin=ci, help_reqs=help_reqs)


@student_bp.route("/session/<int:checkin_id>/help", methods=["POST"])
@login_required
@student_required
def send_help(checkin_id):
    ci = CheckIn.query.get_or_404(checkin_id)
    if ci.student_id != current_user.id:
        flash("Not authorized.", "danger")
        return redirect(url_for("student.dashboard"))
    query = request.form.get("query", "").strip()
    if not query:
        flash("Please enter your question.", "warning")
        return redirect(url_for("student.session_view", checkin_id=checkin_id))
    hr = HelpRequest(checkin_id=checkin_id, question=query)
    db.session.add(hr)
    db.session.commit()

    # Emit via SocketIO to tutor
    from app import socketio
    socketio.emit(
        "new_help",
        {
            "checkin_id": checkin_id,
            "student": current_user.name,
            "query": query,
            "session_id": ci.session_id,
            "timestamp": hr.timestamp.strftime("%H:%M:%S"),
        },
        room=f"session_{ci.session_id}",
    )
    flash("Help request sent to your tutor!", "success")
    return redirect(url_for("student.session_view", checkin_id=checkin_id))


@student_bp.route("/session/<int:checkin_id>/checkout", methods=["POST"])
@login_required
@student_required
def checkout(checkin_id):
    ci = CheckIn.query.get_or_404(checkin_id)
    if ci.student_id != current_user.id:
        flash("Not authorized.", "danger")
        return redirect(url_for("student.dashboard"))
    if not ci.is_active:
        flash("You are already checked out.", "warning")
        return redirect(url_for("student.dashboard"))

    ci.is_active = False
    ci.check_out_time = datetime.utcnow()
    ci.shutdown_comment = "Student self-checkout"
    db.session.commit()

    # Notify tutor monitor in real-time
    from app import socketio
    socketio.emit(
        "student_checkout",
        {
            "checkin_id": checkin_id,
            "session_id": ci.session_id,
            "comment": "Student self-checkout",
        },
        room=f"session_{ci.session_id}",
    )
    flash("You have been checked out successfully. Goodbye! 👋", "success")
    return redirect(url_for("student.dashboard"))

