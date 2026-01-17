from flask import request, jsonify
from datetime import datetime
from app.api import api_bp
from app.models import CheckIn, ActivityLog, HelpRequest, AppBlocklist, LabSession, User
from app import db, socketio


@api_bp.route("/session-config/<int:lab_id>", methods=["GET"])
def session_config(lab_id):
    """Client agent fetches blocklist and active session for this lab."""
    blocklist = AppBlocklist.query.filter_by(lab_id=lab_id).all()
    today = datetime.utcnow().date()
    session = LabSession.query.filter_by(lab_id=lab_id, date=today).first()
    return jsonify({
        "blocklist": [b.app_name for b in blocklist],
        "session_id": session.id if session else None,
    })


@api_bp.route("/checkin", methods=["POST"])
def checkin():
    data = request.get_json()
    student_id = data.get("student_id")
    session_id = data.get("session_id")
    student = User.query.get(student_id)
    if not student or not session_id:
        return jsonify({"error": "Invalid student or session"}), 400
    existing = CheckIn.query.filter_by(student_id=student_id, session_id=session_id, is_active=True).first()
    if existing:
        return jsonify({"checkin_id": existing.id, "status": "already"})
    ci = CheckIn(student_id=student_id, session_id=session_id)
    db.session.add(ci)
    db.session.commit()
    socketio.emit("student_checkin", {
        "checkin_id": ci.id,
        "student": student.name,
        "student_id_field": student.student_id,
        "session_id": session_id,
    }, room=f"session_{session_id}")
    return jsonify({"checkin_id": ci.id, "status": "ok"})


@api_bp.route("/checkout", methods=["POST"])
def checkout():
    data = request.get_json()
    checkin_id = data.get("checkin_id")
    comment = data.get("comment", "")
    ci = CheckIn.query.get(checkin_id)
    if not ci:
        return jsonify({"error": "CheckIn not found"}), 404
    ci.is_active = False
    ci.check_out_time = datetime.utcnow()
    ci.shutdown_comment = comment
    db.session.commit()
    socketio.emit("student_checkout", {
        "checkin_id": checkin_id,
        "session_id": ci.session_id,
        "comment": comment,
    }, room=f"session_{ci.session_id}")
    return jsonify({"status": "ok"})


@api_bp.route("/log", methods=["POST"])
def log_activity():
    data = request.get_json()
    checkin_id = data.get("checkin_id")
    log_type = data.get("log_type")
    content = data.get("content", "")
    ci = CheckIn.query.get(checkin_id)
    if not ci:
        return jsonify({"error": "CheckIn not found"}), 404
    log = ActivityLog(checkin_id=checkin_id, log_type=log_type, content=content)
    db.session.add(log)
    db.session.commit()
    socketio.emit("new_activity", {
        "checkin_id": checkin_id,
        "log_type": log_type,
        "content": content,
        "session_id": ci.session_id,
        "timestamp": log.timestamp.strftime("%H:%M:%S"),
    }, room=f"session_{ci.session_id}")
    return jsonify({"status": "ok"})


@api_bp.route("/help", methods=["POST"])
def help_request():
    data = request.get_json()
    checkin_id = data.get("checkin_id")
    query = data.get("query", "")
    ci = CheckIn.query.get(checkin_id)
    if not ci:
        return jsonify({"error": "CheckIn not found"}), 404
    hr = HelpRequest(checkin_id=checkin_id, question=query)
    db.session.add(hr)
    db.session.commit()
    student = User.query.get(ci.student_id)
    socketio.emit("new_help", {
        "checkin_id": checkin_id,
        "help_id": hr.id,
        "student": student.name if student else "Unknown",
        "query": query,
        "session_id": ci.session_id,
        "timestamp": hr.timestamp.strftime("%H:%M:%S"),
    }, room=f"session_{ci.session_id}")
    return jsonify({"status": "ok", "help_id": hr.id})


@api_bp.route("/shutdown-comment", methods=["POST"])
def shutdown_comment():
    data = request.get_json()
    checkin_id = data.get("checkin_id")
    comment = data.get("comment", "")
    ci = CheckIn.query.get(checkin_id)
    if not ci:
        return jsonify({"error": "not found"}), 404
    ci.shutdown_comment = comment
    ci.is_active = False
    ci.check_out_time = datetime.utcnow()
    db.session.commit()
    return jsonify({"status": "ok"})


@api_bp.route("/active-checkins/<int:lab_id>", methods=["GET"])
def active_checkins(lab_id):
    """Helper: returns all active checkin IDs for a lab's today session.
    Visit http://localhost:5000/api/active-checkins/1 in browser to find checkin_id.
    """
    today = datetime.utcnow().date()
    session = LabSession.query.filter_by(lab_id=lab_id, date=today).first()
    if not session:
        return jsonify({"error": "No session today for this lab"}), 404
    checkins = CheckIn.query.filter_by(session_id=session.id, is_active=True).all()
    result = []
    for ci in checkins:
        student = User.query.get(ci.student_id)
        result.append({
            "checkin_id": ci.id,
            "student_name": student.name if student else "?",
            "student_id": student.student_id if student else "?",
            "check_in_time": ci.check_in_time.strftime("%H:%M:%S"),
        })
    return jsonify({
        "session_id": session.id,
        "session_topic": session.topic,
        "active_checkins": result,
    })

