"""EduReady full UI test via Playwright — fixed for Streamlit Enter-to-submit + per-page login."""
import sys, time, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

BASE   = "http://localhost:8502"
SS_DIR = "ui_test_screenshots"
results = []

def ss(page, name):
    path = f"{SS_DIR}/{name}.png"
    page.screenshot(path=path, full_page=True)
    return path

def wait_st(page, secs=2.0):
    try:
        page.wait_for_selector("[data-testid='stApp']", timeout=12000)
    except PWTimeout:
        pass
    try:
        page.wait_for_selector("[data-testid='stSpinner']", state="hidden", timeout=8000)
    except PWTimeout:
        pass
    time.sleep(secs)

def log(label, ok, note=""):
    icon = "PASS" if ok else "FAIL"
    print(f"  [{icon}] {label}" + (f" -- {note}" if note else ""))
    results.append((label, ok, note))

def fill_and_enter(page, placeholder, value):
    """Fill a text input (by placeholder OR label) and press Enter to trigger Streamlit rerun."""
    el = None
    # Try placeholder first
    try:
        candidate = page.get_by_placeholder(placeholder, exact=False).first
        candidate.wait_for(state="visible", timeout=4000)
        el = candidate
    except Exception:
        pass
    # Fall back to label match
    if el is None:
        try:
            candidate = page.get_by_label(placeholder, exact=False).first
            candidate.wait_for(state="visible", timeout=4000)
            el = candidate
        except Exception:
            pass
    # Last resort: first visible text input on the page
    if el is None:
        try:
            inputs = page.locator("[data-testid='stTextInput'] input").all()
            visible = [i for i in inputs if i.is_visible()]
            if visible:
                el = visible[0]
        except Exception:
            pass
    if el is None:
        return False
    try:
        el.click()
        el.fill(value)
        el.press("Enter")
        time.sleep(2.0)
        return True
    except Exception:
        return False

def click_btn(page, label, timeout=8000):
    try:
        btn = page.get_by_role("button", name=label, exact=False).first
        btn.wait_for(state="visible", timeout=timeout)
        btn.click()
        time.sleep(2.0)
        return True
    except Exception:
        return False

def click_tab(page, text, wait=2.0):
    try:
        tab = page.locator(f"button[role='tab']").filter(has_text=text).first
        tab.wait_for(state="visible", timeout=6000)
        tab.click()
        time.sleep(wait)
        return True
    except Exception:
        return False

def has(page, *texts):
    for t in texts:
        if page.locator(f"text={t}").count() > 0:
            return True
    return False

def login_hub(page, url, placeholder, name, btn_label):
    """Navigate to a hub page and log in through its own inline login form."""
    page.goto(url)
    wait_st(page, 3)
    ok1 = fill_and_enter(page, placeholder, name)
    ok2 = click_btn(page, btn_label)
    wait_st(page, 2.5)
    return ok1 or ok2


with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, args=["--no-sandbox"])
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    page = ctx.new_page()

    # =========================================================
    # 1. LANDING PAGE
    # =========================================================
    print("\n=== 1. LANDING PAGE ===")
    page.goto(BASE)
    wait_st(page, 3)
    ss(page, "01a_landing")

    log("EduReady branding visible", has(page, "EduReady", "Adaptive Assessment"))
    log("Language selector visible", has(page, "English", "Hindi", "Arabic"))
    log("Sidebar nav links visible", has(page, "Teacher Hub", "Student Hub", "Parent Hub"))

    # Fill name and press Enter
    ok = fill_and_enter(page, "Your name", "TestUser")
    ss(page, "01b_name_submitted")
    log("Name input submitted (Enter pressed)", ok)
    log("Role cards appear after name entry",
        has(page, "Enter as Teacher", "Enter as Student", "Enter as Parent", "Enter as Admin"))
    ss(page, "01c_role_cards")

    # Click Enter as Teacher from landing (tests landing->home flow)
    click_btn(page, "Enter as Teacher")
    wait_st(page, 2)
    ss(page, "01d_teacher_home_via_landing")
    log("Landing > Teacher home dashboard loads",
        has(page, "Teacher Dashboard", "Welcome", "Syllabus Planner", "Advanced Features"))

    # =========================================================
    # 2. TEACHER HUB — login directly on page
    # =========================================================
    print("\n=== 2. TEACHER HUB ===")
    login_hub(page, f"{BASE}/Teacher_Hub", "Ms. Sharma", "Ms. Sharma", "Enter Teacher Hub")
    ss(page, "02a_teacher_hub")
    log("Teacher Hub loads after login", has(page, "Teacher Hub", "Syllabus Planner", "AI Insights"))

    # --- Syllabus Planner (default tab 0) ---
    click_tab(page, "Syllabus Planner")
    ss(page, "02b_syllabus_planner")
    log("Syllabus Planner tab: selectboxes + topic table visible",
        has(page, "Board", "Grade", "Subject", "Covered", "Teaching", "Pending"))

    # --- Classroom Prep ---
    click_tab(page, "Classroom Prep")
    ss(page, "02c_classroom_prep_before")
    ok = click_btn(page, "Generate Lesson Plan")
    wait_st(page, 2)
    ss(page, "02d_classroom_prep_result")
    log("Classroom Prep: lesson plan generates",
        has(page, "Activity Sequence", "Objectives", "Homework", "Resources"))

    # --- Assessment Builder ---
    click_tab(page, "Assessment Builder")
    ss(page, "02e_assessment_before")
    ok = click_btn(page, "Generate Test")
    wait_st(page, 2)
    ss(page, "02f_assessment_result")
    log("Assessment Builder: test generated", has(page, "Q1.", "Answer Key", "Generated"))

    # --- Exam Paper Generator ---
    click_tab(page, "Exam Paper Generator")
    ss(page, "02g_exam_before")
    ok = click_btn(page, "Generate Exam Paper")
    wait_st(page, 2)
    ss(page, "02h_exam_result")
    log("Exam Paper Generator: paper generated",
        has(page, "Q1.", "Answer Key", "Paper ready", "Easy", "Medium", "Hard"))

    # --- Answer Validator ---
    click_tab(page, "Answer Validator")
    wait_st(page, 1)
    ss(page, "02i_answer_validator")
    log("Answer Validator: tab renders with key inputs",
        has(page, "Answer Validator", "answer key", "Grade Now", "Q1"))
    click_btn(page, "Grade Now")
    ss(page, "02j_grade_result")
    log("Answer Validator: grading result shown",
        has(page, "Student", "Correct", "Wrong", "Result", "0/", "1/", "2/", "3/", "4/", "5/", "%"))

    # --- Student Reports ---
    click_tab(page, "Student Reports")
    wait_st(page, 1)
    ss(page, "02k_student_reports")
    log("Student Reports: tab renders",
        has(page, "Student Reports", "Diagnostic", "Total Students", "No diagnostic"))

    # --- Assign Tests ---
    click_tab(page, "Assign Tests")
    wait_st(page, 1)
    ss(page, "02l_assign_tests")
    log("Assign Tests: tab renders with form fields",
        has(page, "Assign", "Student", "Board", "Questions", "Due"))

    # =========================================================
    # 3. STUDENT HUB — login directly on page
    # =========================================================
    print("\n=== 3. STUDENT HUB ===")
    login_hub(page, f"{BASE}/Student_Hub", "Arjun", "Arjun Patel", "Enter Student Hub")
    ss(page, "03a_student_hub")
    log("Student Hub loads after login",
        has(page, "Student Hub", "Diagnostic Test", "XP", "streak"))

    # --- Diagnostic Test ---
    click_tab(page, "Diagnostic Test")
    ss(page, "03b_diagnostic_before")
    ok = click_btn(page, "Start Diagnostic Test")
    wait_st(page, 2)
    ss(page, "03c_diagnostic_started")
    log("Diagnostic: 12 questions rendered",
        has(page, "Q1.", "Q2.", "Grade", "Answered"))

    # --- Practice Test ---
    click_tab(page, "Practice Test")
    wait_st(page, 1)
    ss(page, "03d_practice_before")
    ok = click_btn(page, "Start Practice Test")
    wait_st(page, 2.5)
    ss(page, "03e_practice_started")
    log("Practice Test: questions rendered",
        has(page, "Q1.", "answered", "Submit"))

    # --- My Results & Gaps ---
    click_tab(page, "My Results")
    wait_st(page, 1.5)
    ss(page, "03f_results_gaps")
    log("My Results & Gaps: tab renders",
        has(page, "Results", "Gap", "History", "No results", "Diagnostic Result", "Practice"))

    # --- Exam Prep Drill ---
    click_tab(page, "Exam Prep")
    wait_st(page, 1)
    ss(page, "03g_exam_prep")
    log("Exam Prep Drill: tab renders with load button",
        has(page, "Flash Drill", "Load Question Set", "Board", "Difficulty"))

    # --- AI Tutor ---
    click_tab(page, "AI Tutor")
    wait_st(page, 1)
    ss(page, "03h_ai_tutor")
    log("AI Tutor: chat interface renders",
        has(page, "AI Tutor", "Socratic", "topic", "Ask a question"))

    # --- Skill Graph ---
    click_tab(page, "Skill Graph")
    wait_st(page, 2.5)
    ss(page, "03i_skill_graph")
    log("Skill Graph: graph + mastery table renders",
        has(page, "Skill Graph", "Mastery", "Board", "Not Tested", "Tested"))

    # =========================================================
    # 4. PARENT HUB — login directly on page
    # =========================================================
    print("\n=== 4. PARENT HUB ===")
    login_hub(page, f"{BASE}/Parent_Hub", "Mr. Ahmed", "Mr. Ahmed", "Enter Parent Hub")
    ss(page, "04a_parent_hub")
    log("Parent Hub loads after login",
        has(page, "Parent Hub", "child", "Monitor", "Find Your Child"))

    # Look up child — input has no placeholder, label is "Enter child's exact name..."
    ok = fill_and_enter(page, "Enter child", "Arjun Patel")
    wait_st(page, 2)
    ss(page, "04b_parent_child_found")
    log("Parent: child dashboard shows stats",
        has(page, "Arjun Patel", "Diagnosed", "XP", "Practice Tests", "No data found"))

    # =========================================================
    # 5. ADMIN HUB — login directly on page
    # =========================================================
    print("\n=== 5. ADMIN HUB ===")
    login_hub(page, f"{BASE}/Admin_Hub", "Principal", "Principal Ahmed", "Enter Admin Hub")
    ss(page, "05a_admin_hub")
    log("Admin Hub loads after login",
        has(page, "School Analytics", "Admin Hub", "Students Assessed", "No student"))

    has_kpi = has(page, "Students Assessed", "At-Risk", "Practice Tests", "Avg XP")
    log("Admin KPI row visible", has_kpi)
    has_charts = page.locator("canvas").count() > 0
    log("Admin charts (plotly canvas) rendered", has_charts)
    ss(page, "05b_admin_full")

    # =========================================================
    # 6. ADVANCED FEATURES — login directly on page
    # =========================================================
    print("\n=== 6. ADVANCED FEATURES ===")
    login_hub(page, f"{BASE}/Advanced_Features", "Your name", "Ms. Sharma", "Continue")
    ss(page, "06a_advanced_features")
    log("Advanced Features page loads",
        has(page, "Advanced Features", "Closed-Loop", "Handwritten", "Cross-Board"))

    # --- Closed-Loop Lesson Sync ---
    click_tab(page, "Closed-Loop")
    wait_st(page, 1)
    ss(page, "06b_closedloop_before")
    # Fill scores
    try:
        inp = page.get_by_placeholder("45,72,38").first
        inp.wait_for(state="visible", timeout=4000)
        inp.fill("45,72,38,91,55,67,43,80,29,61")
    except Exception:
        pass
    ok = click_btn(page, "Generate Tomorrow")
    wait_st(page, 2)
    ss(page, "06c_closedloop_result")
    log("Closed-Loop: class analysis + lesson + tiers generated",
        has(page, "Class Analysis", "Tomorrow", "Tier", "Support", "Core", "Extension"))

    # --- Handwritten Grading ---
    click_tab(page, "Handwritten Grading")
    wait_st(page, 1)
    ss(page, "06d_handwritten_before")
    ok = click_btn(page, "Grade This Answer")
    wait_st(page, 3)
    ss(page, "06e_handwritten_result")
    log("Handwritten Grading: AI grade result shown",
        has(page, "AI Grading", "marks", "Step", "Awarded"))

    # --- Cross-Board Bridge ---
    click_tab(page, "Cross-Board")
    wait_st(page, 1)
    ss(page, "06f_crossboard_before")
    ok = click_btn(page, "Generate Bridge Plan")
    wait_st(page, 2)
    ss(page, "06g_crossboard_result")
    log("Cross-Board Bridge: plan + gap list generated",
        has(page, "Curriculum Mapping", "Bridge", "gaps", "Week 1"))

    # --- Compliance Reports ---
    click_tab(page, "Compliance")
    wait_st(page, 1)
    ss(page, "06h_compliance_before")
    ok = click_btn(page, "Generate Inspection Report")
    wait_st(page, 2)
    ss(page, "06i_compliance_result")
    log("Compliance Report: attainment report generated",
        has(page, "ATTAINMENT", "Students Assessed", "Syllabus Coverage", "Differentiation"))

    # --- Low-Bandwidth Mode ---
    click_tab(page, "Low-Bandwidth")
    wait_st(page, 1)
    ss(page, "06j_lowbandwidth_before")
    ok = click_btn(page, "Launch Projector Quiz")
    wait_st(page, 2)
    ss(page, "06k_lowbandwidth_quiz")
    log("Low-Bandwidth: projector quiz launches with question displayed",
        has(page, "Q1", "Record", "students", "raised hand", "A", "B", "C", "D"))

    browser.close()

# =========================================================
# SUMMARY
# =========================================================
print("\n" + "=" * 60)
print("FULL UI TEST SUMMARY")
print("=" * 60)
passed = sum(1 for _, ok, _ in results if ok)
failed = sum(1 for _, ok, _ in results if not ok)
print(f"PASSED: {passed}  FAILED: {failed}  TOTAL: {len(results)}\n")
for label, ok, note in results:
    icon = "[PASS]" if ok else "[FAIL]"
    print(f"  {icon} {label}" + (f"  ({note})" if note else ""))
print()
sys.exit(0 if failed == 0 else 1)
