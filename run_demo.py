import time, json, os
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

BASE = "http://localhost:8503"
SS_DIR = os.path.join(os.path.dirname(__file__), "demo_screenshots")
os.makedirs(SS_DIR, exist_ok=True)
log = []

def ss(page, name):
    path = os.path.join(SS_DIR, f"{name}.png")
    page.screenshot(path=path, full_page=True)
    print(f"  [screenshot] {name}.png")
    return path

def wait_st(page, timeout=15000):
    try:
        page.wait_for_selector("[data-testid='stSpinner']", timeout=3000)
        page.wait_for_selector("[data-testid='stSpinner']", state="hidden", timeout=timeout)
    except PWTimeout:
        pass
    time.sleep(0.6)

results = {}

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    page = ctx.new_page()

    # 1. Landing
    print("STEP 1: Landing page")
    page.goto(BASE, timeout=20000)
    page.wait_for_load_state("networkidle", timeout=15000)
    wait_st(page)
    ss(page, "01_landing")
    results["landing"] = "OK" if "EduReady" in page.content() else "FAIL"
    h1 = page.inner_text("h1") if page.query_selector("h1") else "none"
    print(f"  h1: {h1[:80]}")
    log.append(f"1. Landing page: {results['landing']}")

    # 2. Student Hub URL
    print("STEP 2: Navigate to Student Hub")
    page.goto(f"{BASE}/Student_Hub", timeout=15000)
    page.wait_for_load_state("networkidle", timeout=15000)
    wait_st(page)
    ss(page, "02_student_hub_login")
    has_input = page.query_selector("input[type='text']") is not None
    results["nav_student_hub"] = "OK" if has_input else "FAIL"
    print(f"  Login input visible: {has_input}")
    log.append(f"2. Student Hub login screen: {results['nav_student_hub']}")

    # 3. Login
    print("STEP 3: Login as 'Arjun Patel'")
    inp = page.query_selector("input[type='text']")
    if inp:
        inp.fill("Arjun Patel")
        time.sleep(0.3)
        btn = page.query_selector("button:has-text('Enter Student Hub')")
        if btn:
            btn.click()
            page.wait_for_load_state("networkidle", timeout=12000)
            wait_st(page)
            ss(page, "03_logged_in")
            has_tabs = page.query_selector("button[role='tab']") is not None
            results["login"] = "OK" if has_tabs else "FAIL"
            print(f"  Tabs visible: {has_tabs}")
        else:
            results["login"] = "FAIL - no button"
            print("  No 'Enter Student Hub' button found")
    else:
        results["login"] = "FAIL - no input"
    log.append(f"3. Login: {results['login']}")

    # List all tabs
    all_tabs = page.query_selector_all("button[role='tab']")
    tab_texts = [t.inner_text().strip().encode("ascii", "ignore").decode() for t in all_tabs]
    print(f"  Tabs found ({len(tab_texts)}): {tab_texts}")

    # 4. Diagnostic Test (tab 0)
    print("STEP 4: Diagnostic Test")
    if all_tabs:
        all_tabs[0].click()
        wait_st(page)
        time.sleep(0.5)
        ss(page, "04a_diag_tab")

        start_btn = page.query_selector("button:has-text('Start Diagnostic Test')")
        if start_btn:
            start_btn.click()
            wait_st(page, 20000)
            time.sleep(1)
            ss(page, "04b_diag_started")

            rgs = page.query_selector_all("[data-testid='stRadio']")
            print(f"  Radio groups: {len(rgs)}")
            for rg in rgs:
                # Use first visible label via JS scroll-into-view + click
                labels = rg.query_selector_all("label")
                if labels:
                    try:
                        page.evaluate("el => el.scrollIntoView()", labels[0])
                        page.evaluate("el => el.click()", labels[0])
                    except Exception:
                        pass
                    time.sleep(0.12)

            ss(page, "04c_diag_answered")

            sub = page.query_selector("button:has-text('Submit')")
            if sub:
                sub.click()
                wait_st(page, 20000)
                time.sleep(1.5)
                ss(page, "04d_diag_result")
                content = page.content()
                has_grade = "Grade" in content and "Level" in content
                results["diagnostic"] = "OK" if has_grade else "PARTIAL"
                print(f"  Result banner: {has_grade}")
                try:
                    banner = page.query_selector(".result-banner")
                    if banner:
                        print(f"  Banner text: {banner.inner_text()[:120]}")
                except Exception:
                    pass
            else:
                results["diagnostic"] = "FAIL - no submit"
        else:
            results["diagnostic"] = "FAIL - no start btn"
    else:
        results["diagnostic"] = "FAIL - no tabs"
    log.append(f"4. Diagnostic Test: {results['diagnostic']}")

    # Refresh tabs
    all_tabs = page.query_selector_all("button[role='tab']")

    # 5. Practice Test (tab 1)
    print("STEP 5: Practice Test")
    if len(all_tabs) > 1:
        all_tabs[1].click()
        wait_st(page)
        time.sleep(0.5)
        ss(page, "05a_practice_tab")

        start_btn = page.query_selector("button:has-text('Start Practice Test')")
        if start_btn:
            start_btn.click()
            wait_st(page, 15000)
            time.sleep(1)
            ss(page, "05b_practice_started")

            rgs = page.query_selector_all("[data-testid='stRadio']")
            print(f"  Practice radios: {len(rgs)}")
            for rg in rgs:
                labels = rg.query_selector_all("label")
                if labels:
                    try:
                        page.evaluate("el => el.scrollIntoView()", labels[0])
                        page.evaluate("el => el.click()", labels[0])
                    except Exception:
                        pass
                    time.sleep(0.1)

            sub = page.query_selector("button:has-text('Submit & See Results')")
            if sub:
                sub.click()
                wait_st(page, 15000)
                time.sleep(1)
                ss(page, "05c_practice_result")
                content = page.content()
                has_score = any(x in content for x in ["Score", "XP", "Revise"])
                results["practice"] = "OK" if has_score else "PARTIAL"
                print(f"  Score/XP visible: {has_score}")
            else:
                results["practice"] = "FAIL - no submit"
        else:
            results["practice"] = "FAIL - no start"
    else:
        results["practice"] = "FAIL - tab missing"
    log.append(f"5. Practice Test: {results['practice']}")

    all_tabs = page.query_selector_all("button[role='tab']")

    # 6. Results & Gaps (tab 2)
    print("STEP 6: Results & Gaps")
    if len(all_tabs) > 2:
        all_tabs[2].click()
        wait_st(page)
        time.sleep(1.5)
        ss(page, "06_results_gaps")
        content = page.content()
        has_diag = "Diagnostic" in content
        has_hist = "History" in content or "Practice" in content
        results["results_gaps"] = "OK" if (has_diag or has_hist) else "FAIL"
        print(f"  Diag: {has_diag}, History: {has_hist}")
    else:
        results["results_gaps"] = "FAIL - tab missing"
    log.append(f"6. Results & Gaps: {results['results_gaps']}")

    all_tabs = page.query_selector_all("button[role='tab']")

    # 7. Exam Prep Drill (tab 3)
    print("STEP 7: Exam Prep Drill")
    if len(all_tabs) > 3:
        all_tabs[3].click()
        wait_st(page)
        time.sleep(0.5)
        ss(page, "07a_exam_prep_tab")

        load_btn = page.query_selector("button:has-text('Load Question Set')")
        if load_btn:
            load_btn.click()
            wait_st(page, 15000)
            time.sleep(1)
            ss(page, "07b_exam_loaded")

            reveal = page.query_selector("button:has-text('Reveal Answer')")
            if reveal:
                reveal.click()
                wait_st(page)
                time.sleep(0.5)
                ss(page, "07c_revealed")
                got = page.query_selector("button:has-text('Got it right')")
                if got:
                    got.click()
                    wait_st(page)
                    ss(page, "07d_next_q")
                    results["exam_prep"] = "OK"
                else:
                    results["exam_prep"] = "PARTIAL - no got-right btn"
            else:
                content = page.content()
                results["exam_prep"] = "PARTIAL - no questions" if "No questions" in content else "PARTIAL - no reveal"
        else:
            results["exam_prep"] = "FAIL - no load btn"
    else:
        results["exam_prep"] = "FAIL - tab missing"
    log.append(f"7. Exam Prep: {results['exam_prep']}")

    all_tabs = page.query_selector_all("button[role='tab']")

    # 8. AI Tutor (tab 4)
    print("STEP 8: AI Tutor")
    if len(all_tabs) > 4:
        all_tabs[4].click()
        wait_st(page)
        time.sleep(0.5)
        ss(page, "08a_ai_tutor")

        textarea = page.query_selector("textarea")
        if textarea:
            textarea.fill("What is the Pythagorean theorem?")
            textarea.press("Enter")
            wait_st(page, 20000)
            time.sleep(2)
            ss(page, "08b_ai_tutor_response")
            content = page.content()
            has_resp = any(x in content.lower() for x in ["question", "good question", "theorem", "triangle", "pythagor"])
            results["ai_tutor"] = "OK" if has_resp else "PARTIAL"
            print(f"  Response visible: {has_resp}")
        else:
            results["ai_tutor"] = "FAIL - no textarea"
            print("  No textarea found")
    else:
        results["ai_tutor"] = "FAIL - tab missing"
    log.append(f"8. AI Tutor: {results['ai_tutor']}")

    all_tabs = page.query_selector_all("button[role='tab']")

    # 9. Skill Graph (tab 5)
    print("STEP 9: Skill Graph")
    if len(all_tabs) > 5:
        all_tabs[5].click()
        wait_st(page)
        time.sleep(2.5)
        ss(page, "09_skill_graph")
        has_plotly = page.query_selector(".js-plotly-plot") is not None
        has_df = page.query_selector("[data-testid='stDataFrame']") is not None
        results["skill_graph"] = "OK" if (has_plotly or has_df) else "PARTIAL"
        print(f"  Plotly: {has_plotly}, DataFrame: {has_df}")
    else:
        results["skill_graph"] = "FAIL - tab missing"
    log.append(f"9. Skill Graph: {results['skill_graph']}")

    # 10. Sidebar XP
    print("STEP 10: Sidebar XP/level")
    ss(page, "10_final_state")
    sidebar = page.query_selector("[data-testid='stSidebar']")
    sb_text = sidebar.inner_text() if sidebar else ""
    has_xp = "XP" in sb_text
    has_lvl = any(lvl in sb_text for lvl in ["Beginner", "Learner", "Scholar", "Expert", "Master"])
    results["sidebar_xp"] = "OK" if (has_xp and has_lvl) else "PARTIAL"
    print(f"  XP: {has_xp}, Level: {has_lvl}")
    print(f"  Sidebar excerpt: {sb_text[:200]}")
    log.append(f"10. Sidebar XP/level: {results['sidebar_xp']}")

    browser.close()

print("\n" + "=" * 55)
print("SUMMARY")
print("=" * 55)
for line in log:
    status = "OK" if "OK" in line else ("PARTIAL" if "PARTIAL" in line else "FAIL")
    icon = {"OK": "OK", "PARTIAL": "PARTIAL", "FAIL": "FAIL"}.get(status, "?")
    print(f"  {icon:8s} {line}")

print(f"\nScreenshots: {SS_DIR}")
print(f"\nFull results: {json.dumps(results, indent=2)}")
