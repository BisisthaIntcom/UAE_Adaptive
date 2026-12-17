import sqlite3
import json
import os
from datetime import datetime

from utils.region import db_path, current_key

DB_PATH = db_path("uae")  # legacy constant (UAE edition database)


def get_conn():
    return sqlite3.connect(db_path(), timeout=15)


def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            session_id TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS diagnostic_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            detected_grade INTEGER,
            board TEXT,
            subject_scores TEXT,
            gap_topics TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS test_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            board TEXT,
            grade INTEGER,
            subject TEXT,
            score INTEGER,
            total INTEGER,
            wrong_topics TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS syllabus_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            teacher_name TEXT,
            board TEXT,
            grade TEXT,
            subject TEXT,
            topic TEXT,
            status TEXT DEFAULT 'pending',
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(teacher_name, board, grade, subject, topic)
        );

        CREATE TABLE IF NOT EXISTS generated_assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            teacher_name TEXT,
            board TEXT,
            grade INTEGER,
            subject TEXT,
            question_ids TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS student_xp (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT UNIQUE,
            total_xp INTEGER DEFAULT 0,
            streak_days INTEGER DEFAULT 0,
            last_active TEXT,
            level TEXT DEFAULT 'Beginner'
        );

        CREATE TABLE IF NOT EXISTS student_badges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT,
            badge_name TEXT,
            badge_emoji TEXT,
            earned_at TEXT,
            UNIQUE(student_name, badge_name)
        );

        CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            teacher_name TEXT,
            student_name TEXT,
            board TEXT,
            grade INTEGER,
            subject TEXT,
            n_questions INTEGER DEFAULT 10,
            due_date TEXT,
            status TEXT DEFAULT 'pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS ai_chat (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT,
            role TEXT,
            message TEXT,
            topic TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()
    try:
        from utils.demo_data import ensure_demo_data
        ensure_demo_data(conn, current_key())
    except Exception as e:  # demo data must never break the app
        print("demo data skipped:", e)
    conn.close()


def save_diagnostic(student_name: str, detected_grade: int, board: str, subject_scores: dict, gap_topics: list):
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "INSERT INTO diagnostic_results (student_name, detected_grade, board, subject_scores, gap_topics, created_at) VALUES (?,?,?,?,?,?)",
        (student_name, detected_grade, board, json.dumps(subject_scores), json.dumps(gap_topics), datetime.now().isoformat())
    )
    conn.commit()
    conn.close()


def save_test_result(student_name: str, board: str, grade: int, subject: str, score: int, total: int, wrong_topics: list):
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "INSERT INTO test_results (student_name, board, grade, subject, score, total, wrong_topics, created_at) VALUES (?,?,?,?,?,?,?,?)",
        (student_name, board, grade, subject, score, total, json.dumps(wrong_topics), datetime.now().isoformat())
    )
    conn.commit()
    conn.close()


def get_all_diagnostics():
    conn = get_conn()
    c = conn.cursor()
    rows = c.execute("SELECT student_name, detected_grade, board, subject_scores, gap_topics, created_at FROM diagnostic_results ORDER BY created_at DESC").fetchall()
    conn.close()
    results = []
    for r in rows:
        results.append({
            "student": r[0],
            "detected_grade": r[1],
            "board": r[2],
            "subject_scores": json.loads(r[3]) if r[3] else {},
            "gap_topics": json.loads(r[4]) if r[4] else [],
            "date": r[5]
        })
    return results


def get_student_test_history(student_name: str):
    conn = get_conn()
    c = conn.cursor()
    rows = c.execute(
        "SELECT board, grade, subject, score, total, wrong_topics, created_at FROM test_results WHERE student_name=? ORDER BY created_at DESC",
        (student_name,)
    ).fetchall()
    conn.close()
    return [{"board": r[0], "grade": r[1], "subject": r[2], "score": r[3], "total": r[4], "wrong_topics": json.loads(r[5] or "[]"), "date": r[6]} for r in rows]


def save_syllabus_topic(teacher: str, board: str, grade: str, subject: str, topic: str, status: str):
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        INSERT INTO syllabus_progress (teacher_name, board, grade, subject, topic, status, updated_at)
        VALUES (?,?,?,?,?,?,?)
        ON CONFLICT(teacher_name, board, grade, subject, topic)
        DO UPDATE SET status=excluded.status, updated_at=excluded.updated_at
    """, (teacher, board, grade, subject, topic, status, datetime.now().isoformat()))
    conn.commit()
    conn.close()


def get_syllabus_progress(teacher: str, board: str, grade: str, subject: str):
    conn = get_conn()
    c = conn.cursor()
    rows = c.execute(
        "SELECT topic, status FROM syllabus_progress WHERE teacher_name=? AND board=? AND grade=? AND subject=?",
        (teacher, board, grade, subject)
    ).fetchall()
    conn.close()
    return {r[0]: r[1] for r in rows}


def save_assessment(teacher: str, board: str, grade: int, subject: str, question_ids: list):
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "INSERT INTO generated_assessments (teacher_name, board, grade, subject, question_ids, created_at) VALUES (?,?,?,?,?,?)",
        (teacher, board, grade, subject, json.dumps(question_ids), datetime.now().isoformat())
    )
    aid = c.lastrowid
    conn.commit()
    conn.close()
    return aid


# ── XP & Gamification ────────────────────────────────────────────────

def get_xp(student_name: str) -> dict:
    conn = get_conn()
    c = conn.cursor()
    row = c.execute(
        "SELECT total_xp, streak_days, last_active, level FROM student_xp WHERE student_name=?",
        (student_name,)
    ).fetchone()
    conn.close()
    if row:
        return {"total_xp": row[0], "streak_days": row[1], "last_active": row[2], "level": row[3]}
    return {"total_xp": 0, "streak_days": 0, "last_active": None, "level": "Beginner"}


def add_xp(student_name: str, points: int):
    from datetime import date
    today = date.today().isoformat()
    conn = get_conn()
    c = conn.cursor()
    row = c.execute("SELECT total_xp, streak_days, last_active FROM student_xp WHERE student_name=?",
                    (student_name,)).fetchone()
    if row:
        total_xp = row[0] + points
        last = row[2]
        streak = row[1]
        if last != today:
            from datetime import date, timedelta
            yesterday = (date.today() - timedelta(days=1)).isoformat()
            streak = (streak + 1) if last == yesterday else 1
        level = _xp_level(total_xp)
        c.execute("UPDATE student_xp SET total_xp=?, streak_days=?, last_active=?, level=? WHERE student_name=?",
                  (total_xp, streak, today, level, student_name))
    else:
        level = _xp_level(points)
        c.execute("INSERT INTO student_xp (student_name,total_xp,streak_days,last_active,level) VALUES (?,?,1,?,?)",
                  (student_name, points, today, level))
    conn.commit()
    conn.close()


def _xp_level(xp: int) -> str:
    if xp >= 1500: return "Master"
    if xp >= 700:  return "Expert"
    if xp >= 300:  return "Scholar"
    if xp >= 100:  return "Learner"
    return "Beginner"


def award_badge(student_name: str, badge_name: str, badge_emoji: str):
    conn = get_conn()
    c = conn.cursor()
    try:
        c.execute(
            "INSERT INTO student_badges (student_name,badge_name,badge_emoji,earned_at) VALUES (?,?,?,?)",
            (student_name, badge_name, badge_emoji, datetime.now().isoformat())
        )
        conn.commit()
        awarded = True
    except Exception:
        awarded = False
    conn.close()
    return awarded


def get_badges(student_name: str) -> list:
    conn = get_conn()
    c = conn.cursor()
    rows = c.execute(
        "SELECT badge_name, badge_emoji, earned_at FROM student_badges WHERE student_name=? ORDER BY earned_at",
        (student_name,)
    ).fetchall()
    conn.close()
    return [{"name": r[0], "emoji": r[1], "earned_at": r[2]} for r in rows]


# ── Assignments ──────────────────────────────────────────────────────

def create_assignment(teacher: str, student: str, board: str, grade: int, subject: str, n: int, due_date: str):
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "INSERT INTO assignments (teacher_name,student_name,board,grade,subject,n_questions,due_date) VALUES (?,?,?,?,?,?,?)",
        (teacher, student, board, grade, subject, n, due_date)
    )
    conn.commit()
    conn.close()


def get_assignments_for_student(student_name: str) -> list:
    conn = get_conn()
    c = conn.cursor()
    rows = c.execute(
        "SELECT id,teacher_name,board,grade,subject,n_questions,due_date,status,created_at FROM assignments WHERE student_name=? ORDER BY created_at DESC",
        (student_name,)
    ).fetchall()
    conn.close()
    return [{"id": r[0], "teacher": r[1], "board": r[2], "grade": r[3], "subject": r[4],
             "n": r[5], "due_date": r[6], "status": r[7], "created_at": r[8]} for r in rows]


def get_all_assignments(teacher_name: str) -> list:
    conn = get_conn()
    c = conn.cursor()
    rows = c.execute(
        "SELECT id,student_name,board,grade,subject,n_questions,due_date,status FROM assignments WHERE teacher_name=? ORDER BY created_at DESC",
        (teacher_name,)
    ).fetchall()
    conn.close()
    return [{"id": r[0], "student": r[1], "board": r[2], "grade": r[3], "subject": r[4],
             "n": r[5], "due_date": r[6], "status": r[7]} for r in rows]


# ── AI Chat ──────────────────────────────────────────────────────────

def save_chat_message(student_name: str, role: str, message: str, topic: str = ""):
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "INSERT INTO ai_chat (student_name,role,message,topic,created_at) VALUES (?,?,?,?,?)",
        (student_name, role, message, topic, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()


def get_chat_history(student_name: str, topic: str = "", limit: int = 20) -> list:
    conn = get_conn()
    c = conn.cursor()
    if topic:
        rows = c.execute(
            "SELECT role,message FROM ai_chat WHERE student_name=? AND topic=? ORDER BY created_at DESC LIMIT ?",
            (student_name, topic, limit)
        ).fetchall()
    else:
        rows = c.execute(
            "SELECT role,message FROM ai_chat WHERE student_name=? ORDER BY created_at DESC LIMIT ?",
            (student_name, limit)
        ).fetchall()
    conn.close()
    return [{"role": r[0], "content": r[1]} for r in reversed(rows)]


def get_all_students_summary() -> list:
    conn = get_conn()
    c = conn.cursor()
    rows = c.execute("""
        SELECT d.student_name, d.detected_grade, d.board,
               x.total_xp, x.level, x.streak_days,
               COUNT(t.id) as test_count
        FROM diagnostic_results d
        LEFT JOIN student_xp x ON x.student_name = d.student_name
        LEFT JOIN test_results t ON t.student_name = d.student_name
        GROUP BY d.student_name
        ORDER BY d.created_at DESC
    """).fetchall()
    conn.close()
    return [{"student": r[0], "grade": r[1], "board": r[2],
             "xp": r[3] or 0, "level": r[4] or "Beginner",
             "streak": r[5] or 0, "tests": r[6]} for r in rows]
