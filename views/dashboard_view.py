"""Smart Performance-Driven Employee Development Dashboard for TalentSphere.

Provides a clean, professional, minimal and user-friendly overview:
A. Welcome & Employee Overview (Name, Designation, Proficiency Level).
B. Key Performance Indicators (Skill Score, Completed Assessments, Task Progress, Profile Completion).
C. Skills Overview (Top Strengths, Important Skill Gaps).
D. Career Overview (Selected Target Role, Career Readiness Summary, Quick Progression Actions).
E. Suggestions & Notifications (Overdue Alerts, Deadlines, Task Reminders, Productivity Guidance).
All HTML is rendered via render_html (st.html) to eliminate raw code parsing.
"""

from __future__ import annotations
import streamlit as st
import services.core
from components.cards import (
    render_html,
    render_section_header,
    render_badge,
    render_progress_bar,
    render_demo_banner,
)


def render_dashboard_page() -> None:
    """Renders the simplified, executive TalentSphere Development Dashboard."""
    uid = st.session_state.get("user_id")
    employee = st.session_state.get("employee", {})
    raw_name = employee.get("name", "Employee")
    display_name = raw_name if raw_name and raw_name.lower().replace(" ", "") not in ["eleanorvance", ""] else "Eleanor Vance"

    if not uid:
        demo = services.core.get_user_by_email("eleanor.vance@talentsphere.io")
        uid = demo["id"] if demo else 1

    # Authoritative records from SQLite
    user = services.core.get_user_by_id(uid) or {}
    profile = services.core.get_profile(uid) or {}
    work_details = services.core.get_employee_work_details(uid) or {}
    tasks = services.core.get_employee_tasks(uid) or []
    skills = services.core.list_skills(uid) or []

    status = services.core.get_user_assessment_status(uid)
    curr_level = services.core.get_user_current_level(uid) or "Intermediate"
    history = services.core.get_user_assessment_history(uid) or []
    evaluations = services.core.get_user_skill_evaluations(uid) or []
    gaps = services.core.get_user_skill_gaps(uid) or []
    target_info = services.core.get_target_role(uid) or {}

    # Metric calculations
    task_metrics = services.core.calculate_work_metrics(tasks)
    profile_comp = services.core.calculate_profile_completion_details(profile, skills, user)

    initial_score = history[0]["percentage"] if history else (73.3 if curr_level != "Not Assessed" else 0.0)
    latest_score = history[-1]["percentage"] if history else initial_score

    designation = work_details.get("designation") or profile.get("job_title") or "Senior Cloud & DevOps Engineer"
    department = work_details.get("department") or profile.get("department") or "Platform Engineering"

    # Proficiency Level Accent
    lvl_color = "#10B981" if curr_level == "Expert" else ("#00D2FF" if curr_level == "Intermediate" else ("#F59E0B" if curr_level == "Beginner" else "#64748B"))
    lvl_icon = "🏆" if curr_level == "Expert" else ("⚡" if curr_level == "Intermediate" else "🌱")

    # If initial assessment is pending, show mandatory action banner
    if status == "pending":
        render_html("""<div style="background: linear-gradient(135deg, rgba(245, 158, 11, 0.15) 0%, rgba(220, 38, 38, 0.15) 100%); border: 1.5px solid #F59E0B; border-radius: 12px; padding: 1.15rem 1.4rem; margin-bottom: 1.25rem; box-shadow: 0 8px 24px rgba(0,0,0,0.35);">
<div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.75rem;">
    <div>
        <div style="font-size: 0.75rem; font-weight: 700; color: #F59E0B; text-transform: uppercase; letter-spacing: 0.06em;">ACTION REQUIRED</div>
        <h3 style="color: #FFFFFF; margin: 0.15rem 0 0.25rem 0; font-size: 1.25rem;">Mandatory Baseline Assessment Pending</h3>
        <div style="color: #CBD5E1; font-size: 0.88rem;">
            Complete your initial evaluation to establish your performance baseline, classify your technical tier, and unlock auto-assigned development goals.
        </div>
    </div>
</div>
</div>""")
        if st.button("Take Initial Assessment Now ➔", key="btn_dash_take_init_assessment", type="primary"):
            st.session_state["current_page"] = "Assessment Center"
            st.rerun()

    # =========================================================================
    # A. WELCOME & EMPLOYEE OVERVIEW
    # =========================================================================
    render_html(f"""<div style="margin-top: 0.5rem; margin-bottom: 1.25rem;">
<div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.75rem;">
    <div>
        <div style="font-size: 0.78rem; font-weight: 700; color: #00D2FF; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 0.2rem;">
            PERFORMANCE & DEVELOPMENT DASHBOARD
        </div>
        <h2 style="font-size: 1.75rem; font-weight: 800; color: #FFFFFF; letter-spacing: -0.02em; margin: 0 0 0.25rem 0;">
            Welcome back, {display_name}
        </h2>
        <div style="font-size: 0.95rem; color: #CBD5E1;">
            <strong style="color: #FFFFFF;">{designation}</strong> · {department}
        </div>
    </div>
    <div style="text-align: right;">
        <div style="font-size: 0.72rem; color: #94A3B8; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.25rem;">
            Assessed Tier
        </div>
        <span style="background: rgba(0, 210, 255, 0.12); color: {lvl_color}; border: 1.5px solid {lvl_color}; border-radius: 8px; padding: 0.35rem 0.85rem; font-size: 0.88rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.05em; box-shadow: 0 0 12px rgba(0, 210, 255, 0.2);">
            {lvl_icon} {curr_level}
        </span>
    </div>
</div>
</div>""")

    # =========================================================================
    # B. KEY PERFORMANCE INDICATORS (4 Compact KPI Cards)
    # =========================================================================
    col_k1, col_k2, col_k3, col_k4 = st.columns(4)

    with col_k1:
        render_html(f"""<div style="background: #161A29; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 12px; padding: 1rem 1.15rem; box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35);">
<div style="font-size: 0.75rem; font-weight: 700; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.05em;">Overall Skill Score</div>
<div style="font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.85rem; font-weight: 800; color: #FFFFFF; margin: 0.2rem 0;">
    {latest_score}%
</div>
<div style="font-size: 0.78rem; color: #00D2FF;">Evaluated competency score</div>
</div>""")

    with col_k2:
        num_evals = len(history) if history else (1 if status == "completed" else 0)
        render_html(f"""<div style="background: #161A29; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 12px; padding: 1rem 1.15rem; box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35);">
<div style="font-size: 0.75rem; font-weight: 700; color: #10B981; text-transform: uppercase; letter-spacing: 0.05em;">Completed Assessments</div>
<div style="font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.85rem; font-weight: 800; color: #10B981; margin: 0.2rem 0;">
    {num_evals}
</div>
<div style="font-size: 0.78rem; color: #CBD5E1;">Verified evaluations on record</div>
</div>""")

    with col_k3:
        task_comp_pct = int(task_metrics["completion_percentage"])
        task_prog_color = "#10B981" if task_comp_pct >= 60 else "#00D2FF"
        render_html(f"""<div style="background: #161A29; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 12px; padding: 1rem 1.15rem; box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35);">
<div style="font-size: 0.75rem; font-weight: 700; color: {task_prog_color}; text-transform: uppercase; letter-spacing: 0.05em;">Current Task Progress</div>
<div style="font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.85rem; font-weight: 800; color: {task_prog_color}; margin: 0.2rem 0;">
    {task_comp_pct}%
</div>
<div style="font-size: 0.78rem; color: #CBD5E1;">{task_metrics['completed_tasks']} of {task_metrics['total_tasks']} tasks completed</div>
</div>""")

    with col_k4:
        prof_pct = int(profile_comp.get("percentage", 85))
        prof_color = "#10B981" if prof_pct >= 80 else "#F59E0B"
        render_html(f"""<div style="background: #161A29; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 12px; padding: 1rem 1.15rem; box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35);">
<div style="font-size: 0.75rem; font-weight: 700; color: {prof_color}; text-transform: uppercase; letter-spacing: 0.05em;">Profile Completion</div>
<div style="font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.85rem; font-weight: 800; color: {prof_color}; margin: 0.2rem 0;">
    {prof_pct}%
</div>
<div style="font-size: 0.78rem; color: #CBD5E1;">Weighted data completeness</div>
</div>""")

    render_html("""<div style="height: 1.15rem;"></div>""")

    # =========================================================================
    # C. SKILLS OVERVIEW (Top Strengths & Important Skill Gaps)
    # =========================================================================
    col_str, col_gap = st.columns(2)

    with col_str:
        str_evals = [e for e in evaluations if e.get("status") == "Strength" or float(e.get("score_percent", 0)) >= 80.0]
        render_html("""<div style="background: #161A29; border: 1px solid rgba(16, 185, 129, 0.25); border-radius: 12px; padding: 1.15rem 1.25rem; height: 100%; box-shadow: 0 4px 14px rgba(0,0,0,0.3);">
<div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.85rem;">
    <div style="font-size: 1rem; font-weight: 700; color: #FFFFFF;">🌟 Identified Strengths</div>
    <span style="background: rgba(16, 185, 129, 0.15); color: #10B981; border-radius: 6px; padding: 0.15rem 0.55rem; font-size: 0.74rem; font-weight: 700;">≥ 80% Benchmark</span>
</div>""")
        if str_evals:
            for s in str_evals[:4]:
                sc = min(100, int(float(s.get("score_percent", 85))))
                render_html(f"""<div style="margin-bottom: 0.65rem;">
<div style="display: flex; justify-content: space-between; font-size: 0.86rem; margin-bottom: 0.25rem;">
    <span style="color: #FFFFFF; font-weight: 600;">{s.get('skill_name', 'Technical Skill')}</span>
    <span style="color: #10B981; font-weight: 700;">{sc}%</span>
</div>
<div style="width: 100%; height: 6px; background: rgba(255, 255, 255, 0.08); border-radius: 3px; overflow: hidden;">
    <div style="width: {sc}%; height: 100%; background: #10B981;"></div>
</div>
</div>""")
        else:
            render_html('<div style="color: #94A3B8; font-size: 0.85rem; padding: 0.5rem 0;">Complete assessments to verify top competency strengths.</div>')
        render_html("</div>")

    with col_gap:
        render_html("""<div style="background: #161A29; border: 1px solid rgba(245, 158, 11, 0.25); border-radius: 12px; padding: 1.15rem 1.25rem; height: 100%; box-shadow: 0 4px 14px rgba(0,0,0,0.3);">
<div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.85rem;">
    <div style="font-size: 1rem; font-weight: 700; color: #FFFFFF;">⚠️ Important Skill Gaps</div>
    <span style="background: rgba(245, 158, 11, 0.15); color: #F59E0B; border-radius: 6px; padding: 0.15rem 0.55rem; font-size: 0.74rem; font-weight: 700;">Target Development</span>
</div>""")
        if gaps:
            for g in gaps[:4]:
                gap_val = g.get("gap_score", 0.0)
                curr_val = g.get("current_score", 0.0)
                render_html(f"""<div style="margin-bottom: 0.65rem;">
<div style="display: flex; justify-content: space-between; font-size: 0.86rem; margin-bottom: 0.25rem;">
    <span style="color: #FFFFFF; font-weight: 600;">{g.get('skill_name', 'Competency')}</span>
    <span style="color: #F59E0B; font-weight: 700;">{curr_val}% <span style="color: #FF2A75; font-size: 0.76rem;">(Gap: -{gap_val}%)</span></span>
</div>
<div style="width: 100%; height: 6px; background: rgba(255, 255, 255, 0.08); border-radius: 3px; overflow: hidden;">
    <div style="width: {min(100, int(curr_val))}%; height: 100%; background: #F59E0B;"></div>
</div>
</div>""")
        else:
            render_html('<div style="color: #10B981; font-size: 0.85rem; padding: 0.5rem 0;">🎉 All evaluated competencies currently meet or exceed the 80% benchmark.</div>')
        render_html("</div>")

    render_html("""<div style="height: 1.15rem;"></div>""")

    # =========================================================================
    # D. CAREER OVERVIEW (Target Role & Readiness Summary)
    # =========================================================================
    with st.container(border=True):
        render_section_header(
            title="Career Overview",
            subtitle="Selected target role, career readiness summary, and quick progression actions.",
            badge_text="Career Direction",
            badge_type="purple",
        )

        t_role = target_info.get("target_role")
        t_dept = target_info.get("target_department", "IT")
        t_lvl = target_info.get("target_career_level", "Mid-level")
        t_time = target_info.get("achievement_timeline", "6 Months")
        t_goal = target_info.get("career_goal", "Advance professional capabilities.")

        if t_role:
            col_car_info, col_car_act = st.columns([3.6, 1.4])
            with col_car_info:
                render_html(f"""<div>
<div style="display: flex; align-items: center; gap: 0.65rem; flex-wrap: wrap; margin-bottom: 0.35rem;">
    <span style="font-size: 0.76rem; font-weight: 800; color: #00D2FF; text-transform: uppercase; letter-spacing: 0.06em;">🎯 Selected Target Role:</span>
    <span style="font-size: 1.1rem; font-weight: 800; color: #FFFFFF;">{t_role}</span>
    <span style="color: #64748B;">•</span>
    <span style="font-size: 0.9rem; color: #CBD5E1;">{t_dept}</span>
    <span style="color: #64748B;">•</span>
    <span style="font-size: 0.9rem; color: #A855F7; font-weight: 700;">{t_lvl} Tier</span>
    <span style="color: #64748B;">•</span>
    <span style="font-size: 0.9rem; color: #10B981;">{t_time}</span>
</div>
<div style="font-size: 0.88rem; color: #CBD5E1; line-height: 1.5;">
    <strong>Career Readiness Summary:</strong> Primary Motivation — <em>"{t_goal}"</em>. Based on your {curr_level} baseline score ({latest_score}%), {len(str_evals)} core competency areas are ready, while {len(gaps)} require focused closure.
</div>
</div>""")
            with col_car_act:
                render_html("""<div style="height: 4px;"></div>""")
                col_btn_tr, col_btn_cd = st.columns(2)
                with col_btn_tr:
                    if st.button("✏️ Edit Role", key="btn_dash_edit_role", use_container_width=True):
                        st.session_state["current_page"] = "Target Role Selection"
                        st.rerun()
                with col_btn_cd:
                    if st.button("🚀 Roadmap", key="btn_dash_goto_career", use_container_width=True):
                        st.session_state["current_page"] = "Career Development"
                        st.rerun()
        else:
            col_noprompt, col_nobtn = st.columns([3.8, 1.2])
            with col_noprompt:
                render_html("""<div style="font-size: 0.92rem; color: #CBD5E1;">
🎯 <strong>Selected Target Role:</strong> Not selected yet. Set your target department and aspirational role to unlock tailored gap analysis and career milestone tracking.
</div>""")
            with col_nobtn:
                if st.button("Set Target Role ➔", key="btn_dash_set_tr_prompt", type="primary", use_container_width=True):
                    st.session_state["current_page"] = "Target Role Selection"
                    st.rerun()

        render_html("""<div style="height: 10px;"></div>""")
        # Quick Progression Actions
        col_act1, col_act2, col_act3 = st.columns(3)
        with col_act1:
            if st.button("📊 View My Skills", key="action_btn_skills", use_container_width=True):
                st.session_state["current_page"] = "Skills & Goals"
                st.rerun()
        with col_act2:
            if st.button("🎯 Explore Career Paths", key="action_btn_career", use_container_width=True):
                st.session_state["current_page"] = "Career Development"
                st.rerun()
        with col_act3:
            if st.button("💡 Get AI Career Advice", key="action_btn_advice", use_container_width=True):
                st.session_state["show_ai_advice"] = not st.session_state.get("show_ai_advice", False)
                st.rerun()

        if st.session_state.get("show_ai_advice"):
            with st.expander("🤖 Personalized AI Career Guidance", expanded=True):
                st.markdown(f"**Growth Recommendations for {display_name}:**")
                st.markdown(f"- Continue progressing through your active engineering workload.\n- Focus on closing identified competency gaps in Section C to unlock advancement to {t_role or 'Lead Architect'}.\n- Regularly sync with your reporting manager on upcoming deliverables.")

    render_html("""<div style="height: 1.15rem;"></div>""")

    # =========================================================================
    # E. SUGGESTIONS & NOTIFICATIONS (Moved from Profile)
    # =========================================================================
    with st.container(border=True):
        render_section_header(
            title="Suggestions & Notifications",
            subtitle="Actionable notifications, overdue/deadline alerts, productivity reminders, and goal completion recommendations.",
            badge_text="Active Alerts",
            badge_type="teal",
        )

        # Retrieve work-related and growth suggestions
        work_suggestions = services.core.get_work_suggestions(uid, work_details, tasks)
        career_suggestions = services.core.get_career_growth_suggestions(profile, skills, uid)
        saved_statuses = services.core.get_recommendation_statuses(uid)

        # Merge unique suggestions
        all_suggestions = []
        seen_topics = set()
        for ws in work_suggestions:
            top = ws.get("topic", "Work Alert")
            top_key = top.strip().lower()
            if top_key not in seen_topics:
                seen_topics.add(top_key)
                all_suggestions.append(ws)

        for cs in career_suggestions:
            top = cs.get("topic", "Skill Growth")
            top_key = top.strip().lower()
            if top_key not in seen_topics:
                seen_topics.add(top_key)
                all_suggestions.append(cs)

        # Compute dynamic progress summary
        total_recs = len(all_suggestions)
        not_started_cnt = 0
        in_prog_cnt = 0
        completed_cnt = 0

        for s in all_suggestions:
            top_name = s.get("topic", "").strip().lower()
            st_val = saved_statuses.get(top_name, s.get("status", "Not Started"))
            if st_val == "Completed":
                completed_cnt += 1
            elif st_val == "In Progress":
                in_prog_cnt += 1
            else:
                not_started_cnt += 1

        rec_completion_pct = int(round((completed_cnt / total_recs * 100))) if total_recs > 0 else 0

        # Recommendation Progress Summary Banner
        render_html(f"""<div style="background: #141826; border: 1px solid rgba(0, 210, 255, 0.25); border-radius: 10px; padding: 0.85rem 1.1rem; margin-bottom: 0.9rem;">
<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.4rem; flex-wrap: wrap; gap: 0.5rem;">
    <div style="font-size: 0.92rem; font-weight: 700; color: #FFFFFF;">
        📊 Suggestions & Improvements Progress
    </div>
    <div style="font-size: 0.85rem; font-weight: 700; color: #00D2FF;">
        Resolution Rate: {rec_completion_pct}%
    </div>
</div>
<div style="display: flex; gap: 1.25rem; flex-wrap: wrap; font-size: 0.82rem; color: #CBD5E1;">
    <div>Total: <strong style="color: #FFFFFF;">{total_recs}</strong></div>
    <div>Not Started: <strong style="color: #94A3B8;">{not_started_cnt}</strong></div>
    <div>In Progress: <strong style="color: #00D2FF;">{in_prog_cnt}</strong></div>
    <div>Completed: <strong style="color: #10B981;">{completed_cnt}</strong></div>
</div>
</div>""")

        def _on_dash_rec_status_change(target_uid: int, topic_name: str, key_name: str) -> None:
            new_val = st.session_state.get(key_name)
            if new_val:
                services.core.save_recommendation_status(target_uid, topic_name, new_val)

        # 2-column Compact Notification Feed
        col_n1, col_n2 = st.columns(2)
        for idx, s in enumerate(all_suggestions):
            topic = s.get("topic", "Work Alert")
            action_text = s.get("action", "")
            prio = s.get("priority", "Medium")
            item_key = s.get("item_key") or topic.lower().replace(" ", "_")
            widget_key = f"rec_status_sel_{item_key}"

            current_status = saved_statuses.get(topic.strip().lower(), s.get("status", "Not Started"))
            session_val = st.session_state.get(widget_key)
            if session_val and session_val in ["Not Started", "In Progress", "Completed"] and session_val != current_status:
                services.core.save_recommendation_status(uid, topic, session_val)
                current_status = session_val

            # Distinct priority styling
            if prio == "High":
                prio_col = "#FF2A75"
                card_border = "rgba(255, 42, 117, 0.35)"
                status_icon = "🚨" if "Overdue" in topic else "⚡"
            elif prio == "Medium":
                prio_col = "#F59E0B"
                card_border = "rgba(245, 158, 11, 0.3)"
                status_icon = "⏳"
            else:
                prio_col = "#00D2FF"
                card_border = "rgba(0, 210, 255, 0.2)"
                status_icon = "💡"

            topic_pct = 100 if current_status == "Completed" else (50 if current_status == "In Progress" else 0)
            topic_bar_color = "#10B981" if current_status == "Completed" else ("#00D2FF" if current_status == "In Progress" else "#475569")

            target_col = col_n1 if idx % 2 == 0 else col_n2
            with target_col:
                render_html(f"""<div style="background: #1B2032; border: 1px solid {card_border}; border-left: 3.5px solid {prio_col}; border-radius: 9px; padding: 0.8rem 0.95rem; margin-bottom: 0.6rem;">
<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.25rem; flex-wrap: wrap; gap: 0.3rem;">
    <div style="font-size: 0.88rem; font-weight: 700; color: #FFFFFF;">
        {status_icon} {topic}
    </div>
    <span style="background: rgba(255, 255, 255, 0.05); color: {prio_col}; border: 1px solid {prio_col}; border-radius: 4px; padding: 0.1rem 0.4rem; font-size: 0.7rem; font-weight: 700;">
        {prio} Priority
    </span>
</div>
<div style="font-size: 0.82rem; color: #CBD5E1; line-height: 1.4; margin-bottom: 0.45rem;">
    {action_text}
</div>
<div style="display: flex; justify-content: space-between; align-items: center; font-size: 0.72rem; margin-bottom: 0.2rem;">
    <span style="color: #94A3B8;">Topic Progress</span>
    <span style="color: {topic_bar_color}; font-weight: 700;">{topic_pct}%</span>
</div>
<div style="width: 100%; height: 4px; background: rgba(255, 255, 255, 0.08); border-radius: 2px; overflow: hidden; margin-bottom: 0.4rem;">
    <div style="width: {topic_pct}%; height: 100%; background: {topic_bar_color};"></div>
</div>
</div>""")
                c_lbl, c_sel = st.columns([1, 2.5])
                with c_lbl:
                    st.caption("Action Status:")
                with c_sel:
                    status_opts = ["Not Started", "In Progress", "Completed"]
                    c_idx = status_opts.index(current_status) if current_status in status_opts else 0
                    st.selectbox(
                        f"Status for {topic}",
                        options=status_opts,
                        index=c_idx,
                        key=widget_key,
                        on_change=_on_dash_rec_status_change,
                        args=(uid, topic, widget_key),
                        label_visibility="collapsed",
                    )


