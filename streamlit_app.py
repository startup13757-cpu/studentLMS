# streamlit_app.py
"""
Full LMS + Face Attendance (Phase 1–6) – CSV based
Works with:
- app/utils.py
- app/recognize.py

Data is stored in system_data/*.csv and some folders.

IMPORTANT:
- Users are stored in system_data/users.csv
- Attendance is stored in system_data/attendance.csv  (same used by app/recognize)
- Leaves are stored in system_data/leaves.csv        (same used by app/recognize)

Default login:
- Admin:   username = admin,   password = admin123
"""

import os
import json
from pathlib import Path
from datetime import datetime, timedelta, date
from typing import List, Dict, Any, Optional

import pandas as pd
import streamlit as st

# ---- IMPORT LOCAL MODULES ----
from app.recognize import (
    start_recognition,
    capture_face_images,
    generate_gatepass,
)
from app.utils import (
    generate_qr,
    scan_qr_from_frame,
)

# ---------------- PATHS ----------------
BASE_DIR = Path(__file__).resolve().parent
SYSTEM_DIR = BASE_DIR / "system_data"
IMAGES_DIR = BASE_DIR / "Images"
NOTES_DIR = BASE_DIR / "notes"
ASSIGN_DIR = BASE_DIR / "assignments"
SUBMIT_DIR = BASE_DIR / "submissions"
MSG_ATTACH_DIR = BASE_DIR / "msg_files"
EVENT_CERT_DIR = BASE_DIR / "event_certs"
GATEPASS_DIR = SYSTEM_DIR / "gatepasses"

for p in [
    SYSTEM_DIR, IMAGES_DIR, NOTES_DIR, ASSIGN_DIR,
    SUBMIT_DIR, MSG_ATTACH_DIR, EVENT_CERT_DIR, GATEPASS_DIR
]:
    p.mkdir(parents=True, exist_ok=True)

# CSV files
USERS_FILE = SYSTEM_DIR / "users.csv"
ATTENDANCE_FILE = SYSTEM_DIR / "attendance.csv"   # same as app/recognize uses
LEAVES_FILE = SYSTEM_DIR / "leaves.csv"
ASSIGN_FILE = SYSTEM_DIR / "assignments.csv"
SUBMISSION_FILE = SYSTEM_DIR / "submissions.csv"
NOTES_FILE = SYSTEM_DIR / "notes.csv"
QUIZ_FILE = SYSTEM_DIR / "quizzes.json"
QUIZ_RESULTS_FILE = SYSTEM_DIR / "quiz_results.csv"
MESSAGES_FILE = SYSTEM_DIR / "messages.csv"
FORUM_THREADS_FILE = SYSTEM_DIR / "forum_threads.csv"
FORUM_POSTS_FILE = SYSTEM_DIR / "forum_posts.csv"
FORUM_REPLIES_FILE = SYSTEM_DIR / "forum_replies.csv"
FORUM_VOTES_FILE = SYSTEM_DIR / "forum_votes.csv"
TIMETABLE_FILE = SYSTEM_DIR / "timetable.csv"
EVENTS_FILE = SYSTEM_DIR / "events.csv"
ANNOUNCEMENTS_FILE = SYSTEM_DIR / "announcements.csv"


# ------------- BASIC CSV HELPERS -------------
def load_csv(path: Path, columns: List[str]) -> pd.DataFrame:
    if not path.exists():
        df = pd.DataFrame(columns=columns)
        df.to_csv(path, index=False)
        return df
    try:
        df = pd.read_csv(path)
    except Exception:
        df = pd.DataFrame(columns=columns)
    # Ensure all required columns exist
    for c in columns:
        if c not in df.columns:
            df[c] = None
    return df


def save_csv(path: Path, df: pd.DataFrame):
    df.to_csv(path, index=False)


def load_json(path: Path, default):
    if not path.exists():
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path: Path, data: Any):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)


# ------------- INIT CORE FILES -------------
def init_users():
    df = load_csv(
        USERS_FILE,
        ["username", "password", "role", "full_name", "email",
         "phone", "parent_email", "class_name", "created_at"]
    )
    # if no admin present, create default admin
    if not (df["role"] == "admin").any():
        now = datetime.utcnow().isoformat()
        df.loc[len(df)] = [
            "admin", "admin123", "admin", "System Admin",
            "", "", "", "CSE-A", now
        ]
        save_csv(USERS_FILE, df)


def init_attendance():
    load_csv(
        ATTENDANCE_FILE,
        ["username", "date", "time", "status", "mode", "location_ip"]
    )


def init_leaves():
    load_csv(
        LEAVES_FILE,
        ["username", "from_date", "to_date", "reason",
         "status", "medical_proof"]
    )


def init_announcements():
    load_csv(
        ANNOUNCEMENTS_FILE,
        ["id", "title", "message", "priority", "created_by",
         "created_at"]
    )


def init_all():
    init_users()
    init_attendance()
    init_leaves()
    init_announcements()
    load_csv(ASSIGN_FILE, ["id", "title", "description", "deadline",
                           "created_by", "created_at"])
    load_csv(SUBMISSION_FILE, ["id", "assignment_id", "username",
                               "file_path", "submitted_at",
                               "is_late", "marks", "remarks"])
    load_csv(NOTES_FILE, ["id", "title", "subject", "file_path",
                          "version", "uploaded_by", "uploaded_at",
                          "download_count"])
    load_csv(MESSAGES_FILE, ["id", "sender", "receiver", "room",
                             "text", "file_path", "audio_path",
                             "timestamp"])
    load_csv(FORUM_THREADS_FILE, ["id", "title", "created_by",
                                  "category", "created_at", "is_solved"])
    load_csv(FORUM_POSTS_FILE, ["id", "thread_id", "username",
                                "content", "created_at"])
    load_csv(FORUM_REPLIES_FILE, ["id", "post_id", "username",
                                  "content", "created_at"])
    load_csv(FORUM_VOTES_FILE, ["id", "post_id", "username",
                                "vote", "timestamp"])
    load_csv(TIMETABLE_FILE, ["id", "class_name", "subject",
                              "teacher", "day_of_week",
                              "start_time", "end_time", "room"])
    load_csv(EVENTS_FILE, ["id", "title", "event_date", "type",
                           "description", "certificate_template",
                           "created_by", "created_at"])
    # quizzes.json + quiz_results
    if not QUIZ_FILE.exists():
        save_json(QUIZ_FILE, [])
    load_csv(QUIZ_RESULTS_FILE, ["id", "quiz_id", "username",
                                 "score", "total", "submitted_at"])


# ------------- USER / AUTH HELPERS -------------
def get_users_df() -> pd.DataFrame:
    cols = ["username", "password", "role", "full_name", "email",
            "phone", "parent_email", "class_name", "created_at"]
    return load_csv(USERS_FILE, cols)


def save_users_df(df: pd.DataFrame):
    save_csv(USERS_FILE, df)


def get_user(username: str) -> Optional[Dict[str, Any]]:
    df = get_users_df()
    row = df[df["username"] == username]
    if row.empty:
        return None
    return row.iloc[0].to_dict()


def authenticate(username: str, password: str) -> Optional[Dict[str, Any]]:
    u = get_user(username)
    if not u:
        return None
    if str(u["password"]) != str(password):
        return None
    return u


def register_student(
    username: str,
    password: str,
    full_name: str,
    email: str,
    phone: str,
    parent_email: str,
    class_name: str,
):
    df = get_users_df()
    if (df["username"] == username).any():
        raise ValueError("Username already exists.")

    now = datetime.utcnow().isoformat()
    df.loc[len(df)] = [
        username, password, "student", full_name,
        email, phone, parent_email, class_name, now
    ]
    save_users_df(df)


# ------------- ATTENDANCE ANALYTICS -------------
def get_attendance_df() -> pd.DataFrame:
    cols = ["username", "date", "time", "status", "mode", "location_ip"]
    df = load_csv(ATTENDANCE_FILE, cols)
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.date
    return df


def attendance_stats(users_df: pd.DataFrame, att_df: pd.DataFrame) -> pd.DataFrame:
    """Return per-user attendance % and other metrics."""
    if att_df.empty:
        res = users_df[["username", "full_name", "class_name"]].copy()
        res["present_days"] = 0
        res["total_days"] = 0
        res["attendance_percent"] = 0.0
        return res

    # total days = distinct dates in attendance (global)
    total_days = att_df["date"].nunique()
    grouped = att_df.groupby("username")["date"].nunique().reset_index()
    grouped.columns = ["username", "present_days"]

    res = users_df[["username", "full_name", "class_name"]].copy()
    res = res.merge(grouped, on="username", how="left")
    res["present_days"].fillna(0, inplace=True)
    res["total_days"] = total_days
    res["attendance_percent"] = res.apply(
        lambda r: 0.0 if r["total_days"] == 0
        else round((r["present_days"] / r["total_days"]) * 100.0, 2),
        axis=1
    )
    return res


def days_needed_to_reach(present: int, total: int, target_percent: float) -> int:
    """
    Solve (present + x)/(total + x) >= target
    -> x >= (target*total - present)/(1-target)
    """
    if total == 0 and present == 0:
        return 0
    target = target_percent / 100.0
    denom = (1.0 - target)
    if denom <= 0:
        return 0
    required = ((target * total) - present) / denom
    if required <= 0:
        return 0
    return int(required + 0.9999)


def untouched_students(users_df: pd.DataFrame, att_df: pd.DataFrame, days: int = 7):
    """
    Students who have no attendance in the last N days.
    """
    if att_df.empty:
        return users_df
    cutoff = date.today() - timedelta(days=days)
    recent = att_df[att_df["date"] >= cutoff]
    touched_usernames = set(recent["username"].unique())
    return users_df[~users_df["username"].isin(touched_usernames)]


# ------------- LEAVES HELPERS -------------
def get_leaves_df() -> pd.DataFrame:
    cols = ["username", "from_date", "to_date", "reason",
            "status", "medical_proof"]
    df = load_csv(LEAVES_FILE, cols)
    return df


def save_leaves_df(df: pd.DataFrame):
    save_csv(LEAVES_FILE, df)


# ------------- STREAMLIT CONFIG & SESSION -------------
st.set_page_config(
    page_title="Face Attendance LMS (Phase 1–6)",
    layout="wide",
    page_icon="🧿"
)

# Init data files
init_all()

# Session defaults
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user" not in st.session_state:
    st.session_state.user = None
if "role" not in st.session_state:
    st.session_state.role = None


# ------------- LOGIN UI -------------
def login_ui():
    st.title("🔐 Login – Face Attendance LMS")

    col1, col2 = st.columns([2, 1])

    with col1:
        uname = st.text_input("Username")
        pwd = st.text_input("Password", type="password")
        if st.button("Login"):
            user = authenticate(uname, pwd)
            if not user:
                st.error("Invalid username or password")
            else:
                st.session_state.logged_in = True
                st.session_state.user = user
                st.session_state.role = user["role"]
                st.success(f"Welcome, {user['full_name'] or user['username']}!")

    with col2:
        st.markdown("### QR Login (Placeholder)")
        st.info("You can implement QR login here using webcam + scan_qr_from_frame.")


# ------------- COMMON PAGES -------------
def show_my_profile(user):
    st.subheader("👤 My Profile")
    st.write(f"**Username:** {user['username']}")
    st.write(f"**Name:** {user.get('full_name', '')}")
    st.write(f"**Role:** {user.get('role', '')}")
    st.write(f"**Email:** {user.get('email', '')}")
    st.write(f"**Phone:** {user.get('phone', '')}")
    st.write(f"**Parent Email:** {user.get('parent_email', '')}")
    st.write(f"**Class:** {user.get('class_name', '')}")


# ------------- ADMIN PAGES -------------
def admin_dashboard_page():
    st.header("📊 Admin Dashboard")

    users_df = get_users_df()
    att_df = get_attendance_df()
    stats = attendance_stats(users_df, att_df)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Students", int((users_df["role"] == "student").sum()))
    with col2:
        st.metric("Total Attendance Days", int(att_df["date"].nunique()))
    with col3:
        avg_att = stats["attendance_percent"].mean() if not stats.empty else 0
        st.metric("Average Attendance %", f"{avg_att:.2f}")

    st.markdown("### 🔥 Top Defaulters (Low Attendance %)")
    if stats.empty:
        st.info("No attendance data yet.")
    else:
        st.dataframe(stats.sort_values("attendance_percent").head(10))

    st.markdown("### 🏅 Top 10 Most Punctual (Experimental)")
    if not att_df.empty:
        # compute avg first-in time per student
        tmp = att_df.copy()
        tmp["dt"] = pd.to_datetime(tmp["date"].astype(str) + " " + tmp["time"])
        first_in = tmp.groupby(["username", "date"])["dt"].min().reset_index()
        avg_time = first_in.groupby("username")["dt"].mean().reset_index()
        avg_time = avg_time.sort_values("dt")
        merged = avg_time.merge(users_df[["username", "full_name"]],
                                on="username", how="left")
        st.dataframe(merged.head(10))
    else:
        st.info("No time data yet.")

    st.markdown("### ⚠️ Attendance Shortage Prediction")
    if not stats.empty:
        risky = stats[stats["attendance_percent"] < 75]
        st.write("Students already in shortage (<75%):", len(risky))
        st.dataframe(risky[["username", "full_name", "class_name",
                            "attendance_percent"]].head(20))
    else:
        st.info("No data yet.")


def admin_register_student_page():
    st.header("👨‍🎓 Register Student")

    col1, col2 = st.columns(2)
    with col1:
        uname = st.text_input("Username")
        pwd = st.text_input("Password", type="password")
        full_name = st.text_input("Full Name")
        email = st.text_input("Email")
        phone = st.text_input("Phone")
        parent_email = st.text_input("Parent Email")
        class_name = st.text_input("Class / Section", value="CSE-A")

    with col2:
        st.write("🧠 Face Data Capture")
        face_uname = st.text_input("Username for Face Capture", value=uname)
        num_imgs = st.slider("Number of face images", 10, 80, 40)
        if st.button("Capture Face Images (Webcam)"):
            if not face_uname:
                st.error("Enter username first")
            else:
                msg = capture_face_images(face_uname, num_images=num_imgs)
                st.success(msg)

    if st.button("Create Student Account"):
        try:
            if not uname or not pwd:
                st.error("Username and password required.")
            else:
                register_student(uname, pwd, full_name, email, phone,
                                 parent_email, class_name)
                st.success(f"Student {uname} registered.")
        except Exception as e:
            st.error(str(e))


def admin_leaves_page():
    st.header("📝 Leave Requests – Teacher & HOD Flow")

    df = get_leaves_df()
    if df.empty:
        st.info("No leave requests yet.")
        return

    st.write("Status legend: pending_teacher → pending_hod → approved / rejected")

    st.dataframe(df)

    with st.form("leave_action"):
        username = st.text_input("Student username")
        from_date = st.text_input("From date (YYYY-MM-DD)")
        to_date = st.text_input("To date (YYYY-MM-DD)")
        action = st.selectbox("Action", ["Approve as Teacher", "Approve as HOD", "Reject"])
        submitted = st.form_submit_button("Apply Action")

    if submitted:
        if not username or not from_date or not to_date:
            st.error("Fill all fields")
            return

        mask = (
            (df["username"] == username)
            & (df["from_date"] == from_date)
            & (df["to_date"] == to_date)
        )
        if not mask.any():
            st.error("No matching leave entry found.")
            return

        current_status = df.loc[mask, "status"].iloc[0]
        if action == "Approve as Teacher":
            if current_status != "pending_teacher":
                st.error("Leave is not in 'pending_teacher' state.")
            else:
                df.loc[mask, "status"] = "pending_hod"
                save_leaves_df(df)
                st.success("Marked as pending HOD approval.")
        elif action == "Approve as HOD":
            if current_status != "pending_hod":
                st.error("Leave is not in 'pending_hod' state.")
            else:
                df.loc[mask, "status"] = "approved"
                save_leaves_df(df)
                st.success("Leave approved (Medical auto attendance will work if reason is medical).")
        else:
            df.loc[mask, "status"] = "rejected"
            save_leaves_df(df)
            st.success("Leave rejected.")


def admin_assignments_page(admin_username: str):
    st.header("📚 Assignments & LMS – Teacher View")

    assign_df = load_csv(
        ASSIGN_FILE,
        ["id", "title", "description", "deadline",
         "created_by", "created_at"]
    )

    st.subheader("Create / Publish Assignment")
    with st.form("create_assignment"):
        title = st.text_input("Title")
        desc = st.text_area("Description")
        deadline = st.date_input("Deadline")
        submitted = st.form_submit_button("Publish Assignment")

    if submitted:
        if not title.strip():
            st.error("Title required")
        else:
            new_id = int(assign_df["id"].max() + 1) if not assign_df.empty else 1
            assign_df.loc[len(assign_df)] = [
                new_id, title.strip(), desc.strip(),
                deadline.isoformat(), admin_username,
                datetime.utcnow().isoformat(),
            ]
            save_csv(ASSIGN_FILE, assign_df)
            st.success(f"Assignment #{new_id} created.")

    st.subheader("Existing Assignments")
    if assign_df.empty:
        st.info("No assignments yet.")
    else:
        st.dataframe(assign_df)

    st.subheader("Submissions & Grading")
    submissions_df = load_csv(
        SUBMISSION_FILE,
        ["id", "assignment_id", "username",
         "file_path", "submitted_at", "is_late",
         "marks", "remarks"]
    )
    if submissions_df.empty:
        st.info("No submissions yet.")
    else:
        st.dataframe(submissions_df)

        st.markdown("### Grade a Submission")
        with st.form("grade_form"):
            sid = st.number_input("Submission ID", min_value=1, step=1)
            marks = st.text_input("Marks")
            remarks = st.text_area("Remarks")
            ok = st.form_submit_button("Update Grade")
        if ok:
            mask = submissions_df["id"] == sid
            if not mask.any():
                st.error("Submission ID not found.")
            else:
                submissions_df.loc[mask, "marks"] = marks
                submissions_df.loc[mask, "remarks"] = remarks
                save_csv(SUBMISSION_FILE, submissions_df)
                st.success("Grade updated.")


def admin_notes_page(admin_username: str):
    st.header("📂 Notes & Study Material – Teacher View")

    notes_df = load_csv(
        NOTES_FILE,
        ["id", "title", "subject", "file_path", "version",
         "uploaded_by", "uploaded_at", "download_count"]
    )

    st.subheader("Upload / Update Material")
    with st.form("upload_notes_form"):
        title = st.text_input("Title")
        subject = st.text_input("Subject")
        file = st.file_uploader("File (PDF/PPT/Doc)", type=["pdf", "pptx", "ppt", "docx", "doc"])
        submitted = st.form_submit_button("Upload / New Version")

    if submitted:
        if not title.strip() or not subject.strip() or not file:
            st.error("All fields required.")
        else:
            # versioning
            existing = notes_df[notes_df["title"] == title]
            if existing.empty:
                version = 1
                new_id = int(notes_df["id"].max() + 1) if not notes_df.empty else 1
            else:
                version = int(existing["version"].max()) + 1
                new_id = int(existing["id"].iloc[0])

            dest_name = f"{new_id}_v{version}_{file.name}"
            dest_path = NOTES_DIR / dest_name
            with open(dest_path, "wb") as f:
                f.write(file.getbuffer())

            notes_df.loc[len(notes_df)] = [
                new_id,
                title.strip(),
                subject.strip(),
                str(dest_path),
                version,
                admin_username,
                datetime.utcnow().isoformat(),
                0,
            ]
            save_csv(NOTES_FILE, notes_df)
            st.success(f"Uploaded version {version} for '{title}'.")

    st.subheader("All Materials")
    if notes_df.empty:
        st.info("No notes uploaded.")
    else:
        st.dataframe(notes_df.sort_values(["title", "version"], ascending=[True, False]))


def admin_analytics_page():
    st.header("📈 Analytics – Full Institute View")

    users_df = get_users_df()
    att_df = get_attendance_df()
    stats = attendance_stats(users_df, att_df)

    if stats.empty:
        st.info("No attendance yet.")
        return

    st.markdown("### Class-wise Attendance Ranking")
    class_group = stats.groupby("class_name")["attendance_percent"].mean().reset_index()
    class_group = class_group.sort_values("attendance_percent", ascending=False)
    st.dataframe(class_group)

    st.markdown("### Untouched Students (No attendance in last 7 days)")
    untouched = untouched_students(users_df[users_df["role"] == "student"],
                                   att_df, days=7)
    if untouched.empty:
        st.success("All students have attended at least once in last 7 days.")
    else:
        st.dataframe(untouched[["username", "full_name", "class_name"]])

    st.markdown("### Weekly / Monthly Graphs (Global)")
    att_df["date"] = pd.to_datetime(att_df["date"])
    weekly = att_df.groupby(pd.Grouper(key="date", freq="W"))["username"] \
        .nunique().reset_index().rename(columns={"username": "students_present"})
    monthly = att_df.groupby(pd.Grouper(key="date", freq="M"))["username"] \
        .nunique().reset_index().rename(columns={"username": "students_present"})

    st.subheader("Weekly present students")
    st.line_chart(weekly.set_index("date"))

    st.subheader("Monthly present students")
    st.line_chart(monthly.set_index("date"))


def admin_timetable_events_page(admin_username: str):
    st.header("📅 Timetable & Events – Admin")

    st.subheader("Timetable (add class schedule)")
    tt_df = load_csv(
        TIMETABLE_FILE,
        ["id", "class_name", "subject", "teacher", "day_of_week",
         "start_time", "end_time", "room"]
    )

    with st.form("add_timetable"):
        class_name = st.text_input("Class Name", value="CSE-A")
        subject = st.text_input("Subject")
        teacher = st.text_input("Teacher username", value=admin_username)
        day_of_week = st.selectbox("Day", ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"])
        start_time = st.text_input("Start time (HH:MM)")
        end_time = st.text_input("End time (HH:MM)")
        room = st.text_input("Room / Lab")
        submitted = st.form_submit_button("Add Slot")

    if submitted:
        if not (class_name and subject and start_time and end_time):
            st.error("Fill all required fields.")
        else:
            # clash detection
            same_day = tt_df[
                (tt_df["class_name"] == class_name) &
                (tt_df["day_of_week"] == day_of_week)
            ]
            clash = same_day[
                ~(
                    (same_day["end_time"] <= start_time) |
                    (same_day["start_time"] >= end_time)
                )
            ]
            if not clash.empty:
                st.error("Clash detected with existing timetable:")
                st.dataframe(clash)
            else:
                new_id = int(tt_df["id"].max() + 1) if not tt_df.empty else 1
                tt_df.loc[len(tt_df)] = [
                    new_id, class_name, subject, teacher,
                    day_of_week, start_time, end_time, room
                ]
                save_csv(TIMETABLE_FILE, tt_df)
                st.success("Timetable slot added.")

    st.subheader("Current Timetable")
    if tt_df.empty:
        st.info("No timetable yet.")
    else:
        st.dataframe(tt_df)

    # Events
    st.markdown("---")
    st.subheader("Events / Exams / Holidays")

    events_df = load_csv(
        EVENTS_FILE,
        ["id", "title", "event_date", "type", "description",
         "certificate_template", "created_by", "created_at"]
    )

    with st.form("add_event"):
        title = st.text_input("Event Title")
        event_d = st.date_input("Event Date")
        etype = st.selectbox("Type", ["event", "exam", "holiday"])
        desc = st.text_area("Description")
        cert_file = st.file_uploader("Certificate Template (optional PDF)", type=["pdf"])
        submitted = st.form_submit_button("Create Event")

    if submitted:
        if not title.strip():
            st.error("Title required.")
        else:
            cert_path = ""
            if cert_file:
                dest = EVENT_CERT_DIR / f"{event_d.isoformat()}_{cert_file.name}"
                with open(dest, "wb") as f:
                    f.write(cert_file.getbuffer())
                cert_path = str(dest)

            new_id = int(events_df["id"].max() + 1) if not events_df.empty else 1
            events_df.loc[len(events_df)] = [
                new_id, title.strip(), event_d.isoformat(), etype,
                desc.strip(), cert_path, admin_username,
                datetime.utcnow().isoformat()
            ]
            save_csv(EVENTS_FILE, events_df)
            st.success("Event created.")

    st.subheader("All Events")
    if events_df.empty:
        st.info("No events yet.")
    else:
        st.dataframe(events_df)


def admin_announcements_page(admin_username: str):
    st.header("📢 Announcements")

    ann_df = load_csv(
        ANNOUNCEMENTS_FILE,
        ["id", "title", "message", "priority", "created_by", "created_at"]
    )

    st.subheader("Create Announcement")
    with st.form("create_announcement"):
        title = st.text_input("Title")
        msg = st.text_area("Message")
        priority = st.selectbox("Priority", ["normal", "high"])
        submitted = st.form_submit_button("Publish")

    if submitted:
        if not title.strip() or not msg.strip():
            st.error("Title + message required.")
        else:
            new_id = int(ann_df["id"].max() + 1) if not ann_df.empty else 1
            ann_df.loc[len(ann_df)] = [
                new_id, title.strip(), msg.strip(), priority,
                admin_username, datetime.utcnow().isoformat()
            ]
            save_csv(ANNOUNCEMENTS_FILE, ann_df)
            st.success("Announcement created (students see it on their dashboard).")

    st.subheader("Existing Announcements")
    if ann_df.empty:
        st.info("None yet.")
    else:
        st.dataframe(ann_df.sort_values("created_at", ascending=False))


def admin_messages_page(admin_username: str):
    st.header("💬 Messaging – Admin")

    msg_df = load_csv(
        MESSAGES_FILE,
        ["id", "sender", "receiver", "room", "text",
         "file_path", "audio_path", "timestamp"]
    )
    users_df = get_users_df()

    st.subheader("Send 1:1 Message")
    with st.form("send_msg"):
        receiver = st.selectbox(
            "To (username)",
            options=list(users_df["username"].unique())
        )
        text = st.text_area("Message")
        file = st.file_uploader("Attach file (optional)")
        audio = st.file_uploader("Attach audio (voice msg)", type=["mp3", "wav", "m4a"])
        submitted = st.form_submit_button("Send")

    if submitted:
        if not text.strip() and not file and not audio:
            st.error("Write a message or attach something.")
        else:
            file_path = ""
            audio_path = ""
            if file:
                dest = MSG_ATTACH_DIR / f"{int(datetime.utcnow().timestamp())}_{file.name}"
                with open(dest, "wb") as f:
                    f.write(file.getbuffer())
                file_path = str(dest)
            if audio:
                dest = MSG_ATTACH_DIR / f"{int(datetime.utcnow().timestamp())}_{audio.name}"
                with open(dest, "wb") as f:
                    f.write(audio.getbuffer())
                audio_path = str(dest)

            new_id = int(msg_df["id"].max() + 1) if not msg_df.empty else 1
            msg_df.loc[len(msg_df)] = [
                new_id, admin_username, receiver, "", text.strip(),
                file_path, audio_path, datetime.utcnow().isoformat()
            ]
            save_csv(MESSAGES_FILE, msg_df)
            st.success("Message sent.")

    st.subheader("Recent Messages (involving you)")
    my_msgs = msg_df[
        (msg_df["sender"] == admin_username) |
        (msg_df["receiver"] == admin_username)
    ].sort_values("timestamp", ascending=False).head(50)
    if my_msgs.empty:
        st.info("No messages yet.")
    else:
        for _, row in my_msgs.iterrows():
            st.markdown(f"**{row['sender']} → {row['receiver']}** at {row['timestamp']}")
            if row["text"]:
                st.write(row["text"])
            if row["file_path"]:
                fp = Path(row["file_path"])
                if fp.exists():
                    with open(fp, "rb") as f:
                        st.download_button(
                            "Download attachment",
                            data=f.read(),
                            file_name=fp.name,
                            key=f"dl_{row['id']}"
                        )
            if row["audio_path"]:
                ap = Path(row["audio_path"])
                if ap.exists():
                    with open(ap, "rb") as f:
                        st.audio(f.read())
            st.markdown("---")


# ------------- STUDENT PAGES -------------
def student_dashboard_page(user):
    st.header("🎓 Student Dashboard")

    st.write(f"Welcome, **{user['full_name'] or user['username']}**")

    # personal stats
    users_df = get_users_df()
    att_df = get_attendance_df()
    stats = attendance_stats(users_df, att_df)
    my = stats[stats["username"] == user["username"]]
    if not my.empty:
        r = my.iloc[0]
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Attendance %", f"{r['attendance_percent']:.2f}")
        with col2:
            d75 = days_needed_to_reach(r["present_days"], r["total_days"], 75)
            st.metric("Days to reach 75%", d75)
        with col3:
            d85 = days_needed_to_reach(r["present_days"], r["total_days"], 85)
            st.metric("Days to reach 85%", d85)
    else:
        st.info("No attendance data yet for you.")

    # upcoming events
    events_df = load_csv(
        EVENTS_FILE,
        ["id", "title", "event_date", "type", "description",
         "certificate_template", "created_by", "created_at"]
    )
    if not events_df.empty:
        today = date.today()
        upcoming = events_df[
            pd.to_datetime(events_df["event_date"]).dt.date >= today
        ].sort_values("event_date").head(5)
        st.subheader("📅 Upcoming Events / Exams")
        if upcoming.empty:
            st.info("No upcoming events.")
        else:
            st.dataframe(upcoming[["title", "event_date", "type", "description"]])

    # announcements
    ann_df = load_csv(
        ANNOUNCEMENTS_FILE,
        ["id", "title", "message", "priority", "created_by", "created_at"]
    )
    if not ann_df.empty:
        st.subheader("📢 Latest Announcements")
        for _, row in ann_df.sort_values("created_at", ascending=False).head(5).iterrows():
            badge = "🔴" if row["priority"] == "high" else "🔵"
            st.markdown(f"{badge} **{row['title']}** _(by {row['created_by']})_")
            st.write(row["message"])
            st.caption(str(row["created_at"]))
            st.markdown("---")


def student_mark_attendance_page(user):
    st.header("📸 Mark Attendance")

    st.info("Admin can also apply leave; if medical leave is approved your attendance may be auto-marked.")

    mode = st.radio("Method", ["Face Recognition", "Selfie (placeholder)", "QR Scan (placeholder)"])

    if mode == "Face Recognition":
        if st.button("Start Face Recognition"):
            st.info("Opening webcam... Press 'q' in OpenCV window to exit.")
            try:
                result = start_recognition(mode="FACE")
                if result:
                    st.success(f"Recognized and attendance marked for {result}.")
                else:
                    st.error("Could not recognize your face.")
            except Exception as e:
                st.error(f"Error running recognizer: {e}")

    elif mode == "Selfie (placeholder)":
        selfie = st.file_uploader("Upload a selfie for manual verification", type=["jpg", "jpeg", "png"])
        if selfie and st.button("Submit Selfie for Attendance"):
            # For now we just log; real anti-spoof can be added later.
            att_df = get_attendance_df()
            now = datetime.now()
            new_row = {
                "username": user["username"],
                "date": now.date(),
                "time": now.strftime("%H:%M:%S"),
                "status": "Present (Selfie - pending verify)",
                "mode": "Selfie",
                "location_ip": "0.0.0.0",
            }
            att_df.loc[len(att_df)] = new_row
            save_csv(ATTENDANCE_FILE, att_df)
            st.success("Selfie submitted; attendance will be manually verified.")

    else:
        st.info("QR Attendance placeholder – you can implement scanning gate-pass QR here using webcam + scan_qr_from_frame.")


def student_my_attendance_page(user):
    st.header("📘 My Attendance History")

    att_df = get_attendance_df()
    my = att_df[att_df["username"] == user["username"]]
    if my.empty:
        st.info("No records yet.")
    else:
        st.dataframe(my.sort_values("date", ascending=False))


def student_leaves_page(user):
    st.header("📝 Apply for Leave")

    leaves_df = get_leaves_df()

    # attendance restriction <60% except medical
    users_df = get_users_df()
    att_df = get_attendance_df()
    stats = attendance_stats(users_df, att_df)
    my_stat = stats[stats["username"] == user["username"]]
    my_percent = float(my_stat["attendance_percent"].iloc[0]) if not my_stat.empty else 0.0

    st.write(f"Your current attendance %: **{my_percent:.2f}**")

    with st.form("leave_form"):
        from_d = st.date_input("From date")
        to_d = st.date_input("To date")
        reason_type = st.selectbox("Type", ["Normal", "Medical"])
        reason_text = st.text_area("Reason / Description")
        medical_file = st.file_uploader("Medical certificate (PDF only, for Medical type)",
                                        type=["pdf"])
        submitted = st.form_submit_button("Submit Leave Request")

    if submitted:
        if from_d > to_d:
            st.error("From date cannot be after To date.")
            return

        if reason_type == "Normal" and my_percent < 60:
            st.error("Leave cannot be applied when attendance < 60% (only Medical allowed).")
            return

        med_path = ""
        if reason_type == "Medical" and medical_file:
            dest = SYSTEM_DIR / f"medical_{user['username']}_{from_d.isoformat()}_{medical_file.name}"
            with open(dest, "wb") as f:
                f.write(medical_file.getbuffer())
            med_path = str(dest)

        reason_full = f"{reason_type.upper()}: {reason_text}"
        new_row = {
            "username": user["username"],
            "from_date": from_d.isoformat(),
            "to_date": to_d.isoformat(),
            "reason": reason_full,
            "status": "pending_teacher",
            "medical_proof": med_path
        }
        leaves_df.loc[len(leaves_df)] = new_row
        save_leaves_df(leaves_df)
        st.success("Leave request submitted (teacher → HOD approval).")

    st.subheader("My Leave History")
    my_leaves = leaves_df[leaves_df["username"] == user["username"]]
    if my_leaves.empty:
        st.info("No leave history yet.")
    else:
        st.dataframe(my_leaves.sort_values("from_date", ascending=False))


def student_gatepass_page(user):
    st.header("🚪 Gate Pass")

    st.info("Generate QR-based gate-pass. Security can scan this QR at the gate.")
    if st.button("Generate Gate Pass (valid 2 hours)"):
        img_path = generate_gatepass(user["username"])
        st.success("Gate pass generated.")
        st.image(str(img_path), caption="Show this QR to security.")

    st.info("Gate-pass scan & time validation for security can be implemented in a separate script/app.")


def student_assignments_page(user):
    st.header("📚 Assignments")

    assign_df = load_csv(
        ASSIGN_FILE,
        ["id", "title", "description", "deadline",
         "created_by", "created_at"]
    )
    sub_df = load_csv(
        SUBMISSION_FILE,
        ["id", "assignment_id", "username",
         "file_path", "submitted_at", "is_late",
         "marks", "remarks"]
    )

    if assign_df.empty:
        st.info("No assignments yet.")
        return

    st.subheader("Available Assignments")
    today = date.today()
    assign_df["deadline_date"] = pd.to_datetime(assign_df["deadline"]).dt.date
    for _, row in assign_df.sort_values("deadline").iterrows():
        st.markdown(f"#### #{row['id']} – {row['title']}")
        st.write(row["description"])
        st.write(f"Deadline: **{row['deadline']}**")
        if row["deadline_date"] < today:
            st.warning("Deadline over.")
        else:
            st.info("Still open.")
        # check if submitted
        my_sub = sub_df[
            (sub_df["username"] == user["username"]) &
            (sub_df["assignment_id"] == row["id"])
        ]
        if not my_sub.empty:
            st.success("Already submitted.")
        else:
            up = st.file_uploader(
                f"Upload solution for #{row['id']}",
                key=f"upload_{row['id']}"
            )
            if up and st.button(f"Submit #{row['id']}", key=f"btn_{row['id']}"):
                dest = SUBMIT_DIR / f"{row['id']}_{user['username']}_{up.name}"
                with open(dest, "wb") as f:
                    f.write(up.getbuffer())
                now = datetime.utcnow()
                is_late = now.date() > row["deadline_date"]
                new_id = int(sub_df["id"].max() + 1) if not sub_df.empty else 1
                sub_df.loc[len(sub_df)] = [
                    new_id, row["id"], user["username"],
                    str(dest), now.isoformat(), is_late,
                    "", ""
                ]
                save_csv(SUBMISSION_FILE, sub_df)
                st.success("Submission uploaded.")
        st.markdown("---")


def student_notes_page(user):
    st.header("📂 Notes & Study Material")

    notes_df = load_csv(
        NOTES_FILE,
        ["id", "title", "subject", "file_path", "version",
         "uploaded_by", "uploaded_at", "download_count"]
    )
    if notes_df.empty:
        st.info("No study material uploaded yet.")
        return

    class_filter = st.text_input("Filter by subject keyword", value="")

    df = notes_df
    if class_filter:
        df = df[df["subject"].astype(str).str.contains(class_filter, case=False)]

    if df.empty:
        st.info("No matching material.")
        return

    for _, row in df.sort_values(["title", "version"], ascending=[True, False]).iterrows():
        st.markdown(f"**{row['title']}** (Subject: {row['subject']}) – v{row['version']}")
        st.caption(f"Uploaded by {row['uploaded_by']} at {row['uploaded_at']}")
        fp = Path(row["file_path"])
        if fp.exists():
            with open(fp, "rb") as f:
                if st.download_button(
                    "Download",
                    data=f.read(),
                    file_name=fp.name,
                    key=f"dl_note_{row['id']}_{row['version']}"
                ):
                    # increment download count in df
                    notes_df.loc[
                        (notes_df["id"] == row["id"]) &
                        (notes_df["version"] == row["version"]),
                        "download_count"
                    ] = int(row.get("download_count", 0)) + 1
                    save_csv(NOTES_FILE, notes_df)
        st.markdown("---")


def student_timetable_events_page(user):
    st.header("📅 My Timetable & Events")

    tt_df = load_csv(
        TIMETABLE_FILE,
        ["id", "class_name", "subject", "teacher", "day_of_week",
         "start_time", "end_time", "room"]
    )
    if tt_df.empty:
        st.info("No timetable configured.")
    else:
        st.subheader("Weekly Timetable")
        my_tt = tt_df[tt_df["class_name"] == user.get("class_name")]
        if my_tt.empty:
            st.info(f"No timetable for class {user.get('class_name')}.")
        else:
            st.dataframe(my_tt)

    st.markdown("---")
    st.subheader("Events / Exams / Holidays")
    events_df = load_csv(
        EVENTS_FILE,
        ["id", "title", "event_date", "type", "description",
         "certificate_template", "created_by", "created_at"]
    )
    if events_df.empty:
        st.info("No events yet.")
    else:
        today = date.today()
        upcoming = events_df[
            pd.to_datetime(events_df["event_date"]).dt.date >= today
        ].sort_values("event_date")
        st.dataframe(upcoming[["title", "event_date", "type", "description"]])


def student_messages_page(user):
    st.header("💬 Messages")

    msg_df = load_csv(
        MESSAGES_FILE,
        ["id", "sender", "receiver", "room", "text",
         "file_path", "audio_path", "timestamp"]
    )
    users_df = get_users_df()

    st.subheader("Send Message")
    with st.form("send_msg_student"):
        receiver = st.selectbox(
            "To (username)",
            options=list(users_df["username"].unique())
        )
        text = st.text_area("Message")
        file = st.file_uploader("Attach file (optional)")
        audio = st.file_uploader("Attach audio (voice)", type=["mp3", "wav", "m4a"])
        submitted = st.form_submit_button("Send")

    if submitted:
        if not text.strip() and not file and not audio:
            st.error("Write a message or attach something.")
        else:
            file_path = ""
            audio_path = ""
            if file:
                dest = MSG_ATTACH_DIR / f"{int(datetime.utcnow().timestamp())}_{file.name}"
                with open(dest, "wb") as f:
                    f.write(file.getbuffer())
                file_path = str(dest)
            if audio:
                dest = MSG_ATTACH_DIR / f"{int(datetime.utcnow().timestamp())}_{audio.name}"
                with open(dest, "wb") as f:
                    f.write(audio.getbuffer())
                audio_path = str(dest)

            new_id = int(msg_df["id"].max() + 1) if not msg_df.empty else 1
            msg_df.loc[len(msg_df)] = [
                new_id, user["username"], receiver, "", text.strip(),
                file_path, audio_path, datetime.utcnow().isoformat()
            ]
            save_csv(MESSAGES_FILE, msg_df)
            st.success("Message sent.")

    st.subheader("Inbox / Recent Chats")
    my_msgs = msg_df[
        (msg_df["sender"] == user["username"]) |
        (msg_df["receiver"] == user["username"])
    ].sort_values("timestamp", ascending=False).head(50)
    if my_msgs.empty:
        st.info("No messages yet.")
    else:
        for _, row in my_msgs.iterrows():
            st.markdown(f"**{row['sender']} → {row['receiver']}** at {row['timestamp']}")
            if row["text"]:
                st.write(row["text"])
            if row["file_path"]:
                fp = Path(row["file_path"])
                if fp.exists():
                    with open(fp, "rb") as f:
                        st.download_button(
                            "Download attachment",
                            data=f.read(),
                            file_name=fp.name,
                            key=f"dl_msg_{row['id']}"
                        )
            if row["audio_path"]:
                ap = Path(row["audio_path"])
                if ap.exists():
                    with open(ap, "rb") as f:
                        st.audio(f.read())
            st.markdown("---")


def forum_page(user):
    st.header("🗣️ Discussion Forum (with upvote / solved)")

    threads_df = load_csv(
        FORUM_THREADS_FILE,
        ["id", "title", "created_by", "category", "created_at", "is_solved"]
    )
    posts_df = load_csv(
        FORUM_POSTS_FILE,
        ["id", "thread_id", "username", "content", "created_at"]
    )
    replies_df = load_csv(
        FORUM_REPLIES_FILE,
        ["id", "post_id", "username", "content", "created_at"]
    )
    votes_df = load_csv(
        FORUM_VOTES_FILE,
        ["id", "post_id", "username", "vote", "timestamp"]
    )

    st.subheader("Create Thread")
    with st.form("create_thread"):
        title = st.text_input("Title")
        category = st.selectbox("Category", ["General", "Doubts", "Assignments", "Projects"])
        content = st.text_area("Initial Post")
        submitted = st.form_submit_button("Create")
    if submitted:
        if not title.strip() or not content.strip():
            st.error("Fill title + content.")
        else:
            new_tid = int(threads_df["id"].max() + 1) if not threads_df.empty else 1
            threads_df.loc[len(threads_df)] = [
                new_tid, title.strip(), user["username"],
                category, datetime.utcnow().isoformat(), 0
            ]
            save_csv(FORUM_THREADS_FILE, threads_df)
            new_pid = int(posts_df["id"].max() + 1) if not posts_df.empty else 1
            posts_df.loc[len(posts_df)] = [
                new_pid, new_tid, user["username"],
                content.strip(), datetime.utcnow().isoformat()
            ]
            save_csv(FORUM_POSTS_FILE, posts_df)
            st.success("Thread created.")

    st.subheader("All Threads")
    if threads_df.empty:
        st.info("No threads yet.")
        return

    for _, trow in threads_df.sort_values("created_at", ascending=False).iterrows():
        solved_tag = "✅" if int(trow["is_solved"]) == 1 else "❓"
        st.markdown(f"### {solved_tag} [{trow['category']}] {trow['title']}  "
                    f"_(by {trow['created_by']})_")
        if st.button("Open", key=f"open_thread_{trow['id']}"):
            st.session_state["open_thread_id"] = int(trow["id"])
        st.markdown("---")

    # open thread view
    if "open_thread_id" in st.session_state:
        tid = st.session_state["open_thread_id"]
        st.markdown(f"## Thread #{tid}")
        tposts = posts_df[posts_df["thread_id"] == tid]
        if tposts.empty:
            st.info("No posts.")
        else:
            for _, prow in tposts.iterrows():
                st.markdown(f"**{prow['username']}** said:")
                st.write(prow["content"])

                # votes
                pvotes = votes_df[votes_df["post_id"] == prow["id"]]
                score = int((pvotes["vote"] == "up").sum() - (pvotes["vote"] == "down").sum())
                st.caption(f"Score: {score}")

                colu, cold = st.columns(2)
                with colu:
                    if st.button("Upvote", key=f"up_{prow['id']}"):
                        votes_df.loc[len(votes_df)] = [
                            int(votes_df["id"].max() + 1) if not votes_df.empty else 1,
                            prow["id"], user["username"], "up",
                            datetime.utcnow().isoformat()
                        ]
                        save_csv(FORUM_VOTES_FILE, votes_df)
                        st.experimental_rerun()
                with cold:
                    if st.button("Downvote", key=f"down_{prow['id']}"):
                        votes_df.loc[len(votes_df)] = [
                            int(votes_df["id"].max() + 1) if not votes_df.empty else 1,
                            prow["id"], user["username"], "down",
                            datetime.utcnow().isoformat()
                        ]
                        save_csv(FORUM_VOTES_FILE, votes_df)
                        st.experimental_rerun()

                # replies
                rreplies = replies_df[replies_df["post_id"] == prow["id"]]
                for _, r in rreplies.iterrows():
                    st.markdown(f"- **{r['username']}**: {r['content']}")

                reply_text = st.text_input("Reply", key=f"reply_box_{prow['id']}")
                if st.button("Reply", key=f"reply_btn_{prow['id']}"):
                    if not reply_text.strip():
                        st.error("Reply cannot be empty.")
                    else:
                        new_rid = int(replies_df["id"].max() + 1) if not replies_df.empty else 1
                        replies_df.loc[len(replies_df)] = [
                            new_rid, prow["id"], user["username"],
                            reply_text.strip(), datetime.utcnow().isoformat()
                        ]
                        save_csv(FORUM_REPLIES_FILE, replies_df)
                        st.success("Reply posted.")
                        st.experimental_rerun()
                st.markdown("---")

        # mark solved
        if st.button("Mark thread as solved (admin/teacher only)"):
            # very simple: anyone can mark solved in this demo
            threads_df.loc[threads_df["id"] == tid, "is_solved"] = 1
            save_csv(FORUM_THREADS_FILE, threads_df)
            st.success("Thread marked as solved.")
            st.experimental_rerun()


# ------------- SIDEBAR & ROUTING -------------
def logout():
    st.session_state.logged_in = False
    st.session_state.user = None
    st.session_state.role = None
    for key in ["open_thread_id"]:
        if key in st.session_state:
            del st.session_state[key]


if not st.session_state.logged_in:
    login_ui()
else:
    user = st.session_state.user
    role = st.session_state.role

    with st.sidebar:
        st.write(f"Logged in as **{user['username']}** ({role})")
        if st.button("Logout"):
            logout()
            st.experimental_rerun()

        if role == "admin":
            page = st.selectbox(
                "Admin Menu",
                [
                    "Dashboard",
                    "Register Student",
                    "Leaves",
                    "Assignments & LMS",
                    "Notes / Materials",
                    "Analytics",
                    "Timetable & Events",
                    "Announcements",
                    "Messages",
                    "Forum",
                    "My Profile",
                ]
            )
        else:  # student
            page = st.selectbox(
                "Student Menu",
                [
                    "Dashboard",
                    "Mark Attendance",
                    "My Attendance",
                    "Leaves",
                    "Gate Pass",
                    "Assignments",
                    "Notes / Materials",
                    "Timetable & Events",
                    "Messages",
                    "Forum",
                    "My Profile",
                ]
            )

    # ---------- ROUTES ----------
    if role == "admin":
        if page == "Dashboard":
            admin_dashboard_page()
        elif page == "Register Student":
            admin_register_student_page()
        elif page == "Leaves":
            admin_leaves_page()
        elif page == "Assignments & LMS":
            admin_assignments_page(user["username"])
        elif page == "Notes / Materials":
            admin_notes_page(user["username"])
        elif page == "Analytics":
            admin_analytics_page()
        elif page == "Timetable & Events":
            admin_timetable_events_page(user["username"])
        elif page == "Announcements":
            admin_announcements_page(user["username"])
        elif page == "Messages":
            admin_messages_page(user["username"])
        elif page == "Forum":
            forum_page(user)
        elif page == "My Profile":
            show_my_profile(user)

    else:  # student
        if page == "Dashboard":
            student_dashboard_page(user)
        elif page == "Mark Attendance":
            student_mark_attendance_page(user)
        elif page == "My Attendance":
            student_my_attendance_page(user)
        elif page == "Leaves":
            student_leaves_page(user)
        elif page == "Gate Pass":
            student_gatepass_page(user)
        elif page == "Assignments":
            student_assignments_page(user)
        elif page == "Notes / Materials":
            student_notes_page(user)
        elif page == "Timetable & Events":
            student_timetable_events_page(user)
        elif page == "Messages":
            student_messages_page(user)
        elif page == "Forum":
            forum_page(user)
        elif page == "My Profile":
            show_my_profile(user)
