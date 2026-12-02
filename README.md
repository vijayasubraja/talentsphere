# TalentSphere — Career Growth & Development Platform

TalentSphere is a local-first, Python-only Streamlit application for managing employee career growth. It provides automated competency assessments, skill-gap analysis, personalized development goals, ATS resume generation, task management, and career roadmap planning — all stored privately in a local SQLite database.

**Test Status: ✅ 192 / 192 tests passing**

---

## Features

- **Authentication:** Email registration and login with PBKDF2-SHA256 (240k iterations), persistent "Remember Me" cookie sessions, forgot-password / reset-password via SMTP email or direct URL token.
- **Employee Profile:** Work profile with employee ID, designation, department, manager, joining date, work location, process details, goals, and task CRUD.
- **Initial Assessment Gate:** Mandatory 15-question MCQ baseline evaluation for new employees; auto-classifies proficiency tier (Beginner / Intermediate / Expert) and auto-generates development goals.
- **Skills & Goals:** System-assigned development goals from assessment gaps, skill evaluations benchmarked at 80%, and personalized learning recommendations.
- **Target Role Selection:** 5-step form to set career aspirations, experience level, work mode preference, and achievement timeline.
- **Career Development:** Plotly competency gap chart, target-role match %, suggested activities, multi-phase milestones, and PDF career report download.
- **Dashboard:** 5-section executive overview — welcome banner with proficiency tier, 4 KPI cards, identified strengths, skill gaps, career target summary, and dynamic suggestions & notifications.
- **Resume Builder:** 10-section ATS resume editor with live preview, ReportLab PDF export, and PDF/DOCX import.
- **Admin Console:** Org-level analytics, full employee roster, individual gap drill-down, and assessment question bank CRUD.
- **Data Export:** JSON personal data export on the Employee Profile page; career PDF via Career Development.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | Python 3.13+, Streamlit ≥1.35, Custom Dark Theme CSS |
| Charts | Plotly ≥5.18 |
| PDF | ReportLab ≥4.0 |
| Document Import | pypdf ≥4.0, python-docx ≥1.1 |
| Database | SQLite 3 (local file at `data/talentsphere.db`) |
| Security | PBKDF2-HMAC-SHA256, HMAC-signed session tokens |
| Analytics | pandas ≥2.0, numpy ≥1.24, scikit-learn ≥1.3 |
| Testing | pytest ≥8.0, Streamlit AppTest |

---

## Project Structure

```
talentsphere_elevate/
├── app.py                    # Entrypoint, router, session management
├── requirements.txt
├── .env.example              # Environment variable template
├── .streamlit/
│   └── config.toml
├── services/
│   ├── core.py               # 88 service functions, SQLite schema, business logic
│   └── reports.py            # ReportLab multi-page career PDF builder
├── views/
│   ├── login_view.py         # Authentication (sign-in, register, forgot, reset)
│   ├── dashboard_view.py     # Performance dashboard (5 sections, 4 KPIs)
│   ├── profile_view.py       # Employee work profile (6 sections + edit mode)
│   ├── assessment_view.py    # MCQ assessment runner, scoring, completion popup
│   ├── target_role_view.py   # Target role selection (5-step form)
│   ├── skills_goals_view.py  # Assigned goals + learning recommendations
│   ├── career_development_view.py  # Career roadmap + Plotly gap chart
│   ├── resume_builder_view.py      # ATS resume builder (10 sections + PDF)
│   └── admin_view.py         # Admin console + org analytics
├── components/
│   ├── sidebar.py            # Navigation sidebar with account settings
│   ├── cards.py              # Shared HTML rendering helpers
│   └── styles.py             # Global CSS design system (dark theme)
├── data/
│   ├── sample_data.py        # Demo employee seed data
│   └── talentsphere.db       # Auto-created SQLite database (do not commit)
└── tests/                    # 192 acceptance, integration, and unit tests
```

---

## Install and Run

```powershell
# 1. Create and activate virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Launch the application
streamlit run app.py
```

The application opens at `http://localhost:8501`. Create an account on the opening screen (password: minimum 8 characters). A demo account is pre-seeded:

| Email | Password | Role |
|---|---|---|
| `eleanor.vance@talentsphere.io` | `validpassword123` | Employee |
| `admin@talentsphere.io` | `adminpassword123` | Admin |

---

## Run Tests

```powershell
.venv\Scripts\python.exe -m pytest tests -q
# Expected: 192 passed
```

---

## Configuration

Copy `.env.example` to `.env` and set any optional variables:

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_PATH` | `data/talentsphere.db` | Override SQLite file path |
| `SESSION_SECRET_KEY` | (default key) | HMAC key for session tokens — change in production |
| `SESSION_LIFETIME_DAYS` | `30` | Remember-me session lifespan |
| `SMTP_HOST` | (empty) | Mail server host for password reset emails |
| `SMTP_PORT` | `587` | Mail server port |
| `SMTP_USER` | (empty) | SMTP auth username |
| `SMTP_PASSWORD` | (empty) | SMTP auth password |
| `APP_BASE_URL` | (auto-detected) | Used to generate password reset links |

The application runs fully in offline / local mode without any SMTP or API credentials.

---

## Deploy to Streamlit Community Cloud

1. Push the repository to GitHub (ensure `talentsphere.db`, `.env`, and `.venv` are in `.gitignore`).
2. In [Streamlit Community Cloud](https://share.streamlit.io/), create a new app pointing to the repository.
3. Set the entrypoint to `app.py`.
4. Add any secret env vars (e.g., `SESSION_SECRET_KEY`, SMTP credentials) in the app's **Secrets** settings.

> **Important:** Streamlit Community Cloud uses an ephemeral container. The SQLite database will reset on every deployment. For multi-user production use, replace the SQLite layer with a managed PostgreSQL database.

---

## Project Documentation

| Document | Description |
|---|---|
| `PROJECT_STATUS.md` | Full feature audit, bug list, test results, deployment checklist |
| `IMPLEMENTATION_PLAN.md` | Completed fixes this session + prioritized roadmap for future enhancements |
| `SETUP_GUIDE.md` | Detailed setup and troubleshooting instructions |
| `PROJECT_RULES.md` | Development standards and coding guidelines |

---

## Notes and Future Scope

This is a fully functional, production-quality demonstration platform. For public organizational deployment, the following should be added:

- Email verification on registration
- Brute-force login rate limiting
- Persistent managed database (PostgreSQL / Supabase)
- LLM integration for dynamic AI career coaching (adapter scaffolds exist in `adapters/`)
- Audit logging for administrative actions

Role requirements and competency benchmarks in `services/core.py` are sample data intended to be adapted to a real organization's competency framework. Resume content is generated from employee-entered data only; no fictional work history is ever created.

---

## License

This project is licensed under the [MIT License](LICENSE). See the [LICENSE](LICENSE) file for the full license text and permissions.
