"""Administrator Module for TalentSphere platform.

Provides executive visibility into organization performance analytics, employee roster,
individual skill gaps, automatically generated goals, question bank management, and evaluation criteria.
All HTML is rendered via render_html (st.html) to eliminate raw code parsing.
"""

from __future__ import annotations
import json
import streamlit as st
import pandas as pd
import services.core
from components.cards import (
    render_html,
    render_section_header,
    render_badge,
    render_progress_bar,
    render_demo_banner,
)


def render_admin_page() -> None:
    """Renders the executive TalentSphere Administrator Console."""
    uid = st.session_state.get("user_id")

    render_html("""<div style="margin-bottom: 1.25rem;">
<div style="font-size: 0.8rem; font-weight: 700; color: #00D2FF; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 0.2rem;">
    TALENTSPHERE GOVERNANCE CONSOLE
</div>
<h2 style="font-size: 1.75rem; color: #FFFFFF; margin: 0 0 0.35rem 0;">Platform Administration & Analytics</h2>
<p style="color: #CBD5E1; font-size: 0.95rem; margin: 0;">
Monitor workforce competency baselines, inspect skill gaps, track automatically generated development goals, and manage the technical question bank.
</p>
</div>""")

    tab_analytics, tab_roster, tab_questions, tab_criteria = st.tabs([
        "📈 Organization Analytics",
        "👥 Employee Roster & Performance",
        "❓ Assessment Question Bank",
        "⚖️ Evaluation Criteria & Benchmarks",
    ])

    # =========================================================================
    # TAB 1: ORGANIZATION ANALYTICS
    # =========================================================================
    with tab_analytics:
        analytics = services.core.get_org_analytics()

        render_section_header(
            title="Workforce Competency Telemetry",
            subtitle="Aggregated evaluation data across all registered employee profiles.",
            badge_text="Executive Summary",
            badge_type="teal",
        )

        # 4 Summary KPI Cards
        col_k1, col_k2, col_k3, col_k4 = st.columns(4)

        with col_k1:
            render_html(f"""<div style="background: #161A29; border: 1px solid rgba(255,255,255,0.08); border-radius: 14px; padding: 1.2rem; box-shadow: 0 4px 16px rgba(0,0,0,0.35);">
<div style="font-size: 0.78rem; font-weight: 700; color: #94A3B8; text-transform: uppercase;">Total Employees</div>
<div style="font-size: 2rem; font-weight: 800; color: #FFFFFF; margin: 0.35rem 0;">{analytics['total_employees']}</div>
<div style="font-size: 0.8rem; color: #CBD5E1;">Registered workforce accounts</div>
</div>""")

        with col_k2:
            render_html(f"""<div style="background: #161A29; border: 1px solid rgba(255,255,255,0.08); border-radius: 14px; padding: 1.2rem; box-shadow: 0 4px 16px rgba(0,0,0,0.35);">
<div style="font-size: 0.78rem; font-weight: 700; color: #10B981; text-transform: uppercase;">Assessments Completed</div>
<div style="font-size: 2rem; font-weight: 800; color: #10B981; margin: 0.35rem 0;">{analytics['completed_assessments']}</div>
<div style="font-size: 0.8rem; color: #CBD5E1;">Baseline evaluations finalized</div>
</div>""")

        with col_k3:
            render_html(f"""<div style="background: #161A29; border: 1px solid rgba(255,255,255,0.08); border-radius: 14px; padding: 1.2rem; box-shadow: 0 4px 16px rgba(0,0,0,0.35);">
<div style="font-size: 0.78rem; font-weight: 700; color: #F59E0B; text-transform: uppercase;">Pending Initial Tests</div>
<div style="font-size: 2rem; font-weight: 800; color: #F59E0B; margin: 0.35rem 0;">{analytics['pending_assessments']}</div>
<div style="font-size: 0.8rem; color: #CBD5E1;">Awaiting baseline completion</div>
</div>""")

        with col_k4:
            render_html(f"""<div style="background: #161A29; border: 1px solid rgba(255,255,255,0.08); border-radius: 14px; padding: 1.2rem; box-shadow: 0 4px 16px rgba(0,0,0,0.35);">
<div style="font-size: 0.78rem; font-weight: 700; color: #00D2FF; text-transform: uppercase;">Average Score</div>
<div style="font-size: 2rem; font-weight: 800; color: #00D2FF; margin: 0.35rem 0;">{analytics['average_score']}%</div>
<div style="font-size: 0.8rem; color: #CBD5E1;">Mean across all attempts</div>
</div>""")

        render_html("""<div style="height: 1.25rem;"></div>""")

        # Performance Level Distribution and Top Skill Gaps
        col_dist, col_gaps = st.columns([1, 1.2])

        with col_dist:
            render_html("""<div style="background: #161A29; border: 1px solid rgba(255,255,255,0.08); border-radius: 14px; padding: 1.25rem; height: 100%;">
<div style="font-size: 0.95rem; font-weight: 700; color: #FFFFFF; margin-bottom: 0.85rem;">Workforce Level Distribution</div>""")
            dist = analytics.get("level_distribution", {})
            for lvl, col in [("Expert", "#10B981"), ("Intermediate", "#00D2FF"), ("Beginner", "#F59E0B"), ("Not Assessed", "#64748B")]:
                cnt = dist.get(lvl, 0)
                tot = max(1, analytics["total_employees"])
                pct = round((cnt / tot) * 100)
                render_html(f"""<div style="margin-bottom: 0.75rem;">
<div style="display: flex; justify-content: space-between; font-size: 0.85rem; margin-bottom: 0.25rem;">
    <span style="color: #E2E8F0; font-weight: 600;">{lvl}</span>
    <span style="color: {col}; font-weight: 700;">{cnt} ({pct}%)</span>
</div>
<div style="width: 100%; height: 8px; background: rgba(255,255,255,0.06); border-radius: 4px; overflow: hidden;">
    <div style="width: {pct}%; height: 100%; background: {col};"></div>
</div>
</div>""")
            render_html("</div>")

        with col_gaps:
            render_html("""<div style="background: #161A29; border: 1px solid rgba(255,255,255,0.08); border-radius: 14px; padding: 1.25rem; height: 100%;">
<div style="font-size: 0.95rem; font-weight: 700; color: #FFFFFF; margin-bottom: 0.85rem;">Top Organization Skill Gaps</div>""")
            top_gaps = analytics.get("top_skill_gaps", [])
            if top_gaps:
                for g in top_gaps:
                    render_html(f"""<div style="display: flex; justify-content: space-between; align-items: center; padding: 0.65rem 0.85rem; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.06); border-radius: 8px; margin-bottom: 0.5rem;">
<div>
    <div style="font-weight: 700; color: #FFFFFF; font-size: 0.88rem;">{g['skill_name']}</div>
    <div style="font-size: 0.76rem; color: #94A3B8;">{g['count']} employee(s) affected</div>
</div>
<div style="text-align: right;">
    <span style="background: rgba(245, 158, 11, 0.15); color: #F59E0B; border: 1px solid rgba(245, 158, 11, 0.3); border-radius: 6px; padding: 0.2rem 0.55rem; font-size: 0.78rem; font-weight: 700;">
        Avg Gap: -{round(float(g['avg_gap']), 1)}%
    </span>
</div>
</div>""")
            else:
                render_html('<div style="color: #94A3B8; font-size: 0.85rem;">No active organization skill gaps recorded.</div>')
            render_html("</div>")

    # =========================================================================
    # TAB 2: EMPLOYEE ROSTER & PERFORMANCE
    # =========================================================================
    with tab_roster:
        render_section_header(
            title="Registered Employee Directory",
            subtitle="View assessment results, performance levels, and individual development plans.",
            badge_text="Live Roster",
            badge_type="teal",
        )

        employees = services.core.get_all_employees()
        if not employees:
            st.info("No registered employees found.")
        else:
            # Search filter
            search_txt = st.text_input("Filter employees by name, email, or department", placeholder="Type to search...", key="admin_roster_filter")
            filtered_emp = employees
            if search_txt.strip():
                q = search_txt.strip().lower()
                filtered_emp = [
                    e for e in employees
                    if q in e.get("name", "").lower() or q in e.get("email", "").lower() or q in (e.get("department") or "").lower()
                ]

            st.caption(f"Displaying {min(20, len(filtered_emp))} of {len(filtered_emp)} employees. Use search above to locate specific employee records.")
            for emp in filtered_emp[:20]:
                e_id = emp["id"]
                e_name = emp["name"]
                e_email = emp["email"]
                e_role = emp.get("role", "employee").capitalize()
                e_status = emp.get("assessment_status", "pending")
                e_lvl = emp.get("current_level", "Not Assessed")
                e_sc = emp.get("latest_score")
                e_title = emp.get("job_title") or "Technical Specialist"

                lvl_color = "#10B981" if e_lvl == "Expert" else ("#00D2FF" if e_lvl == "Intermediate" else ("#F59E0B" if e_lvl == "Beginner" else "#64748B"))
                status_color = "#10B981" if e_status == "completed" else "#F59E0B"

                with st.expander(f"{e_name} ({e_email}) — Level: {e_lvl}"):
                    c_det1, c_det2 = st.columns([1, 1])
                    with c_det1:
                        st.markdown(f"**Role Title:** {e_title}")
                        st.markdown(f"**Account Role:** {e_role}")
                        st.markdown(f"**Assessment Status:** <span style='color:{status_color}; font-weight:700;'>{e_status.upper()}</span>", unsafe_allow_html=True)
                    with c_det2:
                        st.markdown(f"**Current Level:** <span style='color:{lvl_color}; font-weight:700;'>{e_lvl}</span>", unsafe_allow_html=True)
                        st.markdown(f"**Latest Assessment Score:** {e_sc}%" if e_sc is not None else "**Latest Assessment Score:** Not taken yet")

                    # View individual gaps and goals
                    emp_gaps = services.core.get_user_skill_gaps(e_id)
                    emp_goals = services.core.get_user_auto_goals(e_id)

                    st.markdown("---")
                    st.markdown("**Identified Skill Gaps:**")
                    if emp_gaps:
                        for g in emp_gaps:
                            st.write(f"• **{g['skill_name']}** — Current: {g['current_score']}% (Target: {g['benchmark_score']}%, Gap: -{g['gap_score']}%) [{g['status']}]")
                    else:
                        st.caption("No open skill gaps.")

                    st.markdown("**Assigned Development Goals:**")
                    if emp_goals:
                        for g in emp_goals:
                            st.write(f"• **{g['title']}** — Progress: {g['progress_percent']}% [{g['status']}]")
                    else:
                        st.caption("No development goals assigned.")

    # =========================================================================
    # TAB 3: ASSESSMENT QUESTION BANK
    # =========================================================================
    with tab_questions:
        render_section_header(
            title="Assessment Question Bank Manager",
            subtitle="Maintain professional MCQs, technical questions, and scenario-based evaluations across disciplines.",
            badge_text="Curriculum Management",
            badge_type="teal",
        )

        all_qs = services.core.get_all_questions()

        with st.expander("➕ Add New Assessment Question", expanded=False):
            with st.form("form_add_question", clear_on_submit=True):
                col_q1, col_q2 = st.columns(2)
                with col_q1:
                    new_cat = st.selectbox("Category", [
                        "Technical Skills", "Communication Skills", "Problem Solving and Workplace Skills"
                    ])
                    new_skill = st.text_input("Skill Focus Area (e.g., Concurrency, Indexing)")
                    new_type = st.selectbox("Question Type", ["technical", "scenario", "mcq"])
                    new_diff = st.selectbox("Difficulty", ["Beginner", "Intermediate", "Expert"])
                with col_q2:
                    new_text = st.text_area("Question Text")
                    opt_1 = st.text_input("Option A")
                    opt_2 = st.text_input("Option B")
                    opt_3 = st.text_input("Option C")
                    opt_4 = st.text_input("Option D")
                    correct_opt = st.selectbox("Correct Option", ["Option A", "Option B", "Option C", "Option D"])
                    explanation = st.text_input("Answer Explanation (Optional)")

                submit_q = st.form_submit_button("Add Question to Bank", type="primary", use_container_width=True)
                if submit_q:
                    opts = [opt_1, opt_2, opt_3, opt_4]
                    if not new_text.strip() or any(not o.strip() for o in opts):
                        st.error("Please fill in question text and all 4 options.")
                    else:
                        idx_map = {"Option A": 0, "Option B": 1, "Option C": 2, "Option D": 3}
                        corr_val = opts[idx_map[correct_opt]]
                        services.core.add_assessment_question(
                            category=new_cat,
                            skill=new_skill or new_cat,
                            question_text=new_text,
                            question_type=new_type,
                            options=opts,
                            correct_answer=corr_val,
                            explanation=explanation,
                            difficulty=new_diff,
                        )
                        st.success("New question added successfully!")
                        st.rerun()

        st.markdown(f"**Total Questions in Bank: {len(all_qs)}**")

        for q in all_qs:
            q_id = q["id"]
            with st.container(border=True):
                c_q_head, c_q_del = st.columns([5, 1])
                with c_q_head:
                    render_html(f"""<div>
<span style="font-size: 0.75rem; color: #00D2FF; font-weight: 700; text-transform: uppercase;">{q['category']} · {q.get('question_type', 'mcq').upper()} · {q.get('difficulty', 'Intermediate')}</span>
<div style="font-size: 0.95rem; font-weight: 600; color: #FFFFFF; margin-top: 0.2rem;">{q['question_text']}</div>
<div style="font-size: 0.82rem; color: #10B981; margin-top: 0.35rem;"><b>Correct Answer:</b> {q['correct_answer']}</div>
</div>""")
                with c_q_del:
                    if st.button("Delete", key=f"btn_del_q_{q_id}", use_container_width=True):
                        services.core.delete_assessment_question(q_id)
                        st.rerun()

    # =========================================================================
    # TAB 4: EVALUATION CRITERIA & BENCHMARKS
    # =========================================================================
    with tab_criteria:
        render_section_header(
            title="Evaluation Criteria & Calibration Rules",
            subtitle="Predefined criteria governing automated level classification, skill gap calculations, and goal triggers.",
            badge_text="System Calibration",
            badge_type="teal",
        )

        criteria = services.core.get_evaluation_criteria()

        c_cr1, c_cr2, c_cr3 = st.columns(3)
        levels = criteria.get("levels", {})

        with c_cr1:
            b_info = levels.get("Beginner", {})
            render_html(f"""<div style="background: #161A29; border: 1px solid rgba(245, 158, 11, 0.3); border-radius: 12px; padding: 1.2rem; height: 100%;">
<div style="font-size: 0.8rem; font-weight: 700; color: #F59E0B; text-transform: uppercase;">Beginner Level</div>
<div style="font-size: 1.5rem; font-weight: 800; color: #FFFFFF; margin: 0.3rem 0;">0.0% – 59.9%</div>
<div style="font-size: 0.85rem; color: #CBD5E1; line-height: 1.5;">{b_info.get('description', '')}</div>
<div style="margin-top: 0.75rem; font-size: 0.78rem; color: #F59E0B; font-weight: 700;">Automatic Goal Trigger: YES (High Priority)</div>
</div>""")

        with c_cr2:
            i_info = levels.get("Intermediate", {})
            render_html(f"""<div style="background: #161A29; border: 1px solid rgba(0, 210, 255, 0.3); border-radius: 12px; padding: 1.2rem; height: 100%;">
<div style="font-size: 0.8rem; font-weight: 700; color: #00D2FF; text-transform: uppercase;">Intermediate Level</div>
<div style="font-size: 1.5rem; font-weight: 800; color: #FFFFFF; margin: 0.3rem 0;">60.0% – 84.9%</div>
<div style="font-size: 0.85rem; color: #CBD5E1; line-height: 1.5;">{i_info.get('description', '')}</div>
<div style="margin-top: 0.75rem; font-size: 0.78rem; color: #00D2FF; font-weight: 700;">Automatic Goal Trigger: Partial (For sub-benchmark gaps)</div>
</div>""")

        with c_cr3:
            e_info = levels.get("Expert", {})
            render_html(f"""<div style="background: #161A29; border: 1px solid rgba(16, 185, 129, 0.3); border-radius: 12px; padding: 1.2rem; height: 100%;">
<div style="font-size: 0.8rem; font-weight: 700; color: #10B981; text-transform: uppercase;">Expert Level</div>
<div style="font-size: 1.5rem; font-weight: 800; color: #FFFFFF; margin: 0.3rem 0;">85.0% – 100.0%</div>
<div style="font-size: 0.85rem; color: #CBD5E1; line-height: 1.5;">{e_info.get('description', '')}</div>
<div style="margin-top: 0.75rem; font-size: 0.78rem; color: #10B981; font-weight: 700;">Automatic Goal Trigger: Closed / Mentorship Role</div>
</div>""")

        render_html("""<div style="margin-top: 1.5rem; background: #161A29; border: 1px solid rgba(255,255,255,0.08); border-radius: 12px; padding: 1.2rem;">
<div style="font-size: 0.95rem; font-weight: 700; color: #FFFFFF; margin-bottom: 0.4rem;">Role Benchmark Standard</div>
<div style="font-size: 0.88rem; color: #CBD5E1; line-height: 1.55;">
    The authoritative technical standard is set at <b>80.0%</b> competency score. Whenever an employee scores below 80.0% in any technical category during baseline or follow-up evaluations, the platform automatically flags a skill gap and generates tailored development goals with measurable practice milestones.
</div>
</div>""")
