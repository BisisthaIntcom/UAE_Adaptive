import streamlit as st
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

st.set_page_config(page_title="Home — EduReady", page_icon=None, layout="wide")

from utils.db import init_db, get_conn
from utils.ui import setup_page
from utils.region import get_region
from utils.engine import get_all_questions, get_curriculum
from utils.llm import is_available

init_db()
reg = get_region()
setup_page("", show_hero=False)

st.markdown(f"""
<style>
.hhero {{ border-radius:22px; padding:38px 42px; color:#fff; position:relative; overflow:hidden;
  background:radial-gradient(700px 300px at 90% 0%, rgba(99,102,241,.55), transparent 60%),
             linear-gradient(135deg,#0B1020,#1B1F4B); }}
.hhero .chip {{ display:inline-block; padding:5px 12px; border-radius:999px; font-size:11px; font-weight:700; letter-spacing:.1em; text-transform:uppercase;
  background:rgba(255,255,255,.1); border:1px solid rgba(255,255,255,.2); color:#C7D2FE; }}
.hhero h1 {{ color:#fff !important; font-size:38px !important; margin:14px 0 8px; letter-spacing:-0.03em; }}
.hhero p {{ color:#CBD5E1 !important; font-size:16px; max-width:700px; margin:0; line-height:1.55; }}
.rolec {{ background:#fff; border:1px solid #E2E8F0; border-radius:16px; padding:20px 20px 6px; height:100%; transition:all .15s; }}
.rolec:hover {{ border-color:#818CF8; box-shadow:0 10px 28px rgba(79,70,229,.12); transform:translateY(-2px); }}
.rolec .tag {{ font-size:11px; font-weight:700; letter-spacing:.1em; text-transform:uppercase; color:#94A3B8; }}
.rolec h3 {{ margin:6px 0 6px; font-size:19px; }} .rolec p {{ font-size:13.5px; color:#64748B; line-height:1.5; min-height:84px; }}
.sec {{ font-size:12px; font-weight:700; letter-spacing:.12em; text-transform:uppercase; color:#94A3B8; margin:32px 0 12px; }}
.fx {{ background:#fff; border:1px solid #E2E8F0; border-radius:12px; padding:16px 18px; height:100%; }}
.fx b {{ color:#0F172A; font-size:15px; }} .fx div {{ color:#64748B; font-size:13px; line-height:1.5; margin-top:4px; }}
</style>
<div class='hhero'><span class='chip'>{reg['title']}</span>
<h1>{reg['tagline']}</h1>
<p>Pick a workspace below. Every screen is pre-loaded with a demo school so you can explore the full flow, including the Gemini-powered tools.</p></div>
""", unsafe_allow_html=True)

conn = get_conn()
n_students = conn.execute("SELECT COUNT(DISTINCT student_name) FROM diagnostic_results").fetchone()[0]
n_tests = conn.execute("SELECT COUNT(*) FROM test_results").fetchone()[0]
conn.close()
st.markdown("<br>", unsafe_allow_html=True)
for col, (v, l) in zip(st.columns(4), [(n_students, "Students diagnosed"), (n_tests, "Tests completed"),
                                       (len(get_all_questions()), "Questions in bank"),
                                       (len(get_curriculum()), "Boards supported")]):
    col.markdown(f"<div class='stat'><div class='v'>{v}</div><div class='l'>{l}</div></div>", unsafe_allow_html=True)

st.markdown("<div class='sec'>Choose a workspace</div>", unsafe_allow_html=True)
ROLES = [
    ("Student", "Learning", "Diagnostic test, adaptive practice, Socratic AI tutor, skill graph, XP and badges.", "pages/2_Student_Hub.py"),
    ("Teacher", "Planning and assessment", "Lesson plans, assessment builder, exam papers, syllabus tracker and class insights.", "pages/1_Teacher_Hub.py"),
    ("Parent", "Progress", "Follow a child's results, see weak topics and assign targeted practice.", "pages/3_Parent_Hub.py"),
    ("Admin", "School leadership", "School analytics, at-risk alerts and cohort-level topic gaps.", "pages/4_Admin_Hub.py"),
    ("Advanced", "AI toolkit", "Handwritten grading, closed-loop lesson sync, cross-board bridge and compliance reports.", "pages/5_Advanced_Features.py"),
]
cols = st.columns(5, gap="small")
for col, (name, tag, desc, page) in zip(cols, ROLES):
    with col:
        st.markdown(f"<div class='rolec'><div class='tag'>{tag}</div><h3>{name}</h3><p>{desc}</p></div>", unsafe_allow_html=True)
        if st.button(f"Open {name}", key=f"open_{name}", use_container_width=True):
            st.switch_page(page)

st.markdown("<div class='sec'>Highlights of this edition</div>", unsafe_allow_html=True)
FX = [
    ("Boards", f"{reg['boards_text']} question banks and syllabi, grades 6-10."),
    ("Gemini AI tutor", "Socratic guidance that asks questions rather than giving answers." + (" Live." if is_available() else " Offline: fallback hints.")),
    ("Reporting", f"Attainment reports for {reg['standards_short']}."),
]
for col, (n, d) in zip(st.columns(3, gap="medium"), FX):
    col.markdown(f"<div class='fx'><b>{n}</b><div>{d}</div></div>", unsafe_allow_html=True)
st.markdown(f"<div style='text-align:center;color:#94A3B8;font-size:13px;margin-top:34px'>{reg['subjects_text']}</div>", unsafe_allow_html=True)
