import streamlit as st
import sys
import os
import json

sys.path.insert(0, os.path.dirname(__file__))
from utils.db import init_db, get_conn
from utils.ui import setup_page
from utils.llm import is_available

st.set_page_config(
    page_title="EduReady — Adaptive Assessment Platform",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="collapsed",
)
init_db()

_I18N_PATH = os.path.join(os.path.dirname(__file__), "data", "i18n.json")
with open(_I18N_PATH, encoding="utf-8") as _f:
    _I18N = json.load(_f)

st.session_state.setdefault("lang", "en")


def t(key: str) -> str:
    return _I18N.get(st.session_state.get("lang", "en"), _I18N["en"]).get(key, key)


setup_page("", show_hero=False)

st.markdown("""
<style>
.hero { padding:36px 0 8px; max-width:980px; }
.hero .eyebrow { font-size:12px; font-weight:700; letter-spacing:.12em; text-transform:uppercase; color:#4F46E5; }
.hero h1 { font-size:46px !important; line-height:1.1; margin:10px 0 14px; }
.hero p { font-size:18px; color:#64748B; line-height:1.55; margin:0; }
.role { background:#fff; border:1px solid #E2E8F0; border-radius:14px; padding:22px 22px 8px; height:100%; transition:all .15s; }
.role:hover { border-color:#818CF8; box-shadow:0 6px 24px rgba(79,70,229,.10); }
.role .tag { font-size:11px; font-weight:700; letter-spacing:.1em; text-transform:uppercase; color:#94A3B8; }
.role h3 { margin:6px 0 6px; font-size:20px; }
.role p { font-size:14px; color:#64748B; line-height:1.5; min-height:66px; }
.sec { font-size:12px; font-weight:700; letter-spacing:.12em; text-transform:uppercase; color:#94A3B8; margin:34px 0 12px; }
.feat { background:#fff; border:1px solid #E2E8F0; border-radius:12px; padding:16px 18px; height:100%; }
.feat b { color:#0F172A; font-size:15px; } .feat div { color:#64748B; font-size:13px; line-height:1.5; margin-top:4px; }
.foot { text-align:center; color:#94A3B8; font-size:13px; padding:28px 0 8px; border-top:1px solid #E2E8F0; margin-top:36px; }
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    lang_choice = st.radio("Language", ["English", "Hindi", "Arabic"],
                           index=["en", "hi", "ar"].index(st.session_state.lang), horizontal=True)
    st.session_state.lang = {"English": "en", "Hindi": "hi", "Arabic": "ar"}[lang_choice]

st.markdown("""
<div class='hero'>
  <div class='eyebrow'>Adaptive assessment platform</div>
  <h1>Find the learning gap. Close it. Prove it.</h1>
  <p>EduReady diagnoses each student's true grade level, builds the next lesson from the results and
     reports progress to teachers, parents and inspectors. Built for CBSE, ICSE, IB and MOE UAE schools.</p>
</div>
""", unsafe_allow_html=True)

# Live platform numbers from the demo database
try:
    conn = get_conn()
    n_students = conn.execute("SELECT COUNT(DISTINCT student_name) FROM diagnostic_results").fetchone()[0]
    n_tests = conn.execute("SELECT COUNT(*) FROM test_results").fetchone()[0]
    conn.close()
except Exception:
    n_students = n_tests = 0
try:
    with open(os.path.join(os.path.dirname(__file__), "data", "questions.json"), encoding="utf-8") as f:
        bank = json.load(f)
    n_bank = len(bank) if isinstance(bank, list) else sum(len(v) for v in bank.values())
except Exception:
    n_bank = 0

st.markdown("<br>", unsafe_allow_html=True)
k = st.columns(4)
for col, (v, l) in zip(k, [(n_students, "Students diagnosed"), (n_tests, "Tests completed"),
                           (n_bank, "Questions in bank"), ("Gemini" if is_available() else "Offline", "AI engine")]):
    col.markdown(f"<div class='stat'><div class='v'>{v}</div><div class='l'>{l}</div></div>", unsafe_allow_html=True)

st.markdown("<div class='sec'>Choose a workspace</div>", unsafe_allow_html=True)
ROLES = [
    ("Teacher", "Planning and assessment", "Lesson plans, assessment builder, exam papers, syllabus tracker and class-level insights.", "teacher", "pages/1_Teacher_Hub.py"),
    ("Student", "Learning", "Diagnostic test, adaptive practice, Socratic AI tutor, skill graph, XP and badges.", "student", "pages/2_Student_Hub.py"),
    ("Parent", "Progress", "Follow a child's results, see weak topics and assign targeted practice.", "parent", "pages/3_Parent_Hub.py"),
    ("Admin", "School leadership", "School analytics, at-risk alerts and inspection-ready reports.", "admin", "pages/4_Admin_Hub.py"),
]
cols = st.columns(4)
for col, (name, tag, desc, role, page) in zip(cols, ROLES):
    with col:
        st.markdown(f"<div class='role'><div class='tag'>{tag}</div><h3>{name}</h3><p>{desc}</p></div>", unsafe_allow_html=True)
        if st.button(f"Open {name} workspace", key=f"open_{role}", use_container_width=True,
                     type="primary" if role == "teacher" else "secondary"):
            st.session_state.role = role
            st.switch_page(page)

st.markdown("<div class='sec'>What is inside</div>", unsafe_allow_html=True)
FEATURES = [
    ("Gemini AI tutor", "A Socratic tutor that asks guiding questions instead of giving answers, grounded in the student's grade and topic."),
    ("Lesson plan generator", "Topic-specific 45-minute plans with objectives, activities, resources and homework for any board and grade."),
    ("Handwritten grading", "Upload a scan or photo; Gemini reads it and grades step by step against your marking scheme, flagging low-confidence steps."),
    ("Closed-loop lesson sync", "Paste class scores and get tomorrow's lesson plus three differentiated worksheet tiers."),
    ("Cross-board bridge", "Compare two curricula, list the exact gaps and get a week-by-week transition plan."),
    ("Compliance reports", "KHDA, ADEK, SPEA and NEP 2020 attainment reports generated from platform activity."),
]
for row in (FEATURES[:3], FEATURES[3:]):
    c = st.columns(3)
    for col, (n, d) in zip(c, row):
        col.markdown(f"<div class='feat'><b>{n}</b><div>{d}</div></div>", unsafe_allow_html=True)
    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

st.markdown("<div class='foot'>CBSE · ICSE · IB · MOE UAE &nbsp;|&nbsp; Grades 5–12 &nbsp;|&nbsp; "
            "Mathematics · Science · English · Social Science · Arabic</div>", unsafe_allow_html=True)
