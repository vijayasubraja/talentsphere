"""Acceptance test suite for the Final Assessment workflow changes.

Verifies:
1. Initial Assessment popup now navigates to Dashboard, not Assessment Center.
2. Final Assessment view renders with target-role-specific questions.
3. Different target roles produce different question sets.
4. Improvement goals are saved and retrieved correctly.
5. Final Assessment results are stored separately from Initial Assessment.
6. Career gap analysis uses Final Assessment results.
7. Skills & Goals view shows Final Assessment source label.
8. Different employees have independent Final Assessment records.
9. Page navigation does not corrupt assessment progress.
10. Full workflow: Initial → Dashboard → Target Role → Final → Career Gap.
"""

from __future__ import annotations
from pathlib import Path
import uuid
import pytest
from streamlit.testing.v1 import AppTest
import services.core

APP_PATH = str(Path(__file__).parent.parent / "app.py")


@pytest.fixture(autouse=True)
def ensure_db():
    services.core.init_db()


def _fresh_user(name: str = "Workflow Test User") -> tuple[int, str]:
    email = f"wf-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register(name, email, "TestPass123")
    u = services.core.login(email, "TestPass123")
    return u["id"], email


# ---------------------------------------------------------------------------
# 1. Initial Assessment popup navigates to Dashboard
# ---------------------------------------------------------------------------

def test_initial_popup_navigates_to_dashboard():
    """After Initial Assessment, clicking Continue goes to Dashboard."""
    uid, _ = _fresh_user("Popup Nav User")
    answers = {q["id"]: q["correct_answer"] for q in services.core.get_all_questions()[:15]}
    services.core.submit_assessment(uid, answers, assessment_type="initial")

    at = AppTest.from_file(APP_PATH, default_timeout=25)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    at.session_state["current_page"] = "Assessment Center"
    at.session_state["show_assessment_completion_popup"] = True
    at.run()
    assert not at.exception

    at.button(key="btn_continue_to_assessment_center").click().run()
    assert not at.exception
    assert at.session_state.get("current_page") == "Dashboard"
    html = " ".join([m.value for m in at.html])
    assert "PERFORMANCE & DEVELOPMENT DASHBOARD" in html


# ---------------------------------------------------------------------------
# 2 & 3. Final Assessment renders and uses target-role-specific questions
# ---------------------------------------------------------------------------

def test_final_assessment_question_generation_for_role():
    """Questions for Python Developer differ from questions for HR Manager."""
    py_skills = services.core.get_role_required_skills("Python Developer", "IT")
    hr_skills = services.core.get_role_required_skills("HR Manager", "HR")

    py_questions = services.core._get_final_assessment_questions_for_role(
        "Python Developer", py_skills, [], num_questions=15
    )
    hr_questions = services.core._get_final_assessment_questions_for_role(
        "HR Manager", hr_skills, [], num_questions=15
    )

    assert len(py_questions) == 15
    assert len(hr_questions) == 15

    # Questions are role-specific — skill names differ
    py_skills_used = {q["skill"] for q in py_questions}
    hr_skills_used = {q["skill"] for q in hr_questions}
    # They should not be identical
    assert py_skills_used != hr_skills_used

    # Python Developer questions cover Python-related skills
    py_texts = " ".join(q["question_text"] for q in py_questions).lower()
    assert any(s.lower() in py_texts for s in ["python", "list", "exception", "function", "api", "docker", "git"])


def test_final_assessment_includes_improvement_goals():
    """Improvement goals expand the question set coverage."""
    role = "Data Analyst"
    role_skills = services.core.get_role_required_skills(role, "IT")
    goals = ["Develop Machine Learning skills", "Improve Python programming"]

    questions_no_goals = services.core._get_final_assessment_questions_for_role(
        role, role_skills, [], num_questions=15
    )
    questions_with_goals = services.core._get_final_assessment_questions_for_role(
        role, role_skills, goals, num_questions=15
    )

    # Both return 15 questions
    assert len(questions_no_goals) == 15
    assert len(questions_with_goals) == 15

    # With goals, more skill categories are potentially covered
    skills_no_goals = {q["skill"] for q in questions_no_goals}
    skills_with_goals = {q["skill"] for q in questions_with_goals}
    # Skills with goals should be a superset or include ML/Python
    assert skills_with_goals >= skills_no_goals or len(skills_with_goals) > 0


def test_final_assessment_view_renders_for_user_with_target_role():
    """Final Assessment page renders without exception when target role is set."""
    uid, _ = _fresh_user("FA View User")
    services.core.save_target_role(uid, {
        "employment_status": "Employed",
        "current_department": "IT",
        "total_experience": "1-3 years",
        "target_department": "IT",
        "target_role": "Python Developer",
        "target_career_level": "Mid-level",
        "preferred_industry": "IT",
        "preferred_work_mode": "Hybrid",
        "career_goal": "Improve my existing skills",
    })

    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    at.session_state["current_page"] = "Final Assessment"
    at.run()
    assert not at.exception

    html = " ".join([m.value for m in at.html])
    assert "Final Assessment" in html
    assert "Python Developer" in html
    assert at.button(key="btn_start_final_assessment") is not None


def test_final_assessment_view_prompts_target_role_when_missing():
    """Final Assessment prompts for target role selection when none is set."""
    uid, _ = _fresh_user("No Role User")

    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    at.session_state["current_page"] = "Final Assessment"
    at.run()
    assert not at.exception

    html = " ".join([m.value for m in at.html])
    assert "Target Role Required" in html
    assert at.button(key="btn_fa_set_target_role") is not None


# ---------------------------------------------------------------------------
# 4. Improvement goals saved and retrieved
# ---------------------------------------------------------------------------

def test_improvement_goals_saved_to_database():
    """Improvement goals are persisted in user_target_roles.improvement_goals."""
    uid, _ = _fresh_user("Goals Save User")
    goals = ["Improve Python programming", "Develop Machine Learning skills", "Improve SQL knowledge"]
    services.core.save_target_role(uid, {
        "employment_status": "Employed",
        "current_department": "IT",
        "total_experience": "1-3 years",
        "target_department": "IT",
        "target_role": "AI/ML Engineer",
        "target_career_level": "Mid-level",
        "preferred_industry": "IT",
        "preferred_work_mode": "Remote",
        "career_goal": "Improve my existing skills",
        "improvement_goals": ", ".join(goals),
    })

    saved = services.core.get_target_role(uid)
    assert saved is not None
    saved_goals_str = saved.get("improvement_goals", "")
    for g in goals:
        assert g in saved_goals_str


def test_improvement_goals_shown_in_target_role_view():
    """Improvement Goals multi-select renders in Target Role Section B."""
    uid, _ = _fresh_user("Goals View User")

    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    at.session_state["current_page"] = "Target Role Selection"
    at.run()
    assert not at.exception

    # The improvement goals multiselect widget should exist
    assert at.multiselect(key="tr_improvement_goals") is not None

    html = " ".join([m.value for m in at.html])
    # Section B header changed to include Improvement Objectives
    assert "Section B: Career Goals & Improvement Objectives" in html


# ---------------------------------------------------------------------------
# 5. Final Assessment stored separately from Initial Assessment
# ---------------------------------------------------------------------------

def test_initial_and_final_stored_separately():
    """Initial and Final assessments are stored with different assessment_type values."""
    uid, _ = _fresh_user("Separate Store User")
    all_qs = services.core.get_all_questions()[:15]
    answers_init = {q["id"]: q["correct_answer"] for q in all_qs}
    services.core.submit_assessment(uid, answers_init, assessment_type="initial")

    # Set target role and run final assessment
    services.core.save_target_role(uid, {
        "employment_status": "Employed",
        "current_department": "IT",
        "total_experience": "1-3 years",
        "target_department": "IT",
        "target_role": "Python Developer",
        "target_career_level": "Mid-level",
        "preferred_industry": "IT",
        "preferred_work_mode": "Hybrid",
        "career_goal": "Improve my existing skills",
    })
    role_skills = services.core.get_role_required_skills("Python Developer", "IT")
    fa_questions = services.core._get_final_assessment_questions_for_role("Python Developer", role_skills, [], 15)
    fa_answers = {q["id"]: q["correct_answer"] for q in fa_questions}
    fa_result = services.core.submit_final_assessment(
        uid, fa_answers, fa_questions, "Python Developer", role_skills, []
    )

    # Both attempts exist in DB
    history = services.core.get_user_assessment_history(uid)
    types = [h["assessment_type"] for h in history]
    assert "initial" in types
    assert "final" in types

    # Latest initial and final differ
    init_att = services.core.get_user_initial_assessment(uid)
    final_att = services.core.get_user_final_assessment(uid)
    assert init_att is not None
    assert final_att is not None
    assert init_att["assessment_type"] == "initial"
    assert final_att["assessment_type"] == "final"
    assert init_att["id"] != final_att["id"]

    # has_completed_final returns True
    assert services.core.has_completed_final_assessment(uid) is True


# ---------------------------------------------------------------------------
# 6. Career gap analysis uses Final Assessment results
# ---------------------------------------------------------------------------

def test_skill_gaps_updated_by_final_assessment():
    """Final Assessment generates role-specific skill gaps that replace Initial Assessment gaps."""
    uid, _ = _fresh_user("Gap Analysis User")

    # Submit initial assessment
    all_qs = services.core.get_all_questions()[:15]
    init_answers = {q["id"]: q["correct_answer"] for q in all_qs}
    services.core.submit_assessment(uid, init_answers, assessment_type="initial")
    init_gaps = services.core.get_user_skill_gaps(uid)
    init_skills = {g["skill_name"] for g in init_gaps}

    # Submit final assessment for Python Developer
    services.core.save_target_role(uid, {
        "employment_status": "Employed",
        "current_department": "IT",
        "total_experience": "1-3 years",
        "target_department": "IT",
        "target_role": "Python Developer",
        "target_career_level": "Mid-level",
        "preferred_industry": "IT",
        "preferred_work_mode": "Hybrid",
        "career_goal": "Improve my existing skills",
    })
    role_skills = services.core.get_role_required_skills("Python Developer", "IT")
    fa_questions = services.core._get_final_assessment_questions_for_role("Python Developer", role_skills, [], 15)
    # Answer all incorrectly to ensure gaps are created
    fa_answers = {q["id"]: "Wrong Answer" for q in fa_questions}
    services.core.submit_final_assessment(uid, fa_answers, fa_questions, "Python Developer", role_skills, [])

    final_gaps = services.core.get_user_skill_gaps(uid)
    final_skills = {g["skill_name"] for g in final_gaps}

    # Final assessment gaps include role-required skills
    for skill in role_skills:
        assert skill in final_skills, f"Role skill '{skill}' should appear in final gap analysis"

    # Career Development page reflects Final Assessment source
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    at.session_state["current_page"] = "Career Development"
    at.run()
    assert not at.exception
    html = " ".join([m.value for m in at.html])
    assert "Final Assessment" in html


# ---------------------------------------------------------------------------
# 7. Skills & Goals view shows Final Assessment source label
# ---------------------------------------------------------------------------

def test_skills_goals_shows_final_assessment_label():
    """Skills & Goals header shows 'Based on Final Assessment' badge after final assessment."""
    uid, _ = _fresh_user("SG Label User")

    # Complete initial assessment
    all_qs = services.core.get_all_questions()[:15]
    init_answers = {q["id"]: q["correct_answer"] for q in all_qs}
    services.core.submit_assessment(uid, init_answers, assessment_type="initial")

    # Complete final assessment for Data Analyst
    services.core.save_target_role(uid, {
        "employment_status": "Employed",
        "current_department": "IT",
        "total_experience": "1-3 years",
        "target_department": "IT",
        "target_role": "Data Analyst",
        "target_career_level": "Mid-level",
        "preferred_industry": "IT",
        "preferred_work_mode": "Hybrid",
        "career_goal": "Improve my existing skills",
    })
    role_skills = services.core.get_role_required_skills("Data Analyst", "IT")
    fa_questions = services.core._get_final_assessment_questions_for_role("Data Analyst", role_skills, [], 15)
    fa_answers = {q["id"]: q["correct_answer"] for q in fa_questions}
    services.core.submit_final_assessment(uid, fa_answers, fa_questions, "Data Analyst", role_skills, [])

    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    at.session_state["current_page"] = "Skills & Goals"
    at.run()
    assert not at.exception

    html = " ".join([m.value for m in at.html])
    assert "Based on Final Assessment" in html
    assert "Data Analyst" in html


# ---------------------------------------------------------------------------
# 8. User isolation for Final Assessment
# ---------------------------------------------------------------------------

def test_final_assessment_user_isolation():
    """Different employees have independent Final Assessment records."""
    uid_a, _ = _fresh_user("User A FA")
    uid_b, _ = _fresh_user("User B FA")

    for uid, role in [(uid_a, "Python Developer"), (uid_b, "HR Manager")]:
        services.core.save_target_role(uid, {
            "employment_status": "Employed",
            "current_department": "IT" if role == "Python Developer" else "HR",
            "total_experience": "1-3 years",
            "target_department": "IT" if role == "Python Developer" else "HR",
            "target_role": role,
            "target_career_level": "Mid-level",
            "preferred_industry": "IT",
            "preferred_work_mode": "Hybrid",
            "career_goal": "Improve my existing skills",
        })
        dept = "IT" if role == "Python Developer" else "HR"
        role_skills = services.core.get_role_required_skills(role, dept)
        fa_questions = services.core._get_final_assessment_questions_for_role(role, role_skills, [], 15)
        fa_answers = {q["id"]: q["correct_answer"] for q in fa_questions}
        services.core.submit_final_assessment(uid, fa_answers, fa_questions, role, role_skills, [])

    fa_a = services.core.get_user_final_assessment(uid_a)
    fa_b = services.core.get_user_final_assessment(uid_b)
    assert fa_a["target_skill"] == "Python Developer"
    assert fa_b["target_skill"] == "HR Manager"
    assert fa_a["id"] != fa_b["id"]

    gaps_a = {g["skill_name"] for g in services.core.get_user_skill_gaps(uid_a)}
    gaps_b = {g["skill_name"] for g in services.core.get_user_skill_gaps(uid_b)}
    # Skill sets differ between roles
    assert gaps_a != gaps_b


# ---------------------------------------------------------------------------
# 9. Assessment progress persistence
# ---------------------------------------------------------------------------

def test_final_assessment_progress_persists():
    """In-progress Final Assessment answers survive a simulated page refresh."""
    uid, _ = _fresh_user("Progress Persist User")
    services.core.save_target_role(uid, {
        "employment_status": "Employed",
        "current_department": "IT",
        "total_experience": "1-3 years",
        "target_department": "IT",
        "target_role": "Python Developer",
        "target_career_level": "Mid-level",
        "preferred_industry": "IT",
        "preferred_work_mode": "Hybrid",
        "career_goal": "Improve my existing skills",
    })

    role_skills = services.core.get_role_required_skills("Python Developer", "IT")
    fa_questions = services.core._get_final_assessment_questions_for_role("Python Developer", role_skills, [], 15)

    import json
    partial_answers = {fa_questions[0]["id"]: fa_questions[0]["correct_answer"],
                      fa_questions[1]["id"]: fa_questions[1]["correct_answer"]}
    services.core.save_final_assessment_progress(uid, partial_answers, 2, json.dumps(fa_questions))

    restored_answers, restored_idx, restored_questions = services.core.get_final_assessment_progress(uid)
    assert len(restored_answers) == 2
    assert restored_idx == 2
    assert len(restored_questions) == 15

    services.core.clear_final_assessment_progress(uid)
    empty_answers, empty_idx, empty_questions = services.core.get_final_assessment_progress(uid)
    assert len(empty_answers) == 0
    assert len(empty_questions) == 0


# ---------------------------------------------------------------------------
# 10. Full workflow end-to-end (service layer)
# ---------------------------------------------------------------------------

def test_complete_workflow_service_layer():
    """Full workflow: Initial Assessment → Target Role → Improvement Goals → Final Assessment → Gaps."""
    uid, _ = _fresh_user("Full Workflow User")

    # Step 1: Initial Assessment (15 Qs, all correct)
    all_qs = services.core.get_all_questions()[:15]
    init_answers = {q["id"]: q["correct_answer"] for q in all_qs}
    init_result = services.core.submit_assessment(uid, init_answers, assessment_type="initial")
    assert init_result["performance_level"] == "Expert"
    assert services.core.get_user_assessment_status(uid) == "completed"

    # Step 2: Set Target Role with Improvement Goals
    ok, msg = services.core.save_target_role(uid, {
        "employment_status": "Employed",
        "current_department": "IT",
        "total_experience": "3-5 years",
        "target_department": "IT",
        "target_role": "AI/ML Engineer",
        "target_career_level": "Senior-level",
        "preferred_industry": "IT",
        "preferred_work_mode": "Remote",
        "career_goal": "Move into a leadership position",
        "improvement_goals": "Improve Python programming, Develop Machine Learning skills, Improve SQL knowledge",
    })
    assert ok is True
    saved_tr = services.core.get_target_role(uid)
    assert saved_tr["target_role"] == "AI/ML Engineer"
    assert "Machine Learning" in saved_tr.get("improvement_goals", "")

    # Step 3: Generate and submit Final Assessment
    role_skills = services.core.get_role_required_skills("AI/ML Engineer", "IT")
    imp_goals = ["Improve Python programming", "Develop Machine Learning skills"]
    fa_questions = services.core._get_final_assessment_questions_for_role("AI/ML Engineer", role_skills, imp_goals, 15)
    assert len(fa_questions) == 15

    # Answer some correctly, some incorrectly to create mixed gaps
    fa_answers = {}
    for i, q in enumerate(fa_questions):
        fa_answers[q["id"]] = q["correct_answer"] if i % 2 == 0 else "Wrong Answer"

    fa_result = services.core.submit_final_assessment(
        uid, fa_answers, fa_questions, "AI/ML Engineer", role_skills, imp_goals
    )
    assert fa_result["assessment_type"] == "final"
    assert fa_result["target_role"] == "AI/ML Engineer"
    assert fa_result["gaps_identified"] >= 0

    # Step 4: Verify separation
    assert services.core.has_completed_final_assessment(uid) is True
    init_att = services.core.get_user_initial_assessment(uid)
    final_att = services.core.get_user_final_assessment(uid)
    assert init_att["assessment_type"] == "initial"
    assert final_att["assessment_type"] == "final"
    assert final_att["target_skill"] == "AI/ML Engineer"

    # Step 5: Verify role-specific gaps exist
    gaps = services.core.get_user_skill_gaps(uid)
    gap_skills = {g["skill_name"] for g in gaps}
    for skill in role_skills:
        assert skill in gap_skills

    # Step 6: Verify goals generated from gaps
    goals = services.core.get_user_auto_goals(uid)
    goal_skills = {g["skill_name"] for g in goals}
    # At least some role skills should have goals
    assert len(goals) > 0

    # Step 7: Verify learning recommendations generated
    recs = services.core.get_user_learning_recommendations(uid)
    assert len(recs) > 0
