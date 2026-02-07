from datetime import datetime
from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    student_id = db.Column(db.String(50), unique=True, nullable=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student")  # admin/tutor/student

    labs = db.relationship("Lab", backref="tutor", lazy=True, foreign_keys="Lab.tutor_id")
    sessions = db.relationship("LabSession", backref="tutor", lazy=True, foreign_keys="LabSession.tutor_id")
    requests = db.relationship("LabRequest", backref="student", lazy=True, foreign_keys="LabRequest.student_id")
    checkins = db.relationship("CheckIn", backref="student", lazy=True, foreign_keys="CheckIn.student_id")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"


class Lab(db.Model):
    __tablename__ = "labs"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    capacity = db.Column(db.Integer, default=30)
    tutor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    sessions = db.relationship("LabSession", backref="lab", lazy=True, cascade="all, delete-orphan")
    requests = db.relationship("LabRequest", backref="lab", lazy=True, cascade="all, delete-orphan")
    blocklist = db.relationship("AppBlocklist", backref="lab", lazy=True, cascade="all, delete-orphan")


class LabSession(db.Model):
    __tablename__ = "lab_sessions"
    id = db.Column(db.Integer, primary_key=True)
    lab_id = db.Column(db.Integer, db.ForeignKey("labs.id"), nullable=False)
    tutor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    topic = db.Column(db.String(200), nullable=True)
    max_students = db.Column(db.Integer, default=30)

    # ensure that when a session is deleted, any associated checkins are also
    # removed; the foreign key itself is declared with `ondelete="CASCADE"`
    # so SQLite/other databases will enforce it as well.  Without this cascade
    # SQLAlchemy attempts to null-out the `session_id` on children, which fails
    # because the column is non-nullable (see IntegrityError in issue report).
    checkins = db.relationship(
        "CheckIn",
        backref="session",
        lazy=True,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class LabRequest(db.Model):
    __tablename__ = "lab_requests"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    lab_id = db.Column(db.Integer, db.ForeignKey("labs.id"), nullable=False)
    requested_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default="pending")  # pending/approved/rejected
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    admin_note = db.Column(db.Text, nullable=True)


class CheckIn(db.Model):
    __tablename__ = "checkins"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    # explicit ondelete cascade so that the database itself drops rows when a
    # session is removed; SQLAlchemy will also handle this via the relationship
    session_id = db.Column(
        db.Integer,
        db.ForeignKey("lab_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    check_in_time = db.Column(db.DateTime, default=datetime.utcnow)
    check_out_time = db.Column(db.DateTime, nullable=True)
    shutdown_comment = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, default=True)

    logs = db.relationship("ActivityLog", backref="checkin", lazy=True, cascade="all, delete-orphan")
    help_requests = db.relationship("HelpRequest", backref="checkin", lazy=True, cascade="all, delete-orphan")


class ActivityLog(db.Model):
    __tablename__ = "activity_logs"
    id = db.Column(db.Integer, primary_key=True)
    checkin_id = db.Column(db.Integer, db.ForeignKey("checkins.id"), nullable=False)
    log_type = db.Column(db.String(50), nullable=False)  # app_open/app_blocked/help/keystroke_sample
    content = db.Column(db.Text, nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)


class AppBlocklist(db.Model):
    __tablename__ = "app_blocklist"
    id = db.Column(db.Integer, primary_key=True)
    lab_id = db.Column(db.Integer, db.ForeignKey("labs.id"), nullable=False)
    app_name = db.Column(db.String(100), nullable=False)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)


class HelpRequest(db.Model):
    __tablename__ = "help_requests"
    id = db.Column(db.Integer, primary_key=True)
    checkin_id = db.Column(db.Integer, db.ForeignKey("checkins.id"), nullable=False)
    question = db.Column(db.Text, nullable=False)
    response = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default="pending")  # pending/resolved
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)