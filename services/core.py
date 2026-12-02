"""Local-first career platform logic and SQLite persistence."""
from __future__ import annotations

import hashlib
import hmac
import io
import json
import logging
import os
import re
import secrets
import smtplib
import sqlite3
from datetime import date, datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

try:
    from docx import Document
except ImportError:
    Document = None

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.getenv("DATABASE_PATH", BASE_DIR / "data" / "talentsphere.db"))
ROLE_CATALOG: dict[str, dict[str, Any]] = {
    "Senior Software Engineer": {"skills": {"Python": 4, "System Design": 3, "SQL": 3, "Cloud": 2, "Communication": 3}, "experience": 4, "department": "Engineering", "criteria": "Owns technical design, mentors peers, and delivers reliable systems."},
    "Technical Lead": {"skills": {"System Design": 4, "Python": 4, "Leadership": 4, "Cloud": 3, "Communication": 4}, "experience": 6, "department": "Engineering", "criteria": "Leads delivery, architecture decisions, and team development."},
    "Engineering Manager": {"skills": {"Leadership": 4, "Communication": 4, "Project Management": 3, "System Design": 3}, "experience": 7, "department": "Engineering", "criteria": "Builds teams, sets direction, and improves delivery outcomes."},
    "Data Analyst": {"skills": {"SQL": 3, "Python": 2, "Data Visualization": 3, "Communication": 3}, "experience": 1, "department": "Analytics", "criteria": "Produces trusted analysis and communicates actionable insights."},
    "Senior Data Analyst": {"skills": {"SQL": 4, "Python": 3, "Data Visualization": 4, "Statistics": 3, "Communication": 4}, "experience": 4, "department": "Analytics", "criteria": "Owns analytical projects and advises stakeholders."},
    "Business Analyst": {"skills": {"Requirements Analysis": 3, "SQL": 2, "Communication": 3, "Process Improvement": 3}, "experience": 1, "department": "Business", "criteria": "Maps needs into clear requirements and measurable outcomes."},
    "Senior Business Analyst": {"skills": {"Requirements Analysis": 4, "SQL": 3, "Communication": 4, "Process Improvement": 4, "Leadership": 2}, "experience": 4, "department": "Business", "criteria": "Leads complex analysis and aligns cross-functional teams."},
    "HR Manager": {"skills": {"Talent Management": 4, "Communication": 4, "Leadership": 4, "Analytics": 3, "Employment Law": 3}, "experience": 5, "department": "Human Resources", "criteria": "Leads people programs and improves workforce outcomes."},
    "Project Manager": {"skills": {"Project Management": 4, "Communication": 4, "Risk Management": 3, "Leadership": 3}, "experience": 3, "department": "Operations", "criteria": "Delivers cross-functional projects on time, scope, and budget."},
    "SAP Consultant": {"skills": {"SAP": 4, "Requirements Analysis": 3, "Communication": 3, "Process Improvement": 3}, "experience": 2, "department": "Technology", "criteria": "Configures business systems and delivers adoption outcomes."},
}
LEVELS = {"Beginner": 1, "Intermediate": 2, "Advanced": 3, "Expert": 4}

SESSION_COOKIE_NAME = "talentsphere_remember_token"
SESSION_SECRET_KEY = os.getenv("SESSION_SECRET_KEY", "talentsphere-default-session-secret-key-change-in-prod")
SESSION_LIFETIME_DAYS = int(os.getenv("SESSION_LIFETIME_DAYS", "30"))
RESET_TOKEN_EXPIRE_MINUTES = int(os.getenv("RESET_TOKEN_EXPIRE_MINUTES", "20"))
RESET_COOLDOWN_SECONDS = int(os.getenv("RESET_COOLDOWN_SECONDS", "60"))
GENERIC_RESET_MSG = "If an account with that email exists, password reset instructions have been sent. Please check your inbox and spam folder."


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


def init_db() -> None:
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS profiles(user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, phone TEXT DEFAULT '', location TEXT DEFAULT '', job_title TEXT DEFAULT '', department TEXT DEFAULT '', company TEXT DEFAULT '', industry TEXT DEFAULT '', employment_type TEXT DEFAULT '', years_experience REAL DEFAULT 0, summary TEXT DEFAULT '', linkedin TEXT DEFAULT '', github TEXT DEFAULT '', portfolio TEXT DEFAULT '', target_role TEXT DEFAULT '', target_level TEXT DEFAULT '', target_industry TEXT DEFAULT '', timeline TEXT DEFAULT '', career_goal TEXT DEFAULT '', education TEXT DEFAULT '', certifications TEXT DEFAULT '', projects TEXT DEFAULT '', experience TEXT DEFAULT '', resume_text TEXT DEFAULT '', updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS skills(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, name TEXT NOT NULL, category TEXT NOT NULL, proficiency TEXT NOT NULL, years REAL DEFAULT 0, UNIQUE(user_id,name));
        CREATE TABLE IF NOT EXISTS assessments(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, category TEXT NOT NULL, score INTEGER NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS progress(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, item TEXT NOT NULL, percent INTEGER NOT NULL, status TEXT NOT NULL, updated_at TEXT NOT NULL, UNIQUE(user_id,item));
        CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, token_hash TEXT UNIQUE NOT NULL, created_at TEXT NOT NULL, expires_at TEXT NOT NULL, revoked INTEGER NOT NULL DEFAULT 0, last_used_at TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_sessions_token_hash ON sessions(token_hash);
        CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id);
        CREATE TABLE IF NOT EXISTS password_resets(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, token_hash TEXT UNIQUE NOT NULL, expires_at TEXT NOT NULL, used INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_password_resets_token_hash ON password_resets(token_hash);
        CREATE INDEX IF NOT EXISTS idx_password_resets_user_id ON password_resets(user_id);
        CREATE TABLE IF NOT EXISTS resume_drafts(user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, resume_data TEXT NOT NULL DEFAULT '{}', selected_template TEXT NOT NULL DEFAULT 'puffin', updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS employee_work_details(
            user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            employee_id_code TEXT DEFAULT '',
            reporting_manager TEXT DEFAULT '',
            joining_date TEXT DEFAULT '',
            work_location TEXT DEFAULT '',
            department TEXT DEFAULT '',
            designation TEXT DEFAULT '',
            process_name TEXT DEFAULT '',
            process_description TEXT DEFAULT '',
            assigned_responsibilities TEXT DEFAULT '',
            short_term_goals TEXT DEFAULT '',
            long_term_goals TEXT DEFAULT '',
            expected_deliverables TEXT DEFAULT '',
            target_completion_date TEXT DEFAULT '',
            challenges_faced TEXT DEFAULT '',
            reason_for_delay TEXT DEFAULT '',
            support_required TEXT DEFAULT '',
            manager_remarks TEXT DEFAULT '',
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS employee_tasks(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Not Started',
            progress_percent INTEGER NOT NULL DEFAULT 0,
            priority TEXT NOT NULL DEFAULT 'Medium',
            due_date TEXT DEFAULT '',
            completion_date TEXT DEFAULT '',
            completion_remarks TEXT DEFAULT '',
            work_remarks TEXT DEFAULT '',
            pending_reason TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_employee_tasks_user_id ON employee_tasks(user_id);

        -- Performance Assessment & Automated Development Tables
        CREATE TABLE IF NOT EXISTS assessment_questions(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            skill TEXT NOT NULL,
            question_text TEXT NOT NULL,
            question_type TEXT NOT NULL,
            options_json TEXT NOT NULL,
            correct_answer TEXT NOT NULL,
            explanation TEXT DEFAULT '',
            difficulty TEXT DEFAULT 'Intermediate'
        );
        CREATE INDEX IF NOT EXISTS idx_assessment_questions_cat ON assessment_questions(category);

        CREATE TABLE IF NOT EXISTS assessment_attempts(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            assessment_type TEXT NOT NULL DEFAULT 'initial',
            target_skill TEXT DEFAULT 'Comprehensive',
            total_score INTEGER NOT NULL,
            max_score INTEGER NOT NULL,
            percentage REAL NOT NULL,
            performance_level TEXT NOT NULL,
            category_scores_json TEXT NOT NULL,
            strengths_json TEXT NOT NULL,
            weaknesses_json TEXT NOT NULL,
            completed_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_assessment_attempts_uid ON assessment_attempts(user_id);

        CREATE TABLE IF NOT EXISTS assessment_answers(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            attempt_id INTEGER NOT NULL REFERENCES assessment_attempts(id) ON DELETE CASCADE,
            question_id INTEGER NOT NULL REFERENCES assessment_questions(id) ON DELETE CASCADE,
            selected_answer TEXT NOT NULL,
            is_correct INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_assessment_answers_att ON assessment_answers(attempt_id);

        CREATE TABLE IF NOT EXISTS employee_skill_evaluations(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            skill_name TEXT NOT NULL,
            category TEXT NOT NULL,
            score_percent REAL NOT NULL,
            proficiency_level TEXT NOT NULL,
            status TEXT NOT NULL,
            evaluated_at TEXT NOT NULL,
            UNIQUE(user_id, skill_name)
        );
        CREATE INDEX IF NOT EXISTS idx_employee_skill_eval_uid ON employee_skill_evaluations(user_id);

        CREATE TABLE IF NOT EXISTS skill_gaps(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            skill_name TEXT NOT NULL,
            category TEXT NOT NULL,
            current_score REAL NOT NULL,
            benchmark_score REAL NOT NULL DEFAULT 80.0,
            gap_score REAL NOT NULL,
            priority TEXT NOT NULL DEFAULT 'High',
            status TEXT NOT NULL DEFAULT 'Open',
            updated_at TEXT NOT NULL,
            UNIQUE(user_id, skill_name)
        );
        CREATE INDEX IF NOT EXISTS idx_skill_gaps_uid ON skill_gaps(user_id);

        CREATE TABLE IF NOT EXISTS auto_goals(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            skill_name TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            recommended_activities_json TEXT NOT NULL,
            target_score REAL NOT NULL DEFAULT 85.0,
            current_score REAL NOT NULL DEFAULT 0.0,
            status TEXT NOT NULL DEFAULT 'Assigned',
            progress_percent INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_auto_goals_uid ON auto_goals(user_id);

        CREATE TABLE IF NOT EXISTS learning_recommendations(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            skill_name TEXT NOT NULL,
            title TEXT NOT NULL,
            resource_type TEXT NOT NULL,
            description TEXT NOT NULL,
            url TEXT DEFAULT '',
            is_completed INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_learning_rec_uid ON learning_recommendations(user_id);

        CREATE TABLE IF NOT EXISTS user_target_roles(
            user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            employment_status TEXT NOT NULL DEFAULT '',
            current_department TEXT NOT NULL DEFAULT '',
            current_designation TEXT DEFAULT '',
            total_experience TEXT NOT NULL DEFAULT '',
            current_organization TEXT DEFAULT '',
            target_department TEXT NOT NULL DEFAULT '',
            target_role TEXT NOT NULL DEFAULT '',
            target_career_level TEXT NOT NULL DEFAULT '',
            preferred_industry TEXT NOT NULL DEFAULT '',
            preferred_work_mode TEXT NOT NULL DEFAULT '',
            career_goal TEXT NOT NULL DEFAULT '',
            short_term_goal TEXT DEFAULT '',
            long_term_goal TEXT DEFAULT '',
            achievement_timeline TEXT DEFAULT '6 Months',
            required_skills TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_user_target_roles_uid ON user_target_roles(user_id);
        """)
        demo_user = db.execute("SELECT id FROM users WHERE email='eleanor.vance@talentsphere.io'").fetchone()
        if not demo_user:
            cur = db.execute(
                "INSERT INTO users(name,email,password_hash,created_at) VALUES(?,?,?,?)",
                ("Eleanor Vance", "eleanor.vance@talentsphere.io", _password("validpassword123"), datetime.now().isoformat())
            )
            demo_uid = cur.lastrowid
        else:
            demo_uid = demo_user["id"]
            # Always ensure the demo account has the correct known password hash so tests pass reliably
            db.execute(
                "UPDATE users SET password_hash=? WHERE id=?",
                (_password("validpassword123"), demo_uid)
            )

        # Ensure demo profile has complete information if fields are empty
        prof_check = db.execute("SELECT summary, education FROM profiles WHERE user_id=?", (demo_uid,)).fetchone()
        if not prof_check or not prof_check["summary"]:
            try:
                from data.sample_data import SAMPLE_EMPLOYEE, SAMPLE_SKILLS
                db.execute("""
                    INSERT OR REPLACE INTO profiles(
                        user_id, phone, location, job_title, department, company, industry, employment_type,
                        years_experience, summary, linkedin, github, portfolio, target_role, target_level,
                        timeline, career_goal, education, certifications, projects, experience, updated_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    demo_uid,
                    SAMPLE_EMPLOYEE.get("phone", "+1 (512) 890-4421"),
                    SAMPLE_EMPLOYEE.get("location", "Austin, TX (Hybrid)"),
                    SAMPLE_EMPLOYEE.get("job_title", "Senior Cloud & DevOps Engineer"),
                    SAMPLE_EMPLOYEE.get("department", "Platform Engineering & Infrastructure"),
                    "TalentSphere Platforms Inc.",
                    "Technology & Cloud Infrastructure",
                    SAMPLE_EMPLOYEE.get("employment_type", "Full-time"),
                    float(SAMPLE_EMPLOYEE.get("years_experience", 6.5)),
                    SAMPLE_EMPLOYEE.get("summary", ""),
                    "https://linkedin.com/in/eleanor-vance",
                    "https://github.com/eleanorvance",
                    "https://eleanorvance.dev",
                    "Lead Systems Architect",
                    "Lead",
                    "9–12 Months",
                    "Transition to Principal Cloud Systems Architect by driving cloud infrastructure strategy, technical governance, and cross-team alignment.",
                    json.dumps(SAMPLE_EMPLOYEE.get("education", [])),
                    json.dumps(SAMPLE_EMPLOYEE.get("certifications", [])),
                    json.dumps([
                        {
                            "title": "Automated DevSecOps Pipeline",
                            "description": "Multi-region AWS EKS deployment with zero-downtime blue/green rollouts and automated vulnerability scanning.",
                            "technologies": "Kubernetes, Terraform, AWS, Python, GitHub Actions",
                            "contributions": "Designed automated scanning reducing deploy cycles by 65% and adopted by 35+ development squads.",
                            "url": "https://github.com/talentsphere/devsecops-pipeline"
                        },
                        {
                            "title": "Kubernetes FinOps Cost Allocation Engine",
                            "description": "Showback attribution mechanism attributing shared cluster compute costs down to individual product pods.",
                            "technologies": "Prometheus, Grafana, Python, AWS Cost Explorer",
                            "contributions": "Automated tagging and cost governance saving $180K annually in cloud infrastructure.",
                            "url": "https://github.com/talentsphere/finops-engine"
                        }
                    ]),
                    json.dumps(SAMPLE_EMPLOYEE.get("experience", [])),
                    datetime.now().isoformat()
                ))

                existing_skills = db.execute("SELECT COUNT(*) as cnt FROM skills WHERE user_id=?", (demo_uid,)).fetchone()["cnt"]
                if existing_skills == 0:
                    for s in SAMPLE_SKILLS:
                        cat = "Technical" if any(w in s.get("category", "") for w in ["Cloud", "Software", "DevOps", "Infrastructure"]) else "Soft Skill"
                        try:
                            db.execute(
                                "INSERT OR IGNORE INTO skills(user_id, name, category, proficiency, years) VALUES(?,?,?,?,?)",
                                (demo_uid, s["name"], cat, s.get("proficiency", "Intermediate"), float(s.get("years", 3.0)))
                            )
                        except Exception:
                            pass
            except Exception as exc:
                logger.warning("Could not seed demo profile from sample_data: %s", exc)

        # Seed employee work details for demo user if not present
        work_check = db.execute("SELECT user_id FROM employee_work_details WHERE user_id=?", (demo_uid,)).fetchone()
        if not work_check:
            try:
                db.execute("""
                    INSERT OR REPLACE INTO employee_work_details(
                        user_id, employee_id_code, reporting_manager, joining_date, work_location,
                        department, designation, process_name, process_description, assigned_responsibilities,
                        short_term_goals, long_term_goals, expected_deliverables, target_completion_date,
                        challenges_faced, reason_for_delay, support_required, manager_remarks, updated_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    demo_uid,
                    "EMP-10482",
                    "Marcus Vance (VP, Platform Engineering)",
                    "2022-03-15",
                    "Austin, TX (Hybrid)",
                    "Platform Engineering & Infrastructure",
                    "Senior Cloud & DevOps Engineer",
                    "Cloud Infrastructure Modernization & Kubernetes GitOps",
                    "Architecting and migrating multi-region Kubernetes clusters to GitOps workflows with automated security compliance and automated disaster recovery.",
                    "• Lead migration of core cluster orchestration to ArgoCD\n• Enforce zero-trust IAM policies across EKS workloads\n• Mentor junior DevOps engineers on Terraform modules\n• Maintain 99.95% cluster availability SLAs",
                    "• Finalize ArgoCD automated blue/green canary rollouts\n• Reduce CI/CD deployment cycle times by 30%\n• Implement automated daily Terraform drift detection",
                    "• Achieve ISO-27001 compliance for all platform infrastructure\n• Transition core workloads to multi-cloud active-active architecture\n• Establish self-service developer platform portal",
                    "1. Multi-cluster GitOps orchestration blueprint\n2. Real-time Prometheus/Grafana infrastructure alerting dashboards\n3. Zero-downtime rollback automation runbook",
                    "2026-12-15",
                    "Intermittent network latency during cross-region state replication and legacy service dependencies.",
                    "Awaiting security review approval for IAM cross-account role delegations.",
                    "Platform security architecture sign-off and access to staging VPC peering routes.",
                    "Eleanor is making outstanding technical progress. Meeting scheduled with Security Lead this Thursday to unblock IAM delegations.",
                    datetime.now().isoformat()
                ))
            except Exception as exc:
                logger.warning("Could not seed demo work details: %s", exc)

        # Seed initial demo tasks if empty
        task_check = db.execute("SELECT COUNT(*) as cnt FROM employee_tasks WHERE user_id=?", (demo_uid,)).fetchone()
        if not task_check or task_check["cnt"] == 0:
            try:
                demo_tasks = [
                    (
                        demo_uid,
                        "Provision EKS v1.30 Production Clusters",
                        "Set up Terraform modules for VPC, subnets, and multi-AZ EKS control plane.",
                        "Completed",
                        100,
                        "High",
                        "2026-10-10",
                        "2026-10-12",
                        "Successfully provisioned across us-east-1 and us-west-2 with zero drift.",
                        "Production rollout complete.",
                        "",
                        datetime.now().isoformat(),
                        datetime.now().isoformat()
                    ),
                    (
                        demo_uid,
                        "Implement HashiCorp Vault Secrets Operator",
                        "Integrate Vault agent injector with Kubernetes pod service accounts.",
                        "Completed",
                        100,
                        "Medium",
                        "2026-10-18",
                        "2026-10-20",
                        "Automated rotation verified for database credentials.",
                        "Secrets operator active in staging & prod.",
                        "",
                        datetime.now().isoformat(),
                        datetime.now().isoformat()
                    ),
                    (
                        demo_uid,
                        "Configure ArgoCD Multi-Cluster GitOps Pipelines",
                        "Deploy ArgoCD ApplicationSets for automated service sync and health checks.",
                        "In Progress",
                        65,
                        "High",
                        "2026-11-10",
                        "",
                        "",
                        "Core repo manifests connected; canary rollback tests currently in progress.",
                        "",
                        datetime.now().isoformat(),
                        datetime.now().isoformat()
                    ),
                    (
                        demo_uid,
                        "Prometheus & Grafana SLI/SLO Alerting Rules",
                        "Build latency and error-rate monitoring dashboards for critical API gateways.",
                        "In Progress",
                        40,
                        "Medium",
                        "2026-11-20",
                        "",
                        "",
                        "Grafana dashboards drafted; configuring Alertmanager PagerDuty webhook.",
                        "",
                        datetime.now().isoformat(),
                        datetime.now().isoformat()
                    ),
                    (
                        demo_uid,
                        "Cross-Region Disaster Recovery Automation Drill",
                        "Execute automated failover testing between primary and secondary AWS regions.",
                        "Not Started",
                        0,
                        "High",
                        "2026-12-05",
                        "",
                        "",
                        "",
                        "Dependent on completion of ArgoCD multi-cluster pipelines.",
                        datetime.now().isoformat(),
                        datetime.now().isoformat()
                    ),
                    (
                        demo_uid,
                        "Developer Self-Service Infrastructure Portal Runbook",
                        "Document self-service catalog templates for squad onboarding.",
                        "Not Started",
                        0,
                        "Low",
                        "2026-12-18",
                        "",
                        "",
                        "",
                        "Scheduled for sprint 24 after GitOps rollout.",
                        datetime.now().isoformat(),
                        datetime.now().isoformat()
                    ),
                ]
                db.executemany("""
                    INSERT INTO employee_tasks(
                        user_id, title, description, status, progress_percent, priority, due_date,
                        completion_date, completion_remarks, work_remarks, pending_reason, created_at, updated_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, demo_tasks)
            except Exception as exc:
                logger.warning("Could not seed demo employee tasks: %s", exc)

        # Seed Eleanor Vance target role if absent
        tgt_check = db.execute("SELECT user_id FROM user_target_roles WHERE user_id=?", (demo_uid,)).fetchone()
        if not tgt_check:
            try:
                db.execute("""
                    INSERT OR REPLACE INTO user_target_roles(
                        user_id, employment_status, current_department, current_designation,
                        total_experience, current_organization, target_department, target_role,
                        target_career_level, preferred_industry, preferred_work_mode,
                        career_goal, short_term_goal, long_term_goal, created_at, updated_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    demo_uid,
                    "Employed",
                    "IT",
                    "Senior Cloud & DevOps Engineer",
                    "5–10 years",
                    "TalentSphere Platforms Inc.",
                    "IT",
                    "Lead Systems Architect",
                    "Leadership",
                    "IT",
                    "Hybrid",
                    "Transition to Principal Cloud Systems Architect by driving cloud infrastructure strategy, technical governance, and cross-team alignment.",
                    "Finalize ArgoCD automated blue/green canary rollouts and automated daily Terraform drift detection.",
                    "Achieve ISO-27001 compliance for all platform infrastructure and transition core workloads to multi-cloud active-active architecture.",
                    datetime.now().isoformat(),
                    datetime.now().isoformat(),
                ))
            except Exception as exc:
                logger.warning("Could not seed demo target role: %s", exc)

        # Phase 2 Safe Migrations: ensure columns exist in existing tables
        tgt_cols = [r["name"] for r in db.execute("PRAGMA table_info(user_target_roles)").fetchall()]
        if "achievement_timeline" not in tgt_cols:
            db.execute("ALTER TABLE user_target_roles ADD COLUMN achievement_timeline TEXT DEFAULT '6 Months'")
        if "required_skills" not in tgt_cols:
            db.execute("ALTER TABLE user_target_roles ADD COLUMN required_skills TEXT DEFAULT ''")

        progress_cols = [r["name"] for r in db.execute("PRAGMA table_info(progress)").fetchall()]
        if "goal_type" not in progress_cols:
            db.execute("ALTER TABLE progress ADD COLUMN goal_type TEXT DEFAULT 'Short-Term'")
        if "target_date" not in progress_cols:
            db.execute("ALTER TABLE progress ADD COLUMN target_date TEXT DEFAULT ''")
        if "description" not in progress_cols:
            db.execute("ALTER TABLE progress ADD COLUMN description TEXT DEFAULT ''")

        skills_cols = [r["name"] for r in db.execute("PRAGMA table_info(skills)").fetchall()]
        if "progress" not in skills_cols:
            db.execute("ALTER TABLE skills ADD COLUMN progress INTEGER DEFAULT 50")

        assessments_cols = [r["name"] for r in db.execute("PRAGMA table_info(assessments)").fetchall()]
        if "notes" not in assessments_cols:
            db.execute("ALTER TABLE assessments ADD COLUMN notes TEXT DEFAULT ''")

        # Seed demo goals in progress table if empty
        existing_goals = db.execute(
            "SELECT COUNT(*) as cnt FROM progress WHERE user_id=? AND goal_type IS NOT NULL AND goal_type != ''",
            (demo_uid,)
        ).fetchone()["cnt"]
        if existing_goals == 0:
            try:
                from data.sample_data import SAMPLE_GOALS
                for g in SAMPLE_GOALS:
                    db.execute(
                        """INSERT OR IGNORE INTO progress(user_id, item, percent, status, updated_at, goal_type, target_date, description)
                           VALUES(?, ?, ?, ?, ?, ?, ?, ?)""",
                        (demo_uid, g["title"], g["progress"], g["status"], datetime.now().isoformat(), g["type"], g["target_date"], g["description"])
                    )
            except Exception as exc:
                logger.warning("Could not seed demo goals: %s", exc)

        # Seed demo assessments if empty
        existing_assessments = db.execute("SELECT COUNT(*) as cnt FROM assessments WHERE user_id=?", (demo_uid,)).fetchone()["cnt"]
        if existing_assessments == 0:
            baseline_assessments = [
                ("Cloud & Infrastructure", 85, "Enterprise cloud architecture and distributed cluster deployment."),
                ("DevOps & Tooling", 80, "CI/CD orchestration, automated testing, and infrastructure-as-code."),
                ("Architecture & Strategy", 75, "System design, microservices scalability, and governance."),
                ("Software Engineering", 75, "Backend microservices, REST APIs, and database engineering."),
                ("Leadership & Communication", 70, "Cross-functional squad leadership and stakeholder communication."),
            ]
            for cat, sc, note in baseline_assessments:
                db.execute(
                    "INSERT INTO assessments(user_id, category, score, created_at, notes) VALUES(?,?,?,?,?)",
                    (demo_uid, cat, sc, datetime.now().isoformat(), note)
                )

        # Smart Platform Performance Migrations: users table
        users_cols = [r["name"] for r in db.execute("PRAGMA table_info(users)").fetchall()]
        if "role" not in users_cols:
            db.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'employee'")
        if "assessment_status" not in users_cols:
            db.execute("ALTER TABLE users ADD COLUMN assessment_status TEXT DEFAULT 'pending'")
        if "current_level" not in users_cols:
            db.execute("ALTER TABLE users ADD COLUMN current_level TEXT DEFAULT 'Not Assessed'")
        if "registration_source" not in users_cols:
            db.execute("ALTER TABLE users ADD COLUMN registration_source TEXT DEFAULT 'dataset'")
        if "initial_assessment_required" not in users_cols:
            db.execute("ALTER TABLE users ADD COLUMN initial_assessment_required INTEGER DEFAULT 0")
        if "initial_assessment_completed" not in users_cols:
            db.execute("ALTER TABLE users ADD COLUMN initial_assessment_completed INTEGER DEFAULT 1")
        if "assessment_completed_at" not in users_cols:
            db.execute("ALTER TABLE users ADD COLUMN assessment_completed_at TEXT")

        # In-Progress Assessment Progress Table for Session/Page Refresh Persistence
        db.execute("""
            CREATE TABLE IF NOT EXISTS assessment_progress (
                user_id INTEGER PRIMARY KEY,
                answers_json TEXT,
                current_index INTEGER DEFAULT 0,
                updated_at TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        # Final Assessment in-progress persistence table
        db.execute("""
            CREATE TABLE IF NOT EXISTS final_assessment_progress (
                user_id INTEGER PRIMARY KEY,
                answers_json TEXT,
                current_index INTEGER DEFAULT 0,
                questions_json TEXT,
                updated_at TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        # Safe migration: add improvement_goals column to user_target_roles
        utr_cols = [r["name"] for r in db.execute("PRAGMA table_info(user_target_roles)").fetchall()]
        if "improvement_goals" not in utr_cols:
            db.execute("ALTER TABLE user_target_roles ADD COLUMN improvement_goals TEXT DEFAULT ''")

        # Safe migration: add assessment_source column to skill_gaps (tracks which assessment generated the gap)
        sg_cols = [r["name"] for r in db.execute("PRAGMA table_info(skill_gaps)").fetchall()]
        if "assessment_source" not in sg_cols:
            db.execute("ALTER TABLE skill_gaps ADD COLUMN assessment_source TEXT DEFAULT 'initial'")

        # Ensure all pre-existing dataset users have completed assessment status & no initial assessment required
        db.execute("""
            UPDATE users SET 
                registration_source = 'dataset',
                initial_assessment_required = 0,
                initial_assessment_completed = 1,
                assessment_status = CASE 
                    WHEN assessment_status IS NULL OR assessment_status = 'pending' THEN 'completed' 
                    ELSE assessment_status 
                END
            WHERE registration_source IS NULL OR registration_source = 'dataset'
        """)

        # Seed Platform Administrator account if absent
        admin_user = db.execute("SELECT id FROM users WHERE email='admin@talentsphere.io'").fetchone()
        if not admin_user:
            cur = db.execute(
                "INSERT INTO users(name,email,password_hash,created_at,role,assessment_status,current_level,registration_source,initial_assessment_required,initial_assessment_completed) VALUES(?,?,?,?,?,?,?,?,?,?)",
                ("Platform Administrator", "admin@talentsphere.io", _password("adminpassword123"), datetime.now().isoformat(), "admin", "completed", "Expert", "dataset", 0, 1)
            )
            admin_uid = cur.lastrowid
            db.execute(
                "INSERT OR REPLACE INTO profiles(user_id, job_title, department, summary, updated_at) VALUES(?,?,?,?,?)",
                (admin_uid, "Enterprise Talent Architect", "Executive Operations", "Platform system administrator and talent workforce director.", datetime.now().isoformat())
            )
        else:
            db.execute("UPDATE users SET role='admin', assessment_status='completed', current_level='Expert', registration_source='dataset', initial_assessment_required=0, initial_assessment_completed=1 WHERE id=?", (admin_user["id"],))

        # Ensure Eleanor Vance is marked as completed dataset employee with Intermediate baseline
        db.execute("""
            UPDATE users SET 
                role='employee', 
                assessment_status='completed', 
                current_level='Intermediate',
                registration_source='dataset',
                initial_assessment_required=0,
                initial_assessment_completed=1
            WHERE id=?
        """, (demo_uid,))

        # Seed Assessment Question Bank with 15 Clean Professional MCQs across 3 Balanced Categories
        question_bank = [
            # 1. Technical Skills (Correct: A)
            (
                "Technical Skills", "Basic Troubleshooting",
                "If an essential workplace application freezes and stops responding, what is the best first step to resolve it?",
                "mcq",
                json.dumps([
                    "Force quit the frozen application via Task Manager and restart it",
                    "Continuously click inside the frozen window until it responds",
                    "Submit an urgent ticket to IT support before attempting any local action",
                    "Clear the browser cache and temporary internet files"
                ]),
                "Force quit the frozen application via Task Manager and restart it",
                "Terminating an unresponsive task and relaunching it frees locked memory without requiring a full system reboot.",
                "Intermediate"
            ),

            # 2. Communication Skills (Correct: B)
            (
                "Communication Skills", "Email Etiquette",
                "When drafting an email to a client or team regarding an urgent deadline, which subject line is most effective?",
                "mcq",
                json.dumps([
                    "URGENT READ IMMEDIATELY",
                    "[Action Required] Project Alpha: Milestone Deadline Updated to Nov 15",
                    "Quick question about the recent discussion we had",
                    "FYI: General team thoughts and follow-up notes"
                ]),
                "[Action Required] Project Alpha: Milestone Deadline Updated to Nov 15",
                "A descriptive, structured subject line identifies the project, action needed, and deadline at a glance.",
                "Intermediate"
            ),

            # 3. Problem Solving and Workplace Skills (Correct: C)
            (
                "Problem Solving and Workplace Skills", "Root Cause Analysis",
                "When an unexpected error occurs during a task, what should you do first?",
                "mcq",
                json.dumps([
                    "Immediately restart the task without checking the error details",
                    "Change the entire process without investigating the issue",
                    "Identify the cause of the error before attempting a solution",
                    "Continue working and ignore the error temporarily"
                ]),
                "Identify the cause of the error before attempting a solution",
                "Investigating the underlying root cause prevents recurring issues and avoids implementing ineffective fixes.",
                "Intermediate"
            ),

            # 4. Technical Skills (Correct: D)
            (
                "Technical Skills", "Data Handling & Security",
                "When sharing a sensitive spreadsheet containing confidential customer data with an external partner, what is the safest method?",
                "mcq",
                json.dumps([
                    "Attach the unencrypted spreadsheet directly to a standard email message",
                    "Copy the spreadsheet data into an open, publicly accessible shared document",
                    "Save the spreadsheet to a public cloud link that anyone with the link can view",
                    "Use a password-protected, encrypted link with restricted recipient access"
                ]),
                "Use a password-protected, encrypted link with restricted recipient access",
                "Encrypted access controls and credential verification prevent unauthorized interception and data leaks.",
                "Intermediate"
            ),

            # 5. Communication Skills (Correct: A)
            (
                "Communication Skills", "Active Listening",
                "During a project planning meeting, what is the most effective demonstration of active listening?",
                "mcq",
                json.dumps([
                    "Paraphrasing the speaker's main points and asking clarifying questions",
                    "Waiting quietly while formulating your counter-argument in your head",
                    "Nodding continuously while checking incoming priority messages on your phone",
                    "Interjecting immediately to offer your solution before the speaker finishes"
                ]),
                "Paraphrasing the speaker's main points and asking clarifying questions",
                "Paraphrasing and thoughtful clarification confirm comprehension and signal full cognitive engagement.",
                "Intermediate"
            ),

            # 6. Problem Solving and Workplace Skills (Correct: B)
            (
                "Problem Solving and Workplace Skills", "Task Prioritization",
                "When faced with multiple urgent requests from different team members, how should you determine what to do first?",
                "mcq",
                json.dumps([
                    "Complete the fastest and easiest task first regardless of business importance",
                    "Evaluate the business impact and hard deadlines of each request",
                    "Fulfill requests based strictly on who asked you first (first-come, first-served)",
                    "Work on all tasks simultaneously by switching between them every few minutes"
                ]),
                "Evaluate the business impact and hard deadlines of each request",
                "Evaluating business impact against non-negotiable delivery dates ensures high-value organizational commitments are met.",
                "Intermediate"
            ),

            # 7. Technical Skills (Correct: C)
            (
                "Technical Skills", "Digital Collaboration Tools",
                "Why is it important to use version history when collaborating on shared documents in tools like Google Docs or Microsoft 365?",
                "mcq",
                json.dumps([
                    "It automatically sends a notification email to all company executives on every edit",
                    "It permanently locks previous versions so they can never be viewed again",
                    "It allows the team to track edits, see who made changes, and restore prior versions if needed",
                    "It compresses the document size by removing older paragraphs from the file"
                ]),
                "It allows the team to track edits, see who made changes, and restore prior versions if needed",
                "Version history provides accountability, auditability, and instant rollback protection against accidental deletions.",
                "Intermediate"
            ),

            # 8. Communication Skills (Correct: B)
            (
                "Communication Skills", "Constructive Feedback",
                "What is the best approach when providing feedback to a colleague about an area that needs improvement?",
                "mcq",
                json.dumps([
                    "Share the feedback publicly in a group chat to ensure transparency across the team",
                    "Focus on specific examples and behaviors rather than personal traits in a private setting",
                    "Keep the comments general so the colleague does not feel singled out",
                    "Wait for the annual performance review before mentioning any concerns"
                ]),
                "Focus on specific examples and behaviors rather than personal traits in a private setting",
                "Objective behavioral examples shared privately foster psychological safety and actionable growth.",
                "Intermediate"
            ),

            # 9. Problem Solving and Workplace Skills (Correct: A)
            (
                "Problem Solving and Workplace Skills", "Team Collaboration & Conflict",
                "When two colleagues strongly disagree on which technical approach to use for a project, what should the team do?",
                "mcq",
                json.dumps([
                    "Compare both approaches against project requirements, constraints, and risks",
                    "Adopt the approach favored by the person with the most seniority without evaluation",
                    "Postpone the project indefinitely until both parties reach unanimous personal agreement",
                    "Split the project in half and have both approaches built in parallel"
                ]),
                "Compare both approaches against project requirements, constraints, and risks",
                "Data-driven objective evaluation against shared constraints defuses subjective disagreement.",
                "Intermediate"
            ),

            # 10. Technical Skills (Correct: C)
            (
                "Technical Skills", "Information Security & Phishing",
                "You receive an unexpected email asking you to click a link to verify your corporate login credentials immediately. What should you do?",
                "mcq",
                json.dumps([
                    "Click the link and enter your credentials to avoid account suspension",
                    "Forward the email to all teammates asking if they also received it",
                    "Inspect the sender address, avoid clicking the link, and report it to IT security",
                    "Reply to the email asking the sender to confirm if the message is authentic"
                ]),
                "Inspect the sender address, avoid clicking the link, and report it to IT security",
                "Suspected credential harvesting attacks should never be engaged with; reporting alerts security operations immediately.",
                "Intermediate"
            ),

            # 11. Communication Skills (Correct: D)
            (
                "Communication Skills", "Meeting Effectiveness",
                "To ensure that a scheduled team meeting is productive and stays on track, what should the organizer provide?",
                "mcq",
                json.dumps([
                    "An open-ended discussion format with no predetermined agenda",
                    "A detailed transcript of previous meetings to read aloud during the first 15 minutes",
                    "An invitation to every employee in the department to maximize attendance",
                    "A clear agenda distributed in advance with designated goals and time allocations"
                ]),
                "A clear agenda distributed in advance with designated goals and time allocations",
                "Structured agendas align participants on intended outcomes and prevent conversational drift.",
                "Intermediate"
            ),

            # 12. Problem Solving and Workplace Skills (Correct: B)
            (
                "Problem Solving and Workplace Skills", "Time Management",
                "What is the primary benefit of breaking a large quarterly project into smaller, weekly milestones?",
                "mcq",
                json.dumps([
                    "It guarantees that the project will be completed with zero revisions or feedback",
                    "It makes progress trackable, highlights blockers early, and keeps the workload manageable",
                    "It eliminates the need for status reporting or communication with stakeholders",
                    "It allows team members to defer all testing until the final week before release"
                ]),
                "It makes progress trackable, highlights blockers early, and keeps the workload manageable",
                "Incremental milestones provide early warning indicators for schedule slippage and reduce overwhelm.",
                "Intermediate"
            ),

            # 13. Technical Skills (Correct: A)
            (
                "Technical Skills", "File & Data Backup",
                "Why should important workplace files and project assets be stored in designated cloud storage rather than local desktop folders?",
                "mcq",
                json.dumps([
                    "Cloud storage guarantees automatic synchronization, access control, and recovery if hardware fails",
                    "Files saved on local desktops are automatically mirrored to all company laptops",
                    "Local desktop files run faster and cannot be accidentally deleted by the user",
                    "Cloud storage permanently prevents any file from ever being modified or updated"
                ]),
                "Cloud storage guarantees automatic synchronization, access control, and recovery if hardware fails",
                "Centralized cloud repositories provide fault tolerance, disaster recovery, and automated revision history.",
                "Intermediate"
            ),

            # 14. Communication Skills (Correct: C)
            (
                "Communication Skills", "Handling Misunderstandings",
                "If you notice that a coworker misunderstood your written instructions on a shared task, how should you address it?",
                "mcq",
                json.dumps([
                    "Re-send the exact same email with the instructions written in capital letters",
                    "Complete the task yourself without saying anything to avoid awkwardness",
                    "Initiate a quick direct conversation to clarify expectations and offer support",
                    "Notify the coworker's direct supervisor immediately about the misunderstanding"
                ]),
                "Initiate a quick direct conversation to clarify expectations and offer support",
                "High-bandwidth synchronous conversations quickly resolve ambiguities and preserve psychological safety.",
                "Intermediate"
            ),

            # 15. Problem Solving and Workplace Skills (Correct: D)
            (
                "Problem Solving and Workplace Skills", "Quality & Verification",
                "Before handing off a completed deliverable to a stakeholder or manager, what step demonstrates professional thoroughness?",
                "mcq",
                json.dumps([
                    "Immediately send the draft and rely on the stakeholder to identify any flaws",
                    "Archive the original source files so no further revisions can be requested",
                    "Assume that automated tools caught every error and submit without self-review",
                    "Review the work against acceptance criteria and verify that all requirements were met"
                ]),
                "Review the work against acceptance criteria and verify that all requirements were met",
                "Disciplined self-verification against initial requirements ensures quality standards are met before review.",
                "Intermediate"
            )
        ]

        # Ensure the 15 clean workplace MCQs across the 3 categories are seeded into the database
        chk_q = db.execute("SELECT COUNT(*) as cnt, MIN(category) as min_cat FROM assessment_questions").fetchone()
        if chk_q["cnt"] != 15 or chk_q["min_cat"] not in ("Communication Skills", "Problem Solving and Workplace Skills", "Technical Skills"):
            db.execute("DELETE FROM assessment_questions")
            db.executemany("""
                INSERT INTO assessment_questions(category, skill, question_text, question_type, options_json, correct_answer, explanation, difficulty)
                VALUES (?,?,?,?,?,?,?,?)
            """, question_bank)

        # Seed Eleanor's initial assessment attempt, skill evaluations, skill gaps, auto goals, and recommendations if absent
        init_att = db.execute("SELECT COUNT(*) as cnt FROM assessment_attempts WHERE user_id=?", (demo_uid,)).fetchone()["cnt"]
        if init_att == 0:
            cat_scores = {
                "Technical Skills": 100.0,
                "Communication Skills": 100.0,
                "Problem Solving and Workplace Skills": 40.0,
            }
            db.execute("""
                INSERT INTO assessment_attempts(
                    user_id, assessment_type, target_skill, total_score, max_score, percentage,
                    performance_level, category_scores_json, strengths_json, weaknesses_json, completed_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """, (
                demo_uid, "initial", "Comprehensive", 12, 15, 80.0, "Intermediate",
                json.dumps(cat_scores),
                json.dumps(["Technical Skills", "Communication Skills"]),
                json.dumps(["Problem Solving and Workplace Skills"]),
                datetime.now().isoformat()
            ))

            # Seed Skill Evaluations
            evaluations = [
                (demo_uid, "Technical Skills", "Technical Skills", 100.0, "Expert", "Strength", datetime.now().isoformat()),
                (demo_uid, "Communication Skills", "Communication Skills", 100.0, "Expert", "Strength", datetime.now().isoformat()),
                (demo_uid, "Problem Solving and Workplace Skills", "Problem Solving and Workplace Skills", 40.0, "Beginner", "Needs Improvement", datetime.now().isoformat()),
            ]
            db.executemany("""
                INSERT OR REPLACE INTO employee_skill_evaluations(user_id, skill_name, category, score_percent, proficiency_level, status, evaluated_at)
                VALUES (?,?,?,?,?,?,?)
            """, evaluations)

            # Seed Skill Gaps
            gaps = [
                (demo_uid, "Problem Solving and Workplace Skills", "Problem Solving and Workplace Skills", 40.0, 80.0, 40.0, "High", "In Progress", datetime.now().isoformat()),
            ]
            db.executemany("""
                INSERT OR REPLACE INTO skill_gaps(user_id, skill_name, category, current_score, benchmark_score, gap_score, priority, status, updated_at)
                VALUES (?,?,?,?,?,?,?,?,?)
            """, gaps)

            # Seed Automatically Generated Goals
            auto_goals_seed = [
                (
                    demo_uid,
                    "Improve Problem Solving and Workplace Skills Proficiency",
                    "Problem Solving and Workplace Skills",
                    "Problem Solving and Workplace Skills",
                    "Identified need in structured root cause analysis and task prioritization during initial assessment. Apply milestone planning and decision frameworks.",
                    json.dumps([
                        {"activity": "Implement daily priority triage using urgent vs important criteria", "completed": True},
                        {"activity": "Set measurable milestones for all active tasks and deliverables", "completed": True},
                        {"activity": "Practice root-cause analysis on unexpected operational errors", "completed": False},
                        {"activity": "Take the Problem Solving and Workplace Skills Follow-up Assessment", "completed": False}
                    ]),
                    85.0, 40.0, "In Progress", 50, datetime.now().isoformat(), datetime.now().isoformat()
                )
            ]
            db.executemany("""
                INSERT INTO auto_goals(user_id, title, skill_name, category, description, recommended_activities_json, target_score, current_score, status, progress_percent, created_at, updated_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            """, auto_goals_seed)

            # Seed Learning Recommendations
            recs_seed = [
                (demo_uid, "Problem Solving and Workplace Skills", "Mastering Modern Task Prioritization", "Course", "Practical techniques for managing competing priorities and meeting deliverables without burnout.", "https://talentsphere.io/learn/time-management", 1, datetime.now().isoformat()),
                (demo_uid, "Problem Solving and Workplace Skills", "Milestone Planning & Workflow Organization Guide", "Documentation", "Best practices for breaking complex deliverables into manageable weekly checkpoints.", "https://talentsphere.io/docs/planning", 0, datetime.now().isoformat()),
            ]
            db.executemany("""
                INSERT INTO learning_recommendations(user_id, skill_name, title, resource_type, description, url, is_completed, created_at)
                VALUES (?,?,?,?,?,?,?,?)
            """, recs_seed)



def _password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 240_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split("$", 1)
        return hmac.compare_digest(_password(password, bytes.fromhex(salt_hex)).split("$", 1)[1], digest_hex)
    except (ValueError, TypeError):
        return False


def _hash_token(raw_token: str) -> str:
    """Computes SHA-256 hash of an opaque token for database storage."""
    return hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()


def _sign_token(raw_token: str) -> str:
    """Generates an HMAC-SHA256 signature for a raw session token."""
    sig = hmac.new(SESSION_SECRET_KEY.encode("utf-8"), raw_token.strip().encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{raw_token.strip()}.{sig}"


def _verify_signed_token(signed_token: str) -> str | None:
    """Verifies HMAC signature on a session token and returns raw token, or None if invalid."""
    if not signed_token or not isinstance(signed_token, str):
        return None
    try:
        raw_token, sig = signed_token.split(".", 1)
        expected_sig = hmac.new(SESSION_SECRET_KEY.encode("utf-8"), raw_token.strip().encode("utf-8"), hashlib.sha256).hexdigest()
        if hmac.compare_digest(sig, expected_sig):
            return raw_token.strip()
        return None
    except (ValueError, TypeError):
        return None


def get_user_by_id(user_id: int) -> dict[str, Any] | None:
    """Fetches user details by primary key ID."""
    with connect() as db:
        row = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    return dict(row) if row else None


def get_user_by_email(email: str) -> dict[str, Any] | None:
    """Fetches user details by email address."""
    with connect() as db:
        row = db.execute("SELECT * FROM users WHERE email=?", (email.strip().lower(),)).fetchone()
    return dict(row) if row else None


def register(name: str, email: str, password: str, role: str = "employee", registration_source: str = "dataset") -> tuple[bool, str]:
    name, email = name.strip(), email.strip().lower()
    if not name or "@" not in email or len(password) < 8:
        return False, "Enter a name, valid email, and password with at least 8 characters."
    try:
        with connect() as db:
            is_web = (registration_source == "web_registration")
            init_req = 1 if is_web and role == "employee" else 0
            init_comp = 0 if init_req else 1
            status = "pending" if init_req else "completed"
            level = "Not Assessed" if init_req else "Intermediate"
            cur = db.execute(
                """INSERT INTO users(
                    name, email, password_hash, created_at, role,
                    assessment_status, current_level, registration_source,
                    initial_assessment_required, initial_assessment_completed
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (name, email, _password(password), datetime.now().isoformat(), role,
                 status, level, registration_source, init_req, init_comp)
            )
            db.execute("INSERT OR REPLACE INTO profiles(user_id,updated_at) VALUES(?,?)", (cur.lastrowid, datetime.now().isoformat()))
        return True, "Account created. You can sign in now."
    except sqlite3.IntegrityError:
        return False, "An account with that email already exists."


def login(email: str, password: str) -> dict[str, Any] | None:
    with connect() as db:
        row = db.execute("SELECT * FROM users WHERE email=?", (email.strip().lower(),)).fetchone()
    if row and verify_password(password, row["password_hash"]):
        r_dict = dict(row)
        return {
            "id": r_dict["id"],
            "name": r_dict["name"],
            "email": r_dict["email"],
            "role": r_dict.get("role", "employee"),
            "assessment_status": r_dict.get("assessment_status", "pending"),
            "current_level": r_dict.get("current_level", "Not Assessed"),
            "registration_source": r_dict.get("registration_source", "dataset"),
            "initial_assessment_required": int(r_dict.get("initial_assessment_required", 0) or 0),
            "initial_assessment_completed": int(r_dict.get("initial_assessment_completed", 1) or 0),
        }
    return None


# -----------------------------------------------------------------------------
# Persistent Session Management ("Remember Me")
# -----------------------------------------------------------------------------

def create_persistent_session(user_id: int) -> str:
    """Creates a new persistent session in SQLite and returns the signed cookie token."""
    raw_token = secrets.token_urlsafe(32)
    signed_token = _sign_token(raw_token)
    token_hash = _hash_token(raw_token)
    now_iso = datetime.now().isoformat()
    expires_at = (datetime.now() + timedelta(days=SESSION_LIFETIME_DAYS)).isoformat()
    with connect() as db:
        db.execute(
            "INSERT INTO sessions(user_id, token_hash, created_at, expires_at, revoked, last_used_at) VALUES(?,?,?,?,0,?)",
            (user_id, token_hash, now_iso, expires_at, now_iso)
        )
    return signed_token


def validate_persistent_session(signed_token: str | None) -> dict[str, Any] | None:
    """Validates a signed persistent session token against SQLite.
    Returns user dict with session details if valid, or None if invalid/expired/revoked."""
    if not signed_token or not isinstance(signed_token, str):
        return None
    raw_token = _verify_signed_token(signed_token)
    if not raw_token:
        return None
    token_hash = _hash_token(raw_token)
    with connect() as db:
        row = db.execute(
            "SELECT s.*, u.name, u.email FROM sessions s JOIN users u ON s.user_id=u.id WHERE s.token_hash=? AND s.revoked=0",
            (token_hash,)
        ).fetchone()
        if not row:
            return None
        expires_at = datetime.fromisoformat(row["expires_at"])
        if datetime.now() > expires_at:
            db.execute("UPDATE sessions SET revoked=1 WHERE id=?", (row["id"],))
            return None
        # Renew last_used_at and update expiration if past midpoint
        now = datetime.now()
        now_iso = now.isoformat()
        try:
            created_dt = datetime.fromisoformat(row["created_at"])
            midpoint = created_dt + timedelta(days=SESSION_LIFETIME_DAYS / 2)
            if now > midpoint:
                new_expires = (now + timedelta(days=SESSION_LIFETIME_DAYS)).isoformat()
                db.execute("UPDATE sessions SET last_used_at=?, expires_at=? WHERE id=?", (now_iso, new_expires, row["id"]))
            else:
                db.execute("UPDATE sessions SET last_used_at=? WHERE id=?", (now_iso, row["id"]))
        except Exception:
            db.execute("UPDATE sessions SET last_used_at=? WHERE id=?", (now_iso, row["id"]))

        return {
            "id": row["user_id"],
            "name": row["name"],
            "email": row["email"],
            "session_id": row["id"],
            "raw_token": raw_token,
            "signed_token": signed_token,
        }


def revoke_session(signed_token: str | None) -> None:
    """Revokes a persistent session token in SQLite."""
    if not signed_token or not isinstance(signed_token, str):
        return
    raw_token = _verify_signed_token(signed_token)
    if not raw_token:
        try:
            raw_token = signed_token.split(".", 1)[0]
        except Exception:
            return
    token_hash = _hash_token(raw_token)
    with connect() as db:
        db.execute("UPDATE sessions SET revoked=1 WHERE token_hash=?", (token_hash,))


def revoke_all_user_sessions(user_id: int) -> None:
    """Revokes all active sessions for a user (e.g., upon password reset)."""
    with connect() as db:
        db.execute("UPDATE sessions SET revoked=1 WHERE user_id=?", (user_id,))


# -----------------------------------------------------------------------------
# Password Recovery / Reset Workflow
# -----------------------------------------------------------------------------

def send_reset_email(to_email: str, reset_url: str) -> bool:
    """Sends password reset email via SMTP with HTML/plain-text templates."""
    smtp_host = os.getenv("SMTP_HOST", "")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_password = os.getenv("SMTP_PASSWORD", "")
    smtp_sender = os.getenv("SMTP_SENDER", smtp_user or "noreply@talentsphere.io")
    smtp_use_tls = os.getenv("SMTP_USE_TLS", "true").lower() in ("true", "1", "yes")
    smtp_use_ssl = os.getenv("SMTP_USE_SSL", "false").lower() in ("true", "1", "yes")

    if not smtp_host:
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = "Reset Your TalentSphere Password"
    msg["From"] = smtp_sender
    msg["To"] = to_email

    text_body = f"""Hello,

We received a request to reset your password for TalentSphere.

Please use the following link to set a new password:
{reset_url}

This link is valid for {RESET_TOKEN_EXPIRE_MINUTES} minutes and can only be used once.

If you did not request this password reset, please ignore this email.

Best regards,
The TalentSphere Team
"""

    html_body = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #F8FAFC; margin: 0; padding: 24px; color: #1E293B; }}
.card {{ max-width: 540px; margin: 0 auto; background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 32px; box-shadow: 0 4px 12px rgba(0,0,0,0.05); }}
.header {{ font-size: 20px; font-weight: 700; color: #111827; margin-bottom: 12px; }}
.btn {{ display: inline-block; background-color: #2563EB; color: #FFFFFF !important; font-weight: 600; font-size: 14px; padding: 12px 24px; border-radius: 8px; text-decoration: none; margin: 20px 0; }}
.footer {{ font-size: 12px; color: #94A3B8; margin-top: 24px; border-top: 1px solid #F1F5F9; padding-top: 16px; }}
</style>
</head>
<body>
<div class="card">
    <div class="header">Reset Your TalentSphere Password</div>
    <p>Hello,</p>
    <p>We received a request to reset your TalentSphere account password. Click the button below to choose a new password:</p>
    <p><a href="{reset_url}" class="btn">Reset Password</a></p>
    <p style="font-size: 13px; color: #64748B;">This link is valid for <b>{RESET_TOKEN_EXPIRE_MINUTES} minutes</b> and can only be used once.</p>
    <p style="font-size: 12px; color: #94A3B8; word-break: break-all;">If the button above does not work, copy and paste this link into your browser:<br>{reset_url}</p>
    <div class="footer">If you did not request this, you can safely ignore this email. Your password will remain unchanged.</div>
</div>
</body>
</html>
"""
    msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    try:
        if smtp_use_ssl:
            with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=15) as server:
                if smtp_user and smtp_password:
                    server.login(smtp_user, smtp_password)
                server.sendmail(smtp_sender, [to_email], msg.as_string())
        else:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
                if smtp_use_tls:
                    server.starttls()
                if smtp_user and smtp_password:
                    server.login(smtp_user, smtp_password)
                server.sendmail(smtp_sender, [to_email], msg.as_string())
        return True
    except Exception as exc:
        logger.error("Failed to send password reset email via SMTP: %s", exc)
        return False


def get_app_base_url() -> str:
    """Detects the application's base URL from environment or Streamlit runtime configuration."""
    env_url = os.getenv("APP_BASE_URL", "").strip().rstrip("/")
    if env_url:
        return env_url
    port = 8501
    try:
        import streamlit as st
        if hasattr(st, "config"):
            st_port = st.config.get_option("server.port")
            if st_port:
                port = int(st_port)
    except Exception:
        pass
    port = int(os.getenv("STREAMLIT_SERVER_PORT", os.getenv("PORT", port)))
    return f"http://localhost:{port}"


class ResetRequestResult(tuple):
    """A 2-tuple (ok, message) for full backward compatibility, with .token and .reset_url attributes."""
    def __new__(cls, ok: bool, message: str, token: str | None = None, reset_url: str | None = None):
        return super().__new__(cls, (ok, message))

    def __init__(self, ok: bool, message: str, token: str | None = None, reset_url: str | None = None):
        self.ok = ok
        self.message = message
        self.token = token
        self.reset_url = reset_url


def request_password_reset(email: str, return_token: bool = False) -> ResetRequestResult | tuple[bool, str, str | None]:
    """Initiates a password reset for the specified email.
    Validates whether the email exists in users table. If not, returns an error.
    If registered, generates a cryptographically secure single-use token,
    hashes the token in SQLite password_resets, and constructs the reset URL.
    Does NOT print, log, or display the reset URL in the terminal.
    Dispatches via SMTP if configured."""
    clean_email = email.strip().lower()
    if not clean_email:
        res = ResetRequestResult(False, "Please enter your work email address.")
        return (False, "Please enter your work email address.", None) if return_token else res
    if "@" not in clean_email or "." not in clean_email:
        res = ResetRequestResult(False, "Please enter a valid work email address (e.g., name@company.com).")
        return (False, "Please enter a valid work email address (e.g., name@company.com).", None) if return_token else res

    with connect() as db:
        user = db.execute("SELECT id, name, email FROM users WHERE email=?", (clean_email,)).fetchone()
        if not user:
            res = ResetRequestResult(False, "This email address is not registered. Please enter a valid registered email address.")
            return (False, "This email address is not registered. Please enter a valid registered email address.", None) if return_token else res

        user_id = user["id"]
        # Rate limit checks:
        # 1. Cooldown since last request (60s)
        last_req = db.execute(
            "SELECT created_at FROM password_resets WHERE user_id=? ORDER BY id DESC LIMIT 1",
            (user_id,)
        ).fetchone()
        if last_req:
            try:
                last_time = datetime.fromisoformat(last_req["created_at"])
                if datetime.now() - last_time < timedelta(seconds=RESET_COOLDOWN_SECONDS):
                    msg = f"A reset request was recently submitted. Please wait {RESET_COOLDOWN_SECONDS} seconds before requesting another."
                    return (False, msg, None) if return_token else ResetRequestResult(False, msg)
            except Exception:
                pass

        # 2. Maximum 5 requests in last 15 minutes
        recent_threshold = (datetime.now() - timedelta(minutes=15)).isoformat()
        count_recent = db.execute(
            "SELECT COUNT(*) as cnt FROM password_resets WHERE user_id=? AND created_at > ?",
            (user_id, recent_threshold)
        ).fetchone()["cnt"]
        if count_recent >= 5:
            msg = "Too many password reset requests. Please wait 15 minutes before trying again."
            return (False, msg, None) if return_token else ResetRequestResult(False, msg)

        # Generate single-use reset token
        raw_token = secrets.token_urlsafe(32)
        token_hash = _hash_token(raw_token)
        now_iso = datetime.now().isoformat()
        expires_at = (datetime.now() + timedelta(minutes=RESET_TOKEN_EXPIRE_MINUTES)).isoformat()

        db.execute(
            "INSERT INTO password_resets(user_id, token_hash, expires_at, used, created_at) VALUES(?,?,?,0,?)",
            (user_id, token_hash, expires_at, now_iso)
        )

    # Build reset link using detected base URL and port
    app_base_url = get_app_base_url()
    reset_url = f"{app_base_url}/?reset_token={raw_token}"

    # NOTE: Reset URL and raw token are strictly NOT printed or logged to terminal
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    if smtp_host:
        email_sent = send_reset_email(clean_email, reset_url)
        if email_sent:
            success_msg = "A password reset link has been sent to your email address. Please check your inbox."
        else:
            success_msg = "Password reset token generated successfully."
    else:
        success_msg = "Password reset token generated successfully."

    if return_token:
        return True, success_msg, raw_token
    return ResetRequestResult(True, success_msg, raw_token, reset_url)


def validate_reset_token(raw_token: str | None) -> dict[str, Any] | None:
    """Validates a password reset token.
    Returns token record with user details if valid, or None if invalid/expired/used."""
    if not raw_token or not isinstance(raw_token, str):
        return None
    token_hash = _hash_token(raw_token)
    with connect() as db:
        row = db.execute(
            "SELECT pr.*, u.name, u.email FROM password_resets pr JOIN users u ON pr.user_id=u.id WHERE pr.token_hash=?",
            (token_hash,)
        ).fetchone()
        if not row:
            return None
        if row["used"] == 1:
            return None
        if datetime.now() > datetime.fromisoformat(row["expires_at"]):
            return None
        return {
            "user_id": row["user_id"],
            "name": row["name"],
            "email": row["email"],
            "reset_id": row["id"],
            "expires_at": row["expires_at"],
        }


def reset_password(raw_token: str, new_password: str) -> tuple[bool, str]:
    """Resets the user's password using a valid reset token.
    Invalidates all outstanding reset tokens and revokes all active sessions for that user."""
    token_info = validate_reset_token(raw_token)
    if not token_info:
        return False, "This password reset link is invalid or has expired. Please request a new link."

    new_password = new_password.strip()
    if len(new_password) < 8:
        return False, "Your new password must contain at least 8 characters."
    if not (any(c.isalpha() for c in new_password) and any(c.isdigit() for c in new_password)):
        return False, "Your new password must include both letters and numbers."

    user_id = token_info["user_id"]
    new_hash = _password(new_password)

    with connect() as db:
        # Update user's password hash
        db.execute("UPDATE users SET password_hash=? WHERE id=?", (new_hash, user_id))
        # Invalidate all reset tokens for this user immediately (prevent reuse)
        db.execute("UPDATE password_resets SET used=1 WHERE user_id=?", (user_id,))
        # Revoke all persistent sessions across devices
        db.execute("UPDATE sessions SET revoked=1 WHERE user_id=?", (user_id,))

    return True, "Your password has been reset successfully. You can now sign in with your new password."


PROFILE_FIELDS = ["phone", "location", "job_title", "department", "company", "industry", "employment_type", "years_experience", "summary", "linkedin", "github", "portfolio", "target_role", "target_level", "target_industry", "timeline", "career_goal", "education", "certifications", "projects", "experience", "resume_text"]


def get_profile(user_id: int) -> dict[str, Any]:
    with connect() as db:
        row = db.execute("SELECT u.name,u.email,p.* FROM users u JOIN profiles p ON u.id=p.user_id WHERE u.id=?", (user_id,)).fetchone()
    return dict(row) if row else {}


def parse_json_field(val: Any, default: Any = None) -> Any:
    """Safely decodes JSON strings or returns list/dict structures."""
    if default is None:
        default = []
    if val is None or val == "":
        return default
    if isinstance(val, (list, dict)):
        return val
    if isinstance(val, str):
        trimmed = val.strip()
        if (trimmed.startswith("[") and trimmed.endswith("]")) or (trimmed.startswith("{") and trimmed.endswith("}")):
            try:
                return json.loads(trimmed)
            except Exception:
                pass
        if isinstance(default, list) and trimmed:
            return [{"description": line.strip()} for line in trimmed.splitlines() if line.strip()]
    return default


def update_user_account(user_id: int, name: str, email: str | None = None) -> tuple[bool, str]:
    """Updates user full name and email address in users table with uniqueness checks."""
    clean_name = name.strip()
    if not clean_name:
        return False, "Full name cannot be blank."
    with connect() as db:
        if email:
            clean_email = email.strip().lower()
            if "@" not in clean_email or "." not in clean_email:
                return False, "Please provide a valid email address."
            existing = db.execute("SELECT id FROM users WHERE email=? AND id != ?", (clean_email, user_id)).fetchone()
            if existing:
                return False, "This email address is already associated with another account."
            db.execute("UPDATE users SET name=?, email=? WHERE id=?", (clean_name, clean_email, user_id))
        else:
            db.execute("UPDATE users SET name=? WHERE id=?", (clean_name, user_id))
    return True, "User account successfully updated."


def save_profile(user_id: int, values: dict[str, Any]) -> None:
    if "name" in values or "email" in values:
        name_val = values.get("name")
        email_val = values.get("email")
        if name_val:
            update_user_account(user_id, name_val, email_val)
    fields = [f for f in PROFILE_FIELDS if f in values]
    if not fields:
        return
    with connect() as db:
        db.execute("INSERT OR IGNORE INTO profiles(user_id, updated_at) VALUES(?,?)", (user_id, datetime.now().isoformat()))
        processed = []
        for f in fields:
            v = values[f]
            if isinstance(v, (list, dict)):
                v = json.dumps(v)
            processed.append(v)
        sql = ",".join(f"{f}=?" for f in fields) + ",updated_at=?"
        db.execute(f"UPDATE profiles SET {sql} WHERE user_id=?", processed + [datetime.now().isoformat(), user_id])


def get_resume_draft(user_id: int) -> dict[str, Any]:
    """Retrieves user-specific resume builder draft, prefilling from master profile if not yet saved."""
    with connect() as db:
        row = db.execute("SELECT resume_data, selected_template FROM resume_drafts WHERE user_id=?", (user_id,)).fetchone()
        if row and row["resume_data"]:
            try:
                data = json.loads(row["resume_data"])
                template = row["selected_template"] or "puffin"
                if isinstance(data, dict):
                    data.setdefault("custom_sections", [])
                    data.setdefault("achievements", [])
                    data.setdefault("references", [])
                    if "city" not in data or "country" not in data:
                        loc = data.get("location", "")
                        parts = [p.strip() for p in loc.split(",") if p.strip()]
                        data.setdefault("city", parts[0] if parts else "")
                        data.setdefault("country", parts[1] if len(parts) > 1 else "")
                    return {"resume_data": data, "selected_template": template}
            except Exception:
                pass

    user = get_user_by_id(user_id) or {}
    prof = get_profile(user_id) or {}
    sk_list = list_skills(user_id) or []

    full_name = user.get("name") or prof.get("name") or ""
    name_parts = full_name.split()
    first_name = name_parts[0] if name_parts else ""
    last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else ""

    edu_raw = parse_json_field(prof.get("education", []))
    exp_raw = parse_json_field(prof.get("experience", []))
    proj_raw = parse_json_field(prof.get("projects", []))
    cert_raw = parse_json_field(prof.get("certifications", []))

    loc_str = prof.get("location", "")
    loc_parts = [p.strip() for p in loc_str.split(",") if p.strip()]
    city_val = loc_parts[0] if loc_parts else ""
    country_val = loc_parts[1] if len(loc_parts) > 1 else ""

    initial_data = {
        "first_name": first_name,
        "last_name": last_name,
        "job_title": prof.get("job_title", ""),
        "email": user.get("email") or prof.get("email", ""),
        "phone": prof.get("phone", ""),
        "location": loc_str,
        "city": city_val,
        "country": country_val,
        "linkedin": prof.get("linkedin", ""),
        "portfolio": prof.get("portfolio") or prof.get("github", ""),
        "summary": prof.get("summary", ""),
        "education": edu_raw if isinstance(edu_raw, list) else [],
        "experience": exp_raw if isinstance(exp_raw, list) else [],
        "projects": proj_raw if isinstance(proj_raw, list) else [],
        "skills": [{"name": s.get("name", ""), "category": s.get("category", "Technical"), "proficiency": s.get("proficiency", "Intermediate")} for s in sk_list] if isinstance(sk_list, list) else [],
        "certifications": cert_raw if isinstance(cert_raw, list) else [],
        "achievements": [],
        "references": [],
        "custom_sections": [],
        "languages": [{"name": "English", "proficiency": "Fluent"}],
        "job_preferences": {
            "share_with_recruiters": False,
            "desired_salary": "$120,000",
            "notice_period": "30 Days",
            "work_mode": "Hybrid",
            "hidden": False,
        },
        "filename": f"{first_name}_{last_name}_Resume".strip("_") or "Resume",
    }
    return {"resume_data": initial_data, "selected_template": "puffin"}


def save_resume_draft(user_id: int, resume_data: dict[str, Any], selected_template: str = "puffin") -> None:
    """Safely saves user's customized resume draft without modifying their master profile."""
    with connect() as db:
        db.execute(
            "INSERT OR REPLACE INTO resume_drafts(user_id, resume_data, selected_template, updated_at) VALUES (?, ?, ?, ?)",
            (user_id, json.dumps(resume_data), selected_template, datetime.now().isoformat())
        )


def extract_resume_text(file_source: Any, filename: str = "") -> str:
    """Extracts plain text from a resume document buffer, bytes, or file path.
    Supports PDF (.pdf), Word (.docx), and Plain Text (.txt, .md).
    Returns clean stripped text string.
    """
    if not file_source:
        return ""

    resolved_name = filename or getattr(file_source, "name", "") or ""
    lower_name = resolved_name.lower()

    raw_bytes: bytes = b""
    if isinstance(file_source, (str, Path)):
        p = Path(file_source)
        if not p.exists():
            return ""
        raw_bytes = p.read_bytes()
        if not lower_name:
            lower_name = p.name.lower()
    elif isinstance(file_source, bytes):
        raw_bytes = file_source
    elif hasattr(file_source, "read"):
        pos = file_source.tell() if hasattr(file_source, "tell") else None
        if hasattr(file_source, "seek"):
            file_source.seek(0)
        raw_bytes = file_source.read()
        if pos is not None and hasattr(file_source, "seek"):
            file_source.seek(pos)
    else:
        try:
            raw_bytes = bytes(file_source)
        except Exception:
            return ""

    if not raw_bytes:
        return ""

    is_pdf = lower_name.endswith(".pdf") or raw_bytes.startswith(b"%PDF")
    is_docx = lower_name.endswith(".docx") or (raw_bytes.startswith(b"PK\x03\x04") and not is_pdf)

    # 1. PDF Extraction
    if is_pdf:
        if PdfReader is not None:
            try:
                reader = PdfReader(io.BytesIO(raw_bytes))
                page_texts = []
                for page in reader.pages:
                    txt = page.extract_text()
                    if txt:
                        page_texts.append(txt.strip())
                return "\n\n".join(page_texts).strip()
            except Exception as e:
                logger.warning("Failed to extract PDF with pypdf: %s", e)
        text_matches = re.findall(rb"\(([^()]{3,})\)Tj", raw_bytes)
        if text_matches:
            return "\n".join(m.decode("latin-1", errors="ignore") for m in text_matches).strip()
        return ""

    # 2. DOCX Extraction
    if is_docx:
        if Document is not None:
            try:
                doc = Document(io.BytesIO(raw_bytes))
                paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
                table_texts = []
                for table in doc.tables:
                    for row in table.rows:
                        row_content = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                        if row_content:
                            table_texts.append(" | ".join(row_content))
                combined = paragraphs + table_texts
                return "\n".join(combined).strip()
            except Exception as e:
                logger.warning("Failed to extract DOCX with python-docx: %s", e)
        try:
            import zipfile
            with zipfile.ZipFile(io.BytesIO(raw_bytes)) as z:
                xml_content = z.read("word/document.xml").decode("utf-8", errors="ignore")
                clean = re.sub(r"<[^>]+>", " ", xml_content)
                return re.sub(r"\s+", " ", clean).strip()
        except Exception:
            pass
        return ""

    # 3. Plain Text / Markdown Fallback
    try:
        return raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        try:
            return raw_bytes.decode("latin-1")
        except Exception:
            return raw_bytes.decode("utf-8", errors="ignore")


def parse_resume_data(text: str) -> dict[str, Any]:
    """Parses extracted resume text into structured components:
    - contact information (email, phone, urls)
    - detected skills matching system skills catalog
    - section headers found
    - summary / overview snippet
    - metrics (word count, char count, estimated reading time)
    """
    clean_text = (text or "").strip()
    if not clean_text:
        return {
            "email": "",
            "phone": "",
            "urls": [],
            "matched_skills": [],
            "sections": [],
            "summary_snippet": "",
            "word_count": 0,
            "char_count": 0,
            "reading_time_minutes": 0,
        }

    email_match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", clean_text)
    email = email_match.group(0) if email_match else ""

    phone_match = re.search(r"(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}", clean_text)
    phone = phone_match.group(0).strip() if phone_match else ""

    url_matches = re.findall(r"(?:https?://)?(?:www\.)?(?:linkedin\.com/[\w/-]+|github\.com/[\w/-]+|[a-zA-Z0-9-]+\.(?:io|com|org|dev)/[\w/-]*)", clean_text)
    urls = list(dict.fromkeys(url_matches))

    detected_skills = []
    text_lower = clean_text.lower()
    all_catalog_skills = set()
    for spec in ROLE_CATALOG.values():
        all_catalog_skills.update(spec.get("skills", {}).keys())
    common_skills = [
        "Python", "Java", "SQL", "Docker", "Kubernetes", "AWS", "Azure", "GCP",
        "React", "Node.js", "Git", "Terraform", "Linux", "CI/CD", "DevOps",
        "System Design", "Leadership", "Agile", "Scrum", "Machine Learning", "FastAPI"
    ]
    all_catalog_skills.update(common_skills)
    for skill in sorted(all_catalog_skills):
        pattern = r"\b" + re.escape(skill.lower()) + r"\b"
        if re.search(pattern, text_lower):
            detected_skills.append(skill)

    possible_sections = [
        "Summary", "Experience", "Work Experience", "Professional Experience",
        "Education", "Skills", "Technical Skills", "Certifications",
        "Projects", "Achievements", "Languages", "Publications"
    ]
    found_sections = []
    for sec in possible_sections:
        if re.search(r"(?im)^(?:[#\*\-\s]*)" + re.escape(sec) + r"(?:\s*[:\-])?$", clean_text):
            found_sections.append(sec)

    words = clean_text.split()
    word_count = len(words)
    char_count = len(clean_text)
    reading_time = max(1, round(word_count / 200)) if word_count > 0 else 0
    summary_snippet = clean_text[:300].strip() + ("..." if len(clean_text) > 300 else "")

    return {
        "email": email,
        "phone": phone,
        "urls": urls,
        "matched_skills": detected_skills,
        "sections": found_sections,
        "summary_snippet": summary_snippet,
        "word_count": word_count,
        "char_count": char_count,
        "reading_time_minutes": reading_time,
    }


def list_skills(user_id: int) -> list[dict[str, Any]]:
    with connect() as db:
        return [dict(r) for r in db.execute("SELECT * FROM skills WHERE user_id=? ORDER BY category,name", (user_id,))]


def add_skill(user_id: int, name: str, category: str, proficiency: str, years: float, progress: int | None = None) -> tuple[bool, str]:
    normalized_name = name.strip()
    if not normalized_name:
        return False, "Skill name is required."

    level_defaults = {"Beginner": 40, "Intermediate": 70, "Advanced": 85, "Expert": 95}
    if progress is None:
        progress = level_defaults.get(proficiency, 60)

    try:
        with connect() as db:
            existing = db.execute("SELECT 1 FROM skills WHERE user_id=? AND LOWER(name)=LOWER(?)", (user_id, normalized_name)).fetchone()
            if existing:
                return False, "That skill is already in your profile."
            cols = [r["name"] for r in db.execute("PRAGMA table_info(skills)").fetchall()]
            if "progress" in cols:
                db.execute(
                    "INSERT INTO skills(user_id,name,category,proficiency,years,progress) VALUES(?,?,?,?,?,?)",
                    (user_id, normalized_name, category, proficiency, years, progress)
                )
            else:
                db.execute(
                    "INSERT INTO skills(user_id,name,category,proficiency,years) VALUES(?,?,?,?,?)",
                    (user_id, normalized_name, category, proficiency, years)
                )
        return True, "Skill added."
    except sqlite3.IntegrityError:
        return False, "That skill is already in your profile."


def delete_skill(user_id: int, skill_id: int) -> bool:
    with connect() as db:
        cur = db.execute("DELETE FROM skills WHERE id=? AND user_id=?", (skill_id, user_id))
        return cur.rowcount > 0


def add_assessment(user_id: int, category: str, score: int, notes: str = "") -> bool:
    with connect() as db:
        cols = [r["name"] for r in db.execute("PRAGMA table_info(assessments)").fetchall()]
        if "notes" in cols:
            db.execute("INSERT INTO assessments(user_id,category,score,created_at,notes) VALUES(?,?,?,?,?)",
                       (user_id, category, score, date.today().isoformat(), notes.strip()))
        else:
            db.execute("INSERT INTO assessments(user_id,category,score,created_at) VALUES(?,?,?,?)",
                       (user_id, category, score, date.today().isoformat()))
    return True


def get_assessments(user_id: int) -> list[dict[str, Any]]:
    with connect() as db:
        return [dict(r) for r in db.execute("SELECT * FROM assessments WHERE user_id=? ORDER BY created_at DESC, id DESC", (user_id,))]


def save_progress(user_id: int, item: str, percent: int) -> None:
    with connect() as db:
        db.execute("INSERT INTO progress(user_id,item,percent,status,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(user_id,item) DO UPDATE SET percent=excluded.percent,status=excluded.status,updated_at=excluded.updated_at", (user_id, item, percent, "Complete" if percent == 100 else "In progress", date.today().isoformat()))


def get_progress(user_id: int) -> list[dict[str, Any]]:
    with connect() as db:
        return [dict(r) for r in db.execute("SELECT * FROM progress WHERE user_id=? ORDER BY item", (user_id,))]


def save_goal(user_id: int, title: str, goal_type: str, target_date: str, status: str, progress: int, description: str = "") -> tuple[bool, str]:
    """Persists a career goal to the progress table with complete goal attributes."""
    clean_title = title.strip()
    if not clean_title:
        return False, "Goal title cannot be empty."
    with connect() as db:
        cols = [r["name"] for r in db.execute("PRAGMA table_info(progress)").fetchall()]
        if "goal_type" in cols:
            db.execute(
                """INSERT INTO progress(user_id, item, percent, status, updated_at, goal_type, target_date, description)
                   VALUES(?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(user_id, item) DO UPDATE SET
                       percent=excluded.percent,
                       status=excluded.status,
                       updated_at=excluded.updated_at,
                       goal_type=excluded.goal_type,
                       target_date=excluded.target_date,
                       description=excluded.description""",
                (user_id, clean_title, progress, status, date.today().isoformat(), goal_type, target_date.strip(), description.strip())
            )
        else:
            db.execute(
                """INSERT INTO progress(user_id, item, percent, status, updated_at)
                   VALUES(?, ?, ?, ?, ?)
                   ON CONFLICT(user_id, item) DO UPDATE SET
                       percent=excluded.percent,
                       status=excluded.status,
                       updated_at=excluded.updated_at""",
                (user_id, clean_title, progress, status, date.today().isoformat())
            )
    return True, "Career goal saved."


def list_goals(user_id: int) -> list[dict[str, Any]]:
    """Retrieves all defined career goals for the specified user from SQLite."""
    with connect() as db:
        cols = [r["name"] for r in db.execute("PRAGMA table_info(progress)").fetchall()]
        if "goal_type" in cols:
            rows = db.execute(
                "SELECT * FROM progress WHERE user_id=? AND goal_type IS NOT NULL AND goal_type != '' ORDER BY id",
                (user_id,)
            ).fetchall()
        else:
            rows = db.execute("SELECT * FROM progress WHERE user_id=? ORDER BY id", (user_id,)).fetchall()
        return [dict(r) for r in rows]


def delete_goal(user_id: int, item: str) -> bool:
    """Deletes a career goal record for the specified user."""
    with connect() as db:
        cur = db.execute("DELETE FROM progress WHERE user_id=? AND item=?", (user_id, item.strip()))
        return cur.rowcount > 0


def save_recommendation_status(user_id: int, topic: str, status: str) -> None:
    """Saves or updates tracking status for a recommendation topic in SQLite."""
    s_clean = (status or "").strip().lower()
    if s_clean in ["completed", "complete"]:
        norm_status = "Completed"
        percent = 100
    elif s_clean in ["in progress", "in_progress"]:
        norm_status = "In Progress"
        percent = 50
    else:
        norm_status = "Not Started"
        percent = 0

    item_name = topic.strip()
    with connect() as db:
        db.execute(
            """INSERT INTO progress(user_id, item, percent, status, updated_at)
               VALUES(?, ?, ?, ?, ?)
               ON CONFLICT(user_id, item) DO UPDATE SET
                   percent=excluded.percent,
                   status=excluded.status,
                   updated_at=excluded.updated_at""",
            (user_id, item_name, percent, norm_status, date.today().isoformat()),
        )


def get_recommendation_statuses(user_id: int) -> dict[str, str]:
    """Returns mapping of topic (lowercase) to normalized status."""
    mapping = {}
    with connect() as db:
        rows = db.execute("SELECT item, status FROM progress WHERE user_id=?", (user_id,)).fetchall()
        for r in rows:
            st_val = (r["status"] or "").strip().lower()
            if st_val in ["completed", "complete"]:
                norm = "Completed"
            elif st_val in ["in progress", "in_progress"]:
                norm = "In Progress"
            else:
                norm = "Not Started"
            mapping[r["item"].strip().lower()] = norm
    return mapping


def profile_completion(profile: dict[str, Any], skills: list[dict[str, Any]]) -> tuple[int, list[str]]:
    checks = {"Phone and location": bool(profile.get("phone") and profile.get("location")), "Current role and employer": bool(profile.get("job_title") and profile.get("company")), "Professional summary": bool(profile.get("summary")), "Education": bool(profile.get("education")), "Skills": bool(skills), "Experience": bool(profile.get("experience")), "Certifications": bool(profile.get("certifications")), "Projects": bool(profile.get("projects")), "Career goal and target role": bool(profile.get("career_goal") and profile.get("target_role")), "Professional link": bool(profile.get("linkedin") or profile.get("github") or profile.get("portfolio")), "Resume content": bool(profile.get("resume_text"))}
    missing = [label for label, done in checks.items() if not done]
    return round(100 * (len(checks) - len(missing)) / len(checks)), missing


def calculate_profile_completion_details(profile: dict[str, Any], skills: list[dict[str, Any]], user: dict[str, Any] | None = None) -> dict[str, Any]:
    """Dynamically calculates weighted profile completion percentage and section breakdown.
    
    Sensible weights:
    - Personal Information: 15% (Name, Email, Phone, Location)
    - Professional Summary: 15% (Job Title / Headline, Summary text)
    - Education: 15% (At least 1 valid education entry)
    - Work Experience: 15% (At least 1 valid experience entry)
    - Projects: 15% (At least 1 valid project entry)
    - Skills & Certifications: 15% (Skills recorded: 8%, Certifications: 7%)
    - Career Goals: 10% (Target Role: 5%, Career Goal: 5%)
    Total = 100%. Optional fields (LinkedIn, Portfolio) do not penalize users.
    """
    user_info = user or {}
    name = (user_info.get("name") or profile.get("name") or "").strip()
    email = (user_info.get("email") or profile.get("email") or "").strip()
    phone = (profile.get("phone") or "").strip()
    location = (profile.get("location") or "").strip()

    # 1. Personal Information (15%)
    personal_missing = []
    if not name:
        personal_missing.append("Full Name")
    if not email or "@" not in email:
        personal_missing.append("Email Address")
    if not phone:
        personal_missing.append("Phone Number")
    if not location:
        personal_missing.append("Location")
    personal_complete = len(personal_missing) == 0
    personal_weight = 15 if personal_complete else round(15 * (4 - len(personal_missing)) / 4)

    # 2. Professional Summary (15%)
    summary_missing = []
    job_title = (profile.get("job_title") or "").strip()
    summary = (profile.get("summary") or "").strip()
    if not job_title:
        summary_missing.append("Headline / Job Title")
    if not summary or len(summary) < 15:
        summary_missing.append("Professional Summary")
    summary_complete = len(summary_missing) == 0
    summary_weight = 15 if summary_complete else round(15 * (2 - len(summary_missing)) / 2)

    # 3. Education (15%)
    edu_list = parse_json_field(profile.get("education", []))
    edu_valid = [e for e in edu_list if (isinstance(e, dict) and ((e.get("institution") or "").strip() or (e.get("degree") or "").strip())) or (isinstance(e, str) and e.strip() and e.strip() not in ("[]", "{}"))]
    edu_complete = len(edu_valid) > 0
    edu_weight = 15 if edu_complete else 0

    # 4. Work Experience (15%)
    exp_list = parse_json_field(profile.get("experience", []))
    exp_valid = [e for e in exp_list if (isinstance(e, dict) and ((e.get("company") or "").strip() or (e.get("role") or "").strip())) or (isinstance(e, str) and e.strip() and e.strip() not in ("[]", "{}"))]
    exp_complete = len(exp_valid) > 0
    exp_weight = 15 if exp_complete else 0

    # 5. Projects (15%)
    proj_list = parse_json_field(profile.get("projects", []))
    proj_valid = [p for p in proj_list if (isinstance(p, dict) and (p.get("title") or "").strip()) or (isinstance(p, str) and p.strip() and p.strip() not in ("[]", "{}"))]
    proj_complete = len(proj_valid) > 0
    proj_weight = 15 if proj_complete else 0

    # 6. Skills & Certifications (15%)
    has_skills = bool(skills and len(skills) > 0)
    cert_list = parse_json_field(profile.get("certifications", []))
    cert_valid = [c for c in cert_list if (isinstance(c, dict) and ((c.get("name") or "").strip() or (c.get("issuer") or "").strip())) or (isinstance(c, str) and c.strip() and c.strip() not in ("[]", "{}"))]
    has_certs = len(cert_valid) > 0
    skills_certs_weight = (8 if has_skills else 0) + (7 if has_certs else 0)
    skills_certs_complete = has_skills and has_certs

    # 7. Career Goals (10%)
    target_role = (profile.get("target_role") or "").strip()
    career_goal = (profile.get("career_goal") or "").strip()
    goals_missing = []
    if not target_role:
        goals_missing.append("Target Role")
    if not career_goal:
        goals_missing.append("Career Goal")
    goals_complete = len(goals_missing) == 0
    goals_weight = (5 if target_role else 0) + (5 if career_goal else 0)

    total_score = min(100, max(0, personal_weight + summary_weight + edu_weight + exp_weight + proj_weight + skills_certs_weight + goals_weight))

    sections_status = [
        {
            "name": "Personal Information",
            "complete": personal_complete,
            "weight": personal_weight,
            "max_weight": 15,
            "missing": personal_missing,
            "suggestion": "Add your phone number and location so recruiters and hiring managers can reach you." if personal_missing else "Contact details are complete."
        },
        {
            "name": "Professional Summary",
            "complete": summary_complete,
            "weight": summary_weight,
            "max_weight": 15,
            "missing": summary_missing,
            "suggestion": "Write a concise professional summary highlighting your core strengths and domain leadership." if summary_missing else "Summary is clearly articulated."
        },
        {
            "name": "Education",
            "complete": edu_complete,
            "weight": edu_weight,
            "max_weight": 15,
            "missing": ["Degree & Institution"] if not edu_complete else [],
            "suggestion": "Add your academic degrees, colleges, or universities under Education." if not edu_complete else "Education entries recorded."
        },
        {
            "name": "Work Experience",
            "complete": exp_complete,
            "weight": exp_weight,
            "max_weight": 15,
            "missing": ["Work Experience Roles"] if not exp_complete else [],
            "suggestion": "Document your past roles, companies, and key achievements." if not exp_complete else "Work history is documented."
        },
        {
            "name": "Projects",
            "complete": proj_complete,
            "weight": proj_weight,
            "max_weight": 15,
            "missing": ["Practical Projects"] if not proj_complete else [],
            "suggestion": "Showcase at least one hands-on project with technologies used and quantifiable results." if not proj_complete else "Project evidence is available."
        },
        {
            "name": "Skills & Certifications",
            "complete": skills_certs_complete,
            "weight": skills_certs_weight,
            "max_weight": 15,
            "missing": (["Technical/Soft Skills"] if not has_skills else []) + (["Industry Certifications"] if not has_certs else []),
            "suggestion": "Add your core skills and verified industry certifications." if not skills_certs_complete else "Skills and credentials recorded."
        },
        {
            "name": "Career Goals",
            "complete": goals_complete,
            "weight": goals_weight,
            "max_weight": 10,
            "missing": goals_missing,
            "suggestion": "Select a target role and describe your career aspirations to activate calibrated role matching." if goals_missing else "Target role and direction defined."
        },
    ]

    completed_sections = [s["name"] for s in sections_status if s["complete"]]
    incomplete_sections = [s["name"] for s in sections_status if not s["complete"]]
    suggested_actions = [s["suggestion"] for s in sections_status if not s["complete"]]

    return {
        "percentage": total_score,
        "sections": sections_status,
        "completed_sections": completed_sections,
        "incomplete_sections": incomplete_sections,
        "suggested_actions": suggested_actions,
    }


def get_career_growth_suggestions(profile: dict[str, Any], skills: list[dict[str, Any]], user_id: int | None = None) -> list[dict[str, Any]]:
    """Analyzes profile, skills, and target role requirements to identify actionable drawbacks and growth suggestions."""
    target_role = (profile.get("target_role") or "").strip()
    spec = ROLE_CATALOG.get(target_role)

    progress_map = {}
    if user_id:
        try:
            for p in get_progress(user_id):
                progress_map[p["item"].strip().lower()] = p["status"]
        except Exception:
            pass

    assessment_categories = set()
    if user_id:
        try:
            for a in get_assessments(user_id):
                assessment_categories.add(a.get("category", "").strip().lower())
        except Exception:
            pass

    suggestions = []

    def get_status_for(title: str, topic: str = "", default: str = "Not started") -> str:
        t_low = title.strip().lower()
        top_low = topic.strip().lower() if topic else ""
        for cand in [top_low, t_low]:
            if cand and cand in progress_map:
                v = progress_map[cand]
                v_clean = v.strip().lower()
                if v_clean in ["completed", "complete"]:
                    return "Completed"
                elif v_clean in ["in progress", "in_progress"]:
                    return "In Progress"
                elif v_clean in ["not started", "not_started"]:
                    return "Not Started"
                return v
        for k, v in progress_map.items():
            if (top_low and (k in top_low or top_low in k)) or (k in t_low or t_low in k):
                v_clean = v.strip().lower()
                if v_clean in ["completed", "complete"]:
                    return "Completed"
                elif v_clean in ["in progress", "in_progress"]:
                    return "In Progress"
                elif v_clean in ["not started", "not_started"]:
                    return "Not Started"
                return v
        return default

    if spec:
        required_skills = spec.get("skills", {})
        required_exp = spec.get("experience", 2)
        current_skills_map = {s["name"].strip().lower(): LEVELS.get(s.get("proficiency"), 1) for s in skills}

        # 1. Missing Required Skills
        for skill_name, req_level in required_skills.items():
            s_low = skill_name.lower()
            if s_low not in current_skills_map:
                prio = "High" if req_level >= 3 else "Medium"
                req_title = f"Develop {skill_name}"
                level_names = {1: "Beginner", 2: "Intermediate", 3: "Advanced", 4: "Expert"}
                suggestions.append({
                    "topic": skill_name,
                    "item_key": f"skill_missing_{s_low}",
                    "title": req_title,
                    "gap": f"Missing required capability: {skill_name}",
                    "why": f"{target_role} expects Level {req_level} ({level_names.get(req_level, 'Advanced')}) in {skill_name} for production delivery.",
                    "action": f"Add {skill_name} to your skills inventory and undertake practical exercises to build hands-on competency.",
                    "priority": prio,
                    "status": get_status_for(req_title, skill_name),
                    "category": "Skill Gap"
                })

        # 2. Skill Proficiency Under-threshold
        for skill_name, req_level in required_skills.items():
            s_low = skill_name.lower()
            if s_low in current_skills_map:
                curr_level = current_skills_map[s_low]
                if curr_level < req_level:
                    gap_amt = req_level - curr_level
                    prio = "High" if gap_amt >= 2 else "Medium"
                    req_title = f"Advance {skill_name} proficiency"
                    level_names = {1: "Beginner", 2: "Intermediate", 3: "Advanced", 4: "Expert"}
                    curr_name = level_names.get(curr_level, "Beginner")
                    target_name = level_names.get(req_level, "Advanced")
                    suggestions.append({
                        "topic": skill_name,
                        "item_key": f"skill_advance_{s_low}",
                        "title": req_title,
                        "gap": f"{skill_name} proficiency is {curr_name} (Level {curr_level}), below target {target_name} (Level {req_level}).",
                        "why": f"Operating effectively as a {target_role} requires deeper practical mastery in {skill_name}.",
                        "action": f"Take on challenging tasks involving {skill_name} or mentor colleagues on architecture to reach {target_name}.",
                        "priority": prio,
                        "status": get_status_for(req_title, skill_name),
                        "category": "Skill Gap"
                    })

        # 3. Unassessed Skills
        if skills and not assessment_categories:
            title = "Complete skill competency assessments"
            top_cat = "Skill Assessments"
            suggestions.append({
                "topic": top_cat,
                "item_key": "assessment_baseline",
                "title": title,
                "gap": "Skills are self-reported without verified competency assessment records.",
                "why": "Completing assessments verifies your ratings and increases readiness score accuracy.",
                "action": "Complete a self-assessment in Technical or Problem Solving to validate your ratings.",
                "priority": "Medium",
                "status": get_status_for(title, top_cat),
                "category": "Assessment"
            })

        # 4. Project Evidence
        projects = parse_json_field(profile.get("projects", []))
        if not projects:
            title = f"Document a practical project for {target_role}"
            top_techs = ", ".join(list(required_skills.keys())[:3])
            top_proj = "Practical Projects"
            suggestions.append({
                "topic": top_proj,
                "item_key": "project_evidence_missing",
                "title": title,
                "gap": f"No practical project evidence recorded demonstrating {target_role} competencies.",
                "why": "Hiring managers and mentors evaluate concrete project deliverables over listed skills.",
                "action": f"Add a project showcasing {top_techs} with clear architectural scope and measurable outcomes.",
                "priority": "High",
                "status": get_status_for(title, top_proj),
                "category": "Project Evidence"
            })
        else:
            all_proj_text = " ".join([
                f"{p.get('title','')} {p.get('description','')} {p.get('technologies','')} {p.get('contributions','')}"
                for p in projects if isinstance(p, dict)
            ]).lower()
            missing_in_projects = [s for s in required_skills if s.lower() not in all_proj_text]
            if len(missing_in_projects) > len(required_skills) / 2:
                title = f"Strengthen project descriptions with {target_role} tooling"
                top_proj = "Practical Projects"
                suggestions.append({
                    "topic": top_proj,
                    "item_key": "project_tech_alignment",
                    "title": title,
                    "gap": f"Current project descriptions do not clearly highlight core tools like {', '.join(missing_in_projects[:2])}.",
                    "why": "Applicant tracking systems and reviewers search for explicit evidence of required technologies.",
                    "action": "Update your project entries to specify the tech stack and quantify your architectural contributions.",
                    "priority": "Medium",
                    "status": get_status_for(title, top_proj),
                    "category": "Project Evidence"
                })

        # 5. Work Experience / Tenure
        years_exp = float(profile.get("years_experience", 0) or 0)
        experiences = parse_json_field(profile.get("experience", []))
        if years_exp < required_exp or not experiences:
            title = f"Build relevant experience toward {required_exp}+ years"
            top_exp = "Relevant Experience"
            suggestions.append({
                "topic": top_exp,
                "item_key": "experience_tenure_gap",
                "title": title,
                "gap": f"Recorded experience is {years_exp} years (role benchmark: {required_exp}+ years).",
                "why": f"{target_role} roles typically expect proven organizational delivery over {required_exp} or more years.",
                "action": "Document all previous technical internships, open-source projects, and contracted deliverables to demonstrate tenure.",
                "priority": "Medium" if years_exp > 0 else "High",
                "status": get_status_for(title, top_exp),
                "category": "Experience"
            })

        # 6. Professional Summary Alignment
        summary_text = (profile.get("summary") or "").lower()
        if target_role.lower() not in summary_text:
            title = f"Align professional summary with {target_role}"
            top_sum = "Professional Summary"
            suggestions.append({
                "topic": top_sum,
                "item_key": "summary_alignment",
                "title": title,
                "gap": f"Your executive summary does not explicitly mention your target trajectory toward {target_role}.",
                "why": "A focused summary immediately sets expectations for mentors and hiring committees.",
                "action": f"Revise your summary to state your experience and express your active advancement toward {target_role}.",
                "priority": "Medium",
                "status": get_status_for(title, top_sum),
                "category": "Profile Alignment"
            })

        # 7. Portfolio URL
        if not profile.get("portfolio") and not profile.get("github"):
            title = "Add portfolio or code repository link"
            top_port = "Portfolio & Code Links"
            suggestions.append({
                "topic": top_port,
                "item_key": "portfolio_link_missing",
                "title": title,
                "gap": "No public portfolio or GitHub URL linked on your profile.",
                "why": "Public project repositories and portfolios provide tangible proof of work for technical roles.",
                "action": "Add your GitHub profile or personal portfolio URL under Personal Information.",
                "priority": "Low",
                "status": get_status_for(title, top_port),
                "category": "Portfolio"
            })

        # 8. Industry Certifications
        certs = parse_json_field(profile.get("certifications", []))
        if not certs:
            title = f"Attain an industry certification relevant to {target_role}"
            top_cert = "Industry Certifications"
            suggestions.append({
                "topic": top_cert,
                "item_key": "certification_missing",
                "title": title,
                "gap": "No verified industry certifications or accreditations recorded.",
                "why": "Accredited credentials demonstrate formalized commitment and validated foundational standards.",
                "action": f"Identify a recognized certification in your discipline (e.g. Cloud, Architecture, or Professional certification) to boost credibility.",
                "priority": "Low",
                "status": get_status_for(title, top_cert),
                "category": "Certifications"
            })

    else:
        title_role = "Select a target career role"
        top_role = "Target Career Role"
        suggestions.append({
            "topic": top_role,
            "item_key": "target_role_unset",
            "title": title_role,
            "gap": "No target career role selected in your profile.",
            "why": "A target role is necessary to calculate skill gaps, readiness score, and benchmark requirements.",
            "action": "Go to Career Goals in My Profile and select your target role (e.g. Senior Software Engineer, Technical Lead).",
            "priority": "High",
            "status": get_status_for(title_role, top_role),
            "category": "Target Role"
        })

        if not profile.get("summary"):
            title_s = "Draft your executive summary"
            top_s = "Professional Summary"
            suggestions.append({
                "topic": top_s,
                "item_key": "summary_unset",
                "title": title_s,
                "gap": "Professional summary is blank.",
                "why": "Your summary is the first section read by reviewers and ATS scanners.",
                "action": "Write 2-4 sentences describing your current capabilities, notable achievements, and interests.",
                "priority": "High",
                "status": get_status_for(title_s, top_s),
                "category": "Profile Alignment"
            })

        if not skills:
            title_sk = "Add your core skills"
            top_sk = "Core Skills"
            suggestions.append({
                "topic": top_sk,
                "item_key": "skills_unset",
                "title": title_sk,
                "gap": "No skills recorded in your profile inventory.",
                "why": "Recorded skills form the foundation for career matching and growth roadmaps.",
                "action": "Add your primary technical and soft skills with self-rated proficiencies.",
                "priority": "High",
                "status": get_status_for(title_sk, top_sk),
                "category": "Skill Gap"
            })

    return suggestions


def gap_analysis(target_role: str, skills: list[dict[str, Any]]) -> list[dict[str, Any]]:
    required = ROLE_CATALOG.get(target_role, {}).get("skills", {})
    current = {s["name"].strip().lower(): LEVELS.get(s["proficiency"], 1) for s in skills}
    result = []
    for skill, level in required.items():
        have = current.get(skill.lower(), 0)
        gap = max(0, level - have)
        result.append({"skill": skill, "current": have, "required": level, "gap": gap, "priority": "High" if gap >= 2 else "Medium" if gap == 1 else "On track"})
    return sorted(result, key=lambda x: x["gap"], reverse=True)


def recommendations(profile: dict[str, Any], skills: list[dict[str, Any]]) -> list[dict[str, str]]:
    completion, missing = profile_completion(profile, skills)
    gaps = gap_analysis(profile.get("target_role", ""), skills)
    items = []
    if completion < 80:
        items.append({"priority": "High", "title": "Complete your professional profile", "description": f"Add the missing sections: {', '.join(missing[:4])}. This gives the career matching engine better evidence."})
    for gap in gaps:
        if gap["gap"]:
            items.append({"priority": gap["priority"], "title": f"Develop {gap['skill']}", "description": f"Your target role expects level {gap['required']}; your recorded level is {gap['current']}. Choose a practical project or learning path to build evidence."})
    if not profile.get("resume_text"):
        items.append({"priority": "Medium", "title": "Create a role-aligned resume", "description": "Use your profile details to draft an ATS-friendly resume and add measurable outcomes drawn from your actual work."})
    if not items:
        items.append({"priority": "Medium", "title": "Build evidence for your next step", "description": "Document a recent project with scope, your contribution, and measurable impact. Revisit your target role quarterly."})
    return items[:8]


def profile_analysis(profile: dict[str, Any], skills: list[dict[str, Any]]) -> dict[str, Any]:
    completion, missing = profile_completion(profile, skills)
    gaps = gap_analysis(profile.get("target_role", ""), skills)
    strength = min(100, round(completion * .55 + min(len(skills) * 4, 24) + (12 if profile.get("summary") else 0) + (9 if profile.get("experience") else 0)))
    strengths = []
    if skills: strengths.append(f"A skills profile with {len(skills)} recorded capabilities")
    if profile.get("experience"): strengths.append("Work history is documented")
    if profile.get("projects"): strengths.append("Project evidence is available")
    if not strengths: strengths.append("A clear opportunity to build a complete career baseline")
    weaknesses = [f"Missing profile evidence: {', '.join(missing[:3])}"] if missing else []
    weaknesses += [f"{g['skill']} is {g['gap']} level(s) below target" for g in gaps if g["gap"]][:3]
    return {"score": strength, "completion": completion, "strengths": strengths, "weaknesses": weaknesses or ["Keep adding recent evidence and measurable outcomes."], "recommendations": [r["title"] for r in recommendations(profile, skills)[:4]]}


def role_match(target_role: str, skills: list[dict[str, Any]], years: float = 0) -> int:
    spec = ROLE_CATALOG.get(target_role)
    if not spec: return 0
    required = spec["skills"]
    levels = {str(s["name"]).strip().lower(): LEVELS.get(s["proficiency"], 1) for s in skills}
    fit = sum(min(levels.get(name.strip().lower(), 0), level) / level for name, level in required.items()) / max(1, len(required))
    exp_fit = min(1, years / max(1, spec["experience"]))
    return round(100 * (fit * .85 + exp_fit * .15))


def export_user_data(user_id: int) -> dict[str, Any]:
    profile = get_profile(user_id)
    with connect() as db:
        user = db.execute("SELECT name,email,created_at FROM users WHERE id=?", (user_id,)).fetchone()
    return {"employee": dict(user) if user else {}, "profile": profile, "skills": list_skills(user_id), "assessments": get_assessments(user_id), "progress": get_progress(user_id), "generated_at": datetime.now().isoformat()}


def get_user_career_report_pdf(user_id: int) -> bytes:
    """Compiles and returns the multi-page Career Growth PDF report for the user."""
    import services.reports

    # --- Primary identity & profile ---
    user = get_user_by_id(user_id) or {}
    prof = get_profile(user_id) or {}
    prof["name"] = user.get("name") or prof.get("name") or "Employee"
    prof["email"] = user.get("email") or prof.get("email") or ""

    # --- Skills (from skills table) ---
    skills = list_skills(user_id)

    # --- Target role info (user_target_roles table takes priority over profiles) ---
    target_info = get_target_role(user_id) or {}
    target_role = (
        target_info.get("target_role")
        or prof.get("target_role")
        or ""
    )
    if target_role:
        prof["target_role"] = target_role
    if not prof.get("career_goal") and target_info.get("career_goal"):
        prof["career_goal"] = target_info["career_goal"]

    # --- Analysis (profile completion, strength score, gap list) ---
    analysis = profile_analysis(prof, skills)

    # --- Gap analysis: prefer richer final/initial assessment skill gaps ---
    db_skill_gaps = get_user_skill_gaps(user_id)          # from employee_skill_evaluations
    db_evaluations = get_user_skill_evaluations(user_id)  # scored competencies

    # Build the ROLE_CATALOG style gap list for the report's gap table.
    # Priority: db_skill_gaps (from assessments, role-specific) > ROLE_CATALOG lookup
    if db_skill_gaps:
        gaps = [
            {
                "skill": g["skill_name"],
                "current": round(float(g.get("current_score", 0))),
                "required": round(float(g.get("benchmark_score", 80))),
                "gap": round(float(g.get("gap_score", 0))),
                "priority": g.get("priority", "Medium"),
                "source": "assessment",
            }
            for g in db_skill_gaps
        ]
    else:
        # Fall back to ROLE_CATALOG integer-level gap analysis
        raw_gaps = gap_analysis(target_role, skills)
        level_names = {0: "Not recorded", 1: "Beginner", 2: "Intermediate", 3: "Advanced", 4: "Expert"}
        gaps = [
            {
                "skill": g["skill"],
                "current": level_names.get(g["current"], "Not recorded"),
                "required": level_names.get(g["required"], "Advanced"),
                "gap": g["gap"],
                "priority": g["priority"],
                "source": "catalog",
            }
            for g in raw_gaps
        ]

    # --- Recommendations (profile-based + gap-driven) ---
    recs = recommendations(prof, skills)

    # --- Supplementary data for richer report sections ---
    assessments = get_assessments(user_id)                # legacy assessments table
    progress = get_progress(user_id)                       # progress table
    work_details = get_employee_work_details(user_id) or {}
    auto_goals = get_user_auto_goals(user_id)             # system-generated dev goals
    learning_recs = get_user_learning_recommendations(user_id)
    final_assessment = get_user_final_assessment(user_id)
    initial_assessment = get_user_initial_assessment(user_id)
    assessment_history = get_user_assessment_history(user_id)

    # Role-match score (0-100)
    years_exp = float(prof.get("years_experience") or 0)
    match_pct = role_match(target_role, skills, years_exp) if target_role else 0
    analysis["match"] = match_pct

    # Enrich analysis strengths/weaknesses with assessment data
    if db_evaluations:
        strong_evals = [e["skill_name"] for e in db_evaluations if float(e.get("score_percent", 0)) >= 80]
        weak_evals = [e["skill_name"] for e in db_evaluations if float(e.get("score_percent", 0)) < 60]
        if strong_evals:
            analysis["strengths"] = [f"{s}: demonstrated competency ≥80%" for s in strong_evals[:3]]
        if weak_evals:
            analysis["weaknesses"] = [f"{s}: below 60% — prioritise development" for s in weak_evals[:4]]

    # Required skills for target role (text names for roadmap)
    dept = target_info.get("target_department") or prof.get("department") or "IT"
    required_skills_text = get_role_required_skills(target_role, dept) if target_role else []

    return services.reports.create_report(
        profile=prof,
        skills=skills,
        analysis=analysis,
        gaps=gaps,
        recs=recs,
        assessments=assessments,
        progress=progress,
        # enriched kwargs
        work_details=work_details,
        target_info=target_info,
        auto_goals=auto_goals,
        learning_recs=learning_recs,
        final_assessment=final_assessment,
        initial_assessment=initial_assessment,
        assessment_history=assessment_history,
        db_evaluations=db_evaluations,
        required_skills_text=required_skills_text,
    )


# =============================================================================
# Employee Work Process, Goals, and Task Progress Tracking Services
# =============================================================================

def get_employee_work_details(user_id: int) -> dict[str, Any]:
    """Retrieves employee work details, process, and goals from SQLite with safe fallbacks."""
    with connect() as db:
        row = db.execute("SELECT * FROM employee_work_details WHERE user_id=?", (user_id,)).fetchone()
        user_row = db.execute("SELECT name, email FROM users WHERE id=?", (user_id,)).fetchone()
        prof_row = db.execute("SELECT job_title, department, location, years_experience FROM profiles WHERE user_id=?", (user_id,)).fetchone()

    u_name = user_row["name"] if user_row else "Employee"
    u_email = user_row["email"] if user_row else ""
    p_title = prof_row["job_title"] if prof_row and prof_row["job_title"] else "Senior Professional"
    p_dept = prof_row["department"] if prof_row and prof_row["department"] else "Engineering & Operations"
    p_loc = prof_row["location"] if prof_row and prof_row["location"] else "Hybrid Office"
    p_exp = float(prof_row["years_experience"] or 0) if prof_row else 5.0

    if row:
        d = dict(row)
        d["name"] = u_name
        d["email"] = u_email
        d["years_experience"] = p_exp
        if not d.get("designation"):
            d["designation"] = p_title
        if not d.get("department"):
            d["department"] = p_dept
        if not d.get("work_location"):
            d["work_location"] = p_loc
        if not d.get("employee_id_code"):
            d["employee_id_code"] = f"EMP-{user_id:04d}"
        return d

    return {
        "user_id": user_id,
        "name": u_name,
        "email": u_email,
        "employee_id_code": f"EMP-{user_id:04d}",
        "reporting_manager": "Marcus Vance (VP, Platform Engineering)",
        "joining_date": date.today().isoformat(),
        "work_location": p_loc,
        "department": p_dept,
        "designation": p_title,
        "years_experience": p_exp,
        "process_name": "Core Business Process & System Modernization",
        "process_description": "Managing workflow optimization and deliverables.",
        "assigned_responsibilities": "• Deliver assigned sprint tasks\n• Maintain high delivery quality\n• Collaborate with team members",
        "short_term_goals": "• Complete active deliverables on time\n• Improve sprint execution cycle time",
        "long_term_goals": "• Drive organizational process improvements\n• Achieve quarterly performance targets",
        "expected_deliverables": "• Production-ready deliverables\n• Process documentation and test reports",
        "target_completion_date": (date.today() + timedelta(days=60)).isoformat(),
        "challenges_faced": "",
        "reason_for_delay": "",
        "support_required": "",
        "manager_remarks": "",
        "updated_at": datetime.now().isoformat(),
    }


def save_employee_work_details(user_id: int, values: dict[str, Any]) -> None:
    """Persists employee work process, goals, and organizational details to SQLite."""
    now_iso = datetime.now().isoformat()
    fields = [
        "employee_id_code", "reporting_manager", "joining_date", "work_location",
        "department", "designation", "process_name", "process_description",
        "assigned_responsibilities", "short_term_goals", "long_term_goals",
        "expected_deliverables", "target_completion_date", "challenges_faced",
        "reason_for_delay", "support_required", "manager_remarks"
    ]
    with connect() as db:
        exists = db.execute("SELECT user_id FROM employee_work_details WHERE user_id=?", (user_id,)).fetchone()
        if exists:
            upd_fields = [f for f in fields if f in values]
            if upd_fields:
                sql = ", ".join(f"{f}=?" for f in upd_fields) + ", updated_at=?"
                params = [values[f] for f in upd_fields] + [now_iso, user_id]
                db.execute(f"UPDATE employee_work_details SET {sql} WHERE user_id=?", params)
        else:
            cols = ["user_id"] + [f for f in fields if f in values] + ["updated_at"]
            placeholders = ", ".join(["?"] * len(cols))
            params = [user_id] + [values[f] for f in fields if f in values] + [now_iso]
            db.execute(f"INSERT INTO employee_work_details({', '.join(cols)}) VALUES({placeholders})", params)


def get_employee_tasks(user_id: int, status_filter: str | None = None) -> list[dict[str, Any]]:
    """Retrieves all tasks for the given employee, ensuring tenant isolation."""
    with connect() as db:
        if status_filter:
            rows = db.execute(
                "SELECT * FROM employee_tasks WHERE user_id=? AND status=? ORDER BY id DESC",
                (user_id, status_filter)
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT * FROM employee_tasks WHERE user_id=? ORDER BY id DESC",
                (user_id,)
            ).fetchall()
    return [dict(r) for r in rows]


def get_employee_task(task_id: int, user_id: int) -> dict[str, Any] | None:
    """Fetches a specific employee task while verifying user ownership."""
    with connect() as db:
        row = db.execute("SELECT * FROM employee_tasks WHERE id=? AND user_id=?", (task_id, user_id)).fetchone()
    return dict(row) if row else None


def add_employee_task(user_id: int, task_data: dict[str, Any]) -> int:
    """Creates a new employee task record in SQLite."""
    title = (task_data.get("title") or "").strip()
    if not title:
        raise ValueError("Task title is required.")
    status = task_data.get("status", "Not Started")
    if status not in ("Not Started", "In Progress", "Completed"):
        status = "Not Started"
    progress = int(task_data.get("progress_percent", 0) or 0)
    if status == "Completed":
        progress = 100
    elif status == "In Progress" and progress == 0:
        progress = 25
    priority = task_data.get("priority", "Medium")
    if priority not in ("High", "Medium", "Low"):
        priority = "Medium"
    due_date = str(task_data.get("due_date", "") or "").strip()
    comp_date = str(task_data.get("completion_date", "") or "").strip()
    if status == "Completed" and not comp_date:
        comp_date = date.today().isoformat()
    now_iso = datetime.now().isoformat()

    with connect() as db:
        cur = db.execute("""
            INSERT INTO employee_tasks(
                user_id, title, description, status, progress_percent, priority,
                due_date, completion_date, completion_remarks, work_remarks, pending_reason,
                created_at, updated_at
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            user_id,
            title,
            (task_data.get("description") or "").strip(),
            status,
            progress,
            priority,
            due_date,
            comp_date,
            (task_data.get("completion_remarks") or "").strip(),
            (task_data.get("work_remarks") or "").strip(),
            (task_data.get("pending_reason") or "").strip(),
            now_iso,
            now_iso
        ))
        return cur.lastrowid


def update_employee_task(task_id: int, user_id: int, task_data: dict[str, Any]) -> bool:
    """Updates an existing employee task without creating duplicate records."""
    with connect() as db:
        row = db.execute("SELECT * FROM employee_tasks WHERE id=? AND user_id=?", (task_id, user_id)).fetchone()
        if not row:
            return False

        allowed = [
            "title", "description", "status", "progress_percent", "priority",
            "due_date", "completion_date", "completion_remarks", "work_remarks", "pending_reason"
        ]
        upd = {}
        for k in allowed:
            if k in task_data:
                upd[k] = task_data[k]

        if upd.get("status") == "Completed":
            upd["progress_percent"] = 100
            if not upd.get("completion_date"):
                upd["completion_date"] = date.today().isoformat()
        elif upd.get("status") == "Not Started":
            upd["progress_percent"] = 0
            upd["completion_date"] = ""
        elif upd.get("status") == "In Progress":
            if upd.get("progress_percent", row["progress_percent"]) == 100:
                upd["progress_percent"] = 50
            upd["completion_date"] = ""

        if not upd:
            return True

        upd["updated_at"] = datetime.now().isoformat()
        sql = ", ".join(f"{k}=?" for k in upd.keys())
        params = list(upd.values()) + [task_id, user_id]
        db.execute(f"UPDATE employee_tasks SET {sql} WHERE id=? AND user_id=?", params)
        return True


def update_task_status(task_id: int, user_id: int, new_status: str, progress_percent: int | None = None, remarks: str | None = None) -> bool:
    """Updates task status and categorizes tasks automatically without creating duplicates."""
    if new_status not in ("Not Started", "In Progress", "Completed"):
        return False

    with connect() as db:
        row = db.execute("SELECT * FROM employee_tasks WHERE id=? AND user_id=?", (task_id, user_id)).fetchone()
        if not row:
            return False

        now_iso = datetime.now().isoformat()
        comp_date = row["completion_date"] or ""
        prog = progress_percent if progress_percent is not None else row["progress_percent"]

        if new_status == "Completed":
            prog = 100
            if not comp_date:
                comp_date = date.today().isoformat()
            if remarks:
                db.execute(
                    "UPDATE employee_tasks SET status=?, progress_percent=?, completion_date=?, completion_remarks=?, updated_at=? WHERE id=? AND user_id=?",
                    (new_status, prog, comp_date, remarks, now_iso, task_id, user_id)
                )
            else:
                db.execute(
                    "UPDATE employee_tasks SET status=?, progress_percent=?, completion_date=?, updated_at=? WHERE id=? AND user_id=?",
                    (new_status, prog, comp_date, now_iso, task_id, user_id)
                )
        elif new_status == "In Progress":
            if prog == 0 or prog == 100:
                prog = 25
            comp_date = ""
            if remarks:
                db.execute(
                    "UPDATE employee_tasks SET status=?, progress_percent=?, completion_date=?, work_remarks=?, updated_at=? WHERE id=? AND user_id=?",
                    (new_status, prog, comp_date, remarks, now_iso, task_id, user_id)
                )
            else:
                db.execute(
                    "UPDATE employee_tasks SET status=?, progress_percent=?, completion_date=?, updated_at=? WHERE id=? AND user_id=?",
                    (new_status, prog, comp_date, now_iso, task_id, user_id)
                )
        else:  # Not Started
            prog = 0
            comp_date = ""
            if remarks:
                db.execute(
                    "UPDATE employee_tasks SET status=?, progress_percent=?, completion_date=?, pending_reason=?, updated_at=? WHERE id=? AND user_id=?",
                    (new_status, prog, comp_date, remarks, now_iso, task_id, user_id)
                )
            else:
                db.execute(
                    "UPDATE employee_tasks SET status=?, progress_percent=?, completion_date=?, updated_at=? WHERE id=? AND user_id=?",
                    (new_status, prog, comp_date, now_iso, task_id, user_id)
                )
        return True


def delete_employee_task(task_id: int, user_id: int) -> bool:
    """Deletes an employee task verifying ownership."""
    with connect() as db:
        cur = db.execute("DELETE FROM employee_tasks WHERE id=? AND user_id=?", (task_id, user_id))
        return cur.rowcount > 0


def calculate_work_metrics(tasks: list[dict[str, Any]]) -> dict[str, Any]:
    """Calculates overall work progress metrics and completion percentage.
    Formula: Completion Percentage = (Completed Tasks / Total Assigned Tasks) * 100
    Handles zero tasks safely to avoid division-by-zero.
    """
    total = len(tasks)
    completed = len([t for t in tasks if t.get("status") == "Completed"])
    in_progress = len([t for t in tasks if t.get("status") == "In Progress"])
    pending = len([t for t in tasks if t.get("status") == "Not Started"])
    completion_pct = round((completed / total) * 100, 1) if total > 0 else 0.0
    return {
        "total_tasks": total,
        "completed_tasks": completed,
        "in_progress_tasks": in_progress,
        "pending_tasks": pending,
        "completion_percentage": completion_pct,
    }


def get_work_suggestions(user_id: int, work_details: dict[str, Any], tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Generates 6 dynamic work-related suggestions based on actual employee task and progress info."""
    today = date.today()
    saved_statuses = get_recommendation_statuses(user_id)

    total = len(tasks)
    completed = [t for t in tasks if t.get("status") == "Completed"]
    in_prog = [t for t in tasks if t.get("status") == "In Progress"]
    pending = [t for t in tasks if t.get("status") == "Not Started"]

    overdue_tasks = []
    upcoming_tasks = []
    for t in tasks:
        if t.get("status") != "Completed" and t.get("due_date"):
            try:
                d = date.fromisoformat(str(t["due_date"])[:10])
                delta = (d - today).days
                if delta < 0:
                    overdue_tasks.append((t, abs(delta)))
                elif 0 <= delta <= 14:
                    upcoming_tasks.append((t, delta))
            except Exception:
                pass

    # 1. Overdue Task Notifications
    if overdue_tasks:
        first_od, days_od = overdue_tasks[0]
        od_text = f"Task '{first_od['title']}' is {days_od} day(s) past its due date ({first_od['due_date']}). Review impediments in Challenges & Support or adjust the deadline."
        od_prio = "High"
    else:
        od_text = "No overdue tasks detected. All active deliverables are operating within their scheduled timelines."
        od_prio = "Low"

    # 2. Upcoming Deadline Alerts
    if upcoming_tasks:
        first_up, days_up = upcoming_tasks[0]
        up_text = f"Task '{first_up['title']}' is due in {days_up} day(s) ({first_up['due_date']}). Current progress is at {first_up.get('progress_percent', 0)}%."
        up_prio = "High" if days_up <= 3 else "Medium"
    else:
        up_text = "No immediate task deadlines within the next 14 days. Review future milestone allocations in Section B."
        up_prio = "Low"

    # 3. Pending Task Reminders
    if pending:
        high_pend = [t for t in pending if t.get("priority") == "High"]
        target_pend = high_pend[0] if high_pend else pending[0]
        pend_text = f"{len(pending)} task(s) are yet to be started. Priority item '{target_pend['title']}' ({target_pend.get('priority', 'Medium')} Priority) is awaiting kickoff."
        pend_prio = "High" if high_pend else "Medium"
    else:
        pend_text = "All assigned tasks have been kicked off or completed. Continue monitoring in-progress cycle times."
        pend_prio = "Low"

    # 4. Productivity Improvement Suggestions
    if len(in_prog) > 3:
        prod_text = f"You have {len(in_prog)} tasks concurrently in progress. High concurrent WIP causes context switching. Focus on finishing 1–2 items before starting new ones."
        prod_prio = "High"
    elif total > 0 and (len(completed) / total) >= 0.75:
        prod_text = f"Strong delivery velocity! {len(completed)} of {total} tasks ({round((len(completed)/total)*100)}%) completed. Review upcoming sprint goals with your manager."
        prod_prio = "Low"
    elif in_prog:
        lowest_prog = min(in_prog, key=lambda x: x.get("progress_percent", 0))
        prod_text = f"Task '{lowest_prog['title']}' is currently at {lowest_prog.get('progress_percent', 0)}% progress. Allocate focused sprint blocks to advance this deliverable."
        prod_prio = "Medium"
    else:
        prod_text = "Maintain structured daily execution blocks and ensure work remarks and milestones are updated regularly."
        prod_prio = "Low"

    # 5. Process Improvement Recommendations
    proc_name = work_details.get("process_name") or "Current Process"
    target_dt = work_details.get("target_completion_date", "")
    challs = (work_details.get("challenges_faced") or "").strip()
    if challs:
        snippet = (challs[:70] + "...") if len(challs) > 70 else challs
        proc_text = f"Active challenge recorded: '{snippet}'. Request management alignment to unblock cross-functional dependencies."
        proc_prio = "High"
    elif target_dt:
        proc_text = f"Process '{proc_name}' target completion date is {target_dt}. Validate that remaining deliverables align with this schedule."
        proc_prio = "Medium"
    else:
        proc_text = "Keep expected deliverables and assigned responsibilities in Section B calibrated with sprint goals."
        proc_prio = "Low"

    # 6. Goal Completion Suggestions
    st_goals = (work_details.get("short_term_goals") or "").strip()
    completion_rate = round((len(completed) / total * 100)) if total > 0 else 0
    if total > 0:
        goal_text = f"Overall work progress is at {completion_rate}%. Complete remaining in-progress deliverables to fulfill target short-term milestones."
        goal_prio = "Medium" if completion_rate < 50 else "Low"
    elif st_goals:
        goal_text = "Short-term goals are defined. Convert them into specific, actionable tasks in Section C to track milestone attainment."
        goal_prio = "High"
    else:
        goal_text = "Define short-term and long-term goals in Section B to calibrate task management priorities and deliverables."
        goal_prio = "Medium"

    items = [
        {"topic": "Overdue Task Notification", "category": "Schedule", "priority": od_prio, "action": od_text, "item_key": "overdue_notification"},
        {"topic": "Upcoming Deadline Alert", "category": "Deadline", "priority": up_prio, "action": up_text, "item_key": "deadline_alert"},
        {"topic": "Pending Task Reminder", "category": "Task Alert", "priority": pend_prio, "action": pend_text, "item_key": "pending_reminder"},
        {"topic": "Productivity Improvement Suggestion", "category": "Productivity", "priority": prod_prio, "action": prod_text, "item_key": "productivity_suggestion"},
        {"topic": "Process Improvement Recommendation", "category": "Process", "priority": proc_prio, "action": proc_text, "item_key": "process_recommendation"},
        {"topic": "Goal Completion Suggestion", "category": "Goals", "priority": goal_prio, "action": goal_text, "item_key": "goal_completion_suggestion"},
    ]

    for item in items:
        clean_key = item["topic"].strip().lower()
        stat = saved_statuses.get(clean_key, "Not Started")
        item["status"] = stat
        item["gap"] = item["action"]

    return items


# =============================================================================
# SMART PERFORMANCE-DRIVEN ASSESSMENT & DEVELOPMENT PLATFORM ENGINE
# =============================================================================

def get_user_assessment_status(user_id: int) -> str:
    """Returns 'completed' if user has completed initial assessment, else 'pending'."""
    with connect() as db:
        row = db.execute("SELECT assessment_status FROM users WHERE id=?", (user_id,)).fetchone()
    if row and row["assessment_status"]:
        return row["assessment_status"]
    with connect() as db:
        att = db.execute("SELECT COUNT(*) as cnt FROM assessment_attempts WHERE user_id=?", (user_id,)).fetchone()
    return "completed" if (att and att["cnt"] > 0) else "pending"


def get_user_current_level(user_id: int) -> str:
    """Returns 'Beginner', 'Intermediate', or 'Expert'."""
    with connect() as db:
        row = db.execute("SELECT current_level FROM users WHERE id=?", (user_id,)).fetchone()
    if row and row["current_level"] and row["current_level"] != "Not Assessed":
        return row["current_level"]
    with connect() as db:
        att = db.execute("SELECT performance_level FROM assessment_attempts WHERE user_id=? ORDER BY id DESC LIMIT 1", (user_id,)).fetchone()
    return att["performance_level"] if att else "Not Assessed"


def get_user_role(user_id: int) -> str:
    """Returns 'employee' or 'admin'."""
    with connect() as db:
        row = db.execute("SELECT role FROM users WHERE id=?", (user_id,)).fetchone()
    return row["role"] if (row and row["role"]) else "employee"


def is_initial_assessment_locked(user_id: int) -> bool:
    """Checks whether the user must be locked inside the Initial Assessment flow.

    Returns True ONLY for newly registered web employees who have not completed
    all 15 questions. Existing dataset accounts always return False.
    """
    if not user_id:
        return False
    try:
        with connect() as db:
            row = db.execute(
                "SELECT role, registration_source, initial_assessment_required, initial_assessment_completed, assessment_status FROM users WHERE id=?",
                (user_id,)
            ).fetchone()
        if not row:
            return False
        r = dict(row)
        if r.get("role") != "employee":
            return False
        # Dataset users are never locked into initial assessment
        if r.get("registration_source") == "dataset":
            return False
        is_req = bool(r.get("initial_assessment_required", 0))
        is_comp = bool(r.get("initial_assessment_completed", 0))
        status = r.get("assessment_status", "")
        return is_req and (not is_comp or status == "pending")
    except Exception as e:
        logger.error("Error checking initial assessment lock for user %s: %s", user_id, e)
        return False


def save_assessment_progress(user_id: int, answers: dict[int, str], current_index: int = 0) -> None:
    """Persists in-progress assessment answers to SQLite across browser reloads."""
    if not user_id:
        return
    try:
        with connect() as db:
            db.execute("""
                INSERT OR REPLACE INTO assessment_progress(user_id, answers_json, current_index, updated_at)
                VALUES (?, ?, ?, ?)
            """, (user_id, json.dumps(answers), current_index, datetime.now().isoformat()))
    except Exception as e:
        logger.error("Error saving assessment progress for user %s: %s", user_id, e)


def get_assessment_progress(user_id: int) -> tuple[dict[int, str], int]:
    """Retrieves saved assessment answers and question index for a user."""
    if not user_id:
        return {}, 0
    try:
        with connect() as db:
            row = db.execute("SELECT answers_json, current_index FROM assessment_progress WHERE user_id=?", (user_id,)).fetchone()
        if row and row["answers_json"]:
            raw_answers = json.loads(row["answers_json"])
            answers = {int(k): str(v) for k, v in raw_answers.items()}
            return answers, int(row["current_index"] or 0)
    except Exception as e:
        logger.error("Error retrieving assessment progress for user %s: %s", user_id, e)
    return {}, 0


def clear_assessment_progress(user_id: int) -> None:
    """Clears saved in-progress answers once assessment is submitted."""
    if not user_id:
        return
    try:
        with connect() as db:
            db.execute("DELETE FROM assessment_progress WHERE user_id=?", (user_id,))
    except Exception as e:
        logger.error("Error clearing assessment progress for user %s: %s", user_id, e)


def get_assessment_questions(category: str | None = None, limit: int | None = None) -> list[dict[str, Any]]:
    """Fetches assessment questions, optionally filtered by category."""
    query = "SELECT * FROM assessment_questions"
    params: list[Any] = []
    if category and category != "Comprehensive":
        query += " WHERE category = ?"
        params.append(category)
    query += " ORDER BY id ASC"
    if limit:
        query += f" LIMIT {int(limit)}"
    with connect() as db:
        rows = db.execute(query, params).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        try:
            d["options"] = json.loads(d["options_json"])
        except Exception:
            d["options"] = []
        result.append(d)
    return result


def get_all_questions() -> list[dict[str, Any]]:
    """Returns all questions in the bank."""
    return get_assessment_questions()


def add_assessment_question(
    category: str,
    skill: str,
    question_text: str,
    question_type: str,
    options: list[str],
    correct_answer: str,
    explanation: str = "",
    difficulty: str = "Intermediate",
) -> int:
    """Inserts a new question into the assessment question bank."""
    with connect() as db:
        cur = db.execute("""
            INSERT INTO assessment_questions(category, skill, question_text, question_type, options_json, correct_answer, explanation, difficulty)
            VALUES (?,?,?,?,?,?,?,?)
        """, (
            category.strip(),
            skill.strip(),
            question_text.strip(),
            question_type.strip().lower(),
            json.dumps([o.strip() for o in options]),
            correct_answer.strip(),
            explanation.strip(),
            difficulty.strip()
        ))
        return cur.lastrowid


def delete_assessment_question(question_id: int) -> bool:
    """Deletes a question by ID."""
    with connect() as db:
        cur = db.execute("DELETE FROM assessment_questions WHERE id=?", (question_id,))
        return cur.rowcount > 0


def get_evaluation_criteria() -> dict[str, Any]:
    """Returns the calibrated evaluation criteria and level thresholds."""
    return {
        "levels": {
            "Beginner": {"min_score": 0.0, "max_score": 59.9, "badge_color": "#F59E0B", "description": "Foundational understanding. Requires structured guidance, fundamentals training, and mentored practice."},
            "Intermediate": {"min_score": 60.0, "max_score": 84.9, "badge_color": "#00D2FF", "description": "Competent execution across standard workloads. Focuses on advanced optimization, architecture, and reliability."},
            "Expert": {"min_score": 85.0, "max_score": 100.0, "badge_color": "#10B981", "description": "High mastery. Leads technical initiatives, resolves complex production incidents, and guides system design."},
        },
        "role_benchmark": 80.0,
        "categories": [
            "Technical Skills",
            "Communication Skills",
            "Problem Solving and Workplace Skills",
        ],
    }


def submit_assessment(
    user_id: int,
    answers: dict[int, str],
    assessment_type: str = "initial",
    target_skill: str = "Comprehensive",
) -> dict[str, Any]:
    """Grades submitted answers, analyzes performance, assigns level, identifies gaps,
    automatically generates development goals and recommendations, and commits to SQLite.
    """
    if not answers:
        raise ValueError("Cannot submit an empty assessment. Answers dictionary is required.")

    q_ids = list(answers.keys())
    placeholders = ",".join(["?"] * len(q_ids))
    with connect() as db:
        rows = db.execute(f"SELECT * FROM assessment_questions WHERE id IN ({placeholders})", q_ids).fetchall()

    questions = {r["id"]: dict(r) for r in rows}
    total_questions = len(answers)
    total_correct = 0

    category_stats: dict[str, dict[str, int]] = {}
    detailed_answers: list[dict[str, Any]] = []

    for q_id, selected in answers.items():
        q = questions.get(q_id)
        if not q:
            continue
        cat = q["category"]
        if cat not in category_stats:
            category_stats[cat] = {"total": 0, "correct": 0}
        category_stats[cat]["total"] += 1

        is_corr = (selected.strip().lower() == q["correct_answer"].strip().lower())
        if is_corr:
            total_correct += 1
            category_stats[cat]["correct"] += 1

        detailed_answers.append({
            "question_id": q_id,
            "selected_answer": selected,
            "is_correct": 1 if is_corr else 0,
        })

    overall_percentage = round((total_correct / max(1, total_questions)) * 100, 1)

    # Classify Performance Level
    if overall_percentage >= 85.0:
        level = "Expert"
    elif overall_percentage >= 60.0:
        level = "Intermediate"
    else:
        level = "Beginner"

    category_scores: dict[str, float] = {}
    strengths: list[str] = []
    weaknesses: list[str] = []
    benchmark = 80.0

    evaluations_to_save: list[tuple[int, str, str, float, str, str, str]] = []
    gaps_to_save: list[tuple[int, str, str, float, float, float, str, str, str]] = []
    now_iso = datetime.now().isoformat()

    for cat, stats in category_stats.items():
        score_pct = round((stats["correct"] / max(1, stats["total"])) * 100, 1)
        category_scores[cat] = score_pct

        if score_pct >= 80.0:
            status = "Strength"
            strengths.append(cat)
            prof_level = "Expert" if score_pct >= 90 else "Intermediate"
        elif score_pct >= 60.0:
            status = "Proficient"
            prof_level = "Intermediate"
        else:
            status = "Needs Improvement"
            weaknesses.append(cat)
            prof_level = "Beginner"

        gap_score = max(0.0, round(benchmark - score_pct, 1))
        priority = "High" if gap_score >= 25.0 else ("Medium" if gap_score > 0 else "Low")
        gap_status = "In Progress" if gap_score > 0 else "Resolved"

        evaluations_to_save.append((
            user_id, cat, cat, score_pct, prof_level, status, now_iso
        ))
        gaps_to_save.append((
            user_id, cat, cat, score_pct, benchmark, gap_score, priority, gap_status, now_iso
        ))

    categories_to_improve = list(weaknesses)
    if not categories_to_improve:
        categories_to_improve = [cat for cat, sc in category_scores.items() if sc < benchmark]

    auto_goals_to_save: list[dict[str, Any]] = []
    recs_to_save: list[tuple[int, str, str, str, str, str, int, str]] = []

    for cat in categories_to_improve:
        curr_sc = category_scores.get(cat, 0.0)
        goal_title = f"Improve {cat} Proficiency"
        goal_desc = (
            f"Identified development need in {cat} during competency assessment "
            f"(Current Score: {curr_sc}% vs Target Benchmark: {benchmark}%). "
            f"Complete recommended structured activities and follow-up assessment to close this skill gap."
        )
        activities = [
            {"activity": f"Review core documentation and architectural patterns for {cat}", "completed": False},
            {"activity": f"Solve practical exercises and real-world debugging challenges in {cat}", "completed": False},
            {"activity": f"Implement hands-on mini-project demonstrating mastery of {cat}", "completed": False},
            {"activity": f"Complete follow-up assessment in {cat} to verify competency advancement", "completed": False},
        ]
        auto_goals_to_save.append({
            "title": goal_title,
            "skill_name": cat,
            "category": cat,
            "description": goal_desc,
            "recommended_activities_json": json.dumps(activities),
            "target_score": 85.0,
            "current_score": curr_sc,
            "status": "Assigned",
            "progress_percent": 10,
        })

        recs_to_save.append((
            user_id, cat, f"{cat} Masterclass: Fundamentals to Production", "Course",
            f"Interactive coursework covering key patterns, common pitfalls, and architectural standards for {cat}.",
            "https://talentsphere.io/learn/" + cat.lower().replace(" ", "-"),
            0, now_iso
        ))
        recs_to_save.append((
            user_id, cat, f"{cat} Real-World Scenario Lab & Sandbox", "Hands-on Lab",
            f"Practical debugging environment focusing on live problems and optimization in {cat}.",
            "https://talentsphere.io/labs/" + cat.lower().replace(" ", "-"),
            0, now_iso
        ))

    with connect() as db:
        # 1. Insert assessment attempt
        cur_att = db.execute("""
            INSERT INTO assessment_attempts(
                user_id, assessment_type, target_skill, total_score, max_score, percentage,
                performance_level, category_scores_json, strengths_json, weaknesses_json, completed_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (
            user_id, assessment_type, target_skill, total_correct, total_questions, overall_percentage,
            level, json.dumps(category_scores), json.dumps(strengths), json.dumps(weaknesses), now_iso
        ))
        attempt_id = cur_att.lastrowid

        # 2. Insert detailed answers
        ans_rows = [
            (attempt_id, a["question_id"], a["selected_answer"], a["is_correct"])
            for a in detailed_answers
        ]
        db.executemany("""
            INSERT INTO assessment_answers(attempt_id, question_id, selected_answer, is_correct)
            VALUES (?,?,?,?)
        """, ans_rows)

        # 3. Update employee skill evaluations
        db.executemany("""
            INSERT OR REPLACE INTO employee_skill_evaluations(user_id, skill_name, category, score_percent, proficiency_level, status, evaluated_at)
            VALUES (?,?,?,?,?,?,?)
        """, evaluations_to_save)

        # 4. Update skill gaps
        db.executemany("""
            INSERT OR REPLACE INTO skill_gaps(user_id, skill_name, category, current_score, benchmark_score, gap_score, priority, status, updated_at)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, gaps_to_save)

        # 5. Insert or update auto goals
        for g in auto_goals_to_save:
            existing = db.execute("SELECT id FROM auto_goals WHERE user_id=? AND skill_name=?", (user_id, g["skill_name"])).fetchone()
            if existing:
                db.execute("""
                    UPDATE auto_goals SET current_score=?, updated_at=? WHERE id=?
                """, (g["current_score"], now_iso, existing["id"]))
            else:
                db.execute("""
                    INSERT INTO auto_goals(user_id, title, skill_name, category, description, recommended_activities_json, target_score, current_score, status, progress_percent, created_at, updated_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    user_id, g["title"], g["skill_name"], g["category"], g["description"],
                    g["recommended_activities_json"], g["target_score"], g["current_score"],
                    g["status"], g["progress_percent"], now_iso, now_iso
                ))

        # 6. Insert recommendations
        for r in recs_to_save:
            chk = db.execute("SELECT id FROM learning_recommendations WHERE user_id=? AND title=?", (user_id, r[2])).fetchone()
            if not chk:
                db.execute("""
                    INSERT INTO learning_recommendations(user_id, skill_name, title, resource_type, description, url, is_completed, created_at)
                    VALUES (?,?,?,?,?,?,?,?)
                """, r)

        # 7. Update User status & level and mark initial assessment completed
        db.execute("""
            UPDATE users SET 
                assessment_status='completed', 
                initial_assessment_completed=1, 
                assessment_completed_at=?, 
                current_level=? 
            WHERE id=?
        """, (now_iso, level, user_id))

        # Also synchronize skills table so profile/career views reflect these proficiencies
        for cat, sc in category_scores.items():
            prof_label = "Expert" if sc >= 85 else ("Intermediate" if sc >= 60 else "Beginner")
            db.execute("""
                INSERT OR REPLACE INTO skills(user_id, name, category, proficiency, years, progress)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (user_id, cat, "Technical", prof_label, 3.0, int(sc)))

    clear_assessment_progress(user_id)

    return {
        "attempt_id": attempt_id,
        "total_score": total_correct,
        "max_score": total_questions,
        "percentage": overall_percentage,
        "performance_level": level,
        "category_scores": category_scores,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "goals_generated": len(auto_goals_to_save),
        "recommendations_generated": len(recs_to_save),
        "assessment_type": assessment_type,
    }


def get_user_assessment_history(user_id: int) -> list[dict[str, Any]]:
    """Retrieves full assessment history for a user in chronological order."""
    with connect() as db:
        rows = db.execute("""
            SELECT * FROM assessment_attempts WHERE user_id=? ORDER BY id ASC
        """, (user_id,)).fetchall()
    history = []
    for r in rows:
        d = dict(r)
        try:
            d["category_scores"] = json.loads(d["category_scores_json"])
            d["strengths"] = json.loads(d["strengths_json"])
            d["weaknesses"] = json.loads(d["weaknesses_json"])
        except Exception:
            d["category_scores"] = {}
            d["strengths"] = []
            d["weaknesses"] = []
        history.append(d)
    return history


def get_user_latest_assessment(user_id: int, assessment_type: str | None = None) -> dict[str, Any] | None:
    """Retrieves the latest submitted assessment attempt for a user from SQLite."""
    if not user_id:
        return None
    with connect() as db:
        if assessment_type:
            row = db.execute("""
                SELECT * FROM assessment_attempts 
                WHERE user_id=? AND assessment_type=? 
                ORDER BY id DESC LIMIT 1
            """, (user_id, assessment_type)).fetchone()
        else:
            row = db.execute("""
                SELECT * FROM assessment_attempts 
                WHERE user_id=? 
                ORDER BY id DESC LIMIT 1
            """, (user_id,)).fetchone()
    if not row:
        return None
    d = dict(row)
    try:
        d["category_scores"] = json.loads(d.get("category_scores_json") or "{}")
        d["strengths"] = json.loads(d.get("strengths_json") or "[]")
        d["weaknesses"] = json.loads(d.get("weaknesses_json") or "[]")
    except Exception:
        d["category_scores"] = {}
        d["strengths"] = []
        d["weaknesses"] = []
    return d


def get_user_skill_evaluations(user_id: int) -> list[dict[str, Any]]:
    """Retrieves current evaluated skills and performance standings."""
    with connect() as db:
        rows = db.execute("""
            SELECT * FROM employee_skill_evaluations WHERE user_id=? ORDER BY score_percent DESC
        """, (user_id,)).fetchall()
    return [dict(r) for r in rows]


def get_user_skill_gaps(user_id: int) -> list[dict[str, Any]]:
    """Retrieves active skill gaps against role benchmarks."""
    with connect() as db:
        rows = db.execute("""
            SELECT * FROM skill_gaps WHERE user_id=? ORDER BY gap_score DESC
        """, (user_id,)).fetchall()
    return [dict(r) for r in rows]


def get_user_auto_goals(user_id: int) -> list[dict[str, Any]]:
    """Retrieves system-generated development goals for the employee."""
    with connect() as db:
        rows = db.execute("""
            SELECT * FROM auto_goals WHERE user_id=? ORDER BY id ASC
        """, (user_id,)).fetchall()
    goals = []
    for r in rows:
        d = dict(r)
        try:
            d["activities"] = json.loads(d["recommended_activities_json"])
        except Exception:
            d["activities"] = []
        goals.append(d)
    return goals


def update_auto_goal_progress(goal_id: int, user_id: int, progress_percent: int, status: str | None = None) -> bool:
    """Updates progress percent and optional status for an auto goal."""
    now_iso = datetime.now().isoformat()
    progress_percent = max(0, min(100, int(progress_percent)))
    if status is None:
        if progress_percent >= 100:
            status = "Completed"
        elif progress_percent > 0:
            status = "In Progress"
        else:
            status = "Assigned"
    with connect() as db:
        cur = db.execute("""
            UPDATE auto_goals SET progress_percent=?, status=?, updated_at=? WHERE id=? AND user_id=?
        """, (progress_percent, status, now_iso, goal_id, user_id))
        return cur.rowcount > 0


def toggle_goal_activity(goal_id: int, user_id: int, activity_idx: int) -> bool:
    """Toggles completion state of an activity inside an auto goal and recalibrates progress."""
    with connect() as db:
        row = db.execute("SELECT recommended_activities_json FROM auto_goals WHERE id=? AND user_id=?", (goal_id, user_id)).fetchone()
        if not row:
            return False
        try:
            activities = json.loads(row["recommended_activities_json"])
        except Exception:
            return False
        if activity_idx < 0 or activity_idx >= len(activities):
            return False
        activities[activity_idx]["completed"] = not activities[activity_idx].get("completed", False)
        done_cnt = sum(1 for a in activities if a.get("completed", False))
        total_cnt = max(1, len(activities))
        new_progress = int(round((done_cnt / total_cnt) * 100))
        new_status = "Completed" if new_progress == 100 else ("In Progress" if new_progress > 0 else "Assigned")
        now_iso = datetime.now().isoformat()
        db.execute("""
            UPDATE auto_goals SET recommended_activities_json=?, progress_percent=?, status=?, updated_at=? WHERE id=? AND user_id=?
        """, (json.dumps(activities), new_progress, new_status, now_iso, goal_id, user_id))
        return True


def get_user_learning_recommendations(user_id: int) -> list[dict[str, Any]]:
    """Retrieves personalized learning recommendations."""
    with connect() as db:
        rows = db.execute("""
            SELECT * FROM learning_recommendations WHERE user_id=? ORDER BY is_completed ASC, id ASC
        """, (user_id,)).fetchall()
    return [dict(r) for r in rows]


def toggle_recommendation_status(rec_id: int, user_id: int) -> bool:
    """Toggles completion of a learning recommendation."""
    with connect() as db:
        row = db.execute("SELECT is_completed FROM learning_recommendations WHERE id=? AND user_id=?", (rec_id, user_id)).fetchone()
        if not row:
            return False
        new_val = 0 if row["is_completed"] else 1
        db.execute("UPDATE learning_recommendations SET is_completed=? WHERE id=? AND user_id=?", (new_val, rec_id, user_id))
        return True


def get_all_employees(limit: int = 100) -> list[dict[str, Any]]:
    """Admin function: returns registered employees with assessment status and levels using optimized query."""
    with connect() as db:
        rows = db.execute("""
            SELECT u.id, u.name, u.email, u.role, u.assessment_status, u.current_level, u.created_at,
                   p.job_title, p.department,
                   (SELECT percentage FROM assessment_attempts WHERE user_id=u.id ORDER BY id DESC LIMIT 1) as latest_score
            FROM users u
            LEFT JOIN profiles p ON u.id = p.user_id
            ORDER BY u.id ASC
            LIMIT ?
        """, (limit,)).fetchall()
    return [dict(r) for r in rows]


def get_org_analytics() -> dict[str, Any]:
    """Admin function: aggregates organization-wide performance and skill gaps."""
    with connect() as db:
        total_users = db.execute("SELECT COUNT(*) as cnt FROM users WHERE role='employee'").fetchone()["cnt"]
        completed_users = db.execute("SELECT COUNT(*) as cnt FROM users WHERE role='employee' AND assessment_status='completed'").fetchone()["cnt"]
        levels = db.execute("""
            SELECT current_level, COUNT(*) as cnt FROM users WHERE role='employee' GROUP BY current_level
        """).fetchall()
        avg_score = db.execute("SELECT AVG(percentage) as avg_sc FROM assessment_attempts").fetchone()["avg_sc"] or 0.0
        top_gaps = db.execute("""
            SELECT skill_name, COUNT(*) as count, AVG(gap_score) as avg_gap
            FROM skill_gaps
            WHERE status != 'Resolved'
            GROUP BY skill_name
            ORDER BY count DESC, avg_gap DESC
            LIMIT 5
        """).fetchall()

    level_dist = {r["current_level"]: r["cnt"] for r in levels}
    return {
        "total_employees": total_users,
        "completed_assessments": completed_users,
        "pending_assessments": total_users - completed_users,
        "average_score": round(float(avg_score), 1),
        "level_distribution": level_dist,
        "top_skill_gaps": [dict(g) for g in top_gaps],
    }


# =============================================================================
# TARGET ROLE SELECTION & CAREER GOALS MODULE
# =============================================================================

DEPARTMENT_ROLES_MAP: dict[str, list[str]] = {
    "IT": [
        "Python Developer",
        "Software Developer",
        "Data Analyst",
        "Web Developer",
        "AI/ML Engineer",
        "Cloud / DevOps Engineer",
        "Cybersecurity Specialist",
        "Database Administrator",
        "Systems Architect",
        "Other (Specify custom role)",
    ],
    "HR": [
        "HR Executive",
        "HR Analyst",
        "HR Manager",
        "Talent Acquisition Specialist",
        "Learning & Development Specialist",
        "HR Business Partner",
        "Other (Specify custom role)",
    ],
    "Finance": [
        "Financial Analyst",
        "Accountant",
        "Investment Analyst",
        "Risk Manager",
        "Billing & Payroll Specialist",
        "Audit Associate",
        "Other (Specify custom role)",
    ],
    "Marketing": [
        "Digital Marketing Specialist",
        "Content Strategist",
        "SEO Specialist",
        "Brand Manager",
        "Product Marketing Manager",
        "Marketing Analyst",
        "Other (Specify custom role)",
    ],
    "Sales": [
        "Business Development Executive",
        "Account Executive",
        "Sales Manager",
        "Client Relationship Manager",
        "Inside Sales Specialist",
        "Other (Specify custom role)",
    ],
    "Operations": [
        "Operations Manager",
        "Supply Chain Analyst",
        "Business Operations Specialist",
        "Project Coordinator",
        "Logistics Manager",
        "Other (Specify custom role)",
    ],
    "Other": [
        "General Management",
        "Research Analyst",
        "Business Consultant",
        "Operations Specialist",
        "Other (Specify custom role)",
    ],
}


def get_department_roles(department: str) -> list[str]:
    """Returns the list of relevant job roles for the specified department."""
    dep = (department or "").strip()
    return DEPARTMENT_ROLES_MAP.get(dep, DEPARTMENT_ROLES_MAP["Other"])


ROLE_REQUIRED_SKILLS_MAP: dict[str, list[str]] = {
    "Python Developer": ["Python 3", "Django / FastAPI", "SQL & Database Design", "Docker & Containers", "Git & CI/CD", "RESTful APIs", "Unit Testing"],
    "Software Developer": ["Java / C#", "Object-Oriented Design", "Data Structures & Algorithms", "SQL", "Git", "System Design", "Microservices"],
    "Data Analyst": ["SQL & Relational DBs", "Power BI / Tableau", "Excel & Pivot Tables", "Python (Pandas / NumPy)", "Data Modeling", "Business Intelligence", "Statistical Analysis"],
    "Web Developer": ["JavaScript / TypeScript", "React / Next.js", "HTML5 & Modern CSS", "Node.js", "Tailwind CSS", "REST & GraphQL", "State Management"],
    "DevOps Engineer": ["Kubernetes & Docker", "Terraform & IaC", "AWS / Azure Cloud", "CI/CD Pipelines", "Linux Administration", "Prometheus & Grafana", "GitOps"],
    "Cloud/DevOps Engineer": ["Kubernetes & Docker", "Terraform & IaC", "AWS / Azure Cloud", "CI/CD Pipelines", "Linux Administration", "Prometheus & Grafana", "GitOps"],
    "AI/ML Engineer": ["Python", "PyTorch / TensorFlow", "Scikit-Learn", "Data Preprocessing", "Model Evaluation", "MLOps & Serving", "Deep Learning"],
    "Cloud Architect": ["Multi-Cloud Architecture", "Enterprise Security & IAM", "Kubernetes", "Cost Optimization (FinOps)", "System Scalability", "Disaster Recovery", "Microservices Strategy"],
    "Lead Systems Architect": ["Multi-Cloud Architecture", "Enterprise Security & IAM", "Kubernetes", "Cost Optimization (FinOps)", "System Scalability", "Disaster Recovery", "Microservices Strategy"],
    "Cybersecurity Analyst": ["Network Security", "Vulnerability Assessment", "SIEM & SOC Operations", "Threat Modeling", "IAM Policies", "Compliance & CIS Benchmarks", "Incident Response"],
    "QA / Automation Engineer": ["Selenium / Playwright", "Pytest / JUnit", "API Testing (Postman)", "CI/CD Integration", "Test Automation Frameworks", "Performance Testing", "Bug Tracking"],
    "Database Administrator": ["PostgreSQL / MySQL", "Performance Tuning", "Database Clustering & Replication", "Backup & Recovery", "Security & Encryption", "Query Optimization", "Schema Migration"],
    "HR Executive": ["Employee Onboarding", "HRIS Maintenance", "Policy Communication", "Leave Administration", "Statutory Compliance", "Workplace Culture"],
    "HR Analyst": ["HR Metrics & Telemetry", "Workforce Analytics", "Tableau / Excel", "Attrition Modeling", "Compensation Benchmarking", "Survey Analysis"],
    "HR Manager": ["Talent Strategy", "Employee Relations", "Performance Appraisals", "Organizational Development", "Conflict Resolution", "Labor Laws"],
    "Talent Acquisition Specialist": ["Candidate Sourcing", "Interviewing & Screening", "ATS Management", "Employer Branding", "Offer Negotiation", "Campus Hiring"],
    "Financial Analyst": ["Financial Modeling", "Corporate Budgeting", "DCF Valuation", "Advanced Excel / VBA", "Variance Analysis", "Financial Reporting"],
    "Accountant": ["General Ledger Accounting", "Tax Filing & Compliance", "Bank Reconciliations", "ERP Systems (SAP / NetSuite)", "Auditing Standards", "Accounts Payable/Receivable"],
    "Digital Marketing Specialist": ["SEO / SEM Strategy", "Google Analytics 4", "Paid Ad Campaigns (PPC)", "Content Marketing", "Email Automation", "Conversion Rate Optimization"],
    "Project Manager": ["Agile / Scrum Frameworks", "Sprint Planning", "Jira & Confluence", "Risk Management", "Stakeholder Communication", "Resource Allocation"],
    "Business Analyst": ["Requirements Gathering", "Process Flow Mapping", "User Stories & Acceptance Criteria", "SQL & Data Analysis", "Stakeholder Alignment", "Functional Testing"],
}


def get_role_required_skills(role: str, department: str = "IT") -> list[str]:
    """Returns standard core competencies for the target role track."""
    clean_role = (role or "").strip()
    if clean_role in ROLE_REQUIRED_SKILLS_MAP:
        return ROLE_REQUIRED_SKILLS_MAP[clean_role]
    for k, skills in ROLE_REQUIRED_SKILLS_MAP.items():
        if k.lower() in clean_role.lower() or clean_role.lower() in k.lower():
            return skills
    dept_defaults = {
        "IT": ["Core Programming", "System Architecture", "Cloud Infrastructure", "Version Control & Git", "Problem Solving", "API Design"],
        "HR": ["Talent Management", "Employee Relations", "HRIS Platforms", "Communication Skills", "Compliance & Ethics"],
        "Finance": ["Financial Analysis", "Budgeting & Planning", "Spreadsheets & Modeling", "Regulatory Reporting", "Risk Management"],
        "Marketing": ["Digital Strategy", "Audience Research", "Campaign Management", "Content Creation", "Analytics & Attribution"],
        "Sales": ["Client Relationship Management", "Pipeline Forecasting", "Negotiation", "B2B Sales Strategy", "Account Management"],
        "Operations": ["Process Optimization", "Supply Chain Management", "Resource Planning", "Quality Assurance", "Vendor Management"],
    }
    return dept_defaults.get(department, ["Domain Expertise", "Strategic Planning", "Project Execution", "Cross-Functional Collaboration", "Continuous Improvement"])


def get_target_role(user_id: int) -> dict[str, Any] | None:
    """Retrieves target career and professional details for a user."""
    if not user_id:
        return None
    try:
        with connect() as db:
            row = db.execute("SELECT * FROM user_target_roles WHERE user_id=?", (user_id,)).fetchone()
            if row:
                return dict(row)
            # Fallback to profiles table if user_target_roles row doesn't exist yet
            prof = db.execute("SELECT * FROM profiles WHERE user_id=?", (user_id,)).fetchone()
            if prof and (prof["target_role"] or prof["career_goal"]):
                p = dict(prof)
                exp_val = p.get("years_experience", 0)
                exp_str = f"{int(exp_val)} years" if exp_val else "Fresher"
                return {
                    "user_id": user_id,
                    "employment_status": "Employed" if p.get("job_title") else "Fresher",
                    "current_department": p.get("department", "IT") or "IT",
                    "current_designation": p.get("job_title", ""),
                    "total_experience": exp_str,
                    "current_organization": p.get("company", ""),
                    "target_department": "IT",
                    "target_role": p.get("target_role", ""),
                    "target_career_level": p.get("target_level", "Mid-level") or "Mid-level",
                    "preferred_industry": p.get("target_industry", "IT") or "IT",
                    "preferred_work_mode": "Hybrid",
                    "career_goal": p.get("career_goal", ""),
                    "short_term_goal": "",
                    "long_term_goal": "",
                    "achievement_timeline": "6 Months",
                    "required_skills": "",
                    "created_at": p.get("updated_at", ""),
                    "updated_at": p.get("updated_at", ""),
                }
            return None
    except Exception as e:
        logger.error("Error retrieving target role for user %s: %s", user_id, e)
        return None


def save_target_role(user_id: int, data: dict[str, Any]) -> tuple[bool, str]:
    """Validates and persists target career details to SQLite and synchronizes profile tables."""
    if not user_id:
        return False, "Invalid user ID."

    # Validate essential career fields
    tgt_dept = str(data.get("target_department", "")).strip()
    if not tgt_dept:
        return False, "Target department is required."

    tgt_role = str(data.get("target_role", "")).strip()
    if not tgt_role:
        return False, "Target job role is required."

    tgt_lvl = str(data.get("target_career_level", "")).strip()
    if not tgt_lvl:
        return False, "Target career level is required."

    pref_ind = str(data.get("preferred_industry", "")).strip()
    if not pref_ind:
        return False, "Preferred industry is required."

    pref_mode = str(data.get("preferred_work_mode", "")).strip()
    if not pref_mode:
        return False, "Preferred work mode is required."

    car_goal = str(data.get("career_goal", "")).strip()
    if not car_goal:
        return False, "Primary career goal is required."

    # Auto-fill current employment details from profile / work details if missing from data
    if "employment_status" not in data:
        existing_work = get_employee_work_details(user_id) or {}
        existing_prof = get_profile(user_id) or {}
        emp_status = "Employed" if (existing_work.get("designation") or existing_prof.get("job_title")) else "Fresher"
    else:
        emp_status = str(data.get("employment_status", "")).strip()
        if not emp_status:
            return False, "Employment status is required."

    if "current_department" not in data:
        existing_work = get_employee_work_details(user_id) or {}
        existing_prof = get_profile(user_id) or {}
        curr_dept = existing_work.get("department") or existing_prof.get("department") or "IT"
    else:
        curr_dept = str(data.get("current_department", "")).strip()
        if not curr_dept:
            return False, "Current department is required."

    if "total_experience" not in data:
        existing_prof = get_profile(user_id) or {}
        exp_val = existing_prof.get("years_experience", 0)
        tot_exp = f"{int(exp_val)} years" if exp_val else "1–3 years"
    else:
        tot_exp = str(data.get("total_experience", "")).strip()
        if not tot_exp:
            return False, "Total work experience is required."

    curr_desig = str(data.get("current_designation", "")).strip()
    curr_org = str(data.get("current_organization", "")).strip()
    st_goal = str(data.get("short_term_goal", "")).strip()
    lt_goal = str(data.get("long_term_goal", "")).strip()

    ach_timeline = str(data.get("achievement_timeline", "6 Months") or "6 Months").strip()
    req_skills = data.get("required_skills", "")
    if isinstance(req_skills, list):
        req_skills = ", ".join(req_skills)
    req_skills = str(req_skills or "").strip()

    imp_goals = data.get("improvement_goals", "")
    if isinstance(imp_goals, list):
        imp_goals = ", ".join(imp_goals)
    imp_goals = str(imp_goals or "").strip()

    now_iso = datetime.now().isoformat()

    try:
        with connect() as db:
            # 1. Save or update user_target_roles
            existing = db.execute("SELECT created_at FROM user_target_roles WHERE user_id=?", (user_id,)).fetchone()
            created_at = existing["created_at"] if existing else now_iso

            db.execute("""
                INSERT OR REPLACE INTO user_target_roles(
                    user_id, employment_status, current_department, current_designation,
                    total_experience, current_organization, target_department, target_role,
                    target_career_level, preferred_industry, preferred_work_mode,
                    career_goal, short_term_goal, long_term_goal, achievement_timeline, required_skills,
                    improvement_goals,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                user_id, emp_status, curr_dept, curr_desig, tot_exp, curr_org,
                tgt_dept, tgt_role, tgt_lvl, pref_ind, pref_mode,
                car_goal, st_goal, lt_goal, ach_timeline, req_skills, imp_goals,
                created_at, now_iso
            ))

            # 2. Synchronize with profiles table
            prof_check = db.execute("SELECT user_id FROM profiles WHERE user_id=?", (user_id,)).fetchone()
            if prof_check:
                db.execute("""
                    UPDATE profiles SET 
                        target_role = ?,
                        target_level = ?,
                        target_industry = ?,
                        career_goal = ?,
                        department = CASE WHEN ? != '' THEN ? ELSE department END,
                        job_title = CASE WHEN ? != '' THEN ? ELSE job_title END,
                        company = CASE WHEN ? != '' THEN ? ELSE company END,
                        updated_at = ?
                    WHERE user_id = ?
                """, (
                    tgt_role, tgt_lvl, pref_ind, car_goal,
                    curr_dept, curr_dept,
                    curr_desig, curr_desig,
                    curr_org, curr_org,
                    now_iso, user_id
                ))
            else:
                db.execute("""
                    INSERT INTO profiles(
                        user_id, target_role, target_level, target_industry, career_goal,
                        department, job_title, company, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    user_id, tgt_role, tgt_lvl, pref_ind, car_goal,
                    curr_dept, curr_desig, curr_org, now_iso
                ))

            # 3. Synchronize with employee_work_details safely:
            # Preserve existing work process goals if already present in work details,
            # populating them only if empty (preventing career goals from overwriting work process goals).
            work_check = db.execute("SELECT user_id, short_term_goals, long_term_goals FROM employee_work_details WHERE user_id=?", (user_id,)).fetchone()
            if work_check:
                existing_st = (work_check["short_term_goals"] or "").strip()
                existing_lt = (work_check["long_term_goals"] or "").strip()
                final_st = existing_st if existing_st else st_goal
                final_lt = existing_lt if existing_lt else lt_goal
                db.execute("""
                    UPDATE employee_work_details SET 
                        department = CASE WHEN ? != '' THEN ? ELSE department END,
                        designation = CASE WHEN ? != '' THEN ? ELSE designation END,
                        short_term_goals = ?,
                        long_term_goals = ?,
                        updated_at = ?
                    WHERE user_id = ?
                """, (
                    curr_dept, curr_dept,
                    curr_desig, curr_desig,
                    final_st,
                    final_lt,
                    now_iso, user_id
                ))
            else:
                db.execute("""
                    INSERT INTO employee_work_details(
                        user_id, department, designation, short_term_goals, long_term_goals, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    user_id, curr_dept, curr_desig, st_goal, lt_goal, now_iso
                ))

        return True, "Target career details saved successfully."
    except Exception as e:
        logger.error("Error saving target role for user %s: %s", user_id, e)
        return False, f"Database error: {e}"




# =============================================================================
# FINAL ASSESSMENT SYSTEM — Role-Specific Competency Evaluation
# =============================================================================

# Seed question templates per skill area used for final assessment generation.
# Each key maps to 2 MCQ templates: (question_text, [options], correct_idx, explanation)
_FINAL_ASSESSMENT_QUESTION_TEMPLATES: dict[str, list[tuple]] = {
    # ----- Technical / IT skills -----
    "Python": [
        ("What does `list(map(lambda x: x**2, [1,2,3]))` evaluate to?",
         ["[1, 4, 9]", "[2, 4, 6]", "[1, 2, 3]", "[3, 6, 9]"], 0,
         "map applies the lambda to each element; squaring [1,2,3] gives [1,4,9]."),
        ("Which Python keyword is used to handle exceptions?",
         ["catch", "except", "error", "handle"], 1,
         "Python uses `except` inside a try/except block to catch exceptions."),
    ],
    "Python 3": [
        ("In Python 3, which method removes and returns the last item in a list?",
         ["pop()", "remove()", "delete()", "slice()"], 0,
         "list.pop() removes and returns the last element by default."),
        ("What is the output of `type(5 / 2)` in Python 3?",
         ["<class 'int'>", "<class 'float'>", "<class 'double'>", "<class 'number'>"], 1,
         "Python 3 true division always returns float; use // for integer division."),
    ],
    "SQL & Database Design": [
        ("Which SQL clause filters rows AFTER aggregation?",
         ["WHERE", "HAVING", "GROUP BY", "ORDER BY"], 1,
         "HAVING filters groups produced by GROUP BY; WHERE filters rows before grouping."),
        ("What does a FOREIGN KEY constraint enforce?",
         ["Uniqueness of a column", "Referential integrity between tables", "Non-null values", "Primary key uniqueness"], 1,
         "A FOREIGN KEY ensures every value in a child column exists in the referenced parent table."),
    ],
    "SQL": [
        ("What does `SELECT DISTINCT` do?",
         ["Returns all rows including duplicates", "Returns only unique rows", "Sorts the result", "Groups rows"], 1,
         "DISTINCT eliminates duplicate rows from the result set."),
        ("Which JOIN returns all rows from both tables, with NULLs for non-matching rows?",
         ["INNER JOIN", "LEFT JOIN", "FULL OUTER JOIN", "CROSS JOIN"], 2,
         "FULL OUTER JOIN returns all rows from both tables, padding NULLs where there is no match."),
    ],
    "Docker & Containers": [
        ("What is the purpose of a Dockerfile?",
         ["A runtime log file", "A script to define a container image", "A network configuration", "A storage volume"], 1,
         "A Dockerfile is a text file containing instructions to build a Docker image."),
        ("Which Docker command runs a container interactively?",
         ["docker build", "docker run -it", "docker start", "docker exec"], 1,
         "`docker run -it` starts a container and attaches an interactive terminal."),
    ],
    "Git & CI/CD": [
        ("What does `git rebase` do?",
         ["Merges two branches keeping all commit history", "Rewrites commit history to maintain a linear history", "Reverts the last commit", "Creates a new branch"], 1,
         "git rebase moves or replays commits onto a new base, creating a cleaner linear history."),
        ("What is the main benefit of a CI/CD pipeline?",
         ["Manual deployment approvals", "Automated testing and deployment to reduce integration risks", "Storing source code", "Managing user authentication"], 1,
         "CI/CD automates build, test, and deploy steps, allowing faster and safer software delivery."),
    ],
    "RESTful APIs": [
        ("Which HTTP status code indicates a successful resource creation?",
         ["200 OK", "201 Created", "204 No Content", "400 Bad Request"], 1,
         "HTTP 201 Created is the correct response for a POST that successfully creates a resource."),
        ("What does idempotent mean for HTTP methods?",
         ["The request changes server state each time", "Multiple identical requests have the same effect as one", "The request is cached by the browser", "The response is always empty"], 1,
         "An idempotent operation produces the same result regardless of how many times it is called."),
    ],
    "Unit Testing": [
        ("What is the main purpose of unit testing?",
         ["Test the entire application end-to-end", "Test individual functions or components in isolation", "Test network connectivity", "Measure performance under load"], 1,
         "Unit tests verify individual units of code (functions/methods) in isolation from dependencies."),
        ("Which Python library is used for unit testing?",
         ["requests", "pytest", "flask", "sqlalchemy"], 1,
         "pytest is the standard Python testing library for writing and running unit tests."),
    ],
    "SQL & Relational DBs": [
        ("What is database normalization?",
         ["Backing up the database", "Organizing data to reduce redundancy and improve integrity", "Optimizing query performance with indexes", "Encrypting sensitive columns"], 1,
         "Normalization restructures tables to minimize data duplication and improve consistency."),
        ("Which SQL command permanently removes a table from the database?",
         ["DELETE", "TRUNCATE", "DROP", "REMOVE"], 2,
         "DROP TABLE removes the table structure and all data permanently."),
    ],
    "Power BI / Tableau": [
        ("What is a 'measure' in Power BI?",
         ["A table column", "A calculated value using DAX that is aggregated dynamically", "A chart type", "A data source connection"], 1,
         "Measures are DAX calculations that aggregate data dynamically based on the report context."),
        ("In Tableau, what is a 'dimension'?",
         ["A quantitative field used for calculations", "A categorical field used to partition data", "A chart type", "A calculated field"], 1,
         "Dimensions are qualitative fields (like Name, Region) that categorize or filter data."),
    ],
    "Python (Pandas / NumPy)": [
        ("Which Pandas method fills NaN values with a specified value?",
         ["dropna()", "fillna()", "isna()", "replace()"], 1,
         "fillna() replaces NaN values with the specified scalar, dict, or Series."),
        ("What does `df.groupby('col').agg('sum')` do?",
         ["Sorts the DataFrame by col", "Groups rows by col and computes the sum of each group", "Removes duplicates", "Filters rows where col is non-null"], 1,
         "groupby + agg creates groups by the column and applies the aggregation function to each group."),
    ],
    "Data Modeling": [
        ("What is a star schema in data warehousing?",
         ["A linear data model with no joins", "A central fact table linked to multiple dimension tables", "A fully normalized database schema", "A NoSQL document structure"], 1,
         "A star schema has one central fact table (metrics) surrounded by denormalized dimension tables."),
        ("Which data modeling concept ensures each fact record links to meaningful context?",
         ["Partitioning", "Indexing", "Foreign key relationships to dimension tables", "Data archiving"], 2,
         "Foreign keys from fact tables to dimension tables enable contextual analysis of metrics."),
    ],
    "Statistical Analysis": [
        ("What does a p-value less than 0.05 typically indicate?",
         ["The result is definitely correct", "The null hypothesis is rejected at a 5% significance level", "The sample size is too small", "The data is normally distributed"], 1,
         "A p-value < 0.05 indicates sufficient evidence to reject the null hypothesis at 95% confidence."),
        ("What is the difference between mean and median?",
         ["They are always equal", "Mean is the average; median is the middle value when sorted", "Median includes outliers; mean does not", "Mean is used only for categorical data"], 1,
         "Mean sums all values divided by count; median is the middle value, making it robust to outliers."),
    ],
    "JavaScript / TypeScript": [
        ("What is TypeScript?",
         ["A runtime JavaScript engine", "A statically typed superset of JavaScript that compiles to JS", "A CSS framework", "A backend web framework"], 1,
         "TypeScript adds optional static types and modern features to JavaScript, compiling to plain JS."),
        ("What does `===` check in JavaScript?",
         ["Value equality only", "Both value and type equality (strict equality)", "Reference equality only", "Type compatibility"], 1,
         "`===` performs strict equality, checking both value AND type without coercion."),
    ],
    "React / Next.js": [
        ("What is the purpose of React's `useEffect` hook?",
         ["Manage component state", "Perform side effects in functional components", "Render JSX to the DOM", "Define component props"], 1,
         "useEffect handles side effects (data fetching, subscriptions, DOM manipulation) in functional components."),
        ("What does Next.js's server-side rendering (SSR) provide?",
         ["Client-only rendering for SPAs", "HTML generated on each request at the server", "Static HTML pre-built at build time", "Real-time WebSocket connections"], 1,
         "SSR generates HTML on the server per request, improving SEO and initial load performance."),
    ],
    "Kubernetes & Docker": [
        ("What is a Kubernetes Pod?",
         ["A type of storage volume", "The smallest deployable unit, containing one or more containers", "A network policy", "A deployment strategy"], 1,
         "A Pod is the basic execution unit in Kubernetes, encapsulating one or more tightly coupled containers."),
        ("What does a Kubernetes Deployment ensure?",
         ["One-time job execution", "A desired number of replica Pods are always running", "Persistent storage", "Network load balancing"], 1,
         "A Deployment manages ReplicaSets to maintain the specified number of running Pod replicas."),
    ],
    "Terraform & IaC": [
        ("What does `terraform plan` do?",
         ["Applies infrastructure changes immediately", "Previews changes without modifying real resources", "Destroys all infrastructure", "Generates SSH keys"], 1,
         "terraform plan previews the changes Terraform will make, letting you review before applying."),
        ("What is infrastructure as code?",
         ["Writing application code on servers", "Managing and provisioning infrastructure through machine-readable definition files", "Encrypting server configurations", "Monitoring cloud costs"], 1,
         "IaC lets you define, version, and automate infrastructure in code rather than manual configuration."),
    ],
    "AWS / Azure Cloud": [
        ("What is auto-scaling in cloud computing?",
         ["Manually adding servers during peak hours", "Automatically adjusting compute capacity based on demand", "Backing up data to cold storage", "Encrypting data at rest"], 1,
         "Auto-scaling automatically adds or removes compute instances based on defined metrics like CPU usage."),
        ("What does a cloud VPC (Virtual Private Cloud) provide?",
         ["A public internet gateway", "An isolated virtual network within the cloud provider", "Object storage", "A container registry"], 1,
         "A VPC is a logically isolated network section within the cloud provider for your resources."),
    ],
    "CI/CD Pipelines": [
        ("What does 'continuous integration' mean?",
         ["Deploying code manually once a week", "Automatically merging and testing code changes frequently", "Running tests only before major releases", "Using a single shared server for all developers"], 1,
         "CI automatically integrates code changes into a shared repo, running tests on each commit."),
        ("What is blue-green deployment?",
         ["Deploying to two regions simultaneously", "Maintaining two identical environments (blue/green) and switching traffic between them", "Using two programming languages", "Incrementally rolling out to users"], 1,
         "Blue-green deployment reduces risk by keeping two environments and switching traffic on successful release."),
    ],
    "Linux Administration": [
        ("What does `chmod 755 file.sh` set?",
         ["Read-only for all users", "Owner can rwx; group and others can rx", "Full access for all users", "No access for anyone"], 1,
         "755 means owner has rwx (7), group has rx (5), others have rx (5)."),
        ("What is the purpose of `cron` on Linux?",
         ["A text editor", "A network firewall", "A job scheduler for running commands at specified times", "A package manager"], 2,
         "cron is a time-based job scheduler that runs commands or scripts at scheduled intervals."),
    ],
    "Prometheus & Grafana": [
        ("What is Prometheus used for?",
         ["Log aggregation", "Metrics collection and monitoring via a pull model", "Container orchestration", "Secret management"], 1,
         "Prometheus scrapes and stores time-series metrics from instrumented applications and infrastructure."),
        ("What is a Grafana dashboard?",
         ["A code deployment tool", "A visual interface that displays metrics from data sources like Prometheus", "A log parser", "An alerting database"], 1,
         "Grafana provides interactive panels and charts that visualize data from various monitoring sources."),
    ],
    "GitOps": [
        ("What is the core principle of GitOps?",
         ["Using Git only for code, not infrastructure", "Treating Git as the single source of truth for both application and infrastructure state", "Manually approving all deployments from Git", "Storing secrets in Git repositories"], 1,
         "GitOps uses Git pull requests and merges to trigger automated infrastructure and application deployments."),
        ("Which tool is commonly used for GitOps with Kubernetes?",
         ["Jenkins", "ArgoCD", "Ansible", "Puppet"], 1,
         "ArgoCD continuously syncs Kubernetes cluster state with Git repository manifests."),
    ],
    "PyTorch / TensorFlow": [
        ("What is a tensor in deep learning frameworks?",
         ["A type of neural network layer", "A multi-dimensional array for numerical computation", "A model serialization format", "A hyperparameter tuning algorithm"], 1,
         "Tensors are generalized multi-dimensional arrays that are the fundamental data structure in PyTorch/TensorFlow."),
        ("What does backpropagation compute in a neural network?",
         ["The forward pass predictions", "Gradients of the loss with respect to model weights", "The activation function values", "The batch size for training"], 1,
         "Backpropagation calculates how much each weight contributed to the loss and updates weights via gradients."),
    ],
    "Scikit-Learn": [
        ("What is cross-validation used for?",
         ["Speeding up model training", "Estimating model performance on unseen data", "Visualizing model weights", "Selecting the loss function"], 1,
         "Cross-validation splits data into multiple folds to get a reliable estimate of generalization performance."),
        ("What does `train_test_split` do?",
         ["Normalizes features", "Splits a dataset into training and testing subsets", "Trains a classifier", "Evaluates model accuracy"], 1,
         "train_test_split divides data into training and testing sets to avoid evaluating on training data."),
    ],
    "Data Preprocessing": [
        ("Why is feature scaling important in machine learning?",
         ["It increases the number of features", "It ensures features with different magnitudes do not dominate distance-based algorithms", "It removes all missing values", "It increases model accuracy by 50%"], 1,
         "Scaling normalizes feature ranges, preventing large-magnitude features from biasing the model."),
        ("What technique handles missing values by replacing them with the column mean?",
         ["Dropping rows", "Mean imputation", "One-hot encoding", "Standardization"], 1,
         "Mean imputation replaces missing values with the average of available values in that feature column."),
    ],
    "Model Evaluation": [
        ("What does AUC-ROC measure?",
         ["Training loss", "A model's ability to distinguish between classes across all thresholds", "Feature importance", "Prediction speed"], 1,
         "AUC-ROC measures the area under the receiver operating characteristic curve — a classifier's discriminative ability."),
        ("Which metric is most appropriate when class imbalance is severe?",
         ["Accuracy", "F1-Score", "Mean Squared Error", "R-Squared"], 1,
         "F1-Score (harmonic mean of precision and recall) is better than accuracy for imbalanced datasets."),
    ],
    "MLOps & Serving": [
        ("What is model drift?",
         ["A bug in model training code", "Degradation in model performance over time due to changes in input data distribution", "A network latency issue", "A missing feature in the training set"], 1,
         "Model drift occurs when the statistical properties of input data change after deployment, reducing accuracy."),
        ("What does a feature store provide in MLOps?",
         ["A database for storing raw logs", "A centralized repository for reusable, versioned ML features", "A model deployment server", "A data augmentation tool"], 1,
         "Feature stores centralize feature engineering pipelines, enabling feature reuse and consistency between training and serving."),
    ],
    "Deep Learning": [
        ("What is the purpose of dropout regularization?",
         ["Speed up training", "Reduce overfitting by randomly deactivating neurons during training", "Increase model complexity", "Normalize input features"], 1,
         "Dropout randomly zeroes out neurons during training, forcing the network to learn redundant representations."),
        ("What is a convolutional neural network (CNN) primarily used for?",
         ["Text generation", "Tabular data classification", "Image recognition and spatial feature extraction", "Time-series forecasting"], 2,
         "CNNs use convolutional layers to automatically learn spatial hierarchies of features from images."),
    ],
    # Fallback generic skill questions
    "DEFAULT": [
        ("What is the most effective approach to learning a new technical skill?",
         ["Read documentation without practice", "Combine reading, hands-on projects, and peer review", "Memorize terminology only", "Watch lectures without applying concepts"], 1,
         "Active learning through projects and feedback is proven more effective than passive consumption."),
        ("Why is version control important when developing software?",
         ["It makes code run faster", "It enables collaborative history tracking, branching, and rollback", "It automatically tests code", "It deploys code to production"], 1,
         "Version control (like Git) tracks changes, enables parallel development, and allows rollback to known states."),
    ],
}


def _get_final_assessment_questions_for_role(
    target_role: str,
    required_skills: list[str],
    improvement_goals: list[str],
    num_questions: int = 15,
) -> list[dict[str, Any]]:
    """Generates a role-specific MCQ bank for the Final Assessment.

    Questions are sourced from _FINAL_ASSESSMENT_QUESTION_TEMPLATES keyed by skill name.
    Required skills for the target role take priority; improvement goals add additional coverage.
    Returns exactly num_questions question dicts with the same schema as assessment_questions rows.
    """
    q_pool: list[dict[str, Any]] = []
    seen_texts: set[str] = set()

    # Build skill priority: required role skills first, then improvement goals, then defaults
    skill_order: list[str] = []
    for s in required_skills:
        if s not in skill_order:
            skill_order.append(s)
    for s in improvement_goals:
        if s not in skill_order:
            skill_order.append(s)

    def _add_questions_for_skill(skill_name: str) -> None:
        templates = _FINAL_ASSESSMENT_QUESTION_TEMPLATES.get(skill_name)
        if not templates:
            # Try partial match
            for key in _FINAL_ASSESSMENT_QUESTION_TEMPLATES:
                if key.lower() in skill_name.lower() or skill_name.lower() in key.lower():
                    templates = _FINAL_ASSESSMENT_QUESTION_TEMPLATES[key]
                    break
        if not templates:
            return
        for q_text, options, correct_idx, explanation in templates:
            if q_text not in seen_texts:
                seen_texts.add(q_text)
                q_pool.append({
                    "id": len(q_pool),   # temporary sequential id
                    "category": skill_name,
                    "skill": skill_name,
                    "question_text": q_text,
                    "question_type": "mcq",
                    "options": options,
                    "options_json": json.dumps(options),
                    "correct_answer": options[correct_idx],
                    "explanation": explanation,
                    "difficulty": "Intermediate",
                    "source": "final_role_specific",
                })

    for skill in skill_order:
        _add_questions_for_skill(skill)

    # If pool is short, fill with DEFAULT questions
    _add_questions_for_skill("DEFAULT")

    # If still short, cycle through available skills to fill up
    if len(q_pool) < num_questions:
        for skill in list(_FINAL_ASSESSMENT_QUESTION_TEMPLATES.keys()):
            if skill not in skill_order and skill != "DEFAULT":
                _add_questions_for_skill(skill)
            if len(q_pool) >= num_questions:
                break

    # Return exactly num_questions questions (repeating with offset if needed)
    result = q_pool[:num_questions]
    if len(result) < num_questions:
        extra = q_pool * ((num_questions // max(1, len(q_pool))) + 1)
        result = extra[:num_questions]

    # Re-index with stable sequential ids
    for i, q in enumerate(result):
        q["id"] = i + 1  # 1-based to avoid confusion with real DB question IDs

    return result


def save_final_assessment_progress(
    user_id: int,
    answers: dict[int, str],
    current_index: int,
    questions_json: str,
) -> None:
    """Persists in-progress final assessment answers and generated questions to SQLite."""
    if not user_id:
        return
    try:
        with connect() as db:
            db.execute("""
                INSERT OR REPLACE INTO final_assessment_progress(
                    user_id, answers_json, current_index, questions_json, updated_at
                ) VALUES (?, ?, ?, ?, ?)
            """, (user_id, json.dumps({str(k): v for k, v in answers.items()}),
                  current_index, questions_json, datetime.now().isoformat()))
    except Exception as e:
        logger.error("Error saving final assessment progress for user %s: %s", user_id, e)


def get_final_assessment_progress(user_id: int) -> tuple[dict[int, str], int, list[dict]]:
    """Returns (answers, current_index, questions_list) from the final_assessment_progress table."""
    if not user_id:
        return {}, 0, []
    try:
        with connect() as db:
            row = db.execute(
                "SELECT answers_json, current_index, questions_json FROM final_assessment_progress WHERE user_id=?",
                (user_id,)
            ).fetchone()
        if row and row["answers_json"]:
            raw_answers = json.loads(row["answers_json"])
            answers = {int(k): str(v) for k, v in raw_answers.items()}
            questions = json.loads(row["questions_json"] or "[]") if row["questions_json"] else []
            return answers, int(row["current_index"] or 0), questions
    except Exception as e:
        logger.error("Error retrieving final assessment progress for user %s: %s", user_id, e)
    return {}, 0, []


def clear_final_assessment_progress(user_id: int) -> None:
    """Removes in-progress final assessment data once submitted."""
    if not user_id:
        return
    try:
        with connect() as db:
            db.execute("DELETE FROM final_assessment_progress WHERE user_id=?", (user_id,))
    except Exception as e:
        logger.error("Error clearing final assessment progress for user %s: %s", user_id, e)


def get_user_initial_assessment(user_id: int) -> dict[str, Any] | None:
    """Returns the latest initial assessment attempt for a user."""
    return get_user_latest_assessment(user_id, assessment_type="initial")


def get_user_final_assessment(user_id: int) -> dict[str, Any] | None:
    """Returns the latest final assessment attempt for a user."""
    return get_user_latest_assessment(user_id, assessment_type="final")


def has_completed_final_assessment(user_id: int) -> bool:
    """Returns True if the user has at least one submitted final assessment."""
    if not user_id:
        return False
    with connect() as db:
        row = db.execute(
            "SELECT COUNT(*) as cnt FROM assessment_attempts WHERE user_id=? AND assessment_type='final'",
            (user_id,)
        ).fetchone()
    return bool(row and row["cnt"] > 0)


def submit_final_assessment(
    user_id: int,
    answers: dict[int, str],
    questions: list[dict[str, Any]],
    target_role: str,
    required_skills: list[str],
    improvement_goals: list[str],
) -> dict[str, Any]:
    """Grades a role-specific Final Assessment, identifies competency gaps against required skills,
    generates targeted auto-goals and learning recommendations, and stores results in SQLite.

    Uses assessment_type='final' so results are stored separately from the Initial Assessment.
    Skill gaps and goals generated here are tagged with source='final' and do NOT overwrite
    the initial assessment baseline records.
    """
    if not answers:
        raise ValueError("Cannot submit an empty final assessment.")
    if not questions:
        raise ValueError("Question bank is empty; cannot grade assessment.")

    # Build a lookup map keyed by question id (1-based sequential ids in final assessment)
    q_map: dict[int, dict[str, Any]] = {q["id"]: q for q in questions}

    total_questions = len(answers)
    total_correct = 0

    # Category = skill name in the final assessment
    skill_stats: dict[str, dict[str, int]] = {}
    detailed_answers: list[dict[str, Any]] = []

    for q_id, selected in answers.items():
        q = q_map.get(q_id)
        if not q:
            continue
        skill = q["skill"]
        if skill not in skill_stats:
            skill_stats[skill] = {"total": 0, "correct": 0}
        skill_stats[skill]["total"] += 1
        is_corr = selected.strip().lower() == q["correct_answer"].strip().lower()
        if is_corr:
            total_correct += 1
            skill_stats[skill]["correct"] += 1
        detailed_answers.append({
            "question_id": q_id,
            "selected_answer": selected,
            "is_correct": 1 if is_corr else 0,
        })

    overall_pct = round((total_correct / max(1, total_questions)) * 100, 1)
    if overall_pct >= 85.0:
        level = "Expert"
    elif overall_pct >= 60.0:
        level = "Intermediate"
    else:
        level = "Beginner"

    # Compute per-skill scores, compare against required skills benchmark (80%)
    benchmark = 80.0
    skill_scores: dict[str, float] = {}
    strengths: list[str] = []
    weaknesses: list[str] = []
    now_iso = datetime.now().isoformat()

    # Skills that were actually tested
    for skill, stats in skill_stats.items():
        sc = round((stats["correct"] / max(1, stats["total"])) * 100, 1)
        skill_scores[skill] = sc
        if sc >= benchmark:
            strengths.append(skill)
        else:
            weaknesses.append(skill)

    # Also include required skills that had no questions (score 0 → gap)
    for skill in required_skills:
        if skill not in skill_scores:
            skill_scores[skill] = 0.0
            if skill not in weaknesses:
                weaknesses.append(skill)

    # --- DB writes ---
    # Build evaluation and gap rows — these use a 'final' source tag
    # We use a separate column `assessment_source` to tag rows from final assessment
    final_evaluations: list[tuple] = []
    final_gaps: list[tuple] = []
    final_goals: list[dict[str, Any]] = []
    final_recs: list[tuple] = []

    for skill in required_skills + [s for s in improvement_goals if s not in required_skills]:
        sc = skill_scores.get(skill, 0.0)
        gap = max(0.0, round(benchmark - sc, 1))
        priority = "High" if gap >= 25.0 else ("Medium" if gap > 0 else "Low")
        gap_status = "In Progress" if gap > 0 else "Resolved"
        prof_level = "Expert" if sc >= 85 else ("Intermediate" if sc >= 60 else "Beginner")
        status = "Strength" if sc >= benchmark else ("Proficient" if sc >= 60 else "Needs Improvement")

        final_evaluations.append((user_id, skill, skill, sc, prof_level, status, now_iso))
        final_gaps.append((user_id, skill, skill, sc, benchmark, gap, priority, gap_status, now_iso))

        if gap > 0:
            goal_title = f"Close {skill} Gap for {target_role}"
            goal_desc = (
                f"Final Assessment identified a {gap}% competency gap in {skill} "
                f"(scored {sc}% vs {benchmark}% benchmark required for {target_role}). "
                f"Complete the activities below to reach {target_role} readiness."
            )
            activities = [
                {"activity": f"Study core concepts and best practices for {skill}", "completed": False},
                {"activity": f"Complete a hands-on project applying {skill} in a real context", "completed": False},
                {"activity": f"Review examples and case studies relevant to {target_role} using {skill}", "completed": False},
                {"activity": f"Re-take the Final Assessment in {skill} to verify improvement", "completed": False},
            ]
            final_goals.append({
                "skill_name": skill,
                "title": goal_title,
                "description": goal_desc,
                "activities": activities,
                "current_score": sc,
                "gap": gap,
            })
            final_recs.append((
                user_id, skill,
                f"{skill} Mastery Track for {target_role}",
                "Course",
                f"Targeted learning path covering {skill} competencies required for {target_role} readiness.",
                f"https://talentsphere.io/learn/{skill.lower().replace(' ', '-').replace('/', '-')}",
                0, now_iso,
            ))
            final_recs.append((
                user_id, skill,
                f"{skill} Practical Lab — {target_role} Scenarios",
                "Hands-on Lab",
                f"Scenario-based exercises simulating real {target_role} workflows that require {skill}.",
                f"https://talentsphere.io/labs/{skill.lower().replace(' ', '-').replace('/', '-')}",
                0, now_iso,
            ))

    with connect() as db:
        # 1. Insert final assessment attempt (assessment_type='final')
        cur_att = db.execute("""
            INSERT INTO assessment_attempts(
                user_id, assessment_type, target_skill, total_score, max_score, percentage,
                performance_level, category_scores_json, strengths_json, weaknesses_json, completed_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (
            user_id, "final", target_role, total_correct, total_questions, overall_pct,
            level, json.dumps(skill_scores), json.dumps(strengths), json.dumps(weaknesses), now_iso
        ))
        attempt_id = cur_att.lastrowid

        # 2. Skip storing individual answers for final assessment since question_ids
        # are sequential 1-based references not present in assessment_questions table.
        # All competency results are captured in category_scores_json above.
        # (assessment_answers FK requires question_id to exist in assessment_questions)

        # 3. Update skill evaluations with final assessment results
        # We REPLACE so the most recent (final) scores are reflected in Skills & Goals
        db.executemany("""
            INSERT OR REPLACE INTO employee_skill_evaluations(
                user_id, skill_name, category, score_percent, proficiency_level, status, evaluated_at
            ) VALUES (?,?,?,?,?,?,?)
        """, final_evaluations)

        # 4. Update skill gaps with final assessment gaps
        db.executemany("""
            INSERT OR REPLACE INTO skill_gaps(
                user_id, skill_name, category, current_score, benchmark_score,
                gap_score, priority, status, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?)
        """, final_gaps)

        # 5. Create or update auto-goals from final assessment gaps
        for g in final_goals:
            existing = db.execute(
                "SELECT id FROM auto_goals WHERE user_id=? AND skill_name=?",
                (user_id, g["skill_name"])
            ).fetchone()
            if existing:
                db.execute("""
                    UPDATE auto_goals SET title=?, description=?,
                        recommended_activities_json=?, current_score=?,
                        status='Assigned', progress_percent=0, updated_at=?
                    WHERE id=?
                """, (
                    g["title"], g["description"], json.dumps(g["activities"]),
                    g["current_score"], now_iso, existing["id"]
                ))
            else:
                db.execute("""
                    INSERT INTO auto_goals(
                        user_id, title, skill_name, category, description,
                        recommended_activities_json, target_score, current_score,
                        status, progress_percent, created_at, updated_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    user_id, g["title"], g["skill_name"], g["skill_name"], g["description"],
                    json.dumps(g["activities"]), benchmark, g["current_score"],
                    "Assigned", 0, now_iso, now_iso
                ))

        # 6. Add learning recommendations for final assessment gaps
        for r in final_recs:
            chk = db.execute(
                "SELECT id FROM learning_recommendations WHERE user_id=? AND title=?",
                (user_id, r[2])
            ).fetchone()
            if not chk:
                db.execute("""
                    INSERT INTO learning_recommendations(
                        user_id, skill_name, title, resource_type, description, url, is_completed, created_at
                    ) VALUES (?,?,?,?,?,?,?,?)
                """, r)

        # 7. Update user's current level to reflect final assessment result
        db.execute("""
            UPDATE users SET current_level=? WHERE id=?
        """, (level, user_id))

    clear_final_assessment_progress(user_id)

    return {
        "attempt_id": attempt_id,
        "total_score": total_correct,
        "max_score": total_questions,
        "percentage": overall_pct,
        "performance_level": level,
        "skill_scores": skill_scores,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "gaps_identified": len(final_goals),
        "goals_generated": len(final_goals),
        "recommendations_generated": len(final_recs),
        "assessment_type": "final",
        "target_role": target_role,
    }


def get_improvement_goal_options() -> list[str]:
    """Returns the standard list of improvement goal options for the Final Assessment."""
    return [
        "Improve Python programming",
        "Develop Machine Learning skills",
        "Improve SQL knowledge",
        "Strengthen problem-solving abilities",
        "Improve cloud computing skills",
        "Develop data analysis skills",
        "Improve communication and presentation",
        "Learn DevOps and CI/CD practices",
        "Develop leadership and management skills",
        "Improve project management skills",
        "Learn web development (JavaScript/React)",
        "Develop data visualization skills",
        "Improve database administration skills",
        "Learn cybersecurity fundamentals",
        "Develop testing and QA skills",
        "Improve API design and development",
        "Learn container technologies (Docker/Kubernetes)",
        "Develop financial analysis skills",
        "Improve business analysis techniques",
        "Strengthen HR management knowledge",
    ]
