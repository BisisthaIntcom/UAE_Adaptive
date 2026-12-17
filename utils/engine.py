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


def _qs():
    """Question bank restricted to the active edition's boards."""
    _load()
    from utils.region import get_region
    boards = get_region()["boards"]
    return [q for q in _questions if q["board"] in boards or q["board"] == "ALL"]


def get_curriculum():
    """Curriculum for the active edition only (UAE: incl. MOE UAE; India: CBSE/ICSE/IB)."""
    _load()
    from utils.region import get_region
    boards = get_region()["boards"]
    return {b: v for b, v in _curriculum.items() if b in boards}


def get_all_questions():
    _load()
    return _qs()


def get_questions(board=None, grade=None, subject=None, topic=None, difficulty=None, exclude_ids=None, n=None):
    _load()
    pool = _qs()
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
    diag = [q for q in _qs() if q.get("topic") == "Diagnostic"]
    by_grade = defaultdict(list)
    for q in diag:
        by_grade[q["grade"]].append(q)

    selected = []
    for grade in range(5, 11):
        pool = by_grade.get(grade, [])
        selected.extend(random.sample(pool, min(n_per_grade, len(pool))))

    # Fill remaining with non-diagnostic questions from grade span if needed
    if len(selected) < 8:
        extras = [q for q in _qs() if q.get("topic") != "Diagnostic" and 6 <= q["grade"] <= 10]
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
    """Generate a structured lesson plan. Uses Gemini if key is set, else rule-based."""
    result = _ai_lesson_plan(board, grade, subject, topic)
    if result:
        return result
    return _rule_based_lesson_plan(board, grade, subject, topic)


def _ai_lesson_plan(board: str, grade: str, subject: str, topic: str) -> dict | None:
    """Call Gemini to generate a topic-specific lesson plan, returned as the standard dict."""
    try:
        from utils.llm import generate_json
        prompt = f"""You are an expert curriculum designer for {board} Grade {grade} {subject}.
Create a detailed, specific 45-minute lesson plan for the topic: "{topic}". The classroom is in {__import__("utils.region", fromlist=["x"]).get_region()["country_ctx"]}; use locally familiar examples and contexts.

Return ONLY valid JSON (no markdown, no explanation) in exactly this structure:
{{
  "objectives": ["<specific measurable objective 1>", "<specific measurable objective 2>", "<specific measurable objective 3>"],
  "activities": [
    {{"phase": "Hook / Warm-Up (5 min)", "description": "<specific engaging activity>"}},
    {{"phase": "Direct Instruction (15 min)", "description": "<specific teaching approach with named techniques/examples>"}},
    {{"phase": "Guided Practice (10 min)", "description": "<specific practice activity with named tasks>"}},
    {{"phase": "Independent Practice (10 min)", "description": "<specific individual task>"}},
    {{"phase": "Closure (5 min)", "description": "<specific exit activity>"}}
  ],
  "resources": ["<item 1>", "<item 2>", "<item 3>", "<item 4>", "<item 5>"],
  "homework": "<specific homework task appropriate to this topic>",
  "assessment": "<specific formative assessment approach for this topic>"
}}

Rules:
- Objectives must name concrete skills for THIS topic (not generic phrases like "understand key principles").
- Activities must name real tasks, examples, or experiments relevant to {topic} — not generic sentences.
- Resources must list real materials needed (e.g., lab equipment for Science, graph paper for Maths, texts for English).
- Homework must be appropriate to the subject — do NOT say "complete 10 problems" for a Science or English topic.
- For Science: include investigation/experiment steps where relevant.
- For English: include reading/writing tasks.
- For Maths: include specific problem types with worked examples."""

        data = generate_json(prompt, max_tokens=2500, temperature=0.5)
        if not isinstance(data, dict):
            return None
        for k in ("objectives", "activities", "resources", "homework", "assessment"):
            if k not in data:
                return None
        return {
            "topic": topic, "board": board, "grade": grade, "subject": subject,
            "duration": "45 minutes",
            "objectives": data["objectives"],
            "activities": data["activities"],
            "resources": data["resources"],
            "homework": data["homework"],
            "assessment": data["assessment"],
        }
    except Exception:
        return None


def _rule_based_lesson_plan(board: str, grade: str, subject: str, topic: str) -> dict:
    """Rule-based lesson plan — subject-aware, avoids cross-subject nonsense."""
    t = topic

    if subject == "Mathematics":
        objectives = [
            f"Students will identify and state the definition and properties of {t}.",
            f"Students will solve structured problems involving {t}, showing each step.",
            f"Students will apply {t} to solve a real-world word problem.",
        ]
        activities = [
            {"phase": "Hook / Warm-Up (5 min)", "description": f"Show a real-world scenario that requires {t} (e.g., a shopping bill, a building plan). Ask students where they see this in daily life."},
            {"phase": "Direct Instruction (15 min)", "description": f"Introduce {t} with a worked example on the board. Break the method into numbered steps. Annotate each step — no skipping algebra."},
            {"phase": "Guided Practice (10 min)", "description": f"Give students 3 graded problems on {t} (easy → medium → hard). Solve together: teacher writes, students direct."},
            {"phase": "Independent Practice (10 min)", "description": f"Students independently attempt 4 problems on {t}. Teacher circulates, marks common errors on board without naming students."},
            {"phase": "Closure (5 min)", "description": f"Exit ticket: one unseen {t} problem. Students submit before leaving. Teacher scans to identify who needs follow-up."},
        ]
        resources = [
            f"{board} Grade {grade} Mathematics textbook — chapter on {t}",
            "Whiteboard and coloured markers",
            f"Printed worksheet: {t} — graded practice (easy / medium / hard)",
            "Graph paper or squared paper (if applicable)",
            "Student notebooks",
        ]
        homework = f"Complete the {t} worksheet: 5 structured problems with working shown. Mark your own answers using the answer key provided. Write down any step you found confusing."
        assessment = "Exit ticket (formative — collected). Observation during guided practice. Homework marked and returned with written feedback."

    elif subject == "Science":
        objectives = [
            f"Students will describe the key concepts and terminology of {t} in their own words.",
            f"Students will explain a real-world phenomenon using principles of {t}.",
            f"Students will design or evaluate a simple investigation related to {t}.",
        ]
        activities = [
            {"phase": "Hook / Warm-Up (5 min)", "description": f"Display a photograph or short video clip showing {t} in nature or everyday life. Ask: 'What do you notice? What questions does this raise?'"},
            {"phase": "Direct Instruction (15 min)", "description": f"Teach the core principles of {t} using labelled diagrams on the board. Introduce key vocabulary with definitions. Link to prior knowledge."},
            {"phase": "Guided Practice (10 min)", "description": f"Students complete a partially-filled diagram or annotated diagram of {t} together with the teacher. Discuss as a class."},
            {"phase": "Independent Practice (10 min)", "description": f"Students answer 4–5 short-answer questions about {t}: one recall, one explain, one apply, one evaluate. Teacher circulates and probes understanding."},
            {"phase": "Closure (5 min)", "description": f"Exit ticket: 'Write one thing you learned about {t} and one question you still have.' Collect slips."},
        ]
        resources = [
            f"{board} Grade {grade} Science textbook — chapter on {t}",
            "Whiteboard / Smart board with diagrams",
            f"Printed worksheet: {t} — labelled diagrams + short-answer questions",
            "Lab equipment if applicable (specify per topic)",
            "Student science notebooks",
        ]
        homework = f"Read the textbook section on {t}. Write a 5-sentence summary in your own words. Sketch and label one diagram from the chapter. Bring one real-life example of {t} to discuss next lesson."
        assessment = "Exit ticket (collected). Diagram annotation checked during guided practice. Homework review and class discussion next session."

    elif subject == "English":
        objectives = [
            f"Students will identify and explain the key features of {t} with examples from a text.",
            f"Students will analyse how {t} is used by an author to create meaning or effect.",
            f"Students will produce a short piece of writing that demonstrates {t}.",
        ]
        activities = [
            {"phase": "Hook / Warm-Up (5 min)", "description": f"Display a short extract containing a clear example of {t}. Ask students to highlight what they notice — no explanation yet."},
            {"phase": "Direct Instruction (15 min)", "description": f"Define and explain {t} with two or three annotated examples from published texts. Model how to identify and analyse it using sentence starters."},
            {"phase": "Guided Practice (10 min)", "description": f"Give students a new short extract. Together, identify examples of {t}, discuss their effect, and write one analytical sentence about it as a class."},
            {"phase": "Independent Practice (10 min)", "description": f"Students write a short paragraph (5–7 sentences) using or analysing {t}. Peer-mark using a simple checklist."},
            {"phase": "Closure (5 min)", "description": f"Exit ticket: students write one sentence explaining the effect of {t} in their own words. Collect."},
        ]
        resources = [
            f"{board} Grade {grade} English textbook — section on {t}",
            "Printed extract for annotation",
            f"Model answer exemplar showing {t} in use",
            "Whiteboard for shared annotation",
            "Student writing books",
        ]
        homework = f"Find one example of {t} in a book, article, or any text you read at home. Write 3–5 sentences: what is the example, what does it mean, and what effect does it create?"
        assessment = "Exit ticket (collected). Peer-marked writing paragraph. Homework example reviewed next session."

    else:
        objectives = [
            f"Students will explain the key ideas of {t} using subject-specific vocabulary.",
            f"Students will analyse an example or case study related to {t}.",
            f"Students will evaluate the significance or application of {t}.",
        ]
        activities = [
            {"phase": "Hook / Warm-Up (5 min)", "description": f"Present a stimulus (image, quote, or question) connected to {t}. Students discuss in pairs what they already know."},
            {"phase": "Direct Instruction (15 min)", "description": f"Teach the core content of {t} with structured notes on the board. Use examples and visual aids."},
            {"phase": "Guided Practice (10 min)", "description": f"Students work through an analysis task on {t} with teacher guidance. Share responses with the class."},
            {"phase": "Independent Practice (10 min)", "description": f"Students complete a short written response on {t} independently. Teacher circulates and gives targeted feedback."},
            {"phase": "Closure (5 min)", "description": f"Exit ticket: one focused question on {t} written on a slip of paper. Collected before students leave."},
        ]
        resources = [
            f"{board} Grade {grade} textbook — chapter on {t}",
            "Whiteboard / Smart board",
            f"Printed worksheet or case study on {t}",
            "Student notebooks",
            "Visual aids / diagrams if applicable",
        ]
        homework = f"Review your notes on {t}. Write a 5-sentence summary of the main ideas. Bring one question about {t} to the next lesson."
        assessment = "Exit ticket (collected). Observation during guided practice. Homework reviewed and discussed next session."

    return {
        "topic": topic, "board": board, "grade": grade, "subject": subject,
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
            relevant_qs = [q for q in _qs()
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


def generate_exam_paper(board: str, grade: int, subject: str, topics: list, n_easy: int, n_medium: int, n_hard: int) -> tuple:
    """
    Generate a mock exam paper from the question bank.
    Returns (paper: list, warnings: list[str]) so the caller can surface shortfalls.
    """
    _load()
    result = []
    used_ids = set()
    warnings = []

    def pick(diff, n):
        pool = [q for q in _qs()
                if q.get("board") in (board, "ALL")
                and q["grade"] == grade
                and q["subject"] == subject
                and (not topics or q["topic"] in topics)
                and q["difficulty"] == diff
                and q["id"] not in used_ids]
        chosen = random.sample(pool, min(n, len(pool)))
        for q in chosen:
            used_ids.add(q["id"])
        return chosen, len(pool)

    for diff, requested in [("easy", n_easy), ("medium", n_medium), ("hard", n_hard)]:
        got, available = pick(diff, requested)
        result.extend(got)
        if len(got) < requested:
            warnings.append(
                f"Only {available} {diff} question{'s' if available != 1 else ''} available "
                f"(requested {requested}) — {requested - len(got)} backfilled from other difficulties."
            )

    # Backfill shortfall with any difficulty
    shortfall = (n_easy + n_medium + n_hard) - len(result)
    if shortfall > 0:
        fallback = [q for q in _qs()
                    if q.get("board") in (board, "ALL")
                    and q["grade"] == grade
                    and q["subject"] == subject
                    and q["id"] not in used_ids]
        extras = random.sample(fallback, min(shortfall, len(fallback)))
        result.extend(extras)

    random.shuffle(result)
    return result, warnings
