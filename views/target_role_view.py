"""Target Role Selection view for TalentSphere platform.

Implements the dedicated Target Role Selection and career planning module:
1. Current Professional Baseline (Read-only context synchronized from Employee Profile).
2. Target Career Direction & Role (Target department, dynamic role options, custom role entry, level, industry, work mode).
3. Career Transition & Growth Goals (Primary transition goal, short-term career goal, long-term career goal).
4. Target Timeline & Required Competencies (Achievement timeline selector, dynamic core required skills mapping).
5. Proficiency Integration: Automatically retrieves evaluated proficiency from the completed Initial Assessment.
6. Round-trip SQLite persistence, validation, and profile synchronization.
All HTML is rendered via render_html (st.html) to eliminate raw code parsing.
"""

from __future__ import annotations
from typing import Any
import streamlit as st
import services.core
from components.cards import (
    render_html,
    render_section_header,
    render_badge,
    render_demo_banner,
)


DEPARTMENT_OPTIONS = ["IT", "HR", "Finance", "Marketing", "Sales", "Operations", "Other"]
CAREER_LEVEL_OPTIONS = ["Entry-level", "Mid-level", "Senior-level", "Leadership"]
INDUSTRY_OPTIONS = ["IT", "Banking", "Healthcare", "Manufacturing", "Education", "Other"]
WORK_MODE_OPTIONS = ["Hybrid", "Remote", "On-site"]
PRIMARY_GOAL_OPTIONS = [
    "Switch my career",
    "Get a promotion",
    "Move into a leadership position",
    "Improve my existing skills",
    "Get my first job",
]
TIMELINE_OPTIONS = [
    "3 Months (Immediate)",
    "6 Months (Short-Term)",
    "1 Year (Mid-Term)",
    "1–2 Years (Advancement)",
    "2–3 Years (Strategic)",
]


def render_target_role_page() -> None:
    """Renders the comprehensive, dynamic Target Role Selection and Career Planning page."""
    uid = st.session_state.get("user_id")
    if not uid:
        demo = services.core.get_user_by_email("eleanor.vance@talentsphere.io")
        uid = demo["id"] if demo else 1

    # Retrieve existing saved target role if any
    saved_data = services.core.get_target_role(uid) or {}

    # Retrieve current profile & employee work details for baseline context
    curr_profile = services.core.get_profile(uid) or {}
    curr_work = services.core.get_employee_work_details(uid) or {}
    curr_user = services.core.get_user_by_id(uid) or {}

    curr_desig = curr_work.get("designation") or curr_profile.get("job_title") or saved_data.get("current_designation") or "Professional"
    curr_dept = curr_work.get("department") or curr_profile.get("department") or saved_data.get("current_department") or "IT"
    curr_org = curr_profile.get("company") or saved_data.get("current_organization") or "TalentSphere Organization"
    curr_exp = saved_data.get("total_experience") or (f"{int(curr_profile.get('years_experience', 0))} years" if curr_profile.get("years_experience") else "1–3 years")
    curr_emp_status = saved_data.get("employment_status") or ("Employed" if curr_work.get("designation") or curr_profile.get("job_title") else "Fresher")

    # Retrieve proficiency classification from Initial Assessment
    curr_level = services.core.get_user_current_level(uid)
    if not curr_level or curr_level == "Not Assessed":
        latest_att = services.core.get_user_latest_assessment(uid)
        if latest_att and latest_att.get("performance_level"):
            curr_level = latest_att["performance_level"]
        else:
            curr_level = "Intermediate"

    lvl_color = "#10B981" if curr_level == "Expert" else ("#00D2FF" if curr_level == "Intermediate" else "#F59E0B")
    lvl_icon = "🏆" if curr_level == "Expert" else ("⚡" if curr_level == "Intermediate" else "🌱")

    # Workflow Breadcrumbs Header
    render_html(f"""
    <div style="margin-top: 0.5rem; margin-bottom: 1.25rem;">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.75rem; margin-bottom: 0.75rem;">
            <div>
                <div style="font-size: 0.8rem; font-weight: 700; color: #00D2FF; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 0.2rem;">
                    ONBOARDING & CAREER DIRECTION
                </div>
                <h2 style="font-size: 1.85rem; font-weight: 800; color: #FFFFFF; margin: 0 0 0.35rem 0; letter-spacing: -0.02em;">
                    Target Role Selection & Career Planning
                </h2>
                <p style="font-size: 0.95rem; color: #CBD5E1; margin: 0; line-height: 1.5; max-width: 900px;">
                    Define your target department, aspirational role, career transition goals, timeline, and required skills. Your selections calibrate your personalized skill gap analysis and roadmap.
                </p>
            </div>
            <div style="text-align: right;">
                <div style="font-size: 0.75rem; font-weight: 700; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.3rem;">
                    Evaluated Initial Proficiency
                </div>
                <span style="background: rgba(0, 210, 255, 0.12); color: {lvl_color}; border: 1.5px solid {lvl_color}; border-radius: 10px; padding: 0.45rem 1rem; font-size: 0.95rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.05em; box-shadow: 0 0 14px rgba(0, 210, 255, 0.2);">
                    {lvl_icon} {curr_level}
                </span>
            </div>
        </div>

        <!-- Workflow Step Indicator -->
        <div style="display: flex; gap: 0.5rem; align-items: center; background: #141826; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 0.6rem 1rem; font-size: 0.82rem; color: #94A3B8; overflow-x: auto;">
            <span style="color: #10B981; font-weight: 700;">✓ 1. Initial Assessment</span>
            <span style="color: #64748B;">➔</span>
            <span style="color: #10B981; font-weight: 700;">✓ 2. Proficiency Classification ({curr_level})</span>
            <span style="color: #64748B;">➔</span>
            <span style="color: #00D2FF; font-weight: 800; background: rgba(0, 210, 255, 0.12); padding: 0.2rem 0.6rem; border-radius: 6px; border: 1px solid #00D2FF;">3. Target Role Selection</span>
            <span style="color: #64748B;">➔</span>
            <span style="color: #94A3B8;">4. Detailed Skill Assessment</span>
            <span style="color: #64748B;">➔</span>
            <span style="color: #94A3B8;">5. Dashboard</span>
        </div>
    </div>
    """)

    # Current Professional Baseline Card (Read-only from Profile to eliminate duplicate input)
    render_html(f"""
    <div style="background: #161A29; border: 1px solid rgba(0, 210, 255, 0.25); border-left: 4px solid #00D2FF; border-radius: 12px; padding: 1.15rem 1.35rem; margin-bottom: 1.25rem; box-shadow: 0 4px 14px rgba(0,0,0,0.35);">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 0.4rem;">
            <div style="font-size: 1.05rem; font-weight: 800; color: #FFFFFF; display: flex; align-items: center; gap: 0.5rem;">
                <span>👤</span> <span>Current Professional Baseline</span>
            </div>
            <span style="background: rgba(0, 210, 255, 0.12); color: #00D2FF; border: 1px solid rgba(0, 210, 255, 0.3); border-radius: 6px; padding: 0.2rem 0.6rem; font-size: 0.78rem; font-weight: 700;">
                Synchronized with Employee Profile
            </span>
        </div>
        <div style="font-size: 0.95rem; color: #CBD5E1; line-height: 1.6;">
            <strong>Current Role:</strong> <span style="color: #FFFFFF;">{curr_desig}</span> · 
            <strong>Department:</strong> <span style="color: #FFFFFF;">{curr_dept}</span> · 
            <strong>Organization:</strong> <span style="color: #FFFFFF;">{curr_org}</span> · 
            <strong>Experience:</strong> <span style="color: #00D2FF;">{curr_exp}</span> ({curr_emp_status})
        </div>
        <div style="font-size: 0.82rem; color: #94A3B8; margin-top: 0.35rem;">
            ℹ️ Current employment, operational tasks, and manager details are managed in your <b>Employee Profile</b>. Define your aspirational target career path below.
        </div>
    </div>
    """)

    # Check for success submission banner in session state
    if st.session_state.get("_target_role_submitted_success", False):
        st.session_state["_target_role_submitted_success"] = False
        st.success("🎉 Target career details saved successfully! Your profile has been updated.")

    # =========================================================================
    # SECTION A: TARGET CAREER DIRECTION & ROLE
    # =========================================================================
    with st.container(border=True):
        render_section_header(
            title="Section A: Target Career Details",
            subtitle="Specify your desired department, aspirational role, target seniority tier, and work preferences.",
            badge_text="Step 1 of 3: Target Role",
            badge_type="teal",
        )

        col_b1, col_b2 = st.columns(2)

        with col_b1:
            saved_t_dept = saved_data.get("target_department") or "IT"
            t_dept_idx = DEPARTMENT_OPTIONS.index(saved_t_dept) if saved_t_dept in DEPARTMENT_OPTIONS else 0
            val_target_dept = st.selectbox(
                "Target Department *",
                options=DEPARTMENT_OPTIONS,
                index=t_dept_idx,
                key="tr_target_department",
                help="Select the functional department you are aiming to advance or transition into.",
            )

            # Dynamic Job Role Options based on Target Department
            role_options_base = services.core.get_department_roles(val_target_dept)
            # Prepend placeholder so skills only appear after the user makes an active choice
            ROLE_PLACEHOLDER = "-- Select a Role --"
            role_options = [ROLE_PLACEHOLDER] + role_options_base
            saved_t_role = saved_data.get("target_role", "")

            # Determine default index (placeholder = 0, saved role takes priority)
            if saved_t_role and saved_t_role in role_options_base:
                role_idx = role_options.index(saved_t_role)
                is_custom_initially = False
            elif saved_t_role and saved_t_role not in role_options_base and saved_t_role != ROLE_PLACEHOLDER:
                # Custom role previously saved
                other_opt = "Other (Specify custom role)"
                role_idx = role_options.index(other_opt) if other_opt in role_options else 0
                is_custom_initially = True
            else:
                role_idx = 0
                is_custom_initially = False

            val_selected_role = st.selectbox(
                "Target Job Role *",
                options=role_options,
                index=role_idx,
                key=f"tr_target_role_select_{val_target_dept}",
                help=f"Select from standard {val_target_dept} enterprise career pathways, or choose custom.",
            )

            # Custom role text input when "Other (Specify custom role)" is selected
            if val_selected_role == "Other (Specify custom role)":
                custom_default = saved_t_role if is_custom_initially else ""
                val_custom_role = st.text_input(
                    "Specify Custom Target Job Role *",
                    value=custom_default,
                    key="tr_custom_target_role",
                    placeholder="e.g. Lead Cloud Architect, AI Ethics Consultant",
                    help="Enter your exact target job title.",
                )
                final_target_role = val_custom_role.strip()
            elif val_selected_role == ROLE_PLACEHOLDER:
                final_target_role = ""
            else:
                final_target_role = val_selected_role

        with col_b2:
            saved_lvl = saved_data.get("target_career_level") or "Mid-level"
            lvl_idx = CAREER_LEVEL_OPTIONS.index(saved_lvl) if saved_lvl in CAREER_LEVEL_OPTIONS else 1
            val_target_lvl = st.selectbox(
                "Target Career Level *",
                options=CAREER_LEVEL_OPTIONS,
                index=lvl_idx,
                key="tr_target_career_level",
                help="Aspirational seniority level for this career progression.",
            )

            saved_ind = saved_data.get("preferred_industry") or "IT"
            ind_idx = INDUSTRY_OPTIONS.index(saved_ind) if saved_ind in INDUSTRY_OPTIONS else 0
            val_pref_ind = st.selectbox(
                "Preferred Industry *",
                options=INDUSTRY_OPTIONS,
                index=ind_idx,
                key="tr_preferred_industry",
                help="Target market or industry vertical.",
            )

            saved_mode = saved_data.get("preferred_work_mode") or "Hybrid"
            mode_idx = WORK_MODE_OPTIONS.index(saved_mode) if saved_mode in WORK_MODE_OPTIONS else 0
            val_pref_mode = st.selectbox(
                "Preferred Work Mode *",
                options=WORK_MODE_OPTIONS,
                index=mode_idx,
                key="tr_preferred_work_mode",
                help="Desired working arrangement.",
            )

    render_html("""<div style="height: 10px;"></div>""")

    # =========================================================================
    # SECTION B: CAREER TRANSITION & GROWTH GOALS
    # =========================================================================
    with st.container(border=True):
        render_section_header(
            title="Section B: Career Goals & Improvement Objectives",
            subtitle="Articulate your primary objective, transition motivation, milestones, and specific skills you want to improve.",
            badge_text="Step 2 of 3: Goals",
            badge_type="teal",
        )

        saved_goal = saved_data.get("career_goal") or "Improve my existing skills"
        goal_idx = PRIMARY_GOAL_OPTIONS.index(saved_goal) if saved_goal in PRIMARY_GOAL_OPTIONS else 3
        val_career_goal = st.selectbox(
            "Primary Career Motivation / Transition Goal *",
            options=PRIMARY_GOAL_OPTIONS,
            index=goal_idx,
            key="tr_primary_career_goal",
            help="What is the primary driving motivation for your career growth at this stage?",
        )

        col_g1, col_g2 = st.columns(2)
        with col_g1:
            val_st_goal = st.text_area(
                "Short-term Career Goal (Certifications / Competencies)",
                value=saved_data.get("short_term_goal", ""),
                key="tr_short_term_goal",
                placeholder="e.g. Earn AWS Solutions Architect certification; complete 3 hands-on Python microservices projects within 6 months.",
                help="Specific target skill/certification milestone for the next 3 to 6 months.",
                height=100,
            )

        with col_g2:
            val_lt_goal = st.text_area(
                "Long-term Career Goal (Role / Leadership Aspiration)",
                value=saved_data.get("long_term_goal", ""),
                key="tr_long_term_goal",
                placeholder="e.g. Lead enterprise cross-functional squads; transition into Principal Systems Architect within 2 years.",
                help="Broader aspirational milestone for the next 1 to 3 years.",
                height=100,
            )

        # --- Improvement Goals multi-select (drives Final Assessment question generation) ---
        all_goal_options = services.core.get_improvement_goal_options()
        # Also add role-specific skills as selectable goals so users can focus on them
        if final_target_role:
            role_skills_for_goals = services.core.get_role_required_skills(final_target_role, val_target_dept)
            for rs in role_skills_for_goals:
                opt = f"Improve {rs}"
                if opt not in all_goal_options:
                    all_goal_options.append(opt)

        saved_imp_goals_raw = saved_data.get("improvement_goals", "") or ""
        saved_imp_goals = [g.strip() for g in saved_imp_goals_raw.split(",") if g.strip()]
        valid_saved_imp = [g for g in saved_imp_goals if g in all_goal_options]

        val_improvement_goals = st.multiselect(
            "Improvement Goals for Final Assessment 🎯",
            options=all_goal_options,
            default=valid_saved_imp,
            key="tr_improvement_goals",
            help="Select the specific skills and areas you want the Final Assessment to evaluate. These drive role-specific question generation.",
            max_selections=8,
        )
        render_html("""
        <div style="font-size: 0.82rem; color: #94A3B8; margin-top: 0.3rem;">
            💡 These goals are used to generate your personalised <strong>Final Assessment</strong> questions and direct your career gap analysis.
        </div>
        """)

    render_html("""<div style="height: 10px;"></div>""")

    # =========================================================================
    # SECTION C: TIMELINE & REQUIRED COMPETENCIES
    # =========================================================================
    with st.container(border=True):
        render_section_header(
            title="Section C: Achievement Timeline & Required Skills",
            subtitle="Target timeframe for milestone achievement and primary competencies required for the target role.",
            badge_text="Step 3 of 3: Competencies",
            badge_type="teal",
        )

        col_t1, col_t2 = st.columns([1.2, 2.8])

        with col_t1:
            saved_timeline = saved_data.get("achievement_timeline") or "6 Months (Short-Term)"
            t_match = next((i for i, opt in enumerate(TIMELINE_OPTIONS) if opt.split()[0] in saved_timeline), 1)
            val_timeline = st.selectbox(
                "Target Achievement Timeline *",
                options=TIMELINE_OPTIONS,
                index=t_match,
                key="tr_achievement_timeline",
                help="Estimated timeframe to achieve the target role transition or level milestone.",
            )

        with col_t2:
            if final_target_role:
                # Dynamically derive standard required skills for this target role
                role_skills = services.core.get_role_required_skills(final_target_role, val_target_dept)
                saved_skills_raw = saved_data.get("required_skills", "")
                # Only pre-select saved skills that belong to the current role's catalog
                # This prevents skills from a previous role bleeding into the new selection
                saved_skills_list = [s.strip() for s in saved_skills_raw.split(",") if s.strip()] if saved_skills_raw else []
                valid_saved = [s for s in saved_skills_list if s in role_skills]
                default_selection = valid_saved if valid_saved else role_skills[:5]
            else:
                # No role selected yet — no skills displayed
                role_skills = []
                default_selection = []

            val_required_skills = st.multiselect(
                "Target Role Core Required Skills (Key Focus Areas)",
                options=role_skills,
                default=default_selection,
                key="tr_required_skills_sel",
                help="Select the core competencies you need to develop or demonstrate for your target role.",
            )

            if final_target_role and role_skills:
                # Visual preview of competencies for selected role
                skill_badges = "".join([
                    f"<span class='ts-badge ts-badge-navy' style='margin: 0.2rem 0.3rem 0.2rem 0; font-size: 0.82rem;'>⚡ {s}</span>"
                    for s in role_skills
                ])
                render_html(f"""
                <div style="background: #141826; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 0.85rem 1.15rem; margin-top: 0.5rem;">
                    <div style="font-size: 0.85rem; font-weight: 700; color: #00D2FF; margin-bottom: 0.4rem; text-transform: uppercase; letter-spacing: 0.05em;">
                        Skill Catalog: {final_target_role}
                    </div>
                    <div style="display: flex; flex-wrap: wrap; align-items: center;">
                        {skill_badges}
                    </div>
                </div>
                """)
            elif not final_target_role:
                render_html("""
                <div style="background: #141826; border: 1px dashed rgba(255, 255, 255, 0.12); border-radius: 10px; padding: 1rem 1.15rem; text-align: center; margin-top: 0.25rem;">
                    <div style="font-size: 0.88rem; color: #64748B;">Select a target role above to see required skills.</div>
                </div>
                """)

    render_html("""<div style="height: 10px;"></div>""")

    # =========================================================================
    # SUBMIT & VALIDATION CONTROLS
    # =========================================================================
    col_btn1, col_btn2, col_btn3 = st.columns([1.5, 2, 1.5])
    with col_btn2:
        btn_submit = st.button(
            "Confirm Target Role & Save Career Goals ➔",
            key="btn_submit_target_role",
            type="primary",
            use_container_width=True,
        )

    if btn_submit:
        errors: list[str] = []
        if not val_target_dept:
            errors.append("Target Department is required.")
        if not final_target_role or final_target_role == "Other (Specify custom role)":
            errors.append("Please specify a valid Target Job Role.")
        if not val_target_lvl:
            errors.append("Target Career Level is required.")
        if not val_pref_ind:
            errors.append("Preferred Industry is required.")
        if not val_pref_mode:
            errors.append("Preferred Work Mode is required.")
        if not val_career_goal:
            errors.append("Primary Career Motivation / Goal is required.")

        if errors:
            for err in errors:
                st.error(f"⚠️ {err}")
        else:
            # Include current baseline details from profile to preserve full schema integrity
            form_payload = {
                "employment_status": curr_emp_status,
                "current_department": curr_dept,
                "current_designation": curr_desig,
                "total_experience": curr_exp,
                "current_organization": curr_org,
                "target_department": val_target_dept,
                "target_role": final_target_role,
                "target_career_level": val_target_lvl,
                "preferred_industry": val_pref_ind,
                "preferred_work_mode": val_pref_mode,
                "career_goal": val_career_goal,
                "short_term_goal": val_st_goal.strip(),
                "long_term_goal": val_lt_goal.strip(),
                "achievement_timeline": val_timeline,
                "required_skills": ", ".join(val_required_skills),
                "improvement_goals": ", ".join(val_improvement_goals),
            }

            ok, msg = services.core.save_target_role(uid, form_payload)
            if ok:
                st.session_state["target_role_info"] = form_payload
                st.session_state["_target_role_saved_prompt"] = True
                st.rerun()
            else:
                st.error(f"❌ Failed to save target career details: {msg}")

    # =========================================================================
    # POST-SAVE CONFIRMATION & TRANSITION CONTAINER
    # =========================================================================
    if st.session_state.get("_target_role_saved_prompt", False):
        saved = services.core.get_target_role(uid) or {}
        t_role = saved.get("target_role", "Target Role")
        t_dept = saved.get("target_department", "IT")
        t_lvl = saved.get("target_career_level", "Mid-level")
        t_time = saved.get("achievement_timeline", "6 Months")

        render_html(f"""
        <div style="background: linear-gradient(135deg, rgba(0, 210, 255, 0.12) 0%, rgba(16, 185, 129, 0.12) 100%); border: 1.5px solid #00D2FF; border-radius: 14px; padding: 1.5rem; margin-top: 1.5rem; box-shadow: 0 8px 24px rgba(0,0,0,0.4);">
            <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 1rem;">
                <div>
                    <span style="background: #10B981; color: #FFFFFF; border-radius: 6px; padding: 0.2rem 0.65rem; font-size: 0.75rem; font-weight: 800; text-transform: uppercase;">
                        TARGET ROLE CONFIRMED
                    </span>
                    <h3 style="color: #FFFFFF; margin: 0.4rem 0 0.25rem 0; font-size: 1.4rem;">
                        Target Career Path Set: <span style="color: #00D2FF;">{t_role}</span> ({t_dept})
                    </h3>
                    <div style="color: #CBD5E1; font-size: 0.92rem; line-height: 1.5; max-width: 850px;">
                        Your target direction is confirmed at the <b>{t_lvl}</b> tier with an achievement timeline of <b>{t_time}</b>. The platform uses this benchmark to calibrate your next onboarding stage: <b>Detailed Skill Assessment</b>.
                    </div>
                </div>
            </div>
        </div>
        """)

        c_act1, c_act2, c_act3 = st.columns(3)
        with c_act1:
            if st.button("🎓 Take Final Assessment ➔", key="btn_goto_detailed_assessment", type="primary", use_container_width=True):
                st.session_state["_target_role_saved_prompt"] = False
                st.session_state["current_page"] = "Final Assessment"
                st.rerun()
        with c_act2:
            if st.button("Go to Development Dashboard ➔", key="btn_goto_dash_from_tr", type="secondary", use_container_width=True):
                st.session_state["_target_role_saved_prompt"] = False
                st.session_state["current_page"] = "Dashboard"
                st.rerun()
        with c_act3:
            if st.button("View Updated Profile ➔", key="btn_goto_profile_from_tr", type="secondary", use_container_width=True):
                st.session_state["_target_role_saved_prompt"] = False
                st.session_state["current_page"] = "Employee Profile"
                st.rerun()
