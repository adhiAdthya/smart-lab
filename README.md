# Smart Lab Monitoring & Scheduling System

**A final-year MCA project** — a Python/Flask web application for managing computer labs in educational institutions. It provides real-time student monitoring, scheduled sessions, app blocking, and an instant help system for tutors.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Tech Stack](#2-tech-stack)
3. [Project Structure](#3-project-structure)
4. [Database Models](#4-database-models)
5. [User Roles & Features](#5-user-roles--features)
6. [How to Run](#6-how-to-run)
7. [Client Agent](#7-client-agent)
8. [API Reference](#8-api-reference)
9. [LAN / Multi-Machine Setup](#9-lan--multi-machine-setup)
10. [Demo Credentials](#10-demo-credentials)
11. [System Architecture](#11-system-architecture)
12. [Known Limitations & Future Work](#12-known-limitations--future-work)

---

## 1. Project Overview

The Smart Lab Monitoring & Scheduling System addresses the need for structured, monitored, and efficient use of computer labs in academic institutions. It provides:

- **Centralised control** — Admins manage labs, users, and access permissions from one dashboard
- **Scheduling** — Tutors create and manage lab sessions with date/time/topic
- **Real-time monitoring** — Tutors see student activity live (apps opened, apps blocked) via WebSockets
- **App enforcement** — A lightweight client agent automatically kills unauthorised applications on student machines
- **Instant help** — Students request tutor assistance mid-session; the tutor's screen updates instantly
- **Full audit trail** — Every significant action is logged and filterable

---

## 2. Tech Stack

| Layer | Technology |
|---|---|
| **Language** | Python 3.11 |
| **Web Framework** | Flask |
| **Database ORM** | Flask-SQLAlchemy |
| **Database** | SQLite (zero-config, file-based) |
| **Authentication** | Flask-Login (session-based) |
| **Real-time** | Flask-SocketIO + eventlet |
| **Frontend** | Jinja2 HTML templates + Vanilla CSS |
| **Client Agent** | Python (`psutil`, `requests`, `tkinter`, `subprocess`) |
| **Password Hashing** | Werkzeug |

---

## 3. Project Structure

```
d:\Projects\Adhithya\
│
├── run.py                        # App entry point
├── config.py                     # Flask configuration
├── seed.py                       # Database seeder with demo data
├── requirements.txt              # Python dependencies
│
├── app/
│   ├── __init__.py               # Flask app factory
│   ├── models.py                 # All SQLAlchemy database models
│   ├── socket_events.py          # SocketIO room event handlers
│   │
│   ├── auth/
│   │   ├── __init__.py           # Auth blueprint
│   │   └── routes.py             # Login, logout, root redirect
│   │
│   ├── admin/
│   │   ├── __init__.py           # Admin blueprint
│   │   └── routes.py             # Dashboard, labs, users, requests, blocklist, logs
│   │
│   ├── tutor/
│   │   ├── __init__.py           # Tutor blueprint
│   │   └── routes.py             # Dashboard, schedule, monitor, check-in/out, help
│   │
│   ├── student/
│   │   ├── __init__.py           # Student blueprint
│   │   └── routes.py             # Dashboard, lab request, session view, help, checkout
│   │
│   ├── api/
│   │   ├── __init__.py           # API blueprint
│   │   └── routes.py             # REST API for client agent
│   │
│   ├── templates/
│   │   ├── base.html             # Base layout (sidebar, nav, flash messages)
│   │   ├── auth/login.html
│   │   ├── admin/
│   │   │   ├── dashboard.html
│   │   │   ├── labs.html
│   │   │   ├── users.html
│   │   │   ├── requests.html
│   │   │   ├── blocklist.html
│   │   │   └── logs.html
│   │   ├── tutor/
│   │   │   ├── dashboard.html
│   │   │   ├── schedule.html
│   │   │   └── monitor.html      # Live real-time monitor
│   │   └── student/
│   │       ├── dashboard.html
│   │       ├── request.html
│   │       └── session.html      # Active session + help + checkout
│   │
│   └── static/
│       └── css/style.css         # Dark theme design system
│
└── client_agent/
    └── agent.py                  # Student machine monitoring script
```

---

## 4. Database Models

### `User`
| Column | Type | Description |
|---|---|---|
| id | Integer PK | |
| name | String | Full name |
| email | String (unique) | Login email |
| password_hash | String | Bcrypt hash |
| role | String | `admin` / `tutor` / `student` |
| student_id | String | College roll number (students only) |

### `Lab`
| Column | Type | Description |
|---|---|---|
| id | Integer PK | |
| name | String | e.g. "Lab A - Programming" |
| location | String | e.g. "Block 1, Room 101" |
| capacity | Integer | Max students |
| tutor_id | FK → User | Assigned tutor |

### `LabSession`
| Column | Type | Description |
|---|---|---|
| id | Integer PK | |
| lab_id | FK → Lab | |
| tutor_id | FK → User | |
| date | Date | Session date |
| start_time | Time | |
| end_time | Time | |
| topic | String | e.g. "Python Data Structures" |
| max_students | Integer | |

### `LabRequest`
| Column | Type | Description |
|---|---|---|
| id | Integer PK | |
| student_id | FK → User | |
| lab_id | FK → Lab | |
| requested_date | Date | |
| reason | Text | Student's reason |
| status | String | `pending` / `approved` / `rejected` |
| admin_note | Text | Admin's response note |

### `CheckIn`
| Column | Type | Description |
|---|---|---|
| id | Integer PK | **Used as agent `--checkin-id`** |
| student_id | FK → User | |
| session_id | FK → LabSession | |
| check_in_time | DateTime | Auto-set on creation |
| check_out_time | DateTime | Set on checkout |
| is_active | Boolean | True while student is in session |
| shutdown_comment | Text | Optional comment on checkout |

### `ActivityLog`
| Column | Type | Description |
|---|---|---|
| id | Integer PK | |
| checkin_id | FK → CheckIn | |
| log_type | String | `app_open` / `app_blocked` / `help` / `keystroke_sample` |
| content | Text | Details (e.g. "Blocked and killed: notepad.exe") |
| timestamp | DateTime | |

### `AppBlocklist`
| Column | Type | Description |
|---|---|---|
| id | Integer PK | |
| lab_id | FK → Lab | |
| app_name | String | e.g. `notepad.exe`, `chrome.exe` |

### `HelpRequest`
| Column | Type | Description |
|---|---|---|
| id | Integer PK | |
| checkin_id | FK → CheckIn | |
| question | Text | Student's question |
| response | Text | Tutor's response |
| status | String | `pending` / `resolved` |
| timestamp | DateTime | |

---

## 5. User Roles & Features

### 👨‍💼 Admin (`admin@lab.com`)
- **Dashboard** — Stats: total labs, users, pending requests, active check-ins; recent activity log
- **Lab Management** — Create, edit, delete labs; assign tutor per lab
- **User Management** — Create accounts for tutors and students
- **Lab Requests** — Approve or reject student free-time requests with optional notes
- **App Blocklist** — Add/remove blocked applications per lab
- **Logs** — Filter activity logs by type; view all help request history

### 👩‍🏫 Tutor (`tutor1@lab.com`)
- **Dashboard** — Assigned labs overview, upcoming sessions, pending help count
- **Schedule** — Create sessions (date, time, topic, max students); delete sessions
- **Live Monitor** — Real-time dashboard per session:
  - Each student shown as a card with live activity feed
  - Help requests appear instantly (Socket.IO) with respond form
  - Manual check-in by student ID or email
  - Manual checkout with optional comment

### 🎓 Student (`student1@lab.com`)
- **Dashboard** — Active check-in banner (if in session), upcoming sessions, request status
- **Request Lab** — Submit free-time lab access request with date and reason
- **Session Page** (when checked in):
  - Session info (lab, tutor, topic, check-in time)
  - **Check-in ID displayed** — for use with the client agent
  - **🆘 Request Help** — modal form → tutor monitor updates live instantly
  - **🚪 Check Out** — confirmation modal → tutor monitor removes student card
  - Help request history with tutor responses

---

## 6. How to Run

### Prerequisites
- Python 3.11+
- pip

### Step 1 — Install dependencies
```bash
cd d:\Projects\Adhithya
pip install -r requirements.txt
```

**requirements.txt contents:**
```
flask
flask-sqlalchemy
flask-login
flask-socketio
flask-wtf
eventlet
psutil
requests
werkzeug
```

### Step 2 — Seed the database
```bash
python seed.py
```

Creates `smartlab.db` with:
- 1 Admin, 2 Tutors, 5 Students
- 2 Labs with tutor assignments
- App blocklist per lab
- 1 lab session for today

### Step 3 — Start the server
```bash
python run.py
```

Server starts at: **http://localhost:5000**

> ℹ️ Uses `host="0.0.0.0"` so it's accessible on the local network automatically.

### Resetting the database
```bash
del smartlab.db
python seed.py
```

---

## 7. Client Agent

The client agent (`client_agent/agent.py`) runs on the **student's machine** to monitor and enforce lab rules.

### What it does
- Every **5 seconds**: scans all running processes
- If a blocked app is found → **`taskkill /F /IM <app>`** kills it + shows warning popup
- New (non-blocked) apps are logged to the server → appear on tutor's live monitor
- Shows a small **Help button** window (Tkinter) for students to send queries
- Blocklist is refreshed from the server every **30 seconds**

### Usage
```bash
# Find your checkin_id first (or get it from the student session page)
# http://localhost:5000/api/active-checkins/1

python client_agent\agent.py --lab-id 1 --checkin-id 3 --server http://<server-ip>:5000
```

### Arguments
| Argument | Required | Description |
|---|---|---|
| `--lab-id` | ✅ | ID of the lab this machine belongs to |
| `--checkin-id` | ⚠️ Recommended | CheckIn ID — required for server logging |
| `--server` | Optional | Server URL (default: http://localhost:5000) |

> ⚠️ Without `--checkin-id`, the agent still blocks apps but logs are printed locally only (not sent to server / tutor monitor).

### Getting the Check-in ID
Three ways:
1. **Student session page** — shown prominently after tutor checks you in
2. **API endpoint** — `http://localhost:5000/api/active-checkins/1`
3. **Tutor monitor** — tutor can see the checkin ID on each student card

### Student machine requirements
Only 2 packages needed (no need for the full project):
```bash
pip install psutil requests
```
Copy `client_agent/agent.py` to the student machine and run it.

---

## 8. API Reference

All API endpoints are prefixed with `/api/`.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/session-config/<lab_id>` | Returns blocklist + active session_id for a lab |
| GET | `/api/active-checkins/<lab_id>` | Lists active checkins for today's session (helper) |
| POST | `/api/checkin` | Check in a student by student_id + session_id |
| POST | `/api/checkout` | Check out by checkin_id |
| POST | `/api/log` | Log activity (app_open, app_blocked, etc.) — emits SocketIO |
| POST | `/api/help` | Submit help request — emits SocketIO to tutor monitor |
| POST | `/api/shutdown-comment` | Log shutdown comment + mark checkout |

### Example: Log an activity
```bash
POST /api/log
{
  "checkin_id": 3,
  "log_type": "app_blocked",
  "content": "Blocked and killed: notepad.exe"
}
```

### Example: Get active checkins
```
GET http://localhost:5000/api/active-checkins/1

Response:
{
  "session_id": 1,
  "session_topic": "Python Data Structures",
  "active_checkins": [
    { "checkin_id": 3, "student_name": "Adhithya Kumar", "student_id": "MCA2024001", "check_in_time": "09:15:32" }
  ]
}
```

---

## 9. LAN / Multi-Machine Setup

The server binds to `0.0.0.0` so it's accessible on any device sharing the same WiFi/LAN.

### Setup
1. On the **server machine**, run `ipconfig` and note the IPv4 address (e.g. `192.168.1.5`)
2. Run `python run.py` on the server machine
3. All other machines access `http://192.168.1.5:5000` in the browser
4. Student machines run the agent:
   ```bash
   python agent.py --lab-id 1 --checkin-id <id> --server http://192.168.1.5:5000
   ```

### Firewall (if connection is blocked)
```bash
netsh advfirewall firewall add rule name="SmartLab" dir=in action=allow protocol=TCP localport=5000
```

### Recommended Demo Setup
| Machine | Role | Action |
|---|---|---|
| Laptop 1 | Server + Admin/Tutor | Run server, open monitor |
| Laptop 2 | Student (browser) | Open `http://<ip>:5000`, request help |
| Laptop 3 | Student (agent) | Run agent.py, open notepad to demo blocking |

---

## 10. Demo Credentials

| Role | Email | Password |
|---|---|---|
| Admin | admin@lab.com | admin123 |
| Tutor 1 | tutor1@lab.com | tutor123 |
| Tutor 2 | tutor2@lab.com | tutor123 |
| Student 1 | student1@lab.com | student123 |
| Student 2–5 | student2–5@lab.com | student123 |

**Student IDs:** `MCA2024001` through `MCA2024005`

**Default blocklist for Lab A:** `notepad.exe`, `chrome.exe`, `mspaint.exe`
**Default blocklist for Lab B:** `vlc.exe`, `discord.exe`

---

## 11. System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Flask Server                           │
│                                                             │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │  auth/   │  │  admin/  │  │  tutor/  │  │ student/ │   │
│  │ routes   │  │ routes   │  │ routes   │  │ routes   │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
│                                                             │
│  ┌──────────────────┐  ┌──────────────────────────────┐    │
│  │   api/routes     │  │      socket_events.py        │    │
│  │  (REST for agent)│  │  (join/leave session rooms)  │    │
│  └──────────────────┘  └──────────────────────────────┘    │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐   │
│  │            SQLAlchemy ORM → smartlab.db              │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
        ▲                          ▲
        │ HTTP REST                │ WebSocket (Socket.IO)
        │                          │
┌───────────────┐         ┌────────────────────┐
│  client agent │         │   Tutor Browser    │
│  (student PC) │────────▶│   Live Monitor     │
│               │  emits  │   (auto-updates)   │
│ psutil +      │  events │                    │
│ taskkill      │         └────────────────────┘
└───────────────┘
```

**Real-time flow:**
1. Agent detects blocked app → kills it → `POST /api/log`
2. Server saves to DB → `socketio.emit("new_activity", ..., room="session_1")`
3. Tutor browser (in session room) receives event → updates student card instantly


---

## 12. Known Limitations & Future Work

### Current Limitations (Prototype Scope)
| Feature | Status | Reason |
|---|---|---|
| Face recognition check-in | ❌ Not implemented | Requires webcam + heavy libraries (dlib); not laptop-friendly |
| ID card / RFID scanning | ❌ Not implemented | Requires hardware scanner |
| Keystroke logging | ❌ Not implemented | Raises OS-level permissions and ethical concerns in academic environments |
| Auto PC shutdown | ❌ Not implemented | Requires OS admin privileges on student machine |
| Student machine auto-start agent | ❌ Not implemented | Would require Windows startup script setup on each machine |

### Future Enhancements
- **Face recognition** — OpenCV + face_recognition library for real check-in
- **RFID/ID card scanning** — Hardware integration for contactless check-in
- **Keystroke analytics** — Detect coding patterns, idle time, copy-paste frequency
- **Screenshot capture** — Periodic screenshots sent to tutor (with consent notice)
- **Email notifications** — Notify students of request approval/rejection via email
- **Calendar view** — Visual weekly/monthly schedule for students and tutors
- **Reports & analytics** — Lab utilisation reports, per-student activity summaries
- **Docker deployment** — Containerised setup for easier institution deployment
- **Mobile app** — Student help button available on phone (React Native or Flutter)

---

## Abstract Alignment

This project implements the core objectives stated in the project abstract:

| Abstract Requirement | Implementation |
|---|---|
| Lab access management | Admin creates labs, assigns tutors, approves requests |
| Scheduling | Tutor session scheduling with CRUD |
| Real-time monitoring | Socket.IO live monitor on tutor dashboard |
| App blocking | Client agent + `taskkill /F` + server blocklist |
| Predefined app auto-close on startup | Agent fetches blocklist on start and kills immediately |
| Help button with instant tutor notification | 🆘 button → Socket.IO → tutor monitor |
| All actions logged | `ActivityLog` table + admin logs page |
| Centralized platform | Single Flask server, all roles on one web app |
| Secure check-in/out | Tutor manual check-in + student self-checkout |

*Face recognition and ID scanning are documented as planned future enhancements.*
