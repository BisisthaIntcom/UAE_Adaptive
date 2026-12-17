"""Edition (region) configuration. Each edition has its own boards, personas, standards and database."""
import os

REGIONS = {
    "uae": {
        "key": "uae", "name": "UAE", "title": "UAE Edition",
        "accent": "#B91C1C", "db": "eduready.db",
        "boards": ["CBSE", "ICSE", "IB", "MOE UAE"],
        "hw_boards": ["CBSE", "ICSE", "IGCSE Cambridge", "IB", "MOE UAE"],
        "standards": ["KHDA (Dubai)", "ADEK (Abu Dhabi)", "SPEA (Sharjah)", "Generic School"],
        "standards_short": "KHDA, ADEK and SPEA",
        "boards_text": "CBSE, ICSE, IB and MOE",
        "bridge_note": "Built for UAE families who move between CBSE, British, IB and MOE schools, and for school groups running multiple boards under one roof.",
        "tagline": "Adaptive assessment for the UAE's multi-curriculum classrooms",
        "subjects_text": "Mathematics · Science · English · Social Science · Arabic · Islamic Studies",
        "school": "EduReady Demo School, Dubai",
        "teacher": "Ms. Sharma", "student": "Aryan Sharma", "parent": "Demo Parent", "admin": "Principal Ahmed",
        "country_ctx": "the United Arab Emirates",
    },
    "india": {
        "key": "india", "name": "India", "title": "India Edition",
        "accent": "#C2410C", "db": "eduready_india.db",
        "boards": ["CBSE", "ICSE", "IB"],
        "hw_boards": ["CBSE", "ICSE", "IB", "State Board"],
        "standards": ["NEP 2020", "CBSE Affiliation Bye-laws", "NCERT Learning Outcomes", "Generic School"],
        "standards_short": "NEP 2020 and CBSE affiliation norms",
        "boards_text": "CBSE, ICSE and IB",
        "bridge_note": "Built for families who relocate between cities and boards, and for school groups running CBSE, ICSE and IB under one roof.",
        "tagline": "Adaptive assessment aligned to CBSE, ICSE and IB classrooms across India",
        "subjects_text": "Mathematics · Science · English · Social Science",
        "school": "EduReady Demo School, Pune",
        "teacher": "Ms. Kavita Rao", "student": "Aarav Gupta", "parent": "Mr. Rajesh Gupta", "admin": "Principal Mehra",
        "country_ctx": "India",
    },
}


def _ss():
    try:
        import streamlit as st
        return st.session_state
    except Exception:
        return {}


def current_key() -> str:
    try:
        return _ss().get("region") or "uae"
    except Exception:
        return "uae"


def get_region() -> dict:
    return REGIONS.get(current_key(), REGIONS["uae"])


def has_region() -> bool:
    try:
        return _ss().get("region") in REGIONS
    except Exception:
        return False


def set_region(key: str):
    import streamlit as st
    if st.session_state.get("region") != key:
        for k in list(st.session_state.keys()):
            del st.session_state[k]
    st.session_state["region"] = key


def db_path(key: str | None = None) -> str:
    cfg = REGIONS.get(key or current_key(), REGIONS["uae"])
    return os.path.join(os.path.dirname(os.path.dirname(__file__)), cfg["db"])
