import streamlit as st
import sys
import os
import json

sys.path.insert(0, os.path.dirname(__file__))
from utils.db import init_db

_I18N_PATH = os.path.join(os.path.dirname(__file__), "data", "i18n.json")
with open(_I18N_PATH, encoding="utf-8") as _f:
    _I18N = json.load(_f)

def t(key: str) -> str:
    lang = st.session_state.get("lang", "en")
    return _I18N.get(lang, _I18N["en"]).get(key, key)

st.set_page_config(
    page_title="EduReady — Adaptive Assessment Platform",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()

st.markdown("""
<style>
    /* Global */
    [data-testid="stAppViewContainer"] { background: #F8FAFC; }
    [data-testid="stSidebar"] { background: #1E293B; }
    [data-testid="stSidebar"] * { color: #E2E8F0 !important; }
    [data-testid="stSidebar"] .stSelectbox label { color: #94A3B8 !important; }

    /* Role cards */
    .role-card {
        border-radius: 16px;
        padding: 36px 28px;
        text-align: center;
        cursor: pointer;
        transition: transform 0.2s, box-shadow 0.2s;
        height: 280px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
    }
    .teacher-card {
        background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%);
        color: white;
        box-shadow: 0 8px 32px rgba(79,70,229,0.3);
    }
    .student-card {
        background: linear-gradient(135deg, #059669 0%, #0D9488 100%);
        color: white;
        box-shadow: 0 8px 32px rgba(5,150,105,0.3);
    }
    .role-card:hover { transform: translateY(-4px); box-shadow: 0 16px 40px rgba(0,0,0,0.2); }
    .role-icon { font-size: 64px; margin-bottom: 16px; }
    .role-title { font-size: 28px; font-weight: 700; margin-bottom: 8px; }
    .role-desc { font-size: 14px; opacity: 0.85; line-height: 1.5; }

    /* Feature row — horizontal layout */
    .feat-row {
        display: flex;
        align-items: flex-start;
        gap: 16px;
        background: white;
        border-radius: 12px;
        padding: 16px 20px;
        margin-bottom: 10px;
        box-shadow: 0 1px 6px rgba(0,0,0,0.06);
        border-left: 4px solid;
    }
    .feat-row.purple { border-color: #7C3AED; }
    .feat-row.green  { border-color: #059669; }
    .feat-row.blue   { border-color: #2563EB; }
    .feat-row.amber  { border-color: #D97706; }
    .feat-row.red    { border-color: #DC2626; }
    .feat-row.teal   { border-color: #0D9488; }
    .feat-row.slate  { border-color: #475569; }
    .feat-icon-box {
        font-size: 32px;
        min-width: 48px;
        text-align: center;
        line-height: 1;
        padding-top: 2px;
    }
    .feat-body { flex: 1; }
    .feat-name {
        font-size: 15px;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 3px;
    }
    .feat-explain {
        font-size: 13px;
        color: #475569;
        line-height: 1.55;
    }
    .feat-where {
        font-size: 11px;
        color: #94A3B8;
        margin-top: 4px;
        font-weight: 500;
    }
    .section-label {
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 1.5px;
        text-transform: uppercase;
        color: #94A3B8;
        margin: 24px 0 10px;
    }

    /* Buttons */
    .stButton > button {
        border-radius: 8px;
        font-weight: 600;
        height: 44px;
    }

    /* Hide default page nav label */
    section[data-testid="stSidebarNav"] { padding-top: 0; }
</style>
""", unsafe_allow_html=True)


def main():
    if "role" not in st.session_state:
        st.session_state.role = None
    if "user_name" not in st.session_state:
        st.session_state.user_name = ""
    if "lang" not in st.session_state:
        st.session_state.lang = "en"

    # Language toggle always visible in sidebar
    with st.sidebar:
        lang_choice = st.radio("Language / भाषा / اللغة", ["English", "Hindi", "Arabic"],
                               index=["en", "hi", "ar"].index(st.session_state.lang),
                               horizontal=True, key="lang_radio")
        st.session_state.lang = {"English": "en", "Hindi": "hi", "Arabic": "ar"}[lang_choice]

    if st.session_state.role is None:
        _show_landing()
    else:
        _show_home_nav()


def _show_landing():
    st.markdown("""
    <div style='text-align:center; padding: 40px 0 20px'>
        <div style='font-size:52px'>📚</div>
        <h1 style='font-size:42px; font-weight:800; color:#1E293B; margin:8px 0'>EduReady</h1>
        <p style='font-size:18px; color:#64748B; max-width:560px; margin:0 auto'>
            AI-powered adaptive assessment platform for schools, tuition centres and universities across UAE and India.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    name = st.text_input("Your name", placeholder=t("enter_name"), key="name_input")

    if name:
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown("""
            <div class='role-card teacher-card'>
                <div class='role-icon'>🏫</div>
                <div class='role-title'>Teacher</div>
                <div class='role-desc'>Lesson plans · Assessments · Syllabus tracker · AI insights</div>
            </div>""", unsafe_allow_html=True)
            if st.button("Enter as Teacher", use_container_width=True, type="primary", key="btn_teacher"):
                st.session_state.role = "teacher"
                st.session_state.user_name = name.strip()
                st.rerun()
        with c2:
            st.markdown("""
            <div class='role-card student-card'>
                <div class='role-icon'>🎓</div>
                <div class='role-title'>Student</div>
                <div class='role-desc'>Diagnostic · AI Tutor · Skill Graph · Practice · XP & Badges</div>
            </div>""", unsafe_allow_html=True)
            if st.button("Enter as Student", use_container_width=True, key="btn_student"):
                st.session_state.role = "student"
                st.session_state.user_name = name.strip()
                st.rerun()
        with c3:
            st.markdown("""
            <div class='role-card' style='background:linear-gradient(135deg,#2563EB 0%,#7C3AED 100%);color:white;box-shadow:0 8px 32px rgba(37,99,235,0.3)'>
                <div class='role-icon'>👨‍👩‍👧</div>
                <div class='role-title'>Parent</div>
                <div class='role-desc'>Track child's progress · Weak topics · Assign practice</div>
            </div>""", unsafe_allow_html=True)
            if st.button("Enter as Parent", use_container_width=True, key="btn_parent"):
                st.session_state.role = "parent"
                st.session_state.user_name = name.strip()
                st.rerun()
        with c4:
            st.markdown("""
            <div class='role-card' style='background:linear-gradient(135deg,#0F172A 0%,#334155 100%);color:white;box-shadow:0 8px 32px rgba(15,23,42,0.3)'>
                <div class='role-icon'>🏛️</div>
                <div class='role-title'>Admin</div>
                <div class='role-desc'>School analytics · At-risk alerts · Inspection reports</div>
            </div>""", unsafe_allow_html=True)
            if st.button("Enter as Admin", use_container_width=True, key="btn_admin"):
                st.session_state.role = "admin"
                st.session_state.user_name = name.strip()
                st.rerun()
    else:
        st.info("Enter your name above to get started.")

    st.markdown("""
    <br>
    <div style='text-align:center; color:#94A3B8; font-size:13px; padding-top:20px; border-top:1px solid #E2E8F0'>
        Supports CBSE · ICSE · IB · MOE UAE &nbsp;|&nbsp; Grades 5–12 &nbsp;|&nbsp;
        Maths · Science · English · Social Science · Arabic
    </div>
    """, unsafe_allow_html=True)


def _show_home_nav():
    role = st.session_state.role
    name = st.session_state.user_name
    icons = {"teacher": "🏫", "student": "🎓", "parent": "👨‍👩‍👧", "admin": "🏛️"}
    nav_map = {
        "teacher": ["🏫 Teacher Hub", "🚀 Advanced Features"],
        "student": ["🎓 Student Hub"],
        "parent":  ["👨‍👩‍👧 Parent Hub"],
        "admin":   ["🏛️ Admin Hub"],
    }
    with st.sidebar:
        st.markdown(f"### {icons.get(role,'👤')} {name}")
        st.markdown(f"**Role:** {role.capitalize()}")
        st.divider()
        st.markdown("**Navigation**")
        for page in nav_map.get(role, []):
            st.markdown(f"→ **{page}**")
        st.divider()
        if st.button(f"{t('logout')}", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

    role = st.session_state.role
    if role in ("parent", "admin"):
        icon = "👨‍👩‍👧" if role == "parent" else "🏛️"
        hub  = "Parent Hub" if role == "parent" else "Admin Hub"
        st.markdown(f"# {icon} {t(role)} Dashboard")
        st.markdown(f"Welcome, **{st.session_state.user_name}**.")
        st.info(f"Click **{hub}** in the sidebar to get started.")
        return

    if role == "teacher":
        st.markdown(f"# 🏫 Teacher Dashboard")
        st.markdown(f"Welcome back, **{st.session_state.user_name}**. Everything you need to plan, teach and assess — in one place.")
        st.info("👈 Click **Teacher Hub** or **Advanced Features** in the sidebar to open any tool.")

        st.markdown('<div class="section-label">📚 Core Teaching Tools — Teacher Hub</div>', unsafe_allow_html=True)

        TEACHER_FEATURES = [
            ("purple", "📋", "Syllabus Planner",
             "See every topic in your syllabus for any board, grade and subject. Mark each topic as <b>Pending</b>, <b>Currently Teaching</b> or <b>Covered</b>. A progress bar shows how much of the curriculum you have delivered. Saves you from manually tracking coverage in a spreadsheet.",
             "Teacher Hub → Syllabus Planner tab"),
            ("blue", "🏫", "Classroom Prep — Lesson Plan Generator",
             "Pick any board, grade, subject and topic. EduReady instantly generates a <b>full structured lesson plan</b> with learning objectives, a 45-minute activity sequence (hook → direct instruction → guided practice → closure), resource list and homework. No more starting from a blank page.",
             "Teacher Hub → Classroom Prep tab"),
            ("green", "📄", "Assessment Builder",
             "Select board, grade, subject and difficulty mix (Easy / Medium / Hard or all three). Choose how many questions you need. EduReady picks questions from the curriculum-aligned bank and shows you a <b>ready-to-print test</b> with question numbers and answer options. Download as a text file instantly.",
             "Teacher Hub → Assessment Builder tab"),
            ("amber", "🗂️", "Exam Paper Generator",
             "Build a <b>full mock exam paper</b> with precise control over difficulty split — e.g. 4 Easy + 4 Medium + 2 Hard. Choose specific topics to cover or leave blank for a whole-subject paper. Comes with a detailed answer key including explanations for every question.",
             "Teacher Hub → Exam Paper Generator tab"),
            ("red", "✅", "Answer Validator",
             "Enter the correct answer key (A/B/C/D per question), then paste or enter the student's answers. EduReady <b>grades the submission instantly</b> — shows score, percentage, and a question-by-question table marking each answer correct or wrong. Works with any test, not just ones built in EduReady.",
             "Teacher Hub → Answer Validator tab"),
            ("teal", "📊", "Student Reports",
             "See every student who has completed a diagnostic test in one dashboard. A bar chart shows the <b>grade level distribution</b> across your class. A second chart ranks the topics your whole class is struggling with most — so you know exactly what to reteach.",
             "Teacher Hub → Student Reports tab"),
        ]

        for color, icon, name, explain, where in TEACHER_FEATURES:
            st.markdown(f"""
            <div class="feat-row {color}">
                <div class="feat-icon-box">{icon}</div>
                <div class="feat-body">
                    <div class="feat-name">{name}</div>
                    <div class="feat-explain">{explain}</div>
                    <div class="feat-where">📍 {where}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown('<div class="section-label">🚀 Advanced Features — AI-Powered</div>', unsafe_allow_html=True)

        ADVANCED_FEATURES = [
            ("purple", "🔄", "Closed-Loop Assessment-to-Lesson Sync",
             "Paste your class's test scores (comma-separated percentages). EduReady analyses who is struggling, then <b>auto-generates tomorrow's lesson plan and 3-tier differentiated worksheets</b> (Support for weak students, Core for average, Extension for strong). No more manually rewriting lessons after every test.",
             "Advanced Features → Closed-Loop Lesson Sync tab"),
            ("green", "✍️", "Handwritten Step-by-Step Grading",
             "Upload a photo of a student's handwritten answer sheet. Enter your marking scheme (one step per line, with marks). EduReady grades <b>step-by-step against the marking scheme</b>, flags uncertain answers for your approval, and calculates the final score. Works for CBSE, ICSE, IGCSE and IB subjective questions.",
             "Advanced Features → Handwritten Grading tab"),
            ("amber", "🌐", "Cross-Board Bridge Engine",
             "Student transferring between curricula? Select the source board (e.g. CBSE) and destination board (e.g. British/IGCSE). EduReady compares the two syllabuses, shows <b>exactly which topics are new</b> and which are already covered, and builds a <b>week-by-week bridge plan</b> for the transition period.",
             "Advanced Features → Cross-Board Bridge tab"),
            ("slate", "📋", "Compliance & Inspection Reports",
             "Select a reporting standard (KHDA for Dubai, ADEK for Abu Dhabi, NEP 2020 for India). EduReady pulls all your platform activity — assessments run, syllabus covered, students diagnosed — and formats it into an <b>inspection-ready attainment report</b>. Download and hand to your head of school before an inspection.",
             "Advanced Features → Compliance Reports tab"),
            ("blue", "📡", "Low-Bandwidth Classroom Mode",
             "No student devices? No problem. Set up a quiz and launch it in <b>Projector Mode</b> — the question appears large on screen. Students respond by hand-raise or on paper. You enter how many chose A, B, C or D per question. EduReady instantly shows which questions the class got right and which topics need reteaching.",
             "Advanced Features → Low-Bandwidth Mode tab"),
        ]

        for color, icon, name, explain, where in ADVANCED_FEATURES:
            st.markdown(f"""
            <div class="feat-row {color}">
                <div class="feat-icon-box">{icon}</div>
                <div class="feat-body">
                    <div class="feat-name">{name}</div>
                    <div class="feat-explain">{explain}</div>
                    <div class="feat-where">📍 {where}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

    else:
        st.markdown(f"# 🎓 Student Dashboard")
        st.markdown(f"Welcome, **{st.session_state.user_name}**! Here's everything you can do — click **Student Hub** in the sidebar to begin.")

        STUDENT_FEATURES = [
            ("purple", "🔬", "Diagnostic Test",
             "Answer <b>12 adaptive questions</b> drawn from across Grades 5–10 in Maths, Science and English. EduReady analyses which grade level you get right and which you struggle with, then tells you <b>your current grade level</b> and your strongest/weakest subjects. Takes about 10 minutes. Do this first.",
             "Student Hub → Diagnostic Test tab"),
            ("green", "📝", "Practice Tests",
             "Choose any board (CBSE, ICSE, IB, MOE UAE), grade, subject and difficulty. EduReady picks 5–15 questions and gives you a <b>timed practice session</b>. After submitting, every question shows a green tick or red cross, and each wrong answer has a <b>full explanation</b> so you understand why.",
             "Student Hub → Practice Test tab"),
            ("blue", "📊", "My Results & Gap Analysis",
             "See your diagnostic result, all your past practice test scores on a progress chart, and a <b>gap analysis bar chart</b> ranking the topics you have got wrong most often across all your sessions. Tells you exactly what to revise before your exam.",
             "Student Hub → My Results & Gaps tab"),
            ("amber", "📚", "Flash Drill — Exam Prep",
             "Load a set of questions for any subject. EduReady shows them one at a time. <b>Think of your answer, then click Reveal</b>. Mark yourself correct or wrong. At the end you get a drill score. Perfect for the week before an exam when you need to run through lots of material quickly.",
             "Student Hub → Exam Prep tab"),
        ]

        st.markdown('<div class="section-label">🎓 Your Tools — Student Hub</div>', unsafe_allow_html=True)
        for color, icon, name, explain, where in STUDENT_FEATURES:
            st.markdown(f"""
            <div class="feat-row {color}">
                <div class="feat-icon-box">{icon}</div>
                <div class="feat-body">
                    <div class="feat-name">{name}</div>
                    <div class="feat-explain">{explain}</div>
                    <div class="feat-where">📍 {where}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)


main()
