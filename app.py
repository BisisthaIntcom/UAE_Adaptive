import streamlit as st
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

st.set_page_config(
    page_title="EduReady — Adaptive Assessment Platform",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="collapsed",
)

from utils.ui import setup_page
from utils.region import set_region
from utils.llm import is_available

setup_page("", nav=False)

st.markdown("""
<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display:none !important; }
.block-container { max-width:1180px; padding-top:2.4rem !important; }
.topbar { display:flex; align-items:center; justify-content:space-between; padding:4px 2px 18px; }
.topbar .brand { font-weight:800; font-size:21px; letter-spacing:-0.02em; color:#0F172A; }
.topbar .brand span { color:#4F46E5; }
.topbar .meta { font-size:12px; font-weight:600; color:#64748B; letter-spacing:.08em; text-transform:uppercase; }
.topbar .meta i { display:inline-block; width:7px; height:7px; border-radius:50%; background:#10B981; margin-right:7px; box-shadow:0 0 0 4px rgba(16,185,129,.18); }

.hero-wrap { position:relative; overflow:hidden; border-radius:28px; padding:76px 64px 64px;
  background:radial-gradient(1200px 500px at 85% -10%, rgba(99,102,241,.55), transparent 60%),
             radial-gradient(900px 500px at -10% 110%, rgba(236,72,153,.28), transparent 55%),
             linear-gradient(135deg,#0B1020 0%,#141A3A 55%,#1B1F4B 100%); color:#fff; }
.hero-wrap::before { content:""; position:absolute; inset:0; opacity:.35;
  background-image:linear-gradient(rgba(255,255,255,.06) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.06) 1px,transparent 1px);
  background-size:44px 44px; mask-image:radial-gradient(ellipse at 70% 30%,#000 10%,transparent 70%); -webkit-mask-image:radial-gradient(ellipse at 70% 30%,#000 10%,transparent 70%); }
.orb { position:absolute; border-radius:50%; filter:blur(60px); opacity:.55; animation:float 9s ease-in-out infinite; }
.orb.a { width:260px; height:260px; background:#6366F1; right:8%; top:-60px; }
.orb.b { width:200px; height:200px; background:#EC4899; right:26%; bottom:-80px; animation-delay:-4s; }
@keyframes float { 0%,100%{transform:translateY(0)} 50%{transform:translateY(22px)} }
.chip { display:inline-block; padding:6px 14px; border-radius:999px; font-size:12px; font-weight:600; letter-spacing:.08em; text-transform:uppercase;
  background:rgba(255,255,255,.10); border:1px solid rgba(255,255,255,.18); color:#C7D2FE; }
.hero-wrap h1 { position:relative; color:#fff !important; font-size:60px !important; line-height:1.05; font-weight:800 !important; letter-spacing:-0.035em; margin:22px 0 18px; max-width:820px; }
.hero-wrap h1 em { font-style:normal; background:linear-gradient(90deg,#A5B4FC,#F9A8D4 60%,#FDE68A); -webkit-background-clip:text; background-clip:text; color:transparent; }
.hero-wrap p { position:relative; color:#CBD5E1 !important; font-size:19px; line-height:1.6; max-width:640px; margin:0 0 30px; }
.hero-stats { position:relative; display:flex; gap:28px 48px; flex-wrap:wrap; margin-top:8px; }
.hero-stats div b { display:block; font-size:30px; font-weight:800; color:#fff; letter-spacing:-0.02em; }
.hero-stats div span { font-size:12px; letter-spacing:.09em; text-transform:uppercase; color:#94A3B8; }

.sec-title { text-align:center; margin:56px 0 6px; font-size:32px; font-weight:800; letter-spacing:-0.025em; color:#0F172A; }
.sec-sub { text-align:center; color:#64748B; font-size:16px; margin-bottom:26px; }
.edition { margin-bottom:12px; background:#fff; border:1px solid #E2E8F0; border-radius:22px; padding:30px 30px 18px; transition:all .2s; position:relative; overflow:hidden; }
.edition:hover { transform:translateY(-4px); box-shadow:0 22px 50px rgba(15,23,42,.12); border-color:#A5B4FC; }
.edition .bar { position:absolute; left:0; right:0; top:0; height:5px; }
.edition .flag { width:76px; height:52px; border-radius:10px; box-shadow:0 4px 14px rgba(15,23,42,.18); display:block; margin-bottom:18px; }
.edition h3 { font-size:28px; margin:0 0 6px; letter-spacing:-0.02em; }
.edition .desc { color:#64748B; font-size:15px; line-height:1.55; min-height:70px; }
.edition ul { list-style:none; padding:0; margin:14px 0 10px; }
.edition li { padding:7px 0; border-top:1px solid #F1F5F9; font-size:14px; color:#334155; display:flex; justify-content:space-between; }
.edition li span { color:#94A3B8; font-size:12px; letter-spacing:.06em; text-transform:uppercase; font-weight:600; }
.step { background:#fff; border:1px solid #E2E8F0; border-radius:18px; padding:24px; height:100%; }
.step .n { font-size:13px; font-weight:800; color:#4F46E5; letter-spacing:.12em; }
.step h4 { margin:8px 0 6px; font-size:18px; } .step p { color:#64748B; font-size:14px; line-height:1.55; margin:0; }
.fgrid { background:#fff; border:1px solid #E2E8F0; border-radius:14px; padding:18px 20px; height:100%; }
.fgrid b { color:#0F172A; font-size:15px; } .fgrid div { color:#64748B; font-size:13px; line-height:1.55; margin-top:5px; }
.foot { text-align:center; color:#94A3B8; font-size:13px; padding:34px 0 8px; margin-top:44px; border-top:1px solid #E2E8F0; }
</style>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class='topbar'>
  <div class='brand'>Edu<span>Ready</span></div>
  <div class='meta'><i></i>{'Gemini AI online' if is_available() else 'AI engine offline'}</div>
</div>
<div class='hero-wrap'>
  <div class='orb a'></div><div class='orb b'></div>
  <span class='chip'>Adaptive assessment platform</span>
  <h1>Every student. Every board. <em>One adaptive platform.</em></h1>
  <p>EduReady finds each learner's true grade level in minutes, turns the results into tomorrow's lesson, and gives
     teachers, parents and school leaders one clear picture of progress.</p>
  <div class='hero-stats'>
    <div><b>345+</b><span>Aligned questions</span></div>
    <div><b>Grades 5-12</b><span>Core subjects</span></div>
    <div><b>Gemini</b><span>AI tutor and grading</span></div>
    <div><b>4 roles</b><span>Student to Admin</span></div>
  </div>
</div>
<div class='sec-title'>Choose your edition</div>
<div class='sec-sub'>Each edition ships with its own boards, standards, demo school and data.</div>
""", unsafe_allow_html=True)

FLAG_UAE = ("<svg class='flag' viewBox='0 0 76 52'><rect width='76' height='52' fill='#fff'/>"
            "<rect width='76' height='17.4' y='0' fill='#00732F'/><rect width='76' height='17.3' y='34.7' fill='#000'/>"
            "<rect width='19' height='52' fill='#FF0000'/></svg>")
FLAG_IND = ("<svg class='flag' viewBox='0 0 76 52'><rect width='76' height='52' fill='#fff'/>"
            "<rect width='76' height='17.4' fill='#FF9933'/><rect width='76' height='17.4' y='34.6' fill='#138808'/>"
            "<circle cx='38' cy='26' r='6.2' fill='none' stroke='#000080' stroke-width='1.4'/>"
            "<circle cx='38' cy='26' r='1.2' fill='#000080'/></svg>")

c1, c2 = st.columns(2, gap="large")
with c1:
    st.markdown(f"""<div class='edition'><div class='bar' style='background:linear-gradient(90deg,#00732F,#fff,#E11D2E)'></div>
      {FLAG_UAE}<h3>United Arab Emirates</h3>
      <div class='desc'>For schools in Dubai, Abu Dhabi, Sharjah and the wider UAE running Indian, IB and Ministry of Education curricula side by side.</div>
      <ul><li>Boards<span>CBSE · ICSE · IB · MOE</span></li><li>Inspection standards<span>KHDA · ADEK · SPEA</span></li>
      <li>Extra subjects<span>Arabic · Islamic Studies</span></li></ul></div>""", unsafe_allow_html=True)
    if st.button("Enter UAE edition", key="go_uae", type="primary", use_container_width=True):
        set_region("uae")
        st.switch_page("pages/0_Home.py")
with c2:
    st.markdown(f"""<div class='edition'><div class='bar' style='background:linear-gradient(90deg,#FF9933,#fff,#138808)'></div>
      {FLAG_IND}<h3>India</h3>
      <div class='desc'>For schools across India teaching CBSE, ICSE and IB, with reporting aligned to NEP 2020 and board affiliation norms.</div>
      <ul><li>Boards<span>CBSE · ICSE · IB</span></li><li>Reporting standards<span>NEP 2020 · NCERT outcomes</span></li>
      <li>Core subjects<span>Maths · Science · English · Social</span></li></ul></div>""", unsafe_allow_html=True)
    if st.button("Enter India edition", key="go_india", type="primary", use_container_width=True):
        set_region("india")
        st.switch_page("pages/0_Home.py")

st.markdown("<div class='sec-title'>From diagnosis to proof in three steps</div>"
            "<div class='sec-sub'>One loop that connects the classroom, the home and the leadership office.</div>", unsafe_allow_html=True)
s1, s2, s3 = st.columns(3, gap="medium")
for col, (n, h, p) in zip((s1, s2, s3), [
        ("01", "Diagnose", "A 12-question adaptive test places every student on the right grade level and surfaces their weak topics."),
        ("02", "Teach and practise", "Lesson plans, differentiated worksheets and a Socratic Gemini tutor close each gap, topic by topic."),
        ("03", "Report", "Teachers, parents and school leaders see the same live picture, with inspection-ready reports on demand.")]):
    col.markdown(f"<div class='step'><div class='n'>{n}</div><h4>{h}</h4><p>{p}</p></div>", unsafe_allow_html=True)

st.markdown("<div class='sec-title'>Built for the whole school</div><div class='sec-sub'>Six capabilities, one login-free demo.</div>", unsafe_allow_html=True)
FEATS = [("Socratic AI tutor", "Asks guiding questions instead of handing over answers, tuned to grade and topic."),
         ("Lesson plan generator", "Topic-specific 45-minute plans with objectives, activities and homework."),
         ("Handwritten grading", "Upload a scan; Gemini grades step by step and flags uncertain marks for review."),
         ("Closed-loop lesson sync", "Paste class scores, get tomorrow's lesson and three worksheet tiers."),
         ("Cross-board bridge", "Compare two curricula and get a week-by-week transition plan."),
         ("Compliance reports", "Attainment reports generated from live platform activity.")]
for row in (FEATS[:3], FEATS[3:]):
    cols = st.columns(3, gap="medium")
    for col, (n, d) in zip(cols, row):
        col.markdown(f"<div class='fgrid'><b>{n}</b><div>{d}</div></div>", unsafe_allow_html=True)
    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

st.markdown("<div class='foot'>EduReady · Adaptive assessment for modern classrooms · Powered by Google Gemini</div>", unsafe_allow_html=True)
