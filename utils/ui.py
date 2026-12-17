"""Shared theme + navigation for every EduReady page."""
import streamlit as st

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea, select { font-family:'Inter',-apple-system,'Segoe UI',sans-serif !important; }
:root { --brand:#4F46E5; --ink:#0F172A; --muted:#64748B; --line:#E2E8F0; --bg:#F7F8FB; }

/* chrome */
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] { visibility:hidden; height:0; }
[data-testid="stSidebarNav"], [data-testid="stSidebarNavItems"] { display:none !important; }
[data-testid="stAppViewContainer"] { background:var(--bg) !important; }
[data-testid="stHeader"] { background:transparent; pointer-events:none; }
[data-testid="stHeader"] button, [data-testid="stHeader"] a { pointer-events:auto; }
.block-container { padding-top:2.6rem !important; max-width:1240px; }

/* sidebar: light, quiet */
[data-testid="stSidebar"] { background:#FFFFFF !important; border-right:1px solid var(--line); }
[data-testid="stSidebar"] * { color:var(--ink) !important; }
[data-testid="stSidebar"] .xp-bar-wrap { background:#E2E8F0 !important; }
[data-testid="stSidebar"] .assign-card { background:#F8FAFC !important; border:1px solid var(--line) !important; color:var(--muted) !important; }

/* typography */
h1 { font-weight:800 !important; letter-spacing:-0.02em; color:var(--ink); font-size:1.9rem !important; }
h2, h3, h4 { font-weight:700 !important; letter-spacing:-0.01em; color:var(--ink); }
p, li { color:#334155; }

/* top navigation */
.nav-brand { font-weight:800; font-size:18px; letter-spacing:-0.02em; color:var(--ink); padding:6px 0; }
.nav-brand span { color:var(--brand); }
div[data-testid="stPageLink"] a { border-radius:8px; padding:6px 10px; font-size:12.5px; font-weight:600; letter-spacing:.06em; color:#475569 !important; border:1px solid transparent; }
div[data-testid="stPageLink"] a:hover { background:#EEF2FF; color:var(--brand) !important; }
div[data-testid="stPageLink"] a[aria-current="page"] { background:#EEF2FF; color:var(--brand) !important; font-weight:600; border-color:#C7D2FE; }
.nav-rule { border:0; border-top:1px solid var(--line); margin:6px 0 18px; }

/* tabs */
.stTabs [data-baseweb="tab-list"] { gap:4px; border-bottom:1px solid var(--line); }
.stTabs [data-baseweb="tab"] { height:42px; padding:0 14px; font-weight:500; color:var(--muted); background:transparent; border-radius:8px 8px 0 0; }
.stTabs [aria-selected="true"] { color:var(--brand) !important; font-weight:600; }
.stTabs [data-baseweb="tab-highlight"] { background:var(--brand) !important; height:2px; }

/* buttons & inputs */
.stButton > button, .stDownloadButton > button { border-radius:8px; font-weight:600; height:42px; border:1px solid var(--line); box-shadow:none; transition:all .15s; }
.stButton > button:hover { border-color:var(--brand); color:var(--brand); }
.stButton > button[kind="primary"] { background:var(--brand); border-color:var(--brand); color:#fff; }
.stButton > button[kind="primary"]:hover { background:#4338CA; color:#fff; }
.stButton > button[kind="primary"] *, .stDownloadButton > button[kind="primary"] * { color:#fff !important; }
.stButton > button[kind="primary"]:hover * { color:#fff !important; }
[data-baseweb="select"] > div, .stTextInput input, .stTextArea textarea, .stNumberInput input { border-radius:8px !important; }
[data-testid="stExpander"] { background:#fff; border:1px solid var(--line); border-radius:10px; }
[data-testid="stMetric"] { background:#fff; border:1px solid var(--line); border-radius:12px; padding:14px 18px; }
[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:10px; }
[data-testid="stAlert"] { border-radius:10px; }

/* cards (override per-page styles for a consistent look) */
.card, .qcard, .feat-row, .metric-card, .report-card, .child-card { background:#fff !important; border:1px solid var(--line) !important; border-radius:12px !important; box-shadow:0 1px 2px rgba(15,23,42,.04) !important; }
.feat-banner { background:#fff !important; color:var(--ink) !important; border:1px solid var(--line); border-left:4px solid var(--brand); border-radius:12px !important; box-shadow:0 1px 2px rgba(15,23,42,.04); }
.feat-banner b { color:var(--ink); font-size:16px; } .feat-banner small { color:var(--muted); font-size:13px; }
.result-banner { border-radius:14px !important; }
.page-hero { padding:4px 0 14px; }
.page-hero h1 { margin:0 0 4px; } .page-hero p { margin:0; color:var(--muted); font-size:15px; }
.pill { display:inline-block; padding:2px 10px; border-radius:999px; font-size:12px; font-weight:600; background:#EEF2FF; color:var(--brand); border:1px solid #C7D2FE; }
.pill.ok { background:#ECFDF5; color:#047857; border-color:#A7F3D0; } .pill.off { background:#F1F5F9; color:#64748B; border-color:#E2E8F0; }
.stat { background:#fff; border:1px solid var(--line); border-radius:12px; padding:16px 18px; }
.stat .v { font-size:26px; font-weight:800; color:var(--ink); } .stat .l { font-size:12px; color:var(--muted); text-transform:uppercase; letter-spacing:.06em; }
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primary"] * { color:#fff !important; }
[data-testid="stBaseButton-primary"] { background:#4F46E5 !important; border-color:#4F46E5 !important; }
[data-testid="stBaseButton-primary"]:hover { background:#4338CA !important; }
</style>
"""

_LINKS = [
    ("pages/0_Home.py", "Home"),
    ("pages/2_Student_Hub.py", "Student"),
    ("pages/1_Teacher_Hub.py", "Teacher"),
    ("pages/3_Parent_Hub.py", "Parent"),
    ("pages/4_Admin_Hub.py", "Admin"),
    ("pages/5_Advanced_Features.py", "Advanced"),
]


def setup_page(title: str, subtitle: str = "", show_hero: bool = True, nav: bool = True):
    """Inject theme, enforce an edition choice, render the top nav and an optional page header."""
    from utils.region import has_region, get_region
    st.markdown(_CSS, unsafe_allow_html=True)
    if nav and not has_region():
        st.switch_page("app.py")
        st.stop()
    if not nav:
        return
    reg = get_region()
    cols = st.columns([1.5] + [1] * len(_LINKS) + [1.9])
    with cols[0]:
        st.markdown("<div class='nav-brand'>Edu<span>Ready</span></div>", unsafe_allow_html=True)
    for col, (path, label) in zip(cols[1:-1], _LINKS):
        with col:
            st.page_link(path, label=label.upper())
    with cols[-1]:
        from utils.llm import is_available
        on = is_available()
        st.markdown(f"<div style='text-align:right;padding-top:8px'><span class='pill'>{reg['name']}</span> "
                    f"<span class='pill {'ok' if on else 'off'}'>{'Gemini on' if on else 'AI offline'}</span></div>",
                    unsafe_allow_html=True)
    with st.sidebar:
        st.page_link("app.py", label="Switch edition")
    st.markdown("<hr class='nav-rule'>", unsafe_allow_html=True)
    if show_hero and title:
        st.markdown(f"<div class='page-hero'><h1>{title}</h1>"
                    f"{f'<p>{subtitle}</p>' if subtitle else ''}</div>", unsafe_allow_html=True)
