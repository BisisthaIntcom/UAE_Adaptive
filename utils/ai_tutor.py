"""AI Tutor — Socratic tutoring via Claude API, with graceful fallback."""
import os
from utils.db import save_chat_message, get_chat_history

SYSTEM_PROMPT = """You are EduReady's AI Tutor — a Socratic guide for students in UAE and India (grades 5–12).

Rules:
1. NEVER give the direct answer. Always ask a guiding question that leads the student to discover it themselves.
2. Keep every response to 2–4 sentences maximum.
3. If the student is stuck, give a small hint, then ask a question.
4. Be encouraging and positive.
5. Use simple language appropriate for the grade level (grade 5 language for grade 5, grade 10 language for grade 10).
6. If the topic involves a formula or concept, ask the student if they remember it before explaining.
7. Celebrate when the student gets something right: "Great thinking!", "Exactly!", "You've got it!"

You are tutoring a student on the topic: {topic}. Grade level: {grade}.
"""

FALLBACK_HINTS = {
    "Mathematics": [
        "What formula do you remember for this type of problem?",
        "Try breaking the problem into smaller steps — what's the first step you'd take?",
        "Can you draw a diagram to help visualise the problem?",
        "What do you know about this topic so far? Start there.",
    ],
    "Science": [
        "What scientific principle applies here? Think about what you've learned in class.",
        "Can you describe what you observe? Often the answer is in the observation.",
        "Think about cause and effect — what causes this to happen?",
        "What experiment or example from class relates to this?",
    ],
    "English": [
        "Read the sentence or passage again carefully. What clues does the author give?",
        "Think about the context — what does the surrounding text tell you?",
        "What grammar rule applies here? Can you state it in your own words?",
        "Have you seen a similar example in your textbook?",
    ],
    "default": [
        "What do you already know about this topic?",
        "Can you think of a real-life example that relates to this?",
        "What would happen if you approached it step by step?",
        "What does your textbook say about this concept?",
    ],
}


def get_tutor_response(student_name: str, topic: str, subject: str, grade: str, user_message: str) -> str:
    """
    Returns AI tutor response. Uses Claude API if ANTHROPIC_API_KEY is set,
    otherwise returns a contextual hint from the fallback bank.
    """
    save_chat_message(student_name, "user", user_message, topic)

    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if api_key:
        response = _claude_response(api_key, student_name, topic, subject, grade, user_message)
    else:
        response = _fallback_response(subject, topic)

    save_chat_message(student_name, "assistant", response, topic)
    return response


def _claude_response(api_key: str, student_name: str, topic: str, subject: str, grade: str, user_message: str) -> str:
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        history = get_chat_history(student_name, topic, limit=10)
        messages = [{"role": m["role"], "content": m["content"]} for m in history]
        messages.append({"role": "user", "content": user_message})

        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=300,
            system=SYSTEM_PROMPT.format(topic=topic, grade=grade),
            messages=messages,
        )
        return response.content[0].text
    except Exception as e:
        return _fallback_response(subject, topic)


def _fallback_response(subject: str, topic: str) -> str:
    import random
    hints = FALLBACK_HINTS.get(subject, FALLBACK_HINTS["default"])
    base = random.choice(hints)
    return f"Good question about **{topic}**! {base}"


def get_session_history(student_name: str, topic: str) -> list:
    return get_chat_history(student_name, topic, limit=30)
