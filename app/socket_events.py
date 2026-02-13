from app import socketio
from flask_socketio import join_room, leave_room
from flask_login import current_user


@socketio.on("join_session")
def on_join(data):
    session_id = data.get("session_id")
    if session_id:
        room = f"session_{session_id}"
        join_room(room)


@socketio.on("leave_session")
def on_leave(data):
    session_id = data.get("session_id")
    if session_id:
        room = f"session_{session_id}"
        leave_room(room)
