# app/database.py
"""
SQLite backend for multi-phase Attendance + LMS system (Phases 1–6)

Includes:
- users (admin / teacher / hod / student / guard)
- classes, schedules, geofences
- attendance (with gps, ip, method, class_id)
- leaves (multi-stage approve, medical certificate)
- gate_passes (QR-based out-pass)
- announcements + notifications
- forum (threads, posts, replies, upvotes, attachments)
- assignments + submissions
- study_materials
- quizzes (MCQ) + attempts
- messages (1:1 + group)
- events + registrations
- analytics helpers

NOTE: if you change schema, delete app_data.db once to recreate with new tables.
"""

import sqlite3
from pathlib import Path
from datetime import datetime, date
from typing import Optional, List, Dict, Any, Tuple

DB_PATH = Path(__file__).resolve().parent.parent / "app_data.db"


# ------------ core connection ------------

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(reset: bool = False):
    if reset and DB_PATH.exists():
        DB_PATH.unlink()

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = get_conn()
    cur = conn.cursor()

    # ---------- users ----------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        username      TEXT PRIMARY KEY,
        password      TEXT NOT NULL,
        role          TEXT NOT NULL,   -- admin, teacher, hod, student, guard
        name          TEXT,
        email         TEXT,
        phone         TEXT,
        parent_email  TEXT,
        id_card_code  TEXT,
        created_at    TEXT
    )
    """)

    # ---------- classes ----------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS classes (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        class_code  TEXT,              -- e.g. CSE-A-1
        class_name  TEXT,
        subject     TEXT,
        teacher     TEXT,              -- username of teacher
        created_at  TEXT
    )
    """)

    # ---------- schedules (timetable) ----------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS schedules (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        class_id    INTEGER,
        day_of_week TEXT,  -- Mon, Tue, or specific date (YYYY-MM-DD)
        start_time  TEXT,  -- HH:MM
        end_time    TEXT,  -- HH:MM
        room        TEXT,
        repeat_rule TEXT,  -- weekly/once
        created_at  TEXT,
        FOREIGN KEY(class_id) REFERENCES classes(id) ON DELETE CASCADE
    )
    """)

    # ---------- geofences (GPS zones) ----------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS geofences (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        name          TEXT,
        lat           REAL,
        lon           REAL,
        radius_meters REAL,
        created_at    TEXT
    )
    """)

    # ---------- attendance ----------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        username   TEXT NOT NULL,
        name       TEXT NOT NULL,
        date       TEXT NOT NULL,   -- DD-MM-YYYY
        time       TEXT NOT NULL,   -- HH:MM:SS
        class_id   INTEGER,
        gps_lat    REAL,
        gps_lon    REAL,
        ip_address TEXT,
        method     TEXT,            -- face, face+id, selfie, barcode
        created_at TEXT,
        FOREIGN KEY(username) REFERENCES users(username) ON DELETE CASCADE,
        FOREIGN KEY(class_id) REFERENCES classes(id) ON DELETE SET NULL
    )
    """)

    # ---------- leaves (Phase 3) ----------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS leaves (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        username       TEXT NOT NULL,
        reason         TEXT,
        leave_type     TEXT,     -- normal, medical, duty
        start_date     TEXT,
        end_date       TEXT,
        status         TEXT DEFAULT 'pending',  -- pending / approved / rejected
        teacher_status TEXT,     -- pending/approved/rejected
        hod_status     TEXT,     -- pending/approved/rejected
        medical_cert   TEXT,     -- file path
        auto_mark_att  INTEGER DEFAULT 0,  -- 1 if counted as present (medical)
        applied_at     TEXT,
        last_update_at TEXT,
        FOREIGN KEY(username) REFERENCES users(username) ON DELETE CASCADE
    )
    """)

    # ---------- gate passes (Phase 3) ----------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS gate_passes (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        username       TEXT NOT NULL,
        reason         TEXT,
        from_time      TEXT,
        to_time        TEXT,
        status         TEXT DEFAULT 'pending',  -- pending/approved/rejected/used
        qr_token       TEXT,
        created_at     TEXT,
        approved_by    TEXT,
        guard_scanned_at TEXT,
        FOREIGN KEY(username) REFERENCES users(username) ON DELETE CASCADE
    )
    """)

    # ---------- announcements ----------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS announcements (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        username     TEXT NOT NULL,   -- created_by
        title        TEXT NOT NULL,
        message      TEXT NOT NULL,
        priority     TEXT DEFAULT 'normal',  -- normal / high
        scheduled_at TEXT,                   -- can be null
        created_at   TEXT
    )
    """)

    # ---------- notifications ----------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS notifications (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        username   TEXT NOT NULL,
        message    TEXT NOT NULL,
        link       TEXT,
        is_read    INTEGER DEFAULT 0,
        created_at TEXT,
        FOREIGN KEY(username) REFERENCES users(username) ON DELETE CASCADE
    )
    """)

    # ---------- forum ----------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS forum_threads (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        title       TEXT,
        created_by  TEXT,
        category    TEXT,
        is_solved   INTEGER DEFAULT 0,
        created_at  TEXT,
        FOREIGN KEY(created_by) REFERENCES users(username) ON DELETE SET NULL
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS forum_posts (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        thread_id   INTEGER,
        username    TEXT,
        title       TEXT,
        content     TEXT,
        category    TEXT,
        created_at  TEXT,
        FOREIGN KEY(thread_id) REFERENCES forum_threads(id) ON DELETE CASCADE
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS forum_replies (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        post_id     INTEGER,
        username    TEXT,
        reply       TEXT,
        created_at  TEXT,
        FOREIGN KEY(post_id) REFERENCES forum_posts(id) ON DELETE CASCADE
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS forum_upvotes (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        post_id    INTEGER,
        username   TEXT,
        created_at TEXT,
        UNIQUE(post_id, username),
        FOREIGN KEY(post_id) REFERENCES forum_posts(id) ON DELETE CASCADE,
        FOREIGN KEY(username) REFERENCES users(username) ON DELETE CASCADE
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS forum_attachments (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        post_id     INTEGER,
        reply_id    INTEGER,
        filename    TEXT,
        stored_path TEXT,
        uploaded_by TEXT,
        created_at  TEXT
    )
    """)

    # ---------- assignments ----------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS assignments (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        title       TEXT,
        description TEXT,
        class_id    INTEGER,
        created_by  TEXT,
        deadline    TEXT,
        created_at  TEXT,
        FOREIGN KEY(class_id) REFERENCES classes(id) ON DELETE SET NULL
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS assignment_submissions (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        assignment_id INTEGER,
        username      TEXT,
        file_path     TEXT,
        submitted_at  TEXT,
        is_late       INTEGER DEFAULT 0,
        marks         REAL,
        feedback      TEXT,
        FOREIGN KEY(assignment_id) REFERENCES assignments(id) ON DELETE CASCADE,
        FOREIGN KEY(username) REFERENCES users(username) ON DELETE CASCADE
    )
    """)

    # ---------- study materials ----------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS study_materials (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        class_id    INTEGER,
        title       TEXT,
        description TEXT,
        file_path   TEXT,
        uploader    TEXT,
        version     INTEGER DEFAULT 1,
        download_count INTEGER DEFAULT 0,
        created_at  TEXT,
        FOREIGN KEY(class_id) REFERENCES classes(id) ON DELETE CASCADE
    )
    """)

    # ---------- quizzes ----------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS quizzes (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        title       TEXT,
        class_id    INTEGER,
        created_by  TEXT,
        total_marks REAL,
        duration_min INTEGER,
        created_at  TEXT,
        FOREIGN KEY(class_id) REFERENCES classes(id) ON DELETE SET NULL
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS quiz_questions (
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        quiz_id   INTEGER,
        question  TEXT,
        option_a  TEXT,
        option_b  TEXT,
        option_c  TEXT,
        option_d  TEXT,
        correct_option TEXT,
        marks     REAL,
        FOREIGN KEY(quiz_id) REFERENCES quizzes(id) ON DELETE CASCADE
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS quiz_attempts (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        quiz_id     INTEGER,
        username    TEXT,
        started_at  TEXT,
        finished_at TEXT,
        score       REAL,
        FOREIGN KEY(quiz_id) REFERENCES quizzes(id) ON DELETE CASCADE,
        FOREIGN KEY(username) REFERENCES users(username) ON DELETE CASCADE
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS quiz_answers (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        attempt_id  INTEGER,
        question_id INTEGER,
        chosen_option TEXT,
        is_correct    INTEGER,
        FOREIGN KEY(attempt_id) REFERENCES quiz_attempts(id) ON DELETE CASCADE,
        FOREIGN KEY(question_id) REFERENCES quiz_questions(id) ON DELETE CASCADE
    )
    """)

    # ---------- messages ----------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        sender      TEXT,
        receiver    TEXT,   -- username or group_id prefixed with 'group:'
        content     TEXT,
        is_voice    INTEGER DEFAULT 0,
        created_at  TEXT
    )
    """)

    # ---------- events & registrations ----------
    cur.execute("""
    CREATE TABLE IF NOT EXISTS events (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        title       TEXT,
        description TEXT,
        event_date  TEXT,
        event_type  TEXT, -- exam/holiday/other
        created_by  TEXT,
        created_at  TEXT
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS event_registrations (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id    INTEGER,
        username    TEXT,
        registered_at TEXT,
        certificate_path TEXT,
        FOREIGN KEY(event_id) REFERENCES events(id) ON DELETE CASCADE,
        FOREIGN KEY(username) REFERENCES users(username) ON DELETE CASCADE
    )
    """)

    conn.commit()
    conn.close()

    # create default admin
    if not get_user("ATAL"):
        add_user("ATAL", "Atal@123", role="admin", name="Admin")


# ========== USER FUNCTIONS ==========

def add_user(username, password, role="student", name=None, email=None,
             phone=None, parent_email=None, id_card_code=None):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT OR REPLACE INTO users(username,password,role,name,email,phone,parent_email,id_card_code,created_at)
    VALUES (?,?,?,?,?,?,?,?,?)
    """, (
        username, password, role, name, email, phone,
        parent_email, id_card_code, datetime.utcnow().isoformat()
    ))
    conn.commit()
    conn.close()


def get_user(username) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE username=?", (username,))
    r = cur.fetchone()
    conn.close()
    return dict(r) if r else None


def list_students() -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE role='student' ORDER BY name")
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def list_teachers() -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE role='teacher' ORDER BY name")
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


# ========== CLASSES / SCHEDULES ==========

def create_class(class_code, class_name, subject, teacher):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO classes(class_code,class_name,subject,teacher,created_at)
    VALUES (?,?,?,?,?)
    """, (class_code, class_name, subject, teacher, datetime.utcnow().isoformat()))
    cid = cur.lastrowid
    conn.commit()
    conn.close()
    return cid


def list_classes() -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM classes ORDER BY id DESC")
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def create_schedule(class_id, day_of_week, start_time, end_time, room=None, repeat_rule="weekly"):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO schedules(class_id,day_of_week,start_time,end_time,room,repeat_rule,created_at)
    VALUES (?,?,?,?,?,?,?)
    """, (class_id, day_of_week, start_time, end_time, room, repeat_rule, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()


def list_schedules() -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    SELECT s.*, c.class_code, c.class_name, c.subject
    FROM schedules s
    LEFT JOIN classes c ON s.class_id=c.id
    ORDER BY s.id DESC
    """)
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


# ========== GEOFENCES ==========

def add_geofence(name, lat, lon, radius_meters):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO geofences(name,lat,lon,radius_meters,created_at)
    VALUES (?,?,?,?,?)
    """, (name, lat, lon, radius_meters, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()


def list_geofences():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM geofences")
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


# ========== ATTENDANCE ==========

def add_attendance(username, name, class_id=None, gps_lat=None, gps_lon=None,
                   ip_address=None, method="face"):
    today = datetime.now().strftime("%d-%m-%Y")
    now = datetime.now().strftime("%H:%M:%S")

    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    SELECT id FROM attendance WHERE username=? AND date=? AND IFNULL(class_id,0)=IFNULL(?,0)
    """, (username, today, class_id))
    if cur.fetchone():
        conn.close()
        return

    cur.execute("""
    INSERT INTO attendance(username,name,date,time,class_id,gps_lat,gps_lon,ip_address,method,created_at)
    VALUES (?,?,?,?,?,?,?,?,?,?)
    """, (
        username, name, today, now, class_id,
        gps_lat, gps_lon, ip_address, method, datetime.utcnow().isoformat()
    ))
    conn.commit()
    conn.close()


def get_attendance_for_user(username) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    SELECT * FROM attendance WHERE username=? ORDER BY date DESC, time DESC
    """, (username,))
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def count_total_classes() -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(DISTINCT date) AS total FROM attendance")
    r = cur.fetchone()
    conn.close()
    return r["total"] if r and r["total"] is not None else 0


def count_present(username) -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) AS cnt FROM attendance WHERE username=?", (username,))
    r = cur.fetchone()
    conn.close()
    return r["cnt"] if r else 0


def attendance_percentage(username, since: Optional[str] = None) -> float:
    """
    since: optional YYYY-MM-DD; if provided, filter by that date onward.
    """
    conn = get_conn()
    cur = conn.cursor()

    if since:
        cur.execute("""
        SELECT COUNT(DISTINCT date) as total
        FROM attendance
        WHERE date>=?
        """, (datetime.strptime(since, "%Y-%m-%d").strftime("%d-%m-%Y"),))
        total_row = cur.fetchone()
        cur.execute("""
        SELECT COUNT(*) as present
        FROM attendance
        WHERE username=? AND date>=?
        """, (username, datetime.strptime(since, "%Y-%m-%d").strftime("%d-%m-%Y")))
    else:
        cur.execute("SELECT COUNT(DISTINCT date) as total FROM attendance")
        total_row = cur.fetchone()
        cur.execute("SELECT COUNT(*) as present FROM attendance WHERE username=?", (username,))

    total = total_row["total"] if total_row and total_row["total"] else 0
    present_row = cur.fetchone()
    present = present_row["present"] if present_row else 0

    conn.close()
    if total == 0:
        return 0.0
    return (present / total) * 100.0


def classes_needed_for_percent(username, percent: float) -> int:
    present = count_present(username)
    total = count_total_classes()
    target = percent / 100.0
    denom = (1.0 - target)
    if denom <= 0:
        return 0
    required = int(((target * total) - present) / denom + 0.9999)
    return required if required > 0 else 0


def classes_needed_for_75(username): return classes_needed_for_percent(username, 75.0)
def classes_needed_for_80(username): return classes_needed_for_percent(username, 80.0)
def classes_needed_for_85(username): return classes_needed_for_percent(username, 85.0)


def list_defaulters(threshold: float = 75.0) -> List[Dict[str, Any]]:
    studs = list_students()
    res = []
    for s in studs:
        pct = attendance_percentage(s["username"])
        if pct < threshold:
            res.append({
                "username": s["username"],
                "name": s.get("name", ""),
                "attendance%": round(pct, 2)
            })
    return sorted(res, key=lambda x: x["attendance%"])


def list_top_punctual(limit: int = 10) -> List[Dict[str, Any]]:
    """
    Simple heuristic: earlier average 'time' of attendance -> more punctual.
    """
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    SELECT username, AVG( strftime('%H', time) * 60 + strftime('%M', time) ) as avg_minutes
    FROM attendance
    GROUP BY username
    HAVING COUNT(*) >= 3
    ORDER BY avg_minutes ASC
    LIMIT ?
    """, (limit,))
    rows = cur.fetchall()
    conn.close()

    res = []
    for r in rows:
        u = get_user(r["username"])
        res.append({
            "username": r["username"],
            "name": u.get("name") if u else r["username"],
            "avg_minutes": round(r["avg_minutes"], 2)
        })
    return res


def untouched_students(days: int = 7) -> List[Dict[str, Any]]:
    """
    Students who have NO attendance in last N days.
    """
    today = date.today()
    cutoff = today.toordinal() - days
    date_cutoff_str = date.fromordinal(cutoff).strftime("%d-%m-%Y")

    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    SELECT DISTINCT username FROM attendance WHERE date>=?
    """, (date_cutoff_str,))
    active = {r["username"] for r in cur.fetchall()}
    conn.close()

    res = []
    for s in list_students():
        if s["username"] not in active:
            res.append(s)
    return res


# ========== LEAVES (Phase 3) ==========

def apply_leave(username, reason, start_date, end_date, leave_type="normal",
                medical_cert: Optional[str] = None):
    conn = get_conn()
    cur = conn.cursor()
    now = datetime.utcnow().isoformat()
    cur.execute("""
    INSERT INTO leaves(username,reason,leave_type,start_date,end_date,status,
                       teacher_status,hod_status,medical_cert,auto_mark_att,applied_at,last_update_at)
    VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        username, reason, leave_type, start_date, end_date,
        "pending", "pending", "pending", medical_cert, 1 if leave_type == "medical" else 0,
        now, now
    ))
    conn.commit()
    conn.close()


def list_leave_requests(status: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    if status:
        cur.execute("SELECT * FROM leaves WHERE status=? ORDER BY applied_at DESC", (status,))
    else:
        cur.execute("SELECT * FROM leaves ORDER BY applied_at DESC")
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def get_leave_requests_for_user(username) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM leaves WHERE username=? ORDER BY applied_at DESC", (username,))
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def update_leave_status(leave_id: int, actor_role: str, new_status: str, actor_username: str):
    """
    actor_role: 'teacher' or 'hod' or 'admin'
    new_status: 'approved' or 'rejected'
    """
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("SELECT * FROM leaves WHERE id=?", (leave_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return

    row = dict(row)
    teacher_status = row.get("teacher_status") or "pending"
    hod_status = row.get("hod_status") or "pending"

    if actor_role == "teacher":
        teacher_status = new_status
    elif actor_role in ("hod", "admin"):
        hod_status = new_status

    # final status logic
    if teacher_status == "approved" and hod_status == "approved":
        final = "approved"
    elif teacher_status == "rejected" or hod_status == "rejected":
        final = "rejected"
    else:
        final = "pending"

    cur.execute("""
    UPDATE leaves
    SET teacher_status=?, hod_status=?, status=?, last_update_at=?
    WHERE id=?
    """, (teacher_status, hod_status, final, datetime.utcnow().isoformat(), leave_id))
    conn.commit()
    conn.close()


# ========== GATE PASSES (Phase 3) ==========

def create_gate_pass(username, reason, from_time, to_time, qr_token):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO gate_passes(username,reason,from_time,to_time,status,qr_token,created_at)
    VALUES (?,?,?,?,?,?,?)
    """, (username, reason, from_time, to_time, "pending", qr_token, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()


def list_gate_passes_for_user(username) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM gate_passes WHERE username=? ORDER BY created_at DESC", (username,))
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def list_pending_gate_passes() -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM gate_passes WHERE status='pending' ORDER BY created_at DESC")
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def approve_gate_pass(pass_id: int, admin_username: str, new_status: str = "approved"):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    UPDATE gate_passes SET status=?, approved_by=? WHERE id=?
    """, (new_status, admin_username, pass_id))
    conn.commit()
    conn.close()


def mark_gate_pass_used_by_qr(qr_token: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    UPDATE gate_passes
    SET status='used', guard_scanned_at=?
    WHERE qr_token=? AND status='approved'
    """, (datetime.utcnow().isoformat(), qr_token))
    conn.commit()
    conn.close()


# ========== ANNOUNCEMENTS & NOTIFICATIONS ==========

def add_announcement(username, title, message, priority="normal", scheduled_at: Optional[str] = None):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO announcements(username,title,message,priority,scheduled_at,created_at)
    VALUES (?,?,?,?,?,?)
    """, (username, title, message, priority, scheduled_at, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()


def add_announcement_and_notify(username, title, message, priority="normal"):
    add_announcement(username, title, message, priority)
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT username FROM users WHERE role='student'")
    studs = cur.fetchall()
    for s in studs:
        cur.execute("""
        INSERT INTO notifications(username,message,link,is_read,created_at)
        VALUES (?,?,?,?,?)
        """, (s["username"], f"[{priority.upper()}] {title}", None, 0, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()


def list_announcements(limit=50):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM announcements ORDER BY id DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def add_notification(username, message, link=None):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO notifications(username,message,link,is_read,created_at)
    VALUES (?,?,?,?,?)
    """, (username, message, link, 0, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()


def list_notifications(username, unread_only=False):
    conn = get_conn()
    cur = conn.cursor()
    if unread_only:
        cur.execute("""
        SELECT * FROM notifications WHERE username=? AND is_read=0 ORDER BY id DESC
        """, (username,))
    else:
        cur.execute("""
        SELECT * FROM notifications WHERE username=? ORDER BY id DESC
        """, (username,))
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def mark_notification_read(nid):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE notifications SET is_read=1 WHERE id=?", (nid,))
    conn.commit()
    conn.close()


# ========== FORUM (Phase 5 upgrades) ==========

def create_thread(title, username, category=None):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO forum_threads(title,created_by,category,created_at)
    VALUES (?,?,?,?)
    """, (title, username, category, datetime.utcnow().isoformat()))
    tid = cur.lastrowid
    conn.commit()
    conn.close()
    return tid


def list_threads() -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""SELECT * FROM forum_threads ORDER BY id DESC""")
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def add_post(thread_id, username, title, content, category=None):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO forum_posts(thread_id,username,title,content,category,created_at)
    VALUES (?,?,?,?,?,?)
    """, (thread_id, username, title, content, category, datetime.utcnow().isoformat()))
    pid = cur.lastrowid
    conn.commit()
    conn.close()
    return pid


def get_posts_for_thread(thread_id) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM forum_posts WHERE thread_id=? ORDER BY id ASC", (thread_id,))
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def add_reply(post_id, username, reply):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO forum_replies(post_id,username,reply,created_at)
    VALUES (?,?,?,?)
    """, (post_id, username, reply, datetime.utcnow().isoformat()))
    rid = cur.lastrowid
    conn.commit()
    conn.close()
    return rid


def get_replies(post_id) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM forum_replies WHERE post_id=? ORDER BY id ASC", (post_id,))
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def add_attachment(post_id, reply_id, filename, stored_path, uploaded_by):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO forum_attachments(post_id,reply_id,filename,stored_path,uploaded_by,created_at)
    VALUES (?,?,?,?,?,?)
    """, (post_id, reply_id, filename, stored_path, uploaded_by, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()


def get_attachments_for_post(post_id) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM forum_attachments WHERE post_id=? ORDER BY id ASC", (post_id,))
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def get_attachments_for_reply(reply_id) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM forum_attachments WHERE reply_id=? ORDER BY id ASC", (reply_id,))
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def upvote_post(post_id, username):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("""
        INSERT INTO forum_upvotes(post_id,username,created_at)
        VALUES (?,?,?)
        """, (post_id, username, datetime.utcnow().isoformat()))
        conn.commit()
    except sqlite3.IntegrityError:
        pass  # already upvoted
    conn.close()


def count_upvotes(post_id) -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) as c FROM forum_upvotes WHERE post_id=?", (post_id,))
    r = cur.fetchone()
    conn.close()
    return r["c"] if r else 0


def mark_thread_solved(thread_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE forum_threads SET is_solved=1 WHERE id=?", (thread_id,))
    conn.commit()
    conn.close()


# ========== ASSIGNMENTS (Phase 4) ==========

def create_assignment(title, description, class_id, created_by, deadline: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO assignments(title,description,class_id,created_by,deadline,created_at)
    VALUES (?,?,?,?,?,?)
    """, (title, description, class_id, created_by, deadline, datetime.utcnow().isoformat()))
    aid = cur.lastrowid
    conn.commit()
    conn.close()
    return aid


def list_assignments(class_id: Optional[int] = None) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    if class_id:
        cur.execute("SELECT * FROM assignments WHERE class_id=? ORDER BY deadline ASC", (class_id,))
    else:
        cur.execute("SELECT * FROM assignments ORDER BY deadline ASC")
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def submit_assignment(assignment_id, username, file_path: str, is_late: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO assignment_submissions(assignment_id,username,file_path,submitted_at,is_late)
    VALUES (?,?,?,?,?)
    """, (assignment_id, username, file_path, datetime.utcnow().isoformat(), is_late))
    conn.commit()
    conn.close()


def list_submissions(assignment_id) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM assignment_submissions WHERE assignment_id=? ORDER BY submitted_at", (assignment_id,))
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def grade_submission(submission_id: int, marks: float, feedback: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    UPDATE assignment_submissions
    SET marks=?, feedback=?
    WHERE id=?
    """, (marks, feedback, submission_id))
    conn.commit()
    conn.close()


# ========== STUDY MATERIALS (Phase 4) ==========

def add_study_material(class_id, title, description, file_path, uploader):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO study_materials(class_id,title,description,file_path,uploader,version,download_count,created_at)
    VALUES (?,?,?,?,?,?,?,?)
    """, (class_id, title, description, file_path, uploader, 1, 0, datetime.utcnow().isoformat()))
    mid = cur.lastrowid
    conn.commit()
    conn.close()
    return mid


def list_study_materials(class_id: Optional[int] = None) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    if class_id:
        cur.execute("SELECT * FROM study_materials WHERE class_id=? ORDER BY created_at DESC", (class_id,))
    else:
        cur.execute("SELECT * FROM study_materials ORDER BY created_at DESC")
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def increment_material_download(mid: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    UPDATE study_materials SET download_count = download_count + 1 WHERE id=?
    """, (mid,))
    conn.commit()
    conn.close()


# ========== QUIZZES (Phase 4) ==========

def create_quiz(title, class_id, created_by, total_marks, duration_min):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO quizzes(title,class_id,created_by,total_marks,duration_min,created_at)
    VALUES (?,?,?,?,?,?)
    """, (title, class_id, created_by, total_marks, duration_min, datetime.utcnow().isoformat()))
    qid = cur.lastrowid
    conn.commit()
    conn.close()
    return qid


def add_quiz_question(quiz_id, question, a, b, c, d, correct_option, marks):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO quiz_questions(quiz_id,question,option_a,option_b,option_c,option_d,correct_option,marks)
    VALUES (?,?,?,?,?,?,?,?)
    """, (quiz_id, question, a, b, c, d, correct_option, marks))
    conn.commit()
    conn.close()


def list_quizzes(class_id: Optional[int] = None) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    if class_id:
        cur.execute("SELECT * FROM quizzes WHERE class_id=? ORDER BY created_at DESC", (class_id,))
    else:
        cur.execute("SELECT * FROM quizzes ORDER BY created_at DESC")
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def get_quiz(quiz_id: int) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM quizzes WHERE id=?", (quiz_id,))
    r = cur.fetchone()
    conn.close()
    return dict(r) if r else None


def list_quiz_questions(quiz_id: int) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM quiz_questions WHERE quiz_id=? ORDER BY id ASC", (quiz_id,))
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def create_quiz_attempt(quiz_id, username) -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO quiz_attempts(quiz_id,username,started_at)
    VALUES (?,?,?)
    """, (quiz_id, username, datetime.utcnow().isoformat()))
    aid = cur.lastrowid
    conn.commit()
    conn.close()
    return aid


def save_quiz_answer(attempt_id, question_id, chosen_option, is_correct: bool):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO quiz_answers(attempt_id,question_id,chosen_option,is_correct)
    VALUES (?,?,?,?)
    """, (attempt_id, question_id, chosen_option, 1 if is_correct else 0))
    conn.commit()
    conn.close()


def finalize_quiz_attempt(attempt_id, score: float):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    UPDATE quiz_attempts
    SET score=?, finished_at=?
    WHERE id=?
    """, (score, datetime.utcnow().isoformat(), attempt_id))
    conn.commit()
    conn.close()


def list_quiz_attempts_for_user(username) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    SELECT qa.*, q.title
    FROM quiz_attempts qa
    LEFT JOIN quizzes q ON qa.quiz_id=q.id
    WHERE qa.username=?
    ORDER BY qa.started_at DESC
    """, (username,))
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


# ========== MESSAGES (Phase 5) ==========

def send_message(sender, receiver, content, is_voice: int = 0):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO messages(sender,receiver,content,is_voice,created_at)
    VALUES (?,?,?,?,?)
    """, (sender, receiver, content, is_voice, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()


def get_conversation(user1, user2) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    SELECT * FROM messages
    WHERE (sender=? AND receiver=?) OR (sender=? AND receiver=?)
    ORDER BY created_at ASC
    """, (user1, user2, user2, user1))
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def list_contacts_for_user(username) -> List[str]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    SELECT DISTINCT CASE WHEN sender=? THEN receiver ELSE sender END AS contact
    FROM messages
    WHERE sender=? OR receiver=?
    """, (username, username, username))
    rows = cur.fetchall()
    conn.close()
    return [r["contact"] for r in rows]


# ========== EVENTS & CALENDAR (Phase 6) ==========

def create_event(title, description, event_date, event_type, created_by):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO events(title,description,event_date,event_type,created_by,created_at)
    VALUES (?,?,?,?,?,?)
    """, (title, description, event_date, event_type, created_by, datetime.utcnow().isoformat()))
    eid = cur.lastrowid
    conn.commit()
    conn.close()
    return eid


def list_events() -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM events ORDER BY event_date ASC")
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


def register_event(event_id, username):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO event_registrations(event_id,username,registered_at)
    VALUES (?,?,?)
    """, (event_id, username, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()


def list_event_registrations(event_id) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM event_registrations WHERE event_id=?", (event_id,))
    rows = cur.fetchall()
    conn.close()
    return [dict(x) for x in rows]


# init on import
init_db(reset=False)
