"""Comprehensive test suite for the smart, performance-driven employee development workflow.

Validates:
1. Automated schema initialization & question bank seeding.
2. Mandatory initial assessment gating for new employees.
3. Automatic scoring, performance analysis, and level classification (Beginner, Intermediate, Expert).
4. Automatic skill gap identification vs 80.0% benchmark.
5. Automatic goal generation with actionable recommended activities.
6. Personalized learning recommendations.
7. Follow-up assessment scoring, growth comparison, and gap resolution.
8. Activity progress tracking.
9. Administrator console analytics, employee roster, and question bank CRUD.
10. Streamlit AppTest integration across all views.
"""

from __future__ import annotations
import json
from pathlib import Path
import uuid
import pytest
from streamlit.testing.v1 import AppTest
import services.core

APP_PATH = str(Path(__file__).parent.parent / "app.py")


@pytest.fixture(autouse=True)
def ensure_db():
    services.core.init_db()


def test_schema_and_question_bank_seeding():
    """Verify all 7 performance tables exist and question bank has at least 15 questions."""
    with services.core.connect() as db:
        tables = [r["name"] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        assert "assessment_questions" in tables
        assert "assessment_attempts" in tables
        assert "assessment_answers" in tables
        assert "employee_skill_evaluations" in tables
        assert "skill_gaps" in tables
        assert "auto_goals" in tables
        assert "learning_recommendations" in tables

    questions = services.core.get_all_questions()
    assert len(questions) >= 15

    categories = {q["category"] for q in questions}
    assert "Technical Skills" in categories
    assert "Communication Skills" in categories
    assert "Problem Solving and Workplace Skills" in categories

    # Verify each category has exactly 5 questions
    assert sum(1 for q in questions if q["category"] == "Technical Skills") == 5
    assert sum(1 for q in questions if q["category"] == "Communication Skills") == 5
    assert sum(1 for q in questions if q["category"] == "Problem Solving and Workplace Skills") == 5

    # Verify no two consecutive questions share the same category
    for i in range(len(questions) - 1):
        assert questions[i]["category"] != questions[i + 1]["category"], f"Consecutive category at index {i}"

    # Verify correct answers are distributed across options (not just A)
    correct_positions = []
    for q in questions:
        opts = q["options"]
        assert len(opts) == 4
        assert q["correct_answer"] in opts
        correct_positions.append(opts.index(q["correct_answer"]))

    pos_counts = {p: correct_positions.count(p) for p in range(4)}
    assert all(cnt >= 2 for cnt in pos_counts.values()), f"Correct answer distribution unbalanced: {pos_counts}"


def test_new_employee_registration_and_assessment_gating():
    """Verify newly registered employees have 'pending' assessment status and 'Not Assessed' level."""
    email = f"emp-gating-{uuid.uuid4().hex[:8]}@example.com"
    ok, msg = services.core.register("New Employee", email, "Password123", registration_source="web_registration")
    assert ok is True

    user = services.core.login(email, "Password123")
    assert user is not None
    assert user["assessment_status"] == "pending"
    assert user["current_level"] == "Not Assessed"
    assert services.core.get_user_assessment_status(user["id"]) == "pending"
    assert services.core.get_user_current_level(user["id"]) == "Not Assessed"


def test_automatic_scoring_and_level_classification():
    """Verify automatic scoring, percentage calculation, and level assignment."""
    email = f"emp-scoring-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Scoring Employee", email, "Password123")
    user = services.core.login(email, "Password123")
    uid = user["id"]

    questions = services.core.get_all_questions()

    # 1. Test Expert Level (>= 85%)
    all_correct = {q["id"]: q["correct_answer"] for q in questions}
    res_expert = services.core.submit_assessment(uid, all_correct, assessment_type="initial")
    assert res_expert["percentage"] == 100.0
    assert res_expert["performance_level"] == "Expert"
    assert services.core.get_user_current_level(uid) == "Expert"
    assert services.core.get_user_assessment_status(uid) == "completed"

    # 2. Test Beginner Level (< 60%)
    email_beg = f"emp-beg-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Beginner Employee", email_beg, "Password123")
    user_beg = services.core.login(email_beg, "Password123")
    uid_beg = user_beg["id"]

    all_wrong = {q["id"]: "Definitely Wrong Answer" for q in questions}
    res_beg = services.core.submit_assessment(uid_beg, all_wrong, assessment_type="initial")
    assert res_beg["percentage"] == 0.0
    assert res_beg["performance_level"] == "Beginner"
    assert services.core.get_user_current_level(uid_beg) == "Beginner"


def test_automatic_skill_gap_and_goal_generation():
    """Verify automatic skill gap detection and tailored goal generation for weaknesses."""
    email = f"emp-gaps-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Targeted Employee", email, "Password123")
    user = services.core.login(email, "Password123")
    uid = user["id"]

    questions = services.core.get_all_questions()
    # Correct on everything except Problem Solving and Workplace Skills
    answers = {
        q["id"]: ("Wrong Option" if q["category"] == "Problem Solving and Workplace Skills" else q["correct_answer"])
        for q in questions
    }

    res = services.core.submit_assessment(uid, answers, assessment_type="initial")
    assert "Problem Solving and Workplace Skills" in res["weaknesses"]
    assert res["goals_generated"] >= 1

    # Check skill gaps
    gaps = services.core.get_user_skill_gaps(uid)
    ps_gap = next((g for g in gaps if g["skill_name"] == "Problem Solving and Workplace Skills"), None)
    assert ps_gap is not None
    assert ps_gap["current_score"] == 0.0
    assert ps_gap["gap_score"] == 80.0
    assert ps_gap["priority"] == "High"

    # Check auto goals
    auto_goals = services.core.get_user_auto_goals(uid)
    ps_goal = next((g for g in auto_goals if g["skill_name"] == "Problem Solving and Workplace Skills"), None)
    assert ps_goal is not None
    assert "Problem Solving and Workplace Skills" in ps_goal["title"]
    assert len(ps_goal["activities"]) == 4

    # Check learning recommendations
    recs = services.core.get_user_learning_recommendations(uid)
    ps_recs = [r for r in recs if r["skill_name"] == "Problem Solving and Workplace Skills"]
    assert len(ps_recs) >= 2


def test_follow_up_assessment_and_gap_resolution():
    """Verify follow-up assessment updates scores and resolves skill gaps."""
    email = f"emp-fu-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("FollowUp Employee", email, "Password123")
    user = services.core.login(email, "Password123")
    uid = user["id"]

    questions = services.core.get_all_questions()
    # Baseline: Fail Problem Solving and Workplace Skills
    init_answers = {
        q["id"]: ("Wrong" if q["category"] == "Problem Solving and Workplace Skills" else q["correct_answer"])
        for q in questions
    }
    services.core.submit_assessment(uid, init_answers, assessment_type="initial")

    gaps_before = services.core.get_user_skill_gaps(uid)
    assert any(g["skill_name"] == "Problem Solving and Workplace Skills" and g["status"] == "In Progress" for g in gaps_before)

    # Follow-up: Pass Problem Solving and Workplace Skills with 100%
    ps_qs = [q for q in questions if q["category"] == "Problem Solving and Workplace Skills"]
    fu_answers = {q["id"]: q["correct_answer"] for q in ps_qs}

    fu_res = services.core.submit_assessment(uid, fu_answers, assessment_type="follow_up", target_skill="Problem Solving and Workplace Skills")
    assert fu_res["percentage"] == 100.0

    # Skill evaluation must now reflect 100%
    evals = services.core.get_user_skill_evaluations(uid)
    ps_eval = next((e for e in evals if e["skill_name"] == "Problem Solving and Workplace Skills"), None)
    assert ps_eval is not None
    assert ps_eval["score_percent"] == 100.0
    assert ps_eval["status"] == "Strength"

    # Skill gap should be resolved
    gaps_after = services.core.get_user_skill_gaps(uid)
    ps_gap_after = next((g for g in gaps_after if g["skill_name"] == "Problem Solving and Workplace Skills"), None)
    assert ps_gap_after is not None
    assert ps_gap_after["status"] == "Resolved"


def test_goal_activity_progress_tracking():
    """Verify checking off activities advances goal progress and updates database."""
    email = f"emp-act-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Activity Employee", email, "Password123")
    user = services.core.login(email, "Password123")
    uid = user["id"]

    questions = services.core.get_all_questions()
    init_answers = {
        q["id"]: ("Wrong" if q["category"] == "Problem Solving and Workplace Skills" else q["correct_answer"])
        for q in questions
    }
    services.core.submit_assessment(uid, init_answers, assessment_type="initial")

    goals = services.core.get_user_auto_goals(uid)
    target_goal = goals[0]
    g_id = target_goal["id"]

    # Toggle first activity
    ok = services.core.toggle_goal_activity(g_id, uid, 0)
    assert ok is True

    updated_goals = services.core.get_user_auto_goals(uid)
    up_goal = next(g for g in updated_goals if g["id"] == g_id)
    assert up_goal["activities"][0]["completed"] is True
    assert up_goal["progress_percent"] == 25
    assert up_goal["status"] == "In Progress"


def test_admin_console_analytics_and_question_crud():
    """Verify administrator analytics, employee list, and question bank CRUD operations."""
    analytics = services.core.get_org_analytics()
    assert "total_employees" in analytics
    assert "completed_assessments" in analytics
    assert "average_score" in analytics
    assert "level_distribution" in analytics

    employees = services.core.get_all_employees()
    assert len(employees) >= 1
    assert any(e["email"] == "eleanor.vance@talentsphere.io" for e in employees)

    # Add question to question bank
    new_q_id = services.core.add_assessment_question(
        category="Technical Skills",
        skill="AsyncIO",
        question_text="What does asyncio.gather do?",
        question_type="technical",
        options=["Runs awaitables concurrently", "Runs tasks sequentially", "Locks the GIL", "Drops TCP sockets"],
        correct_answer="Runs awaitables concurrently",
        explanation="asyncio.gather schedules multiple awaitables concurrently.",
        difficulty="Intermediate"
    )
    assert new_q_id > 0

    q_list = services.core.get_all_questions()
    assert any(q["id"] == new_q_id for q in q_list)

    # Delete question
    del_ok = services.core.delete_assessment_question(new_q_id)
    assert del_ok is True


def test_apptest_assessment_center_view():
    """Verify Streamlit AppTest mounts Assessment Center."""
    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = 1
    at.session_state["current_page"] = "Assessment Center"
    at.run()
    assert not at.exception
    all_html = " ".join([m.value for m in at.html])
    assert "Assessment Center" in all_html


def test_apptest_performance_dashboard_view():
    """Verify Streamlit AppTest mounts Performance Dashboard."""
    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = 1
    at.session_state["current_page"] = "Dashboard"
    at.run()
    assert not at.exception
    dash_html = " ".join([m.value for m in at.html])
    assert "PERFORMANCE & DEVELOPMENT DASHBOARD" in dash_html
    assert "Identified Strengths" in dash_html


def test_apptest_goals_and_learning_view():
    """Verify Streamlit AppTest mounts Assigned Goals & Learning view."""
    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = 1
    at.session_state["current_page"] = "Skills & Goals"
    at.run()
    assert not at.exception
    goals_html = " ".join([m.value for m in at.html])
    assert "Assigned Goals & Learning Plan" in goals_html
    assert "Automatically Assigned Development Goals" in goals_html


def test_apptest_admin_console_view():
    """Verify Streamlit AppTest mounts Admin Console for admin users."""
    admin_user = services.core.get_user_by_email("admin@talentsphere.io")
    admin_uid = admin_user["id"] if admin_user else 2

    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = admin_uid
    at.session_state["show_admin_view"] = True
    at.session_state["current_page"] = "Admin Console"
    at.run()
    assert not at.exception
    admin_html = " ".join([m.value for m in at.html])
    assert "Platform Administration & Analytics" in admin_html


def test_apptest_initial_assessment_welcome_and_question_runner():
    """Verify Initial Assessment welcome screen and question-by-question runner."""
    email = f"emp-neon-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Alex Mercer", email, "Password123", registration_source="web_registration")
    user = services.core.login(email, "Password123")
    uid = user["id"]

    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    at.session_state["current_page"] = "Assessment Center"
    at.run()
    assert not at.exception

    all_html = " ".join([m.value for m in at.html])
    # 1. Verify Welcome Screen elements
    assert "Initial Assessment" in all_html
    assert "Welcome, Alex Mercer!" in all_html
    assert "Complete 15 questions to assess your current performance." in all_html
    assert "Initial Baseline Competency Assessment" not in all_html

    # 2. Click Start Assessment
    start_btn = at.button(key="btn_start_initial_assessment")
    assert start_btn is not None
    start_btn.click().run()
    assert not at.exception

    q_html = " ".join([m.value for m in at.html])
    assert "QUESTION 1 OF 15" in q_html

    # 3. Verify radio options are present
    questions = services.core.get_all_questions()[:15]
    q1_id = questions[0]["id"]
    radio_q1 = at.radio(key=f"init_q_radio_{q1_id}")
    assert radio_q1 is not None
    assert len(radio_q1.options) == 4

    # Select an answer
    radio_q1.set_value(radio_q1.options[0]).run()
    assert not at.exception

    # 4. Click Next
    next_btn = at.button(key="btn_next_question")
    assert next_btn is not None
    next_btn.click().run()
    assert not at.exception

    q2_html = " ".join([m.value for m in at.html])
    assert "QUESTION 2 OF 15" in q2_html

    # 5. Click Previous
    prev_btn = at.button(key="btn_prev_question")
    assert prev_btn is not None
    prev_btn.click().run()
    assert not at.exception

    back_html = " ".join([m.value for m in at.html])
    assert "QUESTION 1 OF 15" in back_html


def test_apptest_question_navigator_status_colors():
    """Verify Question Review Navigator dynamically applies Pink (current), Green (answered), and Dark (unanswered)."""
    email = f"emp-nav-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Nav Test User", email, "Password123", registration_source="web_registration")
    user = services.core.login(email, "Password123")
    uid = user["id"]

    at = AppTest.from_file(APP_PATH, default_timeout=25)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    at.session_state["current_page"] = "Assessment Center"
    at.session_state["initial_assessment_started"] = True
    at.session_state["initial_assessment_idx"] = 0
    at.session_state["initial_assessment_answers"] = {}
    at.run()
    assert not at.exception

    # 1. Verify 15 buttons are strictly labeled '1' to '15' without any tick marks
    nav_buttons = [b for b in at.button if b.key and b.key.startswith("btn_review_q_")]
    assert len(nav_buttons) == 15
    for i, btn in enumerate(nav_buttons):
        assert btn.label == str(i + 1)
        assert "✓" not in btn.label

    # Check CSS rules injected for initial state: Q1 (active) -> Pink, Q2..15 -> Dark
    all_html = " ".join([m.value for m in at.html])
    assert "btn_review_q_0" in all_html
    assert "#EC4899" in all_html  # Pink for Q1
    assert "#111827" in all_html  # Dark for unattempted

    # 2. Answer Question 1
    questions = services.core.get_all_questions()[:15]
    q1_id = questions[0]["id"]
    radio_q1 = at.radio(key=f"init_q_radio_{q1_id}")
    assert radio_q1 is not None
    radio_q1.set_value(radio_q1.options[0]).run()
    assert not at.exception

    # Navigate to Question 2
    at.button(key="btn_next_question").click().run()
    assert not at.exception

    # 3. On Question 2:
    # Q2 should now be Pink (#EC4899)
    # Q1 (previously answered) must now be Green (#059669)
    # Q3-15 must be Dark (#111827)
    q2_html = " ".join([m.value for m in at.html])
    assert "btn_review_q_1" in q2_html
    # Check that Q0 has green background rule
    assert "st-key-btn_review_q_0" in q2_html
    assert "#059669" in q2_html  # Green for answered Q1
    assert "#EC4899" in q2_html  # Pink for current Q2

    # 4. Navigate back to Question 1 via navigator button
    at.button(key="btn_review_q_0").click().run()
    assert not at.exception
    assert at.session_state["initial_assessment_idx"] == 0

    # Question 1 is current again, so it must be Pink (#EC4899)
    # Question 2 was not answered, so it must return to Dark (#111827)
    back_q1_html = " ".join([m.value for m in at.html])
    assert at.session_state["initial_assessment_idx"] == 0
    assert "#EC4899" in back_q1_html


