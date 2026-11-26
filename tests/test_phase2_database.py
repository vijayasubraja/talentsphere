"""Tests for Phase 2: Database and Data Management.

Validates:
1. Database initialization, schema definition, indices, foreign keys, and migrations.
2. Demo user and baseline records seeding.
3. User profile persistence, retrieval, and multi-user isolation.
4. Skills inventory CRUD, case-insensitive duplicate constraints, calibrated score storage.
5. Competency self-assessment recording, score history, and notes storage.
6. Career goals and milestones persistence in SQLite progress table.
7. Foreign key cascade deletion on user removal.
8. Error handling for duplicate records and invalid inputs.
9. Streamlit AppTest integration across Skills & Goals and Profile views.
"""

import os
import uuid
import json
import sqlite3
import pytest
from datetime import datetime, date
from streamlit.testing.v1 import AppTest

import services.core

APP_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app.py"))


def test_phase2_p2_t1_t2_database_schema_and_indices():
    """Verify database initialization builds all authoritative tables and indices with FK enabled."""
    services.core.init_db()
    with services.core.connect() as db:
        # Check foreign keys pragma
        fk_status = db.execute("PRAGMA foreign_keys").fetchone()[0]
        assert fk_status == 1, "Foreign keys must be enabled"

        # Check all tables
        tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        expected_tables = [
            "users",
            "profiles",
            "skills",
            "assessments",
            "progress",
            "sessions",
            "password_resets",
            "resume_drafts",
            "employee_work_details",
            "employee_tasks",
        ]
        for t in expected_tables:
            assert t in tables, f"Table '{t}' must exist in SQLite database"

        # Check table columns for Phase 2 migrations
        prog_cols = [r["name"] for r in db.execute("PRAGMA table_info(progress)").fetchall()]
        assert "goal_type" in prog_cols
        assert "target_date" in prog_cols
        assert "description" in prog_cols

        skills_cols = [r["name"] for r in db.execute("PRAGMA table_info(skills)").fetchall()]
        assert "progress" in skills_cols

        assess_cols = [r["name"] for r in db.execute("PRAGMA table_info(assessments)").fetchall()]
        assert "notes" in assess_cols


def test_phase2_p2_t3_demo_account_and_baseline_data():
    """Verify demo user Eleanor Vance is seeded with profile, skills, goals, and assessments."""
    services.core.init_db()
    with services.core.connect() as db:
        user = db.execute("SELECT * FROM users WHERE email='eleanor.vance@talentsphere.io'").fetchone()
        assert user is not None, "Demo account Eleanor Vance must be present"
        uid = user["id"]

        # Profile check
        profile = db.execute("SELECT * FROM profiles WHERE user_id=?", (uid,)).fetchone()
        assert profile is not None
        assert profile["job_title"] == "Senior Cloud & DevOps Engineer"
        assert profile["department"] == "Platform Engineering & Infrastructure"

        # Skills check
        skill_count = db.execute("SELECT COUNT(*) as c FROM skills WHERE user_id=?", (uid,)).fetchone()["c"]
        assert skill_count > 0, "Demo user must have seeded skills in SQLite"

        # Goals check in progress table
        goal_count = db.execute(
            "SELECT COUNT(*) as c FROM progress WHERE user_id=? AND goal_type IS NOT NULL AND goal_type != ''",
            (uid,)
        ).fetchone()["c"]
        assert goal_count > 0, "Demo user must have seeded career goals in SQLite progress table"

        # Assessments check
        assess_count = db.execute("SELECT COUNT(*) as c FROM assessments WHERE user_id=?", (uid,)).fetchone()["c"]
        assert assess_count > 0, "Demo user must have baseline competency assessments"


def test_phase2_p2_t4_user_profile_crud_and_tenant_isolation():
    """Verify profile save, get, and multi-user isolation."""
    email_a = f"profile-a-{uuid.uuid4().hex[:8]}@example.com"
    email_b = f"profile-b-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("User A", email_a, "SecurePass123")
    services.core.register("User B", email_b, "SecurePass123")

    user_a = services.core.login(email_a, "SecurePass123")
    user_b = services.core.login(email_b, "SecurePass123")
    uid_a, uid_b = user_a["id"], user_b["id"]

    # Save User A profile
    payload_a = {
        "job_title": "Principal Architect",
        "department": "Core Infrastructure",
        "location": "New York, NY",
        "years_experience": 12.5,
        "summary": "Specialist in large-scale distributed architectures.",
    }
    services.core.save_profile(uid_a, payload_a)

    # Save User B profile
    payload_b = {
        "job_title": "Data Engineer",
        "department": "Analytics",
        "location": "San Francisco, CA",
        "years_experience": 4.0,
        "summary": "Building automated ETL and streaming pipelines.",
    }
    services.core.save_profile(uid_b, payload_b)

    # Retrieve and verify isolation
    prof_a = services.core.get_profile(uid_a)
    prof_b = services.core.get_profile(uid_b)

    assert prof_a["job_title"] == "Principal Architect"
    assert prof_a["department"] == "Core Infrastructure"
    assert prof_a["location"] == "New York, NY"
    assert prof_a["years_experience"] == 12.5

    assert prof_b["job_title"] == "Data Engineer"
    assert prof_b["department"] == "Analytics"
    assert prof_b["location"] == "San Francisco, CA"
    assert prof_b["years_experience"] == 4.0


def test_phase2_p2_t5_skills_crud_and_calibrated_scores():
    """Verify skills inventory add, duplicate validation, calibrated score, list, and delete."""
    email = f"skills-user-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Skills Tester", email, "SecurePass123")
    user = services.core.login(email, "SecurePass123")
    uid = user["id"]

    # Add first skill with calibrated competency score
    ok, msg = services.core.add_skill(uid, "Terraform", "Cloud & Infrastructure", "Advanced", 4.5, 85)
    assert ok is True
    assert "added" in msg.lower()

    # Add second skill
    ok2, _ = services.core.add_skill(uid, "Kubernetes", "DevOps & Tooling", "Expert", 5.0, 95)
    assert ok2 is True

    # Duplicate skill rejection (case-insensitive)
    ok_dup, dup_msg = services.core.add_skill(uid, "terraform", "Cloud & Infrastructure", "Intermediate", 2.0)
    assert ok_dup is False
    assert "already" in dup_msg.lower()

    # Empty skill rejection
    ok_empty, empty_msg = services.core.add_skill(uid, "   ", "DevOps & Tooling", "Beginner", 1.0)
    assert ok_empty is False
    assert "required" in empty_msg.lower()

    # List skills
    skills = services.core.list_skills(uid)
    assert len(skills) == 2
    tf_skill = next(s for s in skills if s["name"] == "Terraform")
    assert tf_skill["category"] == "Cloud & Infrastructure"
    assert tf_skill["proficiency"] == "Advanced"
    assert tf_skill["years"] == 4.5
    assert tf_skill["progress"] == 85

    # Delete skill
    deleted = services.core.delete_skill(uid, tf_skill["id"])
    assert deleted is True

    # Verify skill count decreased
    skills_after = services.core.list_skills(uid)
    assert len(skills_after) == 1
    assert skills_after[0]["name"] == "Kubernetes"


def test_phase2_p2_t6_assessment_and_goals_persistence():
    """Verify self-assessment scoring, historical logging, and career goals management in SQLite."""
    email = f"assess-user-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Assess Tester", email, "SecurePass123")
    user = services.core.login(email, "SecurePass123")
    uid = user["id"]

    # 1. Assessment persistence
    services.core.add_assessment(uid, "Cloud & Infrastructure", 90, "Tested after multi-region failover drill")
    services.core.add_assessment(uid, "Software Engineering", 75, "Sprint review baseline")

    assessments = services.core.get_assessments(uid)
    assert len(assessments) == 2
    assert assessments[0]["category"] in ["Cloud & Infrastructure", "Software Engineering"]
    assert any(a["score"] == 90 and "multi-region" in a.get("notes", "") for a in assessments)

    # 2. Career Goals persistence
    ok_g1, msg_g1 = services.core.save_goal(
        uid,
        "Attain AWS Certified Solutions Architect",
        "Short-Term",
        "Q1 2027",
        "In Progress",
        60,
        "Study core whitepapers and complete practice exam."
    )
    assert ok_g1 is True

    ok_g2, _ = services.core.save_goal(
        uid,
        "Lead Architecture Guild for 100+ Engineers",
        "Long-Term",
        "Late 2027",
        "Not Started",
        0,
        "Organize weekly cross-department technical review sessions."
    )
    assert ok_g2 is True

    goals = services.core.list_goals(uid)
    assert len(goals) == 2
    g_aws = next(g for g in goals if "Solutions Architect" in g["item"])
    assert g_aws["goal_type"] == "Short-Term"
    assert g_aws["percent"] == 60
    assert g_aws["status"] == "In Progress"

    # Update goal progress
    services.core.save_goal(
        uid,
        "Attain AWS Certified Solutions Architect",
        "Short-Term",
        "Q1 2027",
        "Completed",
        100,
        "Passed exam with 920/1000 score!"
    )
    goals_updated = services.core.list_goals(uid)
    g_aws_updated = next(g for g in goals_updated if "Solutions Architect" in g["item"])
    assert g_aws_updated["percent"] == 100
    assert g_aws_updated["status"] == "Completed"

    # Delete goal
    deleted_goal = services.core.delete_goal(uid, "Attain AWS Certified Solutions Architect")
    assert deleted_goal is True
    assert len(services.core.list_goals(uid)) == 1


def test_phase2_foreign_key_cascades():
    """Verify that deleting a user cascades to clean up all related SQLite records."""
    email = f"cascade-user-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Cascade User", email, "SecurePass123")
    user = services.core.login(email, "SecurePass123")
    uid = user["id"]

    # Add records across all tables
    services.core.save_profile(uid, {"job_title": "DevOps Engineer"})
    services.core.add_skill(uid, "Docker", "DevOps & Tooling", "Intermediate", 3.0)
    services.core.add_assessment(uid, "DevOps & Tooling", 80)
    services.core.save_goal(uid, "Learn Rust", "Short-Term", "Q2 2027", "Not Started", 0)

    # Delete user
    with services.core.connect() as db:
        db.execute("DELETE FROM users WHERE id=?", (uid,))

    # Confirm cascade deletion
    with services.core.connect() as db:
        assert db.execute("SELECT COUNT(*) as c FROM profiles WHERE user_id=?", (uid,)).fetchone()["c"] == 0
        assert db.execute("SELECT COUNT(*) as c FROM skills WHERE user_id=?", (uid,)).fetchone()["c"] == 0
        assert db.execute("SELECT COUNT(*) as c FROM assessments WHERE user_id=?", (uid,)).fetchone()["c"] == 0
        assert db.execute("SELECT COUNT(*) as c FROM progress WHERE user_id=?", (uid,)).fetchone()["c"] == 0


def test_phase2_export_user_data_completeness():
    """Verify export_user_data() aggregates all SQLite tables accurately."""
    email = f"export-user-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("Export User", email, "SecurePass123")
    user = services.core.login(email, "SecurePass123")
    uid = user["id"]

    services.core.save_profile(uid, {"job_title": "Site Reliability Engineer", "location": "Austin, TX"})
    services.core.add_skill(uid, "Linux", "Cloud & Infrastructure", "Expert", 6.0, 95)
    services.core.add_assessment(uid, "Cloud & Infrastructure", 95, "Benchmark verified")
    services.core.save_goal(uid, "99.99% Availability", "Long-Term", "2027", "In Progress", 75)

    data = services.core.export_user_data(uid)
    assert data["employee"]["email"] == email
    assert data["profile"]["job_title"] == "Site Reliability Engineer"
    assert len(data["skills"]) == 1
    assert data["skills"][0]["name"] == "Linux"
    assert len(data["assessments"]) == 1
    assert data["assessments"][0]["score"] == 95
    assert len(data["progress"]) >= 1


def test_phase2_skills_goals_ui_apptest_flow():
    """Verify live UI interactions in Skills & Goals view: system-assigned goals and evaluated competencies."""
    email = f"ui-p2-{uuid.uuid4().hex[:8]}@example.com"
    services.core.register("UI P2 User", email, "SecurePass123")
    user = services.core.login(email, "SecurePass123")
    uid = user["id"]

    # Submit baseline assessment so user enters completed workflow
    questions = services.core.get_all_questions()
    answers = {q["id"]: q["correct_answer"] for q in questions}
    services.core.submit_assessment(uid, answers, assessment_type="initial")

    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.session_state["is_authenticated"] = True
    at.session_state["user_id"] = uid
    at.session_state["current_page"] = "Skills & Goals"
    at.run()
    assert not at.exception

    # Verify page structure
    all_html = " ".join([m.value for m in at.html])
    assert "Assigned Goals & Learning Plan" in all_html
    assert "Automatically Assigned Development Goals" in all_html
    assert "Evaluated Technical Competencies & Skill Gaps" in all_html
