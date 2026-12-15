"""Gamification: XP awarding, badge checking, level display."""
from utils.db import add_xp, award_badge, get_xp, get_badges, get_student_test_history

XP_PER_CORRECT = {"easy": 5, "medium": 10, "hard": 20}

BADGES = [
    ("First Step",    "🎯", lambda stats: stats["total_tests"] >= 1),
    ("Perfect Score", "🌟", lambda stats: stats["perfect_tests"] >= 1),
    ("Scholar",       "📚", lambda stats: stats["total_xp"] >= 500),
    ("Consistent",    "🔥", lambda stats: stats["streak_days"] >= 3),
    ("Math Pro",      "🧮", lambda stats: stats["math_90plus"] >= 3),
    ("Science Ace",   "🔬", lambda stats: stats["sci_90plus"] >= 3),
    ("High Scorer",   "🏆", lambda stats: stats["total_xp"] >= 1000),
]


def award_test_xp(student_name: str, questions: list, answers: dict) -> int:
    """Award XP for each correct answer. Returns total XP earned this test."""
    earned = 0
    for q in questions:
        if answers.get(q["id"]) == q["correct"]:
            earned += XP_PER_CORRECT.get(q.get("difficulty", "medium"), 10)
    if earned > 0:
        add_xp(student_name, earned)
    return earned


def check_and_award_badges(student_name: str) -> list:
    """Check all badge conditions and award any new ones. Returns list of newly earned badges."""
    history = get_student_test_history(student_name)
    xp_data = get_xp(student_name)
    existing = {b["name"] for b in get_badges(student_name)}

    stats = {
        "total_tests":   len(history),
        "perfect_tests": sum(1 for t in history if t["score"] == t["total"] and t["total"] > 0),
        "total_xp":      xp_data["total_xp"],
        "streak_days":   xp_data["streak_days"],
        "math_90plus":   sum(1 for t in history if t["subject"] == "Mathematics"
                             and t["total"] > 0 and t["score"] / t["total"] >= 0.9),
        "sci_90plus":    sum(1 for t in history if t["subject"] == "Science"
                             and t["total"] > 0 and t["score"] / t["total"] >= 0.9),
    }

    newly_earned = []
    for name, emoji, condition in BADGES:
        if name not in existing and condition(stats):
            awarded = award_badge(student_name, name, emoji)
            if awarded:
                newly_earned.append({"name": name, "emoji": emoji})
    return newly_earned


def level_display(level: str) -> str:
    icons = {"Beginner": "🌱", "Learner": "📖", "Scholar": "🎓", "Expert": "⚡", "Master": "👑"}
    return f"{icons.get(level, '🌱')} {level}"


def xp_to_next_level(total_xp: int) -> tuple:
    """Returns (current_level, next_level, xp_needed, pct_progress)."""
    thresholds = [("Beginner", 0), ("Learner", 100), ("Scholar", 300), ("Expert", 700), ("Master", 1500)]
    for i, (level, low) in enumerate(thresholds):
        if i + 1 < len(thresholds):
            _, high = thresholds[i + 1]
            if total_xp < high:
                pct = int((total_xp - low) / (high - low) * 100)
                return level, thresholds[i + 1][0], high - total_xp, pct
    return "Master", "Master", 0, 100
