import streamlit as st
import sys, os
import pandas as pd
import plotly.express as px
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from utils.db import init_db, get_student_test_history, get_xp, get_badges, create_assignment
from utils.db import get_conn

st.set_page_config(page_title="Parent Hub — EduReady", page_icon="👨‍👩‍👧", layout="wide")
init_db()

st.markdown("""
<style>
[data-testid="stAppViewContainer"] { background:#F8FAFC; }
[data-testid="stSidebar"] { background:#1E293B; }
[data-testid="stSidebar"] * { color:#E2E8F0 !important; }
.stat-card { background:white; border-radius:12px; padding:20px; text-align:center;
             box-shadow:0 2px 8px rgba(0,0,0,0.08); }
.stat-num  { font-size:36px; font-weight:800; color:#4F46E5; }
.stat-lbl  { font-size:13px; color:#64748B; margin-top:4px; }
.login-box { background:white; border-radius:12px; padding:28px;
             box-shadow:0 2px 12px rgba(0,0,0,0.08); max-width:460px; margin:60px auto; }
</style>
""", unsafe_allow_html=True)

# ── Inline login ───────────────────────────────────────────────
if "role" not in st.session_state or st.session_state.get("role") != "parent":
    st.markdown("""
    <div class='login-box'>
        <div style='font-size:40px;text-align:center'>👨‍👩‍👧</div>
        <h2 style='text-align:center;color:#1E293B;margin:8px 0 4px'>Parent Hub</h2>
        <p style='text-align:center;color:#64748B;margin-bottom:20px'>
            Monitor your child's progress, see weak topics, and assign practice.
        </p>
    </div>
    """, unsafe_allow_html=True)
    name = st.text_input("Your name", placeholder="e.g. Mr. Ahmed", key="ph_login_name")
    if st.button("Enter Parent Hub", type="primary", use_container_width=True):
        if name.strip():
            st.session_state.role = "parent"
            st.session_state.user_name = name.strip()
            st.rerun()
        else:
            st.error("Please enter your name.")
    st.stop()

parent_name = st.session_state.get("user_name", "Parent")

with st.sidebar:
    st.markdown(f"**{parent_name}** · Parent")
    st.divider()
    if st.button("Log Out", use_container_width=True):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()

st.markdown("# Parent Hub")
st.markdown("Monitor your child's learning, track progress, and assign practice sessions.")

# ── Child lookup ─────────────────────────────────────────────
st.markdown("### Find Your Child")
child_name = st.text_input("Enter child's exact name (as used when logging in)", key="ph_child")

if not child_name:
    st.info("Enter your child's name above to view their dashboard.")
    st.stop()

# Fetch data
history    = get_student_test_history(child_name.strip())
xp_data    = get_xp(child_name.strip())
badges     = get_badges(child_name.strip())

# Diagnostic result
conn = get_conn()
diag = conn.execute(
    "SELECT detected_grade, board, subject_scores, gap_topics, created_at FROM diagnostic_results WHERE student_name=? ORDER BY created_at DESC LIMIT 1",
    (child_name.strip(),)
).fetchone()
conn.close()

if not diag and not history:
    st.warning(f"No data found for **{child_name}**. Make sure the name matches exactly what they use to log in.")
    st.stop()

import json
detected_grade = diag[0] if diag else "—"
board          = diag[1] if diag else "—"
gap_topics     = json.loads(diag[3]) if diag and diag[3] else []

# ── Summary cards ────────────────────────────────────────────
st.markdown(f"### {child_name}'s Learning Dashboard")
c1, c2, c3, c4 = st.columns(4)
c1.markdown(f"<div class='stat-card'><div class='stat-num'>{detected_grade}</div><div class='stat-lbl'>Diagnosed Grade Level</div></div>", unsafe_allow_html=True)
c2.markdown(f"<div class='stat-card'><div class='stat-num'>{xp_data['total_xp']}</div><div class='stat-lbl'>Total XP Earned</div></div>", unsafe_allow_html=True)
c3.markdown(f"<div class='stat-card'><div class='stat-num'>{len(history)}</div><div class='stat-lbl'>Practice Tests Done</div></div>", unsafe_allow_html=True)
c4.markdown(f"<div class='stat-card'><div class='stat-num'>{xp_data['streak_days']}</div><div class='stat-lbl'>Day Streak</div></div>", unsafe_allow_html=True)

st.markdown(f"**Level:** {xp_data['level']} &nbsp;|&nbsp; **Board:** {board}")

# ── Badges ───────────────────────────────────────────────────
if badges:
    st.markdown("### Badges Earned")
    cols = st.columns(min(len(badges), 6))
    for i, b in enumerate(badges):
        with cols[i % 6]:
            st.markdown(f"<div style='text-align:center;background:white;border-radius:10px;padding:12px;box-shadow:0 1px 4px rgba(0,0,0,0.08)'>"
                        f"<div style='font-size:28px'>{b['emoji']}</div>"
                        f"<div style='font-size:11px;color:#475569;margin-top:4px'>{b['name']}</div></div>",
                        unsafe_allow_html=True)

# ── Score trend ───────────────────────────────────────────────
if history:
    st.markdown("### Practice Test Score History")
    df = pd.DataFrame(history)
    df["date"]  = pd.to_datetime(df["date"]).dt.strftime("%d %b")
    df["pct"]   = (df["score"] / df["total"] * 100).round(1)
    df["label"] = df["subject"] + " Gr" + df["grade"].astype(str)
    fig = px.line(df, x="date", y="pct", color="subject", markers=True,
                  labels={"pct": "Score (%)", "date": "Date"},
                  title="Score Trend by Subject")
    fig.update_layout(height=300, yaxis_range=[0, 110])
    st.plotly_chart(fig, use_container_width=True)

# ── Weak topics ────────────────────────────────────────────────
all_wrong = []
for t in history:
    all_wrong.extend(t.get("wrong_topics", []))
if gap_topics:
    all_wrong.extend(gap_topics)

if all_wrong:
    st.markdown("### Topics Needing Attention")
    gap_df = pd.DataFrame(Counter(all_wrong).most_common(8), columns=["Topic", "Times Wrong"])
    fig2 = px.bar(gap_df, x="Times Wrong", y="Topic", orientation="h",
                  color="Times Wrong", color_continuous_scale="Reds",
                  title="Topics your child has struggled with most")
    fig2.update_layout(height=300, showlegend=False)
    st.plotly_chart(fig2, use_container_width=True)

# ── Assign practice ────────────────────────────────────────────
st.markdown("---")
st.markdown("### Assign Practice Session")
st.caption("Send a practice assignment to your child. They will see it in Student Hub.")

from utils.engine import get_curriculum
curriculum = get_curriculum()
boards = list(curriculum.keys())

pa1, pa2, pa3, pa4, pa5 = st.columns(5)
with pa1:
    p_board = st.selectbox("Board", boards, key="ph_board")
with pa2:
    p_grades = list(curriculum[p_board].keys())
    p_grade  = st.selectbox("Grade", p_grades, key="ph_grade")
with pa3:
    p_subjects = list(curriculum[p_board][p_grade].keys())
    p_subject  = st.selectbox("Subject", p_subjects, key="ph_subject")
with pa4:
    p_n = st.number_input("Questions", 5, 20, 10, key="ph_n")
with pa5:
    import datetime
    p_due = st.date_input("Due Date", value=datetime.date.today() + datetime.timedelta(days=3), key="ph_due")

if st.button("Send Assignment", type="primary", key="ph_assign"):
    create_assignment(parent_name, child_name.strip(), p_board, int(p_grade), p_subject, p_n, str(p_due))
    st.success(f"Assignment sent to {child_name}: {p_n} {p_subject} questions (Grade {p_grade}) due {p_due}.")
