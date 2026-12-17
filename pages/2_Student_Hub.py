import streamlit as st
import sys, os, random, json, math
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from utils.db import (init_db, save_diagnostic, save_test_result, get_student_test_history,
                      get_all_diagnostics, get_xp, get_badges, get_assignments_for_student)
from utils.engine import (get_diagnostic_questions, score_diagnostic, get_questions,
                          score_test, get_curriculum, get_skill_mastery)
from utils.gamification import award_test_xp, check_and_award_badges, level_display, xp_to_next_level
from utils.ai_tutor import get_tutor_response, get_session_history, is_claude_available

st.set_page_config(page_title="Student Hub — EduReady", page_icon="🎓", layout="wide")
init_db()

st.markdown("""
<style>
[data-testid="stAppViewContainer"] { background:#F8FAFC; }
[data-testid="stSidebar"] { background:#1E293B; }
[data-testid="stSidebar"] * { color:#E2E8F0 !important; }
.qcard { background:white; border-radius:12px; padding:20px 24px; margin-bottom:14px;
         box-shadow:0 2px 8px rgba(0,0,0,0.07); border-left:4px solid #059669; }
.result-banner { border-radius:12px; padding:24px; color:white; text-align:center; margin-bottom:16px; }
.explain-ok   { background:#F0FDF4; border-left:4px solid #059669; border-radius:6px; padding:10px 16px; margin-top:6px; font-size:14px; }
.explain-fail { background:#FEF2F2; border-left:4px solid #DC2626; border-radius:6px; padding:10px 16px; margin-top:6px; font-size:14px; }
.login-box    { background:white; border-radius:12px; padding:28px; box-shadow:0 2px 12px rgba(0,0,0,0.08); max-width:460px; margin:60px auto; }
.xp-bar-wrap  { background:#334155; border-radius:8px; height:8px; margin:4px 0 8px; overflow:hidden; }
.xp-bar-fill  { background:linear-gradient(90deg,#4F46E5,#7C3AED); height:100%; border-radius:8px; }
.assign-card  { background:#0F172A; border:1px solid #334155; border-radius:8px;
                padding:8px 12px; margin-bottom:6px; font-size:12px; color:#CBD5E1 !important; }
</style>
""", unsafe_allow_html=True)

curriculum = get_curriculum()

# ── Auto-login with hard-coded demo student ───────────────────
if "role" not in st.session_state or st.session_state.get("role") != "student":
    st.session_state.role = "student"
    st.session_state.user_name = "Aryan Sharma"
    st.rerun()

student_name = st.session_state.get("user_name", "Student")

# ── Sidebar with XP / level / streak ─────────────────────────
xp_data     = get_xp(student_name)
badges      = get_badges(student_name)
assignments = get_assignments_for_student(student_name)
pending_asgn = [a for a in assignments if a.get("status") == "pending"]

LEVEL_EMOJI = {"Beginner": "🌱", "Learner": "📚", "Scholar": "🎓", "Expert": "⭐", "Master": "👑"}

with st.sidebar:
    st.markdown(f"**{student_name}** · Student")
    lvl    = xp_data["level"]
    total  = xp_data["total_xp"]
    streak = xp_data["streak_days"]
    _cur_lvl, _next_lvl, xp_needed, pct_xp = xp_to_next_level(total)
    st.markdown(
        f"{LEVEL_EMOJI.get(lvl, '🌱')} **{lvl}** &nbsp;·&nbsp; **{total}** XP",
        unsafe_allow_html=True
    )
    st.markdown(
        f"<div class='xp-bar-wrap'><div class='xp-bar-fill' style='width:{pct_xp}%'></div></div>",
        unsafe_allow_html=True
    )
    if xp_needed:
        st.caption(f"{xp_needed} XP to reach {_next_lvl}")
    else:
        st.caption("Max level reached!")
    st.markdown(f"🔥 **{streak}** day streak")
    if badges:
        st.markdown(" ".join(b["emoji"] for b in badges[:8]))
    if pending_asgn:
        st.markdown("---")
        st.markdown(f"**📋 {len(pending_asgn)} pending**")
        for a in pending_asgn:
            st.markdown(
                f"<div class='assign-card'>📌 {a['subject']} Gr{a['grade']}"
                f"<br>Due: {a['due_date']}</div>",
                unsafe_allow_html=True
            )
    st.divider()
    if st.button("Log Out", use_container_width=True):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()

st.markdown(
    f"# Student Hub &nbsp;&nbsp;<span style='font-size:16px;color:#64748B;font-weight:400'>Welcome, {student_name}</span>",
    unsafe_allow_html=True
)

tabs = st.tabs(["🔬 Diagnostic Test", "📝 Practice Test", "📊 My Results & Gaps",
                "📚 Exam Prep Drill", "🤖 AI Tutor", "🌐 Skill Graph"])


# ── TAB 1: DIAGNOSTIC TEST ──────────────────────────────────
with tabs[0]:
    st.markdown("### 🔬 Diagnostic Assessment")
    st.caption("12 questions across Grades 5–10. EduReady finds your grade level and subject strengths in ~10 minutes. Do this first.")

    for key, default in [("diag_started", False), ("diag_questions", []),
                         ("diag_answers", {}), ("diag_submitted", False), ("diag_result", None)]:
        if key not in st.session_state:
            st.session_state[key] = default

    if not st.session_state.diag_started and not st.session_state.diag_submitted:
        st.info("The test has questions from every grade level (5–10) so it can find exactly where you are. Answer honestly — if you don't know, skip it.")
        col1, _ = st.columns([1, 3])
        with col1:
            if st.button("🚀 Start Diagnostic Test", type="primary", key="diag_start"):
                st.session_state.diag_questions = get_diagnostic_questions(n_per_grade=2)
                st.session_state.diag_answers   = {}
                st.session_state.diag_started   = True
                st.session_state.diag_submitted = False
                st.rerun()

    elif st.session_state.diag_started and not st.session_state.diag_submitted:
        questions    = st.session_state.diag_questions
        answered_n   = len([v for v in st.session_state.diag_answers.values() if v])
        st.progress(answered_n / len(questions), text=f"Answered {answered_n} of {len(questions)}")

        for i, q in enumerate(questions, 1):
            qid = q["id"]
            st.markdown(f"""
            <div class='qcard'>
                <b>Q{i}. {q['question']}</b>
                <div style='font-size:12px;color:#94A3B8;margin-top:4px'>Grade {q['grade']} · {q['subject']}</div>
            </div>""", unsafe_allow_html=True)
            opts     = [f"{k}) {v}" for k, v in q["options"].items()]
            opt_keys = list(q["options"].keys())
            cur      = st.session_state.diag_answers.get(qid)
            idx      = opt_keys.index(cur) if cur in opt_keys else 0
            chosen   = st.radio("", opts, index=idx, key=f"diag_{qid}", horizontal=True, label_visibility="collapsed")
            st.session_state.diag_answers[qid] = chosen.split(")")[0].strip()

        col_a, col_b = st.columns([1, 4])
        with col_a:
            if st.button("📊 Submit & See My Level", type="primary", key="diag_submit"):
                result = score_diagnostic(st.session_state.diag_answers, questions)
                st.session_state.diag_result    = result
                st.session_state.diag_submitted = True
                st.session_state.diag_started   = False
                save_diagnostic(student_name, result["detected_grade"], "CBSE",
                                result["subject_scores"], result["gap_topics"])
                st.rerun()
        with col_b:
            if st.button("🔄 Restart", key="diag_restart_mid"):
                st.session_state.diag_started   = False
                st.session_state.diag_submitted = False
                st.session_state.diag_result    = None
                st.rerun()

    elif st.session_state.diag_submitted and st.session_state.diag_result:
        result    = st.session_state.diag_result
        detected  = result["detected_grade"]
        sub_scores= result["subject_scores"]
        gaps      = result["gap_topics"]
        g_scores  = result["grade_scores"]

        st.markdown(f"""
        <div class='result-banner' style='background:linear-gradient(135deg,#059669,#0D9488)'>
            <div style='font-size:48px'>🎓</div>
            <h2 style='color:white;margin:8px 0'>Your Level: Grade {detected}</h2>
            <p style='opacity:0.85'>Based on your answers across all grade levels</p>
        </div>""", unsafe_allow_html=True)

        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Performance by Grade Level**")
            gs_df = pd.DataFrame(list(g_scores.items()), columns=["Grade", "Score (%)"])
            fig = px.bar(gs_df, x="Grade", y="Score (%)", color="Score (%)",
                         color_continuous_scale=["#FEE2E2", "#059669"], range_color=[0, 100])
            fig.add_hline(y=50, line_dash="dash", line_color="gray", annotation_text="Pass line")
            fig.update_layout(height=270, coloraxis_showscale=False, margin=dict(t=10))
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            st.markdown("**Subject Scores**")
            if sub_scores:
                fig2 = go.Figure(go.Bar(
                    x=list(sub_scores.values()), y=list(sub_scores.keys()), orientation="h",
                    marker_color=["#059669" if v >= 60 else "#D97706" if v >= 40 else "#DC2626"
                                  for v in sub_scores.values()]
                ))
                fig2.update_layout(height=250, margin=dict(t=10), xaxis=dict(range=[0, 100]))
                st.plotly_chart(fig2, use_container_width=True)

        if gaps:
            st.markdown("**Topics to Revise:**")
            cols = st.columns(3)
            for i, t in enumerate(gaps[:9]):
                with cols[i % 3]:
                    st.markdown(f"<span style='background:#FEF3C7;color:#92400E;padding:4px 10px;border-radius:12px;font-size:13px'>⚡ {t}</span>", unsafe_allow_html=True)

        c_r, c_n = st.columns(2)
        with c_r:
            if st.button("🔄 Retake Diagnostic", key="diag_retake"):
                st.session_state.diag_started   = False
                st.session_state.diag_submitted = False
                st.session_state.diag_result    = None
                st.rerun()
        with c_n:
            st.info(f"Go to **Practice Test** tab to work on Grade {detected} topics.")


# ── TAB 2: PRACTICE TEST ────────────────────────────────────
with tabs[1]:
    st.markdown("### 📝 Practice Test")
    st.caption("Choose a board, grade, subject and difficulty. Submit answers to earn XP and unlock badges.")

    for key, default in [("pt_questions", []), ("pt_answers", {}), ("pt_started", False),
                         ("pt_result", None), ("pt_xp_earned", 0), ("pt_new_badges", [])]:
        if key not in st.session_state:
            st.session_state[key] = default

    if not st.session_state.pt_started:
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            pt_board = st.selectbox("Board", list(curriculum.keys()), key="pt_board")
        with c2:
            pt_grade = st.selectbox("Grade", list(curriculum[pt_board].keys()), key="pt_grade")
        with c3:
            pt_subs    = list(curriculum[pt_board][pt_grade].keys())
            pt_subject = st.selectbox("Subject", pt_subs, key="pt_subject")
        with c4:
            pt_diff = st.selectbox("Difficulty", ["Mixed", "Easy", "Medium", "Hard"], key="pt_diff")
        pt_n = st.slider("Number of questions", 5, 15, 10, key="pt_n")

        if st.button("▶️ Start Practice Test", type="primary", key="pt_start"):
            diff_map = {"Mixed": None, "Easy": "easy", "Medium": "medium", "Hard": "hard"}
            qs = get_questions(board=pt_board, grade=int(pt_grade), subject=pt_subject,
                               difficulty=diff_map[pt_diff], n=pt_n)
            if not qs:
                if pt_diff != "Mixed":
                    st.warning(f"No {pt_diff.lower()} questions available for Grade {pt_grade} {pt_subject}. Try 'Mixed' difficulty or a different grade.")
                else:
                    st.warning(f"No questions found for Grade {pt_grade} {pt_subject} ({pt_board}). Try a different board, grade, or subject.")
            else:
                st.session_state.pt_questions  = qs
                st.session_state.pt_answers    = {}
                st.session_state.pt_started    = True
                st.session_state.pt_result     = None
                st.session_state.pt_xp_earned  = 0
                st.session_state.pt_new_badges = []
                st.session_state["_pt_board"]  = pt_board
                st.session_state["_pt_grade"]  = pt_grade
                st.session_state["_pt_subj"]   = pt_subject
                st.rerun()
    else:
        questions  = st.session_state.pt_questions
        answered_n = len([v for v in st.session_state.pt_answers.values() if v])
        st.progress(answered_n / len(questions), text=f"{answered_n}/{len(questions)} answered")

        for i, q in enumerate(questions, 1):
            qid = q["id"]
            dc  = {"easy": "#059669", "medium": "#D97706", "hard": "#DC2626"}.get(q["difficulty"], "#64748B")
            st.markdown(f"<div class='qcard'><b>Q{i}. {q['question']}</b><div style='font-size:12px;color:{dc};margin-top:4px'>{q['difficulty'].upper()} · {q['topic']}</div></div>", unsafe_allow_html=True)
            opts     = [f"{k}) {v}" for k, v in q["options"].items()]
            opt_keys = list(q["options"].keys())
            cur      = st.session_state.pt_answers.get(qid)
            idx      = opt_keys.index(cur) if cur in opt_keys else 0
            chosen   = st.radio("", opts, index=idx, key=f"pt_{qid}", horizontal=True, label_visibility="collapsed")
            st.session_state.pt_answers[qid] = chosen.split(")")[0].strip()

            if st.session_state.pt_result:
                correct = q["correct"]
                is_ok   = st.session_state.pt_answers.get(qid, "") == correct
                css     = "explain-ok" if is_ok else "explain-fail"
                icon    = "✅" if is_ok else "❌"
                st.markdown(f"<div class='{css}'>{icon} Answer: <b>{correct}) {q['options'][correct]}</b><br><i>{q['explanation']}</i></div>", unsafe_allow_html=True)

        c_sub, c_rst = st.columns(2)
        with c_sub:
            if not st.session_state.pt_result:
                if st.button("📊 Submit & See Results", type="primary", key="pt_submit"):
                    result = score_test(st.session_state.pt_answers, questions)
                    st.session_state.pt_result = result
                    save_test_result(
                        student_name,
                        st.session_state.get("_pt_board", "CBSE"),
                        int(st.session_state.get("_pt_grade", 6)),
                        st.session_state.get("_pt_subj", ""),
                        result["score"], result["total"], result["wrong_topics"]
                    )
                    xp_earned  = award_test_xp(student_name, questions, st.session_state.pt_answers)
                    new_badges = check_and_award_badges(student_name)
                    st.session_state.pt_xp_earned  = xp_earned
                    st.session_state.pt_new_badges = new_badges
                    st.rerun()
        with c_rst:
            if st.button("🔄 New Test", key="pt_reset"):
                st.session_state.pt_started    = False
                st.session_state.pt_result     = None
                st.session_state.pt_xp_earned  = 0
                st.session_state.pt_new_badges = []
                st.rerun()

        if st.session_state.pt_result:
            r     = st.session_state.pt_result
            color = "#059669" if r["pct"] >= 60 else "#DC2626"
            st.markdown(f"""
            <div class='result-banner' style='background:{color}'>
                <span style='font-size:40px;font-weight:800'>{r["score"]}/{r["total"]}</span>
                &nbsp;&nbsp;<span style='font-size:22px'>{r["pct"]}%</span>
            </div>""", unsafe_allow_html=True)

            xp_e = st.session_state.pt_xp_earned
            if xp_e > 0:
                st.success(f"⚡ +{xp_e} XP earned! Total: {get_xp(student_name)['total_xp']} XP")

            for b in st.session_state.pt_new_badges:
                st.balloons()
                st.success(f"🏅 Badge unlocked: {b['emoji']} **{b['name']}**")

            if r["wrong_topics"]:
                st.warning(f"Revise: {', '.join(set(r['wrong_topics']))}")


# ── TAB 3: MY RESULTS & GAPS ────────────────────────────────
with tabs[2]:
    st.markdown("### 📊 My Results & Gap Analysis")
    st.caption("Your diagnostic result, test history and a gap chart showing which topics you get wrong most often.")

    history  = get_student_test_history(student_name)
    all_diag = [d for d in get_all_diagnostics() if d["student"] == student_name]

    if not history and not all_diag:
        st.info("No results yet. Take the Diagnostic Test and some Practice Tests to see your progress here.")
    else:
        if all_diag:
            latest = all_diag[0]
            st.markdown(f"""
            <div style='background:linear-gradient(135deg,#4F46E5,#7C3AED);color:white;border-radius:12px;padding:20px 24px;margin-bottom:16px'>
                <h3 style='color:white;margin:0'>Diagnostic Result</h3>
                <p style='margin:4px 0 0;opacity:0.85'>Detected Grade Level: <b>Grade {latest["detected_grade"]}</b> &nbsp;|&nbsp; {latest["date"]}</p>
            </div>""", unsafe_allow_html=True)
            ss = latest.get("subject_scores", {})
            if ss:
                fig = go.Figure(go.Bar(
                    x=list(ss.keys()), y=list(ss.values()),
                    marker_color=["#059669" if v >= 60 else "#D97706" if v >= 40 else "#DC2626" for v in ss.values()]
                ))
                fig.update_layout(title="Subject Scores from Diagnostic", height=240, yaxis=dict(range=[0, 100]))
                st.plotly_chart(fig, use_container_width=True)
            if latest.get("gap_topics"):
                st.markdown("**Topics to revise:**")
                for t in latest["gap_topics"]:
                    st.markdown(f"- {t}")

        if history:
            st.markdown("### Practice Test History")
            df = pd.DataFrame(history)
            df["Percent"] = df["score"] / df["total"] * 100
            df["date"]    = pd.to_datetime(df["date"]).dt.strftime("%d %b")
            fig2 = px.line(df, x="date", y="Percent", color="subject", markers=True,
                           title="Practice Test Progress")
            fig2.update_layout(height=280, yaxis=dict(range=[0, 100]))
            st.plotly_chart(fig2, use_container_width=True)

            display = df[["date", "subject", "grade", "score", "total", "Percent"]].copy()
            display["Percent"] = display["Percent"].round(1)
            st.dataframe(display.rename(columns={"date": "Date", "subject": "Subject", "grade": "Grade",
                                                  "score": "Score", "total": "Total", "Percent": "%"}),
                         use_container_width=True, hide_index=True)

            all_wrong = []
            for row in history:
                all_wrong.extend(row.get("wrong_topics", []))
            if all_wrong:
                top_gaps = pd.DataFrame(Counter(all_wrong).most_common(8), columns=["Topic", "Times Wrong"])
                fig3 = px.bar(top_gaps, x="Times Wrong", y="Topic", orientation="h",
                              title="Your Top Gap Areas", color="Times Wrong", color_continuous_scale="Reds")
                fig3.update_layout(height=300, showlegend=False)
                st.plotly_chart(fig3, use_container_width=True)


# ── TAB 4: EXAM PREP DRILL ──────────────────────────────────
with tabs[3]:
    st.markdown("### 📚 Exam Prep — Flash Drill Mode")
    st.caption("See a question. Think of your answer. Click Reveal. Mark yourself. Fast revision before exams.")

    for key, default in [("ep_q_idx", 0), ("ep_pool", []), ("ep_revealed", False),
                         ("ep_score", 0), ("ep_total", 0)]:
        if key not in st.session_state:
            st.session_state[key] = default

    c1, c2, c3 = st.columns(3)
    with c1:
        ep_board = st.selectbox("Board", list(curriculum.keys()), key="ep_board2")
        ep_grade = st.selectbox("Grade", list(curriculum[ep_board].keys()), key="ep_grade2")
    with c2:
        ep_subs    = list(curriculum[ep_board][ep_grade].keys())
        ep_subject = st.selectbox("Subject", ep_subs, key="ep_subject2")
        ep_diff    = st.selectbox("Difficulty", ["Mixed", "Easy", "Medium", "Hard"], key="ep_diff2")
    with c3:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🎯 Load Question Set", type="primary", key="ep_load"):
            diff_map = {"Mixed": None, "Easy": "easy", "Medium": "medium", "Hard": "hard"}
            qs = get_questions(board=ep_board, grade=int(ep_grade), subject=ep_subject,
                               difficulty=diff_map[ep_diff])
            if not qs:
                if ep_diff != "Mixed":
                    st.warning(f"No {ep_diff.lower()} questions available for Grade {ep_grade} {ep_subject}. Try 'Mixed' difficulty or a different grade.")
                else:
                    st.warning(f"No questions found for Grade {ep_grade} {ep_subject} ({ep_board}). Try a different board or grade.")
            else:
                random.shuffle(qs)
                st.session_state.ep_pool     = qs
                st.session_state.ep_q_idx    = 0
                st.session_state.ep_revealed = False
                st.session_state.ep_score    = 0
                st.session_state.ep_total    = 0
                st.rerun()

    if st.session_state.ep_pool:
        pool = st.session_state.ep_pool
        idx  = st.session_state.ep_q_idx

        if idx < len(pool):
            q  = pool[idx]
            dc = {"easy": "#059669", "medium": "#D97706", "hard": "#DC2626"}.get(q["difficulty"], "#64748B")
            st.progress(idx / len(pool), text=f"Q{idx+1}/{len(pool)} · Score: {st.session_state.ep_score}/{st.session_state.ep_total}")
            st.markdown(f"""
            <div style='background:white;border-radius:14px;padding:24px 28px;box-shadow:0 2px 12px rgba(0,0,0,0.08);margin:12px 0'>
                <div style='font-size:12px;color:{dc};font-weight:600;margin-bottom:8px'>{q["difficulty"].upper()} · {q["subject"]} · {q["topic"]} · Grade {q["grade"]}</div>
                <div style='font-size:20px;font-weight:600;color:#1E293B'>{q["question"]}</div>
                <div style='margin-top:14px'>
            """, unsafe_allow_html=True)
            for opt, text in q["options"].items():
                st.markdown(f"**{opt})** {text}")
            st.markdown("</div></div>", unsafe_allow_html=True)

            if not st.session_state.ep_revealed:
                if st.button("💡 Reveal Answer", key=f"ep_rev_{idx}"):
                    st.session_state.ep_revealed = True
                    st.rerun()
            else:
                correct = q["correct"]
                st.markdown(f"""
                <div style='background:#F0FDF4;border-left:4px solid #059669;border-radius:8px;padding:14px 18px;margin:8px 0'>
                    Answer: <b>{correct}) {q["options"][correct]}</b><br>
                    <span style='color:#374151;font-size:14px'>{q["explanation"]}</span>
                </div>""", unsafe_allow_html=True)
                c1, c2, c3 = st.columns(3)
                with c1:
                    if st.button("✅ Got it right", type="primary", key=f"ep_right_{idx}"):
                        st.session_state.ep_score += 1
                        st.session_state.ep_total += 1
                        st.session_state.ep_q_idx += 1
                        st.session_state.ep_revealed = False
                        st.rerun()
                with c2:
                    if st.button("❌ Got it wrong", key=f"ep_wrong_{idx}"):
                        st.session_state.ep_total += 1
                        st.session_state.ep_q_idx += 1
                        st.session_state.ep_revealed = False
                        st.rerun()
                with c3:
                    if st.button("⏭️ Skip", key=f"ep_skip_{idx}"):
                        st.session_state.ep_q_idx += 1
                        st.session_state.ep_revealed = False
                        st.rerun()
        else:
            sc  = st.session_state.ep_score
            tot = st.session_state.ep_total
            pct = round(sc / tot * 100, 1) if tot else 0
            color = "#059669" if pct >= 70 else "#D97706" if pct >= 50 else "#DC2626"
            msg   = "Excellent! Ready for the exam." if pct >= 70 else "Good effort! Keep revising." if pct >= 50 else "More practice needed. Review the gap topics."
            st.markdown(f"""
            <div style='background:{color};color:white;border-radius:14px;padding:32px;text-align:center'>
                <div style='font-size:48px'>🏆</div>
                <h2 style='color:white'>Drill Complete!</h2>
                <div style='font-size:36px;font-weight:800'>{sc}/{tot} &nbsp; {pct}%</div>
                <p>{msg}</p>
            </div>""", unsafe_allow_html=True)
            if st.button("🔄 Restart Drill", type="primary"):
                random.shuffle(st.session_state.ep_pool)
                st.session_state.ep_q_idx    = 0
                st.session_state.ep_score    = 0
                st.session_state.ep_total    = 0
                st.session_state.ep_revealed = False
                st.rerun()


# ── TAB 5: AI TUTOR ─────────────────────────────────────────
with tabs[4]:
    st.markdown("### 🤖 AI Tutor")
    st.caption("Your Socratic AI tutor guides you to answers — it asks questions rather than giving them. Pick a topic and start asking.")

    if not is_claude_available():
        st.warning(
            "**Claude AI not configured.** The tutor is running in fallback mode (generic hints). "
            "To enable real Socratic AI tutoring, set `ANTHROPIC_API_KEY` as an environment variable "
            "or add it to `.streamlit/secrets.toml` as `ANTHROPIC_API_KEY = \"sk-ant-...\"` and restart the app.",
            icon="⚠️",
        )

    tc1, tc2, tc3 = st.columns(3)
    with tc1:
        at_board = st.selectbox("Board", list(curriculum.keys()), key="at_board")
    with tc2:
        at_grade = st.selectbox("Grade", list(curriculum[at_board].keys()), key="at_grade")
    with tc3:
        at_subjects = list(curriculum[at_board][at_grade].keys())
        at_subject  = st.selectbox("Subject", at_subjects, key="at_subject")

    at_topics = curriculum[at_board][at_grade].get(at_subject, ["General"])
    at_topic  = st.selectbox("Topic to study", at_topics, key="at_topic")

    # Sample questions per subject to help students get started
    _sample_qs = {
        "Mathematics": [
            f"How do I solve a problem involving {at_topic}?",
            f"What formula do I need for {at_topic}?",
            f"Can you give me a step-by-step example of {at_topic}?",
            "What is the difference between LCM and HCF?",
            "How do I multiply decimals?",
        ],
        "Science": [
            f"What are the main concepts in {at_topic}?",
            f"Can you explain how {at_topic} works with an example?",
            "What is the difference between a mixture and a compound?",
            "Why does ice float on water?",
            "What is Newton's second law of motion?",
        ],
        "English": [
            f"What are the key features of {at_topic}?",
            "What is the difference between active and passive voice?",
            "How do I identify a metaphor in a text?",
            "Can you explain subject-verb agreement?",
            "What makes a good paragraph?",
        ],
    }
    sample_list = _sample_qs.get(at_subject, [
        f"What do I need to know about {at_topic}?",
        "Can you explain this topic step by step?",
        "What is a common mistake students make on this topic?",
    ])
    with st.expander("💡 Sample questions you can ask", expanded=False):
        for sq in sample_list:
            st.markdown(f"- *{sq}*")

    chat_history = get_session_history(student_name, at_topic)
    for msg in chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_msg = st.chat_input("Ask a question about this topic...")
    if user_msg:
        with st.chat_message("user"):
            st.markdown(user_msg)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                response = get_tutor_response(
                    student_name, at_topic, at_subject, int(at_grade), user_msg
                )
            st.markdown(response)
        st.rerun()


# ── TAB 6: SKILL GRAPH ──────────────────────────────────────
with tabs[5]:
    st.markdown("### 🌐 Skill Graph")
    st.caption("Node color = your mastery. Gray = not tested, Red < 50%, Yellow 50–80%, Green > 80%.")

    sg1, sg2, sg3 = st.columns(3)
    with sg1:
        sg_board = st.selectbox("Board", list(curriculum.keys()), key="sg_board")
    with sg2:
        sg_grade = st.selectbox("Grade", list(curriculum[sg_board].keys()), key="sg_grade")
    with sg3:
        sg_subjects = list(curriculum[sg_board][sg_grade].keys())
        sg_subject  = st.selectbox("Subject", sg_subjects, key="sg_subject")

    topics  = curriculum[sg_board][sg_grade].get(sg_subject, [])
    mastery = get_skill_mastery(student_name, sg_board, int(sg_grade), sg_subject)

    if not topics:
        st.info("No topics found for this combination.")
    else:
        n      = len(topics)
        angles = [2 * math.pi * i / n for i in range(n)]
        x_pos  = [math.cos(a) for a in angles]
        y_pos  = [math.sin(a) for a in angles]

        node_colors, hover_texts = [], []
        for t in topics:
            m = mastery.get(t, -1)
            if m < 0:
                node_colors.append("#94A3B8")
                hover_texts.append(f"<b>{t}</b><br>Not tested yet")
            elif m < 50:
                node_colors.append("#DC2626")
                hover_texts.append(f"<b>{t}</b><br>Mastery: {m:.0f}%")
            elif m < 80:
                node_colors.append("#D97706")
                hover_texts.append(f"<b>{t}</b><br>Mastery: {m:.0f}%")
            else:
                node_colors.append("#059669")
                hover_texts.append(f"<b>{t}</b><br>Mastery: {m:.0f}%")

        # Prerequisite edges from skill_tree.json
        skill_tree_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "skill_tree.json")
        edge_x, edge_y = [], []
        try:
            with open(skill_tree_path, encoding="utf-8") as f:
                skill_tree = json.load(f)
            prereqs   = skill_tree.get(sg_board, {}).get(sg_subject, {}).get("prerequisites", {})
            topic_idx = {t: i for i, t in enumerate(topics)}
            for topic, pres in prereqs.items():
                if topic in topic_idx:
                    for pre in pres:
                        if pre in topic_idx:
                            i1, i2 = topic_idx[pre], topic_idx[topic]
                            edge_x += [x_pos[i1], x_pos[i2], None]
                            edge_y += [y_pos[i1], y_pos[i2], None]
        except Exception:
            pass

        fig = go.Figure()
        if edge_x:
            fig.add_trace(go.Scatter(
                x=edge_x, y=edge_y, mode="lines",
                line=dict(color="#CBD5E1", width=1.5),
                hoverinfo="none", showlegend=False
            ))
        fig.add_trace(go.Scatter(
            x=x_pos, y=y_pos,
            mode="markers+text",
            marker=dict(size=28, color=node_colors, line=dict(color="white", width=2)),
            text=[t[:16] + ("…" if len(t) > 16 else "") for t in topics],
            textposition="top center",
            hovertext=hover_texts,
            hoverinfo="text",
            showlegend=False
        ))
        fig.update_layout(
            height=540,
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-1.6, 1.6]),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-1.6, 1.6]),
            margin=dict(t=20, b=20, l=20, r=20),
            plot_bgcolor="#F8FAFC",
            paper_bgcolor="#F8FAFC"
        )
        st.plotly_chart(fig, use_container_width=True)

        lc1, lc2, lc3, lc4 = st.columns(4)
        lc1.markdown("<span style='color:#94A3B8'>⬤</span> Not tested", unsafe_allow_html=True)
        lc2.markdown("<span style='color:#DC2626'>⬤</span> < 50% needs work", unsafe_allow_html=True)
        lc3.markdown("<span style='color:#D97706'>⬤</span> 50–80% developing", unsafe_allow_html=True)
        lc4.markdown("<span style='color:#059669'>⬤</span> > 80% mastered", unsafe_allow_html=True)

        st.markdown("#### Topic Mastery")
        mdf = pd.DataFrame([
            {
                "Topic": t,
                "Mastery %": f"{mastery[t]:.0f}%" if mastery.get(t, -1) >= 0 else "—",
                "Status": ("Mastered" if mastery.get(t, -1) >= 80
                           else "Developing" if mastery.get(t, -1) >= 50
                           else "Needs Work" if mastery.get(t, -1) >= 0
                           else "Not Tested")
            }
            for t in topics
        ])
        st.dataframe(mdf, use_container_width=True, hide_index=True)
