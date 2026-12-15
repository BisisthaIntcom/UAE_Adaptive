import streamlit as st
import sys, os, json, random
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from utils.db import (
    init_db, save_syllabus_topic, get_syllabus_progress,
    save_assessment, get_all_diagnostics,
    create_assignment, get_all_assignments
)
from utils.engine import (
    get_curriculum, get_questions, get_lesson_plan,
    validate_answers, generate_exam_paper
)

st.set_page_config(page_title="Teacher Hub — EduReady", page_icon="🏫", layout="wide")
init_db()

st.markdown("""
<style>
[data-testid="stAppViewContainer"] { background:#F8FAFC; }
[data-testid="stSidebar"] { background:#1E293B; }
[data-testid="stSidebar"] * { color:#E2E8F0 !important; }
.qcard { background:white; border-radius:10px; padding:16px 20px; margin-bottom:12px;
         box-shadow:0 1px 4px rgba(0,0,0,0.08); border-left:4px solid #4F46E5; }
.qcard.easy   { border-color:#059669; }
.qcard.medium { border-color:#D97706; }
.qcard.hard   { border-color:#DC2626; }
.topic-row  { padding:6px 12px; border-radius:6px; margin-bottom:4px; }
.covered    { background:#DCFCE7; }
.teaching   { background:#FEF3C7; }
.pending    { background:#F1F5F9; }
.lesson-box { background:white; border-radius:10px; padding:16px 20px;
              margin-bottom:12px; box-shadow:0 1px 4px rgba(0,0,0,0.06); }
.login-box  { background:white; border-radius:12px; padding:28px;
              box-shadow:0 2px 12px rgba(0,0,0,0.08); max-width:460px; margin:60px auto; }
.alert-box  { border-radius:10px; padding:14px 18px; margin-bottom:10px; }
.alert-warn { background:#FEF3C7; border-left:4px solid #D97706; }
.alert-info { background:#EFF6FF; border-left:4px solid #3B82F6; }
.alert-crit { background:#FEF2F2; border-left:4px solid #DC2626; }
</style>
""", unsafe_allow_html=True)

curriculum = get_curriculum()

# ── Inline login if not yet set ──────────────────────────────
if "role" not in st.session_state or st.session_state.get("role") != "teacher":
    st.markdown("""
    <div class='login-box'>
        <div style='font-size:40px;text-align:center'>🏫</div>
        <h2 style='text-align:center;color:#1E293B;margin:8px 0 4px'>Teacher Hub</h2>
        <p style='text-align:center;color:#64748B;margin-bottom:20px'>Enter your name to access all teacher tools</p>
    </div>
    """, unsafe_allow_html=True)
    name = st.text_input("Your name", placeholder="e.g. Ms. Sharma", key="th_login_name")
    if st.button("Enter Teacher Hub", type="primary", use_container_width=True, key="th_login_btn"):
        if name.strip():
            st.session_state.role = "teacher"
            st.session_state.user_name = name.strip()
            st.rerun()
        else:
            st.error("Please enter your name.")
    st.stop()

teacher_name = st.session_state.get("user_name", "Teacher")

st.markdown(
    f"# Teacher Hub &nbsp;&nbsp;<span style='font-size:16px;color:#64748B;font-weight:400'>Welcome, {teacher_name}</span>",
    unsafe_allow_html=True
)

with st.sidebar:
    st.markdown(f"**{teacher_name}** · Teacher")
    st.divider()
    if st.button("Log Out", use_container_width=True):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()

# ── AI Alert Panel (rule-based, no API needed) ───────────────
all_diag = get_all_diagnostics()
if all_diag:
    at_risk    = [d for d in all_diag if d.get("detected_grade") is not None and d["detected_grade"] <= 6]
    all_gaps   = []
    for d in all_diag:
        all_gaps.extend(d.get("gap_topics", []))
    top_gaps   = [t for t, _ in Counter(all_gaps).most_common(3)]
    reteach    = top_gaps[0] if top_gaps else None

    with st.expander("📡 AI Insights & Alerts", expanded=True):
        ac1, ac2 = st.columns(2)
        with ac1:
            if at_risk:
                names = ", ".join(d["student"] for d in at_risk[:3])
                extra = f" and {len(at_risk)-3} more" if len(at_risk) > 3 else ""
                st.markdown(
                    f"<div class='alert-box alert-crit'>🚨 <b>{len(at_risk)} student(s) at risk</b> (diagnosed Grade ≤ 6)<br>"
                    f"<span style='font-size:13px'>{names}{extra}</span></div>",
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    "<div class='alert-box alert-info'>✅ <b>No at-risk students</b> — all diagnosed Grade 7+</div>",
                    unsafe_allow_html=True
                )
        with ac2:
            if top_gaps:
                gaps_str = " · ".join(top_gaps)
                st.markdown(
                    f"<div class='alert-box alert-warn'>📌 <b>Top weak topics school-wide:</b><br>"
                    f"<span style='font-size:13px'>{gaps_str}</span></div>",
                    unsafe_allow_html=True
                )
            if reteach:
                st.markdown(
                    f"<div class='alert-box alert-info'>💡 <b>Suggested reteach:</b> {reteach}<br>"
                    f"<span style='font-size:13px'>Most students struggle with this topic</span></div>",
                    unsafe_allow_html=True
                )

tabs = st.tabs(["📋 Syllabus Planner", "🏫 Classroom Prep", "📄 Assessment Builder",
                "🗂️ Exam Paper Generator", "✅ Answer Validator", "📊 Student Reports",
                "📌 Assign Tests"])


# ── TAB 1: SYLLABUS PLANNER ─────────────────────────────────
with tabs[0]:
    st.markdown("### 📋 Syllabus Planner")
    st.caption("Track topic coverage. Mark each topic as Pending → Teaching Now → Covered. Click Save after any changes.")
    c1, c2, c3 = st.columns(3)
    with c1:
        board = st.selectbox("Board", list(curriculum.keys()), key="sp_board")
    with c2:
        grades = list(curriculum[board].keys())
        if st.session_state.get("sp_grade") not in grades:
            st.session_state["sp_grade"] = grades[0]
        grade = st.selectbox("Grade", grades, key="sp_grade")
    with c3:
        subjects = list(curriculum[board][grade].keys())
        if st.session_state.get("sp_subject") not in subjects:
            st.session_state["sp_subject"] = subjects[0]
        subject = st.selectbox("Subject", subjects, key="sp_subject")

    topics = curriculum[board][grade].get(subject, [])
    saved  = get_syllabus_progress(teacher_name, board, grade, subject)

    if not topics:
        st.info("No topics found for this combination.")
    else:
        covered  = sum(1 for t in topics if saved.get(t) == "covered")
        teaching = sum(1 for t in topics if saved.get(t) == "teaching")
        pending  = len(topics) - covered - teaching
        pct      = int(covered / len(topics) * 100)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Topics", len(topics))
        m2.metric("Covered", covered)
        m3.metric("Teaching Now", teaching)
        m4.metric("Pending", pending)
        st.progress(pct / 100, text=f"Curriculum coverage: {pct}%")

        fig = go.Figure(go.Pie(
            labels=["Covered", "Teaching", "Pending"],
            values=[max(covered, 0), max(teaching, 0), max(pending, 0)],
            marker_colors=["#059669", "#D97706", "#94A3B8"], hole=0.4,
        ))
        fig.update_layout(height=220, margin=dict(t=10, b=10, l=10, r=10))
        col_p, _ = st.columns([1, 2])
        with col_p:
            st.plotly_chart(fig, use_container_width=True)

        LABEL_TO_DB = {"Pending": "pending", "Teaching Now": "teaching", "Covered": "covered"}
        DB_TO_LABEL = {v: k for k, v in LABEL_TO_DB.items()}

        df_topics = pd.DataFrame({
            "Topic":  topics,
            "Status": [DB_TO_LABEL.get(saved.get(t, "pending"), "Pending") for t in topics],
        })

        edited_df = st.data_editor(
            df_topics,
            column_config={
                "Topic":  st.column_config.TextColumn("Topic", disabled=True, width="large"),
                "Status": st.column_config.SelectboxColumn(
                    "Status",
                    options=["Pending", "Teaching Now", "Covered"],
                    required=True,
                    width="medium",
                ),
            },
            hide_index=True,
            use_container_width=True,
            key=f"sp_editor_{board}_{grade}_{subject}",
        )

        if st.button("Save Progress", type="primary", key="sp_save"):
            for _, row in edited_df.iterrows():
                db_status = LABEL_TO_DB.get(row["Status"], "pending")
                save_syllabus_topic(teacher_name, board, grade, subject, row["Topic"], db_status)
            st.success(f"Saved {len(topics)} topics for {board} Grade {grade} — {subject}.")
            st.rerun()


# ── TAB 2: CLASSROOM PREP ───────────────────────────────────
with tabs[1]:
    st.markdown("### 🏫 Classroom Prep — Lesson Plan Generator")
    st.caption("Select any topic and get a fully structured 45-minute lesson plan instantly.")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        cp_board = st.selectbox("Board", list(curriculum.keys()), key="cp_board")
    with c2:
        cp_grade = st.selectbox("Grade", list(curriculum[cp_board].keys()), key="cp_grade")
    with c3:
        cp_subjects = list(curriculum[cp_board][cp_grade].keys())
        cp_subject  = st.selectbox("Subject", cp_subjects, key="cp_subject")
    with c4:
        cp_topics = curriculum[cp_board][cp_grade].get(cp_subject, [])
        cp_topic  = st.selectbox("Topic", cp_topics or ["(none)"], key="cp_topic")

    if st.button("Generate Lesson Plan", type="primary", key="cp_gen"):
        plan = get_lesson_plan(cp_board, cp_grade, cp_subject, cp_topic)
        st.markdown(f"""
        <div style='background:#4F46E5;color:white;border-radius:12px;padding:20px 24px;margin-bottom:16px'>
            <h2 style='margin:0;color:white'>📖 {plan["topic"]}</h2>
            <p style='margin:4px 0 0;opacity:0.85'>{plan["board"]} · Grade {plan["grade"]} · {plan["subject"]} · {plan["duration"]}</p>
        </div>
        """, unsafe_allow_html=True)
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown('<div class="lesson-box">', unsafe_allow_html=True)
            st.markdown("#### 🎯 Learning Objectives")
            for obj in plan["objectives"]:
                st.markdown(f"- {obj}")
            st.markdown("</div>", unsafe_allow_html=True)
            st.markdown('<div class="lesson-box">', unsafe_allow_html=True)
            st.markdown("#### 📦 Resources Needed")
            for r in plan["resources"]:
                st.markdown(f"- {r}")
            st.markdown("</div>", unsafe_allow_html=True)
        with col_b:
            st.markdown('<div class="lesson-box">', unsafe_allow_html=True)
            st.markdown("#### 🕐 Activity Sequence")
            for act in plan["activities"]:
                st.markdown(f"**{act['phase']}**  \n{act['description']}")
            st.markdown("</div>", unsafe_allow_html=True)
        c_hw, c_as = st.columns(2)
        with c_hw:
            st.markdown(f'<div class="lesson-box">**📚 Homework**  \n{plan["homework"]}</div>', unsafe_allow_html=True)
        with c_as:
            st.markdown(f'<div class="lesson-box">**📏 Assessment**  \n{plan["assessment"]}</div>', unsafe_allow_html=True)


# ── TAB 3: ASSESSMENT BUILDER ───────────────────────────────
with tabs[2]:
    st.markdown("### 📄 Assessment Builder")
    st.caption("Generate a ready-to-use test from the question bank. Download as text file.")
    c1, c2, c3 = st.columns(3)
    with c1:
        ab_board = st.selectbox("Board", list(curriculum.keys()), key="ab_board")
        ab_grade = st.selectbox("Grade", list(curriculum[ab_board].keys()), key="ab_grade")
    with c2:
        ab_subjects = list(curriculum[ab_board][ab_grade].keys())
        ab_subject  = st.selectbox("Subject", ab_subjects, key="ab_subject")
        ab_diff     = st.selectbox("Difficulty", ["Mixed", "Easy only", "Medium only", "Hard only"], key="ab_diff")
    with c3:
        ab_n    = st.slider("Number of questions", 5, 20, 10, key="ab_n")
        ab_name = st.text_input("Test title", value=f"Grade {ab_grade} {ab_subject} Test", key="ab_name")

    if st.button("Generate Test", type="primary", key="ab_gen"):
        diff_map = {"Mixed": None, "Easy only": "easy", "Medium only": "medium", "Hard only": "hard"}
        qs = get_questions(board=ab_board, grade=int(ab_grade), subject=ab_subject,
                           difficulty=diff_map[ab_diff], n=ab_n)
        if not qs:
            st.warning("Not enough questions for this combination. Try CBSE, Grade 6–10, Mathematics or Science.")
        else:
            st.session_state["ab_questions"] = qs
            st.session_state["ab_title"]     = ab_name
            save_assessment(teacher_name, ab_board, int(ab_grade), ab_subject, [q["id"] for q in qs])
            st.success(f"Generated {len(qs)} questions.")

    if st.session_state.get("ab_questions"):
        qs    = st.session_state["ab_questions"]
        title = st.session_state.get("ab_title", "Test")
        st.markdown(f"""
        <div style='background:#4F46E5;color:white;border-radius:10px;padding:16px 20px;margin:12px 0'>
            <b>📄 {title}</b> &nbsp;|&nbsp; {len(qs)} questions &nbsp;|&nbsp; Est. time: {len(qs)*2} min
        </div>""", unsafe_allow_html=True)
        answer_key_lines = []
        for i, q in enumerate(qs, 1):
            diff_badge = {"easy": "🟢 Easy", "medium": "🟡 Medium", "hard": "🔴 Hard"}.get(q["difficulty"], "")
            diff_cls   = q["difficulty"]
            st.markdown(f"<div class='qcard {diff_cls}'><b>Q{i}. {q['question']}</b> <span style='float:right;font-size:12px;color:#94A3B8'>{diff_badge} · {q['topic']}</span></div>", unsafe_allow_html=True)
            for opt, text in q["options"].items():
                st.markdown(f"&nbsp;&nbsp;**{opt})** {text}")
            answer_key_lines.append(f"Q{i}: {q['correct']} — {q['options'][q['correct']]}")
        with st.expander("🔑 Answer Key (Teacher Only)"):
            for line in answer_key_lines:
                st.markdown(f"- {line}")
        lines = [f"=== {title} ===\n"]
        for i, q in enumerate(qs, 1):
            lines += [f"Q{i}. {q['question']}"] + [f"   {k}) {v}" for k, v in q["options"].items()] + [""]
        st.download_button("Download Test (txt)", "\n".join(lines), file_name=f"{title.replace(' ', '_')}.txt")


# ── TAB 4: EXAM PAPER GENERATOR ─────────────────────────────
with tabs[3]:
    st.markdown("### 🗂️ Mock Exam Paper Generator")
    st.caption("Full exam paper with controlled Easy / Medium / Hard distribution. Includes answer key with explanations.")
    c1, c2, c3 = st.columns(3)
    with c1:
        ep_board = st.selectbox("Board", list(curriculum.keys()), key="ep_board")
        ep_grade = st.selectbox("Grade", list(curriculum[ep_board].keys()), key="ep_grade")
        ep_subjects = list(curriculum[ep_board][ep_grade].keys())
        ep_subject  = st.selectbox("Subject", ep_subjects, key="ep_subject")
    with c2:
        ep_topics_all = curriculum[ep_board][ep_grade].get(ep_subject, [])
        ep_topics     = st.multiselect("Topics (blank = all)", ep_topics_all, key="ep_topics")
        ep_title      = st.text_input("Exam title", value=f"Grade {ep_grade} {ep_subject} Mock Exam", key="ep_title")
    with c3:
        ep_easy = st.number_input("Easy questions",   1, 10, 4, key="ep_easy")
        ep_med  = st.number_input("Medium questions", 1, 10, 4, key="ep_med")
        ep_hard = st.number_input("Hard questions",   1, 10, 2, key="ep_hard")

    if st.button("Generate Exam Paper", type="primary", key="ep_gen"):
        paper = generate_exam_paper(ep_board, int(ep_grade), ep_subject, ep_topics, ep_easy, ep_med, ep_hard)
        if not paper:
            st.warning("Not enough questions. Try CBSE, Grade 6–10.")
        else:
            st.session_state["ep_paper"]     = paper
            st.session_state["ep_title_val"] = ep_title
            st.success(f"Paper ready: {len(paper)} questions.")

    if st.session_state.get("ep_paper"):
        paper = st.session_state["ep_paper"]
        title = st.session_state.get("ep_title_val", "Mock Exam")
        st.markdown(f"""
        <div style='background:#1E293B;color:white;border-radius:10px;padding:20px;margin:12px 0'>
            <h3 style='color:white;margin:0'>{title}</h3>
            <p style='opacity:0.7;margin:4px 0 0'>Questions: {len(paper)} &nbsp;|&nbsp;
            Easy: {sum(1 for q in paper if q["difficulty"]=="easy")} &nbsp;|&nbsp;
            Medium: {sum(1 for q in paper if q["difficulty"]=="medium")} &nbsp;|&nbsp;
            Hard: {sum(1 for q in paper if q["difficulty"]=="hard")}</p>
        </div>""", unsafe_allow_html=True)
        answer_key = []
        for i, q in enumerate(paper, 1):
            dc = {"easy": "#059669", "medium": "#D97706", "hard": "#DC2626"}[q["difficulty"]]
            st.markdown(f"**Q{i}.** {q['question']} &nbsp;<span style='color:{dc};font-size:11px'>[{q['difficulty'].upper()}]</span>", unsafe_allow_html=True)
            for opt, text in q["options"].items():
                st.markdown(f"&nbsp;&nbsp;**{opt})** {text}")
            st.markdown("---")
            answer_key.append(f"Q{i}: ({q['correct']}) {q['options'][q['correct']]} — {q['explanation']}")
        with st.expander("🔑 Answer Key + Explanations"):
            for line in answer_key:
                st.markdown(f"- {line}")
        lines = [title, "="*60, ""]
        for i, q in enumerate(paper, 1):
            lines += [f"Q{i}. [{q['difficulty'].upper()}] {q['question']}"] + [f"    {k}) {v}" for k, v in q["options"].items()] + [""]
        st.download_button("Download Exam Paper (txt)", "\n".join(lines), file_name=f"{title.replace(' ', '_')}.txt")


# ── TAB 5: ANSWER VALIDATOR ─────────────────────────────────
with tabs[4]:
    st.markdown("### ✅ Answer Validator")
    st.caption("Enter the answer key and student answers — get an instant score with question-by-question breakdown.")

    source_opts = ["Enter manually"]
    if st.session_state.get("ab_questions"):
        source_opts.insert(0, "Last Assessment Builder test")
    if st.session_state.get("ep_paper"):
        source_opts.insert(0, "Last Exam Paper")

    source = st.radio("Load answer key from:", source_opts, horizontal=True, key="av_source")

    answer_key = {}
    if source == "Last Assessment Builder test" and st.session_state.get("ab_questions"):
        for i, q in enumerate(st.session_state["ab_questions"], 1):
            answer_key[f"Q{i}"] = q["correct"]
        st.success(f"Loaded {len(answer_key)} questions from Assessment Builder.")
    elif source == "Last Exam Paper" and st.session_state.get("ep_paper"):
        for i, q in enumerate(st.session_state["ep_paper"], 1):
            answer_key[f"Q{i}"] = q["correct"]
        st.success(f"Loaded {len(answer_key)} questions from Exam Paper.")
    else:
        n_q = st.number_input("Number of questions", 1, 50, 10, key="av_nq")
        st.markdown("**Correct answer per question (A/B/C/D):**")
        cols = st.columns(5)
        for i in range(1, n_q + 1):
            with cols[(i-1) % 5]:
                answer_key[f"Q{i}"] = st.selectbox(f"Q{i}", ["A", "B", "C", "D"], key=f"av_key_{i}")

    if answer_key:
        st.markdown("---")
        student_name_v = st.text_input("Student name (for records)", key="av_sname")
        paste_mode     = st.checkbox("Paste all answers at once (space-separated, e.g. A B C D A)", key="av_paste")
        student_answers = {}
        if paste_mode:
            pasted = st.text_area("Paste answers:", key="av_pasted", height=60)
            if pasted:
                parts = pasted.strip().split()
                for i, p in enumerate(parts[:len(answer_key)], 1):
                    student_answers[f"Q{i}"] = p.upper()
        else:
            cols = st.columns(5)
            for i, qn in enumerate(sorted(answer_key.keys(), key=lambda x: int(x[1:])), 1):
                with cols[(i-1) % 5]:
                    student_answers[qn] = st.selectbox(f"{qn}", ["A", "B", "C", "D"], key=f"av_s_{qn}")

        if st.button("Grade Now", type="primary", key="av_grade"):
            result = validate_answers(answer_key, student_answers)
            pct    = result["pct"]
            grade  = "A+" if pct >= 90 else "A" if pct >= 80 else "B" if pct >= 70 else "C" if pct >= 60 else "D" if pct >= 50 else "F"
            color  = "#059669" if pct >= 60 else "#DC2626"
            st.markdown(f"""
            <div style='background:{color};color:white;border-radius:10px;padding:16px 24px;margin:12px 0'>
                <span style='font-size:32px;font-weight:800'>{result["score"]}/{result["total"]}</span>
                &nbsp;&nbsp;<span style='font-size:20px'>{pct}% — Grade {grade}</span>
                &nbsp;&nbsp;<span style='opacity:0.8'>{student_name_v or "Student"}</span>
            </div>""", unsafe_allow_html=True)
            df = pd.DataFrame(result["details"])
            df["icon"] = df["result"].map({"Correct": "✅", "Wrong": "❌"})
            st.dataframe(df[["question", "student_answer", "correct_answer", "icon"]].rename(columns={
                "question": "Q", "student_answer": "Student", "correct_answer": "Correct", "icon": "Result"
            }), use_container_width=True, hide_index=True)
            wrong = [d["question"] for d in result["details"] if d["result"] == "Wrong"]
            if wrong:
                st.warning(f"Wrong answers: {', '.join(wrong)}")


# ── TAB 6: STUDENT REPORTS ──────────────────────────────────
with tabs[5]:
    st.markdown("### 📊 Student Reports — Class Diagnostic Overview")
    st.caption("Every student who completed a diagnostic appears here. See grade distribution and class-wide gaps.")
    all_diag_r = get_all_diagnostics()
    if not all_diag_r:
        st.info("No diagnostic data yet. Ask students to complete the Diagnostic Test in the Student Hub.")
    else:
        df = pd.DataFrame(all_diag_r)
        df["date"] = pd.to_datetime(df["date"]).dt.strftime("%d %b %Y")
        st.metric("Total Students Assessed", len(df))

        # Individual student drill-down
        student_list = sorted(df["student"].unique())
        sel_student  = st.selectbox("View individual student", ["— class overview —"] + student_list, key="sr_student")

        if sel_student != "— class overview —":
            s_data = df[df["student"] == sel_student].iloc[0]
            sc1, sc2 = st.columns(2)
            sc1.metric("Diagnosed Grade", s_data["detected_grade"])
            sc2.metric("Board", s_data["board"])
            gap_row = [d for d in all_diag_r if d["student"] == sel_student]
            if gap_row and gap_row[0].get("gap_topics"):
                st.markdown("**Gap topics:** " + ", ".join(gap_row[0]["gap_topics"]))
        else:
            grade_dist = df["detected_grade"].value_counts().reset_index()
            grade_dist.columns = ["Grade", "Count"]
            fig = px.bar(grade_dist, x="Grade", y="Count", title="Grade Level Distribution",
                         color="Count", color_continuous_scale="Blues")
            fig.update_layout(height=280, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(df[["student", "detected_grade", "board", "date"]].rename(columns={
                "student": "Student", "detected_grade": "Grade", "board": "Board", "date": "Date"
            }), use_container_width=True, hide_index=True)
            all_gaps_r = []
            for row in all_diag_r:
                all_gaps_r.extend(row.get("gap_topics", []))
            if all_gaps_r:
                gap_df = pd.DataFrame(Counter(all_gaps_r).most_common(10), columns=["Topic", "Students Struggling"])
                fig2 = px.bar(gap_df, x="Students Struggling", y="Topic", orientation="h",
                              title="Top 10 Topics Students Struggle With",
                              color="Students Struggling", color_continuous_scale="Reds")
                fig2.update_layout(height=360, showlegend=False)
                st.plotly_chart(fig2, use_container_width=True)


# ── TAB 7: ASSIGN TESTS ─────────────────────────────────────
with tabs[6]:
    st.markdown("### 📌 Assign Tests to Students")
    st.caption("Send a targeted practice assignment to any student. They will see it in their Student Hub.")

    at1, at2, at3, at4, at5, at6 = st.columns(6)
    with at1:
        asgn_student = st.text_input("Student name", placeholder="e.g. Arjun Patel", key="asgn_student")
    with at2:
        asgn_board = st.selectbox("Board", list(curriculum.keys()), key="asgn_board")
    with at3:
        asgn_grades   = list(curriculum[asgn_board].keys())
        asgn_grade    = st.selectbox("Grade", asgn_grades, key="asgn_grade")
    with at4:
        asgn_subjects = list(curriculum[asgn_board][asgn_grade].keys())
        asgn_subject  = st.selectbox("Subject", asgn_subjects, key="asgn_subject")
    with at5:
        asgn_n = st.number_input("Questions", 5, 20, 10, key="asgn_n")
    with at6:
        import datetime
        asgn_due = st.date_input(
            "Due Date",
            value=datetime.date.today() + datetime.timedelta(days=3),
            key="asgn_due"
        )

    if st.button("Send Assignment", type="primary", key="asgn_send"):
        if not asgn_student.strip():
            st.error("Please enter the student's name.")
        else:
            create_assignment(
                teacher_name, asgn_student.strip(),
                asgn_board, int(asgn_grade),
                asgn_subject, asgn_n, str(asgn_due)
            )
            st.success(
                f"Assignment sent to **{asgn_student}**: {asgn_n} {asgn_subject} "
                f"questions (Grade {asgn_grade}) due {asgn_due}."
            )

    st.markdown("---")
    st.markdown("### Open Assignments")
    all_asgn = get_all_assignments(teacher_name)
    if not all_asgn:
        st.info("No assignments yet.")
    else:
        asgn_df = pd.DataFrame(all_asgn)
        asgn_df = asgn_df.rename(columns={
            "teacher_name": "Teacher", "student_name": "Student",
            "board": "Board", "grade": "Grade", "subject": "Subject",
            "n_questions": "Questions", "due_date": "Due", "status": "Status",
            "created_at": "Created"
        })
        cols_show = [c for c in ["Teacher", "Student", "Board", "Grade", "Subject",
                                  "Questions", "Due", "Status"] if c in asgn_df.columns]
        st.dataframe(asgn_df[cols_show], use_container_width=True, hide_index=True)
