import json
import os
import random
from collections import defaultdict

_Q_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "questions.json")
_C_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "curriculum.json")

_questions: list = []
_curriculum: dict = {}


def _load():
    global _questions, _curriculum
    if not _questions:
        with open(_Q_PATH, encoding="utf-8") as f:
            _questions = json.load(f)
    if not _curriculum:
        with open(_C_PATH, encoding="utf-8") as f:
            _curriculum = json.load(f)


def get_curriculum():
    _load()
    return _curriculum


def get_all_questions():
    _load()
    return _questions


def get_questions(board=None, grade=None, subject=None, topic=None, difficulty=None, exclude_ids=None, n=None):
    _load()
    pool = _questions
    if board and board != "ALL":
        pool = [q for q in pool if q["board"] in (board, "ALL")]
    if grade is not None:
        pool = [q for q in pool if q["grade"] == int(grade)]
    if subject:
        pool = [q for q in pool if q["subject"] == subject]
    if topic:
        pool = [q for q in pool if q["topic"] == topic]
    if difficulty:
        pool = [q for q in pool if q["difficulty"] == difficulty]
    if exclude_ids:
        pool = [q for q in pool if q["id"] not in exclude_ids]
    if n:
        pool = random.sample(pool, min(n, len(pool)))
    return pool


def get_diagnostic_questions(n_per_grade: int = 2):
    """Return diagnostic questions, 2 per grade level 5-10, shuffled."""
    _load()
    diag = [q for q in _questions if q.get("topic") == "Diagnostic"]
    by_grade = defaultdict(list)
    for q in diag:
        by_grade[q["grade"]].append(q)

    selected = []
    for grade in range(5, 11):
        pool = by_grade.get(grade, [])
        selected.extend(random.sample(pool, min(n_per_grade, len(pool))))

    # Fill remaining with non-diagnostic questions from grade span if needed
    if len(selected) < 8:
        extras = [q for q in _questions if q.get("topic") != "Diagnostic" and 6 <= q["grade"] <= 10]
        random.shuffle(extras)
        seen_ids = {q["id"] for q in selected}
        for q in extras:
            if q["id"] not in seen_ids and len(selected) < 12:
                selected.append(q)
                seen_ids.add(q["id"])

    random.shuffle(selected)
    return selected


def score_diagnostic(answers: dict, questions: list) -> dict:
    """
    answers: {question_id: chosen_option}
    returns: {detected_grade, subject_scores, gap_topics, grade_scores}
    """
    grade_correct = defaultdict(int)
    grade_total = defaultdict(int)
    subject_correct = defaultdict(int)
    subject_total = defaultdict(int)
    gap_topics = []

    for q in questions:
        qid = q["id"]
        grade = q["grade"]
        subject = q["subject"]
        grade_total[grade] += 1
        subject_total[subject] += 1
        if answers.get(qid) == q["correct"]:
            grade_correct[grade] += 1
            subject_correct[subject] += 1
        else:
            gap_topics.append(q["topic"])

    grade_scores = {}
    for g in sorted(grade_total.keys()):
        pct = (grade_correct[g] / grade_total[g] * 100) if grade_total[g] > 0 else 0
        grade_scores[g] = round(pct, 1)

    # Detected grade: highest grade where ≥ 50% correct
    detected = 5
    for g in sorted(grade_scores.keys()):
        if grade_scores[g] >= 50:
            detected = g

    subject_scores = {}
    for s in subject_total:
        pct = (subject_correct[s] / subject_total[s] * 100) if subject_total[s] > 0 else 0
        subject_scores[s] = round(pct, 1)

    return {
        "detected_grade": detected,
        "subject_scores": subject_scores,
        "gap_topics": list(set(gap_topics)),
        "grade_scores": grade_scores,
    }


def score_test(answers: dict, questions: list) -> dict:
    """Score a targeted test. Returns score, total, wrong_topics."""
    score = 0
    wrong_topics = []
    for q in questions:
        if answers.get(q["id"]) == q["correct"]:
            score += 1
        else:
            wrong_topics.append(q["topic"])
    return {"score": score, "total": len(questions), "wrong_topics": wrong_topics, "pct": round(score / len(questions) * 100, 1) if questions else 0}


def get_lesson_plan(board: str, grade: str, subject: str, topic: str) -> dict:
    """Generate a structured lesson plan for a given topic."""
    objectives_map = {
        "Mathematics": [
            f"Students will understand the core concepts of {topic}.",
            f"Students will be able to solve problems involving {topic}.",
            f"Students will apply {topic} to real-world scenarios."
        ],
        "Science": [
            f"Students will explain the key principles of {topic}.",
            f"Students will conduct or describe an experiment related to {topic}.",
            f"Students will connect {topic} to everyday phenomena."
        ],
        "English": [
            f"Students will identify and use {topic} correctly in context.",
            f"Students will analyse examples of {topic} from texts.",
            f"Students will produce written or oral work applying {topic}."
        ],
    }
    subject_key = subject if subject in objectives_map else "Mathematics"
    objectives = objectives_map[subject_key]

    activities = [
        {"phase": "Hook / Warm-Up (5 min)", "description": f"Present a real-world question or puzzle connected to {topic}. Ask students what they know."},
        {"phase": "Direct Instruction (15 min)", "description": f"Explain {topic} with clear worked examples on the board. Use visual aids and step-by-step breakdown."},
        {"phase": "Guided Practice (10 min)", "description": f"Students attempt 3–4 practice problems on {topic} together with the teacher. Circulate to check understanding."},
        {"phase": "Independent Practice (10 min)", "description": f"Students work individually on 5–6 problems. Teacher identifies and supports struggling students."},
        {"phase": "Closure (5 min)", "description": f"Exit ticket: one question on {topic} that every student answers on a slip of paper before leaving."},
    ]

    resources = [
        f"Textbook Chapter: {topic}",
        "Whiteboard / Smart board",
        "Practice worksheet (printable)",
        "Ruler, geometry tools (if applicable)",
        "Student notebooks"
    ]

    homework = f"Complete 10 problems on {topic} from the textbook. Revise class notes and prepare one question you still have."

    assessment = f"Exit ticket (formative). Class observation during guided practice. Homework review next session."

    return {
        "topic": topic,
        "board": board,
        "grade": grade,
        "subject": subject,
        "duration": "45 minutes",
        "objectives": objectives,
        "activities": activities,
        "resources": resources,
        "homework": homework,
        "assessment": assessment,
    }


def validate_answers(answer_key: dict, student_answers: dict) -> dict:
    """
    answer_key: {q_num: correct_answer (str)}
    student_answers: {q_num: student_answer (str)}
    Returns: score, total, details per question
    """
    details = []
    score = 0
    for q_num, correct in answer_key.items():
        student = student_answers.get(q_num, "").strip().upper()
        correct_clean = correct.strip().upper()
        is_correct = student == correct_clean
        if is_correct:
            score += 1
        details.append({
            "question": q_num,
            "student_answer": student,
            "correct_answer": correct_clean,
            "result": "Correct" if is_correct else "Wrong"
        })
    return {"score": score, "total": len(answer_key), "details": details, "pct": round(score / len(answer_key) * 100, 1) if answer_key else 0}


def get_skill_mastery(student_name: str, board: str, grade: str, subject: str) -> dict:
    """
    Returns {topic: mastery_pct} for a student, computed from test_results.
    Mastery: fraction of correct answers on questions tagged with that topic.
    """
    from utils.db import get_student_test_history, get_conn
    import sqlite3
    _load()

    # Get all test questions for this board/grade/subject from DB
    conn = get_conn()
    rows = conn.execute(
        "SELECT wrong_topics FROM test_results WHERE student_name=? AND board=? AND grade=? AND subject=?",
        (student_name, board, int(grade), subject)
    ).fetchall()
    conn.close()

    topics = get_curriculum().get(board, {}).get(grade, {}).get(subject, [])
    if not topics:
        return {}

    # Count wrong appearances per topic
    wrong_count = {t: 0 for t in topics}
    attempt_count = {t: 0 for t in topics}

    for row in rows:
        wrongs = json.loads(row[0]) if row[0] else []
        for t in topics:
            relevant_qs = [q for q in _questions
                           if q.get("board") in (board, "ALL")
                           and q["grade"] == int(grade)
                           and q["subject"] == subject
                           and q["topic"] == t]
            if relevant_qs:
                attempt_count[t] += 1
                if t in wrongs:
                    wrong_count[t] += 1

    mastery = {}
    for t in topics:
        if attempt_count[t] == 0:
            mastery[t] = -1  # Not attempted
        else:
            mastery[t] = round((1 - wrong_count[t] / attempt_count[t]) * 100)
    return mastery


def generate_exam_paper(board: str, grade: int, subject: str, topics: list, n_easy: int, n_medium: int, n_hard: int) -> list:
    """Generate a mock exam paper from the question bank."""
    _load()
    result = []
    used_ids = set()

    def pick(diff, n):
        pool = [q for q in _questions
                if q.get("board") in (board, "ALL")
                and q["grade"] == grade
                and q["subject"] == subject
                and (not topics or q["topic"] in topics)
                and q["difficulty"] == diff
                and q["id"] not in used_ids]
        chosen = random.sample(pool, min(n, len(pool)))
        for q in chosen:
            used_ids.add(q["id"])
        return chosen

    result.extend(pick("easy", n_easy))
    result.extend(pick("medium", n_medium))
    result.extend(pick("hard", n_hard))

    # Backfill with any difficulty if not enough
    if len(result) < (n_easy + n_medium + n_hard):
        fallback = [q for q in _questions
                    if q.get("board") in (board, "ALL")
                    and q["grade"] == grade
                    and q["subject"] == subject
                    and q["id"] not in used_ids]
        need = (n_easy + n_medium + n_hard) - len(result)
        extras = random.sample(fallback, min(need, len(fallback)))
        result.extend(extras)

    random.shuffle(result)
    return result
