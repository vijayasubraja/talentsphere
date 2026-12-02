# TalentSphere — Implementation Plan

**Date:** November 27, 2026  
**Author:** Kiro (Senior Python Developer & Software Architect)  
**Current State:** 192/192 tests passing · Application runs and serves HTTP 200 · All core features implemented

---

## 1. Work Completed in This Session

The following items were identified as failing tests or missing/incorrect functionality and **have been fixed**:

### 1.1 Fix: "Work Location:" Label in Profile Section 1
- **File:** `views/profile_view.py` (line ~195)
- **Issue:** HTML rendered `"Location:"` but acceptance test expected `"Work Location:"`
- **Change:** `📍 <strong>Location:</strong>` → `📍 <strong>Work Location:</strong>`
- **Test verified:** `test_employee_work_profile.py::test_req_1_employee_details_displayed_correctly`

### 1.2 Fix: Target Completion Date Visible in Profile Section 2
- **File:** `views/profile_view.py` Section 2 process banner
- **Issue:** `target_completion_date` was saved to and loaded from the database, but not rendered in the view HTML. Test asserting `"2027-01-31" in html` failed.
- **Change:** Added a "🎯 Target Completion Date:" row to the process banner in Section 2.
- **Test verified:** `test_employee_work_profile.py::test_req_2_process_and_goals_added_and_edited`

### 1.3 Fix: Dashboard Header Label Alignment
- **File:** `views/dashboard_view.py`
- **Issue:** Header subtitle read `"EXECUTIVE PERFORMANCE OVERVIEW"` while acceptance tests expected `"PERFORMANCE & DEVELOPMENT DASHBOARD"`.
- **Change:** Updated section header label to `"PERFORMANCE & DEVELOPMENT DASHBOARD"`.
- **Test verified:** `test_performance_workflow.py::test_apptest_performance_dashboard_view`

### 1.4 Fix: Dashboard Strengths Panel Label
- **File:** `views/dashboard_view.py`
- **Issue:** Panel title was `"🌟 Top Verified Strengths"` while tests expected `"Identified Strengths"`.
- **Change:** Renamed to `"🌟 Identified Strengths"`.
- **Test verified:** `test_performance_workflow.py::test_apptest_performance_dashboard_view`

### 1.5 Fix: Missing `Any` Import in `app.py`
- **File:** `app.py`
- **Issue:** `CookieManager` class used `Any` type annotation without importing it from `typing`.
- **Change:** Added `from typing import Any` after the page-config block.
- **Impact:** Eliminates a silent runtime risk in strict type-checking environments.

---

## 2. Remaining Optional Enhancements (Post-MVP)

These items are **not blocking current functionality** or test coverage. They represent hardening work for a production-grade deployment.

### P1 — High Priority (Production Security)

| ID | Task | File(s) | Steps |
|---|---|---|---|
| P1-01 | Add login brute-force rate limiting | `services/core.py` | Track failed login attempts per email per hour in a `login_attempts` table; block after 10 failures for 15 minutes |
| P1-02 | Add email verification on registration | `services/core.py`, `views/login_view.py` | Generate a one-use verification token on register; send email; flag `email_verified` in `users` table; block login until verified |
| P1-03 | Move SQLite to managed persistent DB for cloud | `services/core.py` | Replace `sqlite3.connect(DB_PATH)` with an abstraction layer; add `DATABASE_URL` env var support for PostgreSQL via `psycopg2` or SQLAlchemy |

### P2 — Medium Priority (Feature Enhancement)

| ID | Task | File(s) | Steps |
|---|---|---|---|
| P2-01 | LLM-powered AI career coach | `services/core.py`, `views/career_development_view.py` | Wire `adapters/GEMINI.md` scaffold to real Gemini API; add `GEMINI_API_KEY` env var; replace static advice section with dynamic LLM response |
| P2-02 | Manager/HR view with employee oversight | `views/admin_view.py` | Extend admin view to allow managers to review and annotate employee goals; add `manager_id` FK in `users` table |
| P2-03 | Skill gap trend charts (over time) | `views/skills_goals_view.py` | Store timestamped `skill_gap` snapshots; render Plotly line chart showing gap closure over multiple assessment attempts |
| P2-04 | Notification badges in sidebar | `components/sidebar.py` | Query count of overdue tasks and pending recommendations; render numeric badge on relevant nav items |

### P3 — Low Priority (Nice-to-Have)

| ID | Task | File(s) | Steps |
|---|---|---|---|
| P3-01 | Dark/light theme toggle | `components/styles.py`, `app.py` | Add a theme preference to `users` or cookies; switch between existing dark CSS and a light variant |
| P3-02 | Resume ATS keyword match against job description | `views/resume_builder_view.py` | Accept a pasted JD; run TF-IDF keyword intersection; show match % and missing keywords |
| P3-03 | Multi-language support (i18n) | All views | Introduce a locale dict in `components/`; wrap all user-facing strings; default English with pluggable translations |
| P3-04 | Automated database backup utility | `scripts/` | Add a PowerShell/bash script that timestamps and copies `talentsphere.db` to a backup directory |

---

## 3. Testing Requirements for Each Enhancement

| Enhancement | Test Required |
|---|---|
| P1-01 (rate limiting) | Add `test_login_rate_limiting.py`; assert 11th attempt returns blocked message |
| P1-02 (email verification) | Add `test_email_verification.py`; mock SMTP; assert login blocked pre-verification |
| P1-03 (PostgreSQL) | Integration test with real PostgreSQL instance or mock `psycopg2` |
| P2-01 (LLM) | Mock API response; assert career advice section renders with non-empty text |
| P2-04 (notification badges) | Extend sidebar AppTest; assert badge count > 0 when overdue tasks exist |

---

## 4. Files Reference

| File | Purpose | Status |
|---|---|---|
| `app.py` | Application entrypoint, router, session management | ✅ Complete |
| `services/core.py` | 88 service functions, SQLite schema, business logic | ✅ Complete |
| `services/reports.py` | ReportLab career PDF generator | ✅ Complete |
| `views/login_view.py` | Auth UI (sign-in, register, forgot, reset) | ✅ Complete |
| `views/assessment_view.py` | 15-question MCQ runner, scoring, completion popup | ✅ Complete |
| `views/dashboard_view.py` | Performance dashboard (5 sections) | ✅ Complete (fixed this session) |
| `views/profile_view.py` | Employee work profile (6 sections + edit mode) | ✅ Complete (fixed this session) |
| `views/resume_builder_view.py` | ATS resume builder (10 sections + PDF) | ✅ Complete |
| `views/skills_goals_view.py` | Assigned goals + learning recommendations | ✅ Complete |
| `views/target_role_view.py` | Target role selection (5-step form) | ✅ Complete |
| `views/career_development_view.py` | Career roadmap + gap chart + PDF download | ✅ Complete |
| `views/admin_view.py` | Admin console + analytics | ✅ Complete |
| `components/sidebar.py` | Navigation sidebar with account settings | ✅ Complete |
| `components/cards.py` | Shared HTML card rendering helpers | ✅ Complete |
| `components/styles.py` | Global CSS design system + dark theme | ✅ Complete |
| `data/sample_data.py` | Demo employee seed data | ✅ Complete |
| `tests/` (17 files) | 192 acceptance + unit + integration tests | ✅ All passing |

---

## 5. Expected Outcomes

After implementing P1 security hardening:
- Application is suitable for limited team use in a managed-cloud environment.
- Password attack surface is bounded by rate limiting.
- Registration pipeline is complete with identity verification.

After implementing P2 feature enhancements:
- AI career advice differentiates TalentSphere from static HR tools.
- Manager oversight closes the feedback loop between employees and leadership.
- Trend visualization allows employees to demonstrate skill improvement over time.
