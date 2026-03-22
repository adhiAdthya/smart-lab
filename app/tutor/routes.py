from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from functools import wraps
from app.tutor import tutor_bp
from app.models import Lab, LabSession, CheckIn, HelpRequest, ActivityLog, User
from app import db
from datetime import date, datetime


def tutor_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role not in ("tutor", "admin"):
            flash("Tutor access required.", "danger")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


@tutor_bp.route("/dashboard")
@login_required
@tutor_required
def dashboard():
    my_labs = Lab.query.filter_by(tutor_id=current_user.id).all()
    upcoming = (
        LabSession.query.filter(
            LabSession.tutor_id == current_user.id,
            LabSession.date >= date.today(),
        )
        .order_by(LabSession.date, LabSession.start_time)
        .all()
    )
    pending_help = (
        HelpRequest.query.join(CheckIn)
        .join(LabSession)
        .filter(LabSession.tutor_id == current_user.id, HelpRequest.status == "pending")
        .count()
    )
    return render_template(
        "tutor/dashboard.html",
        my_labs=my_labs,
        upcoming=upcoming,
        pending_help=pending_help,
    )


@tutor_bp.route("/schedule")
@login_required
@tutor_required
def schedule():
    my_labs = Lab.query.filter_by(tutor_id=current_user.id).all()
    sessions = (
        LabSession.query.filter_by(tutor_id=current_user.id)
        .order_by(LabSession.date.desc(), LabSession.start_time)
        .all()
    )
    return render_template("tutor/schedule.html", sessions=sessions, my_labs=my_labs)


@tutor_bp.route("/schedule/create", methods=["POST"])
@login_required
@tutor_required
def create_session():
    lab_id = request.form.get("lab_id")
    session_date = request.form.get("date")
    start_time = request.form.get("start_time")
    end_time = request.form.get("end_time")
    topic = request.form.get("topic", "")
    max_students = request.form.get("max_students", 30)

    sess = LabSession(
        lab_id=int(lab_id),
        tutor_id=current_user.id,
        date=date.fromisoformat(session_date),
        start_time=datetime.strptime(start_time, "%H:%M").time(),
        end_time=datetime.strptime(end_time, "%H:%M").time(),
        topic=topic,
        max_students=int(max_students),
    )
    db.session.add(sess)
    db.session.commit()
    flash("Session created successfully.", "success")
    return redirect(url_for("tutor.schedule"))


@tutor_bp.route("/schedule/<int:session_id>/delete", methods=["POST"])
@login_required
@tutor_required
def delete_session(session_id):
    
    sess = LabSession.query.get_or_404(session_id)
    if sess.tutor_id != current_user.id:
        flash("Not authorized.", "danger")
        return redirect(url_for("tutor.schedule"))

    # only prevent deletion if there are *active* checkins; past/checked-out
    # records are harmless because the relationship is now configured with
    # cascade+ondelete, so they'll be removed automatically.  tutors complain if
    # they try to remove a session and the monitor shows "0 active students"
    # but the message below still appears, because `sess.checkins` includes
    # historical rows.  check the live flag instead.
    active_count = CheckIn.query.filter_by(session_id=session_id, is_active=True).count()
    if active_count:
        flash(
            "Cannot delete session; there are active check-ins. "
            "Please check students out before deleting the session.",
            "warning",
        )
        return redirect(url_for("tutor.schedule"))

    db.session.delete(sess)
    db.session.commit()
    flash("Session deleted.", "info")
    return redirect(url_for("tutor.schedule"))


@tutor_bp.route("/monitor/<int:session_id>")
@login_required
@tutor_required
def monitor(session_id):
    sess = LabSession.query.get_or_404(session_id)
    checkins = (
        CheckIn.query.filter_by(session_id=session_id, is_active=True)
        .all()
    )
    help_reqs = (
        HelpRequest.query.join(CheckIn)
        .filter(CheckIn.session_id == session_id, HelpRequest.status == "pending")
        .order_by(HelpRequest.timestamp.desc())
        .all()
    )
    return render_template(
        "tutor/monitor.html",
        session=sess,
        checkins=checkins,
        help_reqs=help_reqs,
    )


@tutor_bp.route("/help/<int:help_id>/respond", methods=["POST"])
@login_required
@tutor_required
def respond_help(help_id):
    hr = HelpRequest.query.get_or_404(help_id)
    hr.response = request.form.get("response", "")
    hr.status = "resolved"
    db.session.commit()
    flash("Response sent.", "success")
    return redirect(request.referrer or url_for("tutor.dashboard"))


@tutor_bp.route("/checkin/<int:session_id>", methods=["POST"])
@login_required
@tutor_required
def manual_checkin(session_id):
    """Tutor manually checks in a student by student_id."""
    sess = LabSession.query.get_or_404(session_id)
    student_id_field = request.form.get("student_id_field", "").strip()
    student = User.query.filter_by(student_id=student_id_field).first()
    if not student:
        student = User.query.filter(User.email == student_id_field, User.role == "student").first()
    if not student:
        flash("Student not found.", "danger")
        return redirect(url_for("tutor.monitor", session_id=session_id))
    existing = CheckIn.query.filter_by(student_id=student.id, session_id=session_id, is_active=True).first()
    if existing:
        flash(f"{student.name} is already checked in.", "info")
        return redirect(url_for("tutor.monitor", session_id=session_id))
    ci = CheckIn(student_id=student.id, session_id=session_id)
    db.session.add(ci)
    db.session.commit()
    flash(f"{student.name} checked in.", "success")
    return redirect(url_for("tutor.monitor", session_id=session_id))


@tutor_bp.route("/checkout/<int:checkin_id>", methods=["POST"])
@login_required
@tutor_required
def manual_checkout(checkin_id):
    ci = CheckIn.query.get_or_404(checkin_id)
    ci.is_active = False
    ci.check_out_time = datetime.utcnow()
    ci.shutdown_comment = request.form.get("comment", "")
    db.session.commit()
    flash("Student checked out.", "success")
    return redirect(request.referrer or url_for("tutor.dashboard"))
