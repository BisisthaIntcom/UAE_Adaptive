"""Idempotent demo dataset so every dashboard has something to show on first launch.

Runs once per database (guarded by the demo_meta table). Existing rows are kept; only
duplicates and obvious test rows are cleaned up, then extra students / history are added.
"""
import json
import os
import random
from datetime import datetime, timedelta

_CUR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "curriculum.json")

# name, board, grade, strength profile (0-1), streak, tests
_STUDENTS_BY_REGION = {
    "uae": [
        ("Aryan Sharma", "CBSE", 8, 0.62, 6, 14), ("Priya Mehta", "CBSE", 9, 0.82, 12, 16),
        ("Leo D'Souza", "ICSE", 9, 0.70, 4, 12), ("Sara Ali", "CBSE", 10, 0.74, 9, 12),
        ("Fatima Al Mansoori", "MOE UAE", 9, 0.88, 15, 14), ("Omar Khalid", "IB", 8, 0.55, 2, 9),
        ("Ananya Iyer", "ICSE", 9, 0.78, 7, 11), ("Rashid Al Ketbi", "MOE UAE", 7, 0.48, 1, 8),
        ("Meera Nair", "CBSE", 7, 0.66, 5, 10), ("Yusuf Hassan", "IB", 9, 0.41, 0, 7),
    ],
    "india": [
        ("Aarav Gupta", "CBSE", 8, 0.62, 6, 14), ("Diya Patel", "CBSE", 9, 0.84, 14, 16),
        ("Kabir Singh", "ICSE", 9, 0.70, 4, 12), ("Ishita Reddy", "CBSE", 10, 0.76, 9, 12),
        ("Saanvi Joshi", "ICSE", 8, 0.88, 15, 14), ("Vihaan Nair", "IB", 8, 0.55, 2, 9),
        ("Ananya Iyer", "ICSE", 9, 0.78, 7, 11), ("Rohan Mehta", "CBSE", 7, 0.46, 1, 8),
        ("Meera Krishnan", "CBSE", 7, 0.66, 5, 10), ("Arjun Verma", "IB", 9, 0.40, 0, 7),
    ],
}
_BADGES = [("First Step", "target"), ("Perfect Score", "star"), ("Scholar", "book"), ("Consistent", "flame"),
           ("Math Pro", "calc"), ("Science Ace", "flask"), ("High Scorer", "trophy")]
_LEVELS = [(1500, "Master"), (700, "Expert"), (300, "Scholar"), (100, "Learner"), (0, "Beginner")]


def _level(xp):
    return next(n for t, n in _LEVELS if xp >= t)


def ensure_demo_data(conn, region: str = "uae"):
    from utils.region import REGIONS
    cfg = REGIONS[region]
    _STUDENTS = _STUDENTS_BY_REGION[region]
    teacher, hero = cfg["teacher"], cfg["student"]
    _MARK = "demo_seed_v2" if region == "uae" else f"demo_seed_v2_{region}"
    conn.execute("CREATE TABLE IF NOT EXISTS demo_meta (k TEXT PRIMARY KEY)")
    if conn.execute("SELECT 1 FROM demo_meta WHERE k=?", (_MARK,)).fetchone():
        return
    rnd = random.Random(2026)
    cur = json.load(open(_CUR, encoding="utf-8"))
    now = datetime.now()

    # ---- cleanup of obvious test rows and duplicate diagnostics
    for t in ("diagnostic_results", "test_results", "student_xp", "student_badges", "assignments", "ai_chat"):
        col = "student_name"
        conn.execute(f"DELETE FROM {t} WHERE {col} IN ('TestStudent')")
    conn.execute("""DELETE FROM diagnostic_results WHERE id NOT IN
                    (SELECT MAX(id) FROM diagnostic_results GROUP BY student_name)""")
    conn.execute("DELETE FROM syllabus_progress WHERE teacher_name IN ('TestTeacher','Teacher1','TeacherDemo')")
    conn.execute("DELETE FROM generated_assessments WHERE teacher_name IN ('srayasi','Demo Teacher')")

    have_diag = {r[0] for r in conn.execute("SELECT student_name FROM diagnostic_results")}
    have_tests = {r[0]: r[1] for r in conn.execute("SELECT student_name, COUNT(*) FROM test_results GROUP BY 1")}

    for name, board, grade, strength, streak, n_tests in _STUDENTS:
        subjects = [s for s in cur.get(board, {}).get(str(grade), {}) if s in ("Mathematics", "Science", "English")] \
            or ["Mathematics", "Science", "English"]
        topics = {s: cur.get(board, {}).get(str(grade), {}).get(s, ["General"]) for s in subjects}
        if name not in have_diag:
            scores = {s: int(max(25, min(98, strength * 100 + rnd.randint(-18, 14)))) for s in subjects}
            weakest = sorted(scores, key=scores.get)[:2]
            gaps = [rnd.choice(topics[s]) for s in weakest for _ in range(2)]
            conn.execute("INSERT INTO diagnostic_results (student_name,detected_grade,board,subject_scores,gap_topics,created_at) VALUES (?,?,?,?,?,?)",
                         (name, max(5, grade - (1 if strength < 0.6 else 0)), board, json.dumps(scores),
                          json.dumps(list(dict.fromkeys(gaps))), (now - timedelta(days=45)).isoformat()))
        if have_tests.get(name, 0) < 6:
            for i in range(n_tests):
                sub = subjects[i % len(subjects)]
                progress = i / max(1, n_tests - 1)
                p = min(0.98, max(0.2, strength - 0.1 + 0.15 * progress + rnd.uniform(-0.1, 0.1)))
                total = rnd.choice([10, 15, 20])
                score = round(p * total)
                wrong = rnd.sample(topics[sub], k=min(len(topics[sub]), 3 if p < 0.7 else 1))
                ts = now - timedelta(days=int((1 - progress) * 55) + rnd.randint(0, 2))
                conn.execute("INSERT INTO test_results (student_name,board,grade,subject,score,total,wrong_topics,created_at) VALUES (?,?,?,?,?,?,?,?)",
                             (name, board, grade, sub, score, total, json.dumps(wrong), ts.isoformat()))
        xp = int(strength * 1300 + rnd.randint(-120, 120))
        conn.execute("INSERT OR IGNORE INTO student_xp (student_name,total_xp,streak_days,last_active,level) VALUES (?,?,?,?,?)",
                     (name, xp, streak, now.date().isoformat(), _level(xp)))
        for bname, ico in rnd.sample(_BADGES, k=2 + int(strength * 3)):
            conn.execute("INSERT OR IGNORE INTO student_badges (student_name,badge_name,badge_emoji,earned_at) VALUES (?,?,?,?)",
                         (name, bname, ico, (now - timedelta(days=rnd.randint(1, 40))).isoformat()))

    # ---- teacher workspace: syllabus coverage + generated assessments for the demo teacher
    for board, grade, subj, done, doing in [("CBSE", "8", "Mathematics", 5, 1), ("CBSE", "8", "Science", 4, 1),
                                            ("CBSE", "8", "English", 3, 1), ("CBSE", "9", "Mathematics", 2, 1)]:
        tl = cur[board][grade][subj]
        for i, tp in enumerate(tl):
            st_ = "covered" if i < done else "teaching" if i < done + doing else "pending"
            conn.execute("""INSERT OR REPLACE INTO syllabus_progress (teacher_name,board,grade,subject,topic,status,updated_at)
                            VALUES (?,?,?,?,?,?,?)""", (teacher, board, grade, subj, tp, st_, now.isoformat()))
    if conn.execute("SELECT COUNT(*) FROM generated_assessments WHERE teacher_name=?", (teacher,)).fetchone()[0] < 4:
        qs = json.load(open(os.path.join(os.path.dirname(_CUR), "questions.json"), encoding="utf-8"))
        for board, grade, subj in [("CBSE", 8, "Mathematics"), ("CBSE", 8, "Science"), ("CBSE", 9, "Mathematics"), ("ICSE", 9, "English")]:
            ids = [q["id"] for q in qs if q["board"] == board and q["grade"] == grade and q["subject"] == subj][:10]
            conn.execute("INSERT INTO generated_assessments (teacher_name,board,grade,subject,question_ids,created_at) VALUES (?,?,?,?,?,?)",
                         (teacher, board, grade, subj, json.dumps(ids), (now - timedelta(days=rnd.randint(1, 20))).isoformat()))

    # ---- assignments
    conn.execute("DELETE FROM assignments")
    S = {i: _STUDENTS[i] for i in range(len(_STUDENTS))}
    for si, subj, n, due, status in [(0, "Mathematics", 10, 3, "pending"), (0, "Science", 8, 7, "pending"),
                                     (5, "Mathematics", 10, 4, "pending"), (7, "English", 8, 5, "pending"),
                                     (1, "Mathematics", 12, -2, "completed")]:
        stu, board, grade = S[si][0], S[si][1], S[si][2]
        conn.execute("INSERT INTO assignments (teacher_name,student_name,board,grade,subject,n_questions,due_date,status) VALUES (?,?,?,?,?,?,?,?)",
                     (teacher, stu, board, grade, subj, n, (now + timedelta(days=due)).date().isoformat(), status))

    # ---- sample tutor conversation
    if not conn.execute("SELECT 1 FROM ai_chat WHERE student_name=? AND topic='Algebra' LIMIT 1", (hero,)).fetchone():
        for role, msg in [("user", "How do I solve 2x + 3 = 11?"),
                          ("assistant", "Good question. What do you think we should do first to get the term with x on its own?"),
                          ("user", "Subtract 3 from both sides?"),
                          ("assistant", "Exactly. What does the equation look like after you subtract 3, and what is the next step?")]:
            conn.execute("INSERT INTO ai_chat (student_name,role,message,topic) VALUES (?,?,?,'Algebra')", (hero, role, msg))

    conn.execute("INSERT INTO demo_meta (k) VALUES (?)", (_MARK,))
    conn.commit()
