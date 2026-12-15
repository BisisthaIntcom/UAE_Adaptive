import streamlit as st
import sys, os, json
import pandas as pd
import plotly.express as px
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from utils.db import init_db, get_all_diagnostics, get_conn, get_all_students_summary

st.set_page_config(page_title="Admin Hub — EduReady", page_icon="🏛️", layout="wide")
init_db()

st.markdown("""
<style>
[data-testid="stAppViewContainer"] { background:#F8FAFC; }
[data-testid="stSidebar"] { background:#1E293B; }
[data-testid="stSidebar"] * { color:#E2E8F0 !important; }
.kpi { background:white; border-radius:12px; padding:20px; text-align:center;
       box-shadow:0 2px 8px rgba(0,0,0,0.08); }
.kpi-num { font-size:40px; font-weight:800; }
.kpi-lbl { font-size:13px; color:#64748B; margin-top:4px; }
.at-risk { background:#FEF2F2; border-left:4px solid #DC2626; border-radius:8px; padding:12px 16px; margin-bottom:8px; }
.login-box { background:white; border-radius:12px; padding:28px;
             box-shadow:0 2px 12px rgba(0,0,0,0.08); max-width:460px; margin:60px auto; }
</style>
""", unsafe_allow_html=True)

# ── Inline login ───────────────────────────────────────────────
if "role" not in st.session_state or st.session_state.get("role") != "admin":
    st.markdown("""
    <div class='login-box'>
        <div style='font-size:40px;text-align:center'>🏛️</div>
        <h2 style='text-align:center;color:#1E293B;margin:8px 0 4px'>Admin Hub</h2>
        <p style='text-align:center;color:#64748B;margin-bottom:20px'>
            School-wide analytics, at-risk alerts, and inspection-ready reports.
        </p>
    </div>
    """, unsafe_allow_html=True)
    name = st.text_input("Your name / school name", placeholder="e.g. Principal Ahmed / GEMS School", key="ah_login_name")
    if st.button("Enter Admin Hub", type="primary", use_container_width=True):
        if name.strip():
            st.session_state.role = "admin"
            st.session_state.user_name = name.strip()
            st.rerun()
        else:
            st.error("Please enter your name.")
    st.stop()

admin_name = st.session_state.get("user_name", "Admin")

with st.sidebar:
    st.markdown(f"**{admin_name}** · Admin")
    st.divider()
    if st.button("Log Out", use_container_width=True):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()

st.markdown("# School Analytics Dashboard")
st.markdown(f"Welcome, **{admin_name}**. Here is your school-wide learning overview.")

all_diag = get_all_diagnostics()
summary  = get_all_students_summary()

if not all_diag:
    st.info("No student data yet. Students need to complete the Diagnostic Test in Student Hub first.")
    st.stop()

# ── KPI row ──────────────────────────────────────────────────
total_students = len(summary)
at_risk        = [s for s in summary if s["grade"] is not None and s["grade"] <= 6]
avg_xp         = int(sum(s["xp"] for s in summary) / total_students) if total_students else 0
conn = get_conn()
test_count = conn.execute("SELECT COUNT(*) FROM test_results").fetchone()[0]
assessment_count = conn.execute("SELECT COUNT(*) FROM generated_assessments").fetchone()[0]
conn.close()

k1, k2, k3, k4, k5 = st.columns(5)
k1.markdown(f"<div class='kpi'><div class='kpi-num' style='color:#4F46E5'>{total_students}</div><div class='kpi-lbl'>Students Assessed</div></div>", unsafe_allow_html=True)
k2.markdown(f"<div class='kpi'><div class='kpi-num' style='color:#DC2626'>{len(at_risk)}</div><div class='kpi-lbl'>At-Risk Students</div></div>", unsafe_allow_html=True)
k3.markdown(f"<div class='kpi'><div class='kpi-num' style='color:#059669'>{test_count}</div><div class='kpi-lbl'>Practice Tests Done</div></div>", unsafe_allow_html=True)
k4.markdown(f"<div class='kpi'><div class='kpi-num' style='color:#D97706'>{assessment_count}</div><div class='kpi-lbl'>Assessments Built</div></div>", unsafe_allow_html=True)
k5.markdown(f"<div class='kpi'><div class='kpi-num' style='color:#0D9488'>{avg_xp}</div><div class='kpi-lbl'>Avg XP per Student</div></div>", unsafe_allow_html=True)

st.markdown("---")

col_left, col_right = st.columns(2)

with col_left:
    # Grade distribution
    df = pd.DataFrame(all_diag)
    grade_dist = df["detected_grade"].value_counts().reset_index()
    grade_dist.columns = ["Grade", "Students"]
    grade_dist = grade_dist.sort_values("Grade")
    fig = px.bar(grade_dist, x="Grade", y="Students",
                 title="Grade Level Distribution (Diagnostic)",
                 color="Students", color_continuous_scale="Blues")
    fig.update_layout(height=300, showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

with col_right:
    # Level distribution
    if summary:
        level_df = pd.DataFrame(summary)
        level_counts = level_df["level"].value_counts().reset_index()
        level_counts.columns = ["Level", "Students"]
        level_order = ["Beginner", "Learner", "Scholar", "Expert", "Master"]
        level_counts["Level"] = pd.Categorical(level_counts["Level"], categories=level_order, ordered=True)
        level_counts = level_counts.sort_values("Level")
        fig2 = px.bar(level_counts, x="Level", y="Students",
                      title="Gamification Level Distribution",
                      color="Students", color_continuous_scale="Greens")
        fig2.update_layout(height=300, showlegend=False)
        st.plotly_chart(fig2, use_container_width=True)

# ── Top weak topics ───────────────────────────────────────────
st.markdown("### School-Wide Topic Gaps")
all_gaps = []
for row in all_diag:
    all_gaps.extend(row.get("gap_topics", []))

# Also from test_results
conn = get_conn()
wrong_rows = conn.execute("SELECT wrong_topics FROM test_results WHERE wrong_topics IS NOT NULL").fetchall()
conn.close()
for r in wrong_rows:
    all_gaps.extend(json.loads(r[0]) if r[0] else [])

if all_gaps:
    gap_df = pd.DataFrame(Counter(all_gaps).most_common(12), columns=["Topic", "Students Struggling"])
    fig3 = px.bar(gap_df, x="Students Struggling", y="Topic", orientation="h",
                  title="Top 12 Topics Students Struggle With (School-Wide)",
                  color="Students Struggling", color_continuous_scale="Reds")
    fig3.update_layout(height=400, showlegend=False)
    st.plotly_chart(fig3, use_container_width=True)
else:
    st.info("No gap data yet — students need to complete practice tests.")

# ── At-risk students ──────────────────────────────────────────
st.markdown("### At-Risk Students (Diagnosed Grade ≤ 6)")
if at_risk:
    for s in at_risk:
        st.markdown(f"""
        <div class='at-risk'>
            <b>{s['student']}</b> &nbsp;|&nbsp; Diagnosed: Grade {s['grade']}
            &nbsp;|&nbsp; Board: {s['board']}
            &nbsp;|&nbsp; XP: {s['xp']} ({s['level']})
            &nbsp;|&nbsp; Tests done: {s['tests']}
        </div>
        """, unsafe_allow_html=True)
else:
    st.success("No at-risk students (all diagnosed Grade 7 or above).")

# ── Full student table ────────────────────────────────────────
st.markdown("### All Students")
if summary:
    df_all = pd.DataFrame(summary)
    df_all = df_all.rename(columns={
        "student": "Student", "grade": "Diagnosed Grade", "board": "Board",
        "xp": "Total XP", "level": "Level", "streak": "Streak (days)", "tests": "Tests Done"
    })
    st.dataframe(df_all, use_container_width=True, hide_index=True)

# ── Board breakdown ───────────────────────────────────────────
st.markdown("### Board-Wise Breakdown")
df2 = pd.DataFrame(all_diag)
board_df = df2.groupby("board")["detected_grade"].agg(["count", "mean"]).reset_index()
board_df.columns = ["Board", "Students", "Avg Grade"]
board_df["Avg Grade"] = board_df["Avg Grade"].round(1)
st.dataframe(board_df, use_container_width=True, hide_index=True)
