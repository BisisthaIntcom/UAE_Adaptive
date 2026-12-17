"""Seed script: populates EduReady DB with demo student data."""
import sys, os, json, sqlite3
sys.path.insert(0, os.path.dirname(__file__))

from utils.db import init_db, DB_PATH
from datetime import datetime, timedelta
import random

random.seed(42)
init_db()

STUDENTS = [
    {"name": "Aryan Sharma",   "grade": 8,  "board": "CBSE"},
    {"name": "Priya Mehta",    "grade": 9,  "board": "CBSE"},
    {"name": "Leo D'Souza",    "grade": 7,  "board": "ICSE"},
    {"name": "Sara Ali",       "grade": 10, "board": "CBSE"},
]

SUBJECTS = {
    "CBSE": ["Mathematics", "Science", "English"],
    "ICSE": ["Mathematics", "Physics",  "English"],
}

WEAK_TOPICS = {
    "Mathematics": ["Fractions", "Algebra", "Geometry", "Trigonometry", "Statistics"],
    "Science":     ["Photosynthesis", "Chemical Reactions", "Force & Motion", "Light"],
    "Physics":     ["Optics", "Electrostatics", "Momentum", "Waves"],
    "English":     ["Grammar – Tenses", "Comprehension", "Essay Writing", "Vocabulary"],
}

BADGES_POOL = [
    ("First Test", "🎯"), ("7-Day Streak", "🔥"), ("Math Whiz", "🧮"),
    ("Science Star", "⭐"), ("Perfect Score", "💯"), ("Consistent", "📅"),
]

def xp_level(xp):
    if xp >= 1500: return "Master"
    if xp >= 700:  return "Expert"
    if xp >= 300:  return "Scholar"
    if xp >= 100:  return "Learner"
    return "Beginner"

conn = sqlite3.connect(DB_PATH, timeout=10)
c = conn.cursor()

for s in STUDENTS:
    name  = s["name"]
    grade = s["grade"]
    board = s["board"]
    subs  = SUBJECTS[board]

    # diagnostic
    scores = {sub: random.randint(45, 90) for sub in subs}
    gaps   = random.sample(WEAK_TOPICS[subs[0]], k=2) + random.sample(WEAK_TOPICS[subs[1]], k=2)
    c.execute(
        "INSERT INTO diagnostic_results (student_name,detected_grade,board,subject_scores,gap_topics,created_at) VALUES (?,?,?,?,?,?)",
        (name, grade, board, json.dumps(scores), json.dumps(gaps), datetime.now().isoformat())
    )

    # test history
    for _ in range(random.randint(8, 12)):
        sub   = random.choice(subs)
        total = 20
        score = random.randint(8, 19)
        wrong = random.sample(WEAK_TOPICS.get(sub, ["Topic A"]), k=min(3, len(WEAK_TOPICS.get(sub, []))))
        ts    = (datetime.now() - timedelta(days=random.randint(1, 60))).isoformat()
        c.execute(
            "INSERT INTO test_results (student_name,board,grade,subject,score,total,wrong_topics,created_at) VALUES (?,?,?,?,?,?,?,?)",
            (name, board, grade, sub, score, total, json.dumps(wrong), ts)
        )

    # XP
    xp     = random.randint(150, 1400)
    streak = random.randint(1, 21)
    today  = datetime.now().date().isoformat()
    level  = xp_level(xp)
    c.execute(
        "INSERT OR REPLACE INTO student_xp (student_name,total_xp,streak_days,last_active,level) VALUES (?,?,?,?,?)",
        (name, xp, streak, today, level)
    )

    # badges
    for badge, emoji in random.sample(BADGES_POOL, k=random.randint(2, 4)):
        try:
            c.execute(
                "INSERT OR IGNORE INTO student_badges (student_name,badge_name,badge_emoji,earned_at) VALUES (?,?,?,?)",
                (name, badge, emoji, datetime.now().isoformat())
            )
        except Exception:
            pass

conn.commit()
conn.close()

print("Seeded", len(STUDENTS), "students:")
for s in STUDENTS:
    print(f"  {s['name']}  (Grade {s['grade']}, {s['board']})")
print("\nOpen Parent Hub at http://localhost:8503")
print("Log in with any name, then enter a student name below.")
