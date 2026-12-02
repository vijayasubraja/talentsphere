"""Assigned Goals & Performance Learning view for TalentSphere platform.

Implements the smart, performance-driven employee development workflow:
1. System-assigned development goals generated automatically from assessment gaps.
2. Evaluated competencies and active skill gaps benchmarked against 80% role standards.
3. Personalized learning recommendations and practice activities.
Manual skill creation and manual goal creation have been completely removed.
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


def render_skills_goals_page() -> None:
    """Renders the Performance-Driven Goals, Competencies & Learning page."""
    uid = st.session_state.get("user_id")
    if not uid:
        demo = services.core.get_user_by_email("eleanor.vance@talentsphere.io")
        uid = demo["id"] if demo else 1

    goals = services.core.get_user_auto_goals(uid)
    evaluations = services.core.get_user_skill_evaluations(uid)
    gaps = services.core.get_user_skill_gaps(uid)
    recs = services.core.get_user_learning_recommendations(uid)
    curr_level = services.core.get_user_current_level(uid)

    # Determine which assessment is driving the current results
    has_final = services.core.has_completed_final_assessment(uid)
    final_att = services.core.get_user_final_assessment(uid) if has_final else None
    target_role_name = ""
    if final_att:
        target_role_name = final_att.get("target_skill", "") or ""

    source_badge = (
        f"<span style='background: rgba(168,85,247,0.15); color: #C084FC; border: 1px solid rgba(168,85,247,0.4); border-radius: 6px; padding: 0.15rem 0.6rem; font-size: 0.78rem; font-weight: 700;'>📊 Based on Final Assessment — {target_role_name}</span>"
        if has_final else
        "<span style='background: rgba(0,210,255,0.1); color: #00D2FF; border: 1px solid rgba(0,210,255,0.3); border-radius: 6px; padding: 0.15rem 0.6rem; font-size: 0.78rem; font-weight: 700;'>📋 Based on Initial Assessment</span>"
    )

    render_html(f"""<div style="margin-bottom: 1.25rem;">
<div style="font-size: 0.8rem; font-weight: 700; color: #00D2FF; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 0.2rem;">
    PERFORMANCE-DRIVEN DEVELOPMENT
</div>
<div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 0.4rem;">
    <h2 style="font-size: 1.75rem; color: #FFFFFF; margin: 0;">Assigned Goals & Learning Plan</h2>
    {source_badge}
</div>
<p style="color: #CBD5E1; font-size: 0.95rem; margin: 0;">
Development goals and learning paths are {"generated from your Final Assessment competency evaluation for " + target_role_name if has_final else "generated from your Initial Assessment baseline"}. Track your progress on assigned milestones and complete practice activities.
</p>
</div>""")

    tab_goals, tab_gaps, tab_learning = st.tabs([
        "🎯 System-Assigned Goals",
        "⭐ Evaluated Competencies & Gaps",
        "📚 Personalized Learning Resources",
    ])

    # =========================================================================
    # TAB 1: SYSTEM-ASSIGNED DEVELOPMENT GOALS
    # =========================================================================
    with tab_goals:
        render_section_header(
            title="Automatically Assigned Development Goals",
            subtitle="Targeted milestones generated from your performance evaluations. Complete assigned activities to advance progress.",
            badge_text=f"{len(goals)} Active Goals",
            badge_type="teal",
        )

        render_html("""<div style="padding: 0.75rem 1rem; background: rgba(0, 210, 255, 0.08); border-left: 3px solid #00D2FF; border-radius: 0 8px 8px 0; margin-bottom: 1.25rem; font-size: 0.88rem; color: #CBD5E1;">
ℹ️ <b>Performance Governance:</b> Goals are automatically provisioned by the platform based on identified skill gaps. As you check off completed activities or score higher on follow-up assessments, your goal progress updates automatically.
</div>""")

        if not goals:
            st.info("No active development goals assigned. Complete your initial performance assessment to generate your personalized goals.")
            if st.button("Go to Assessment Center", key="btn_goto_assess_from_goals"):
                st.session_state["current_page"] = "Assessment Center"
                st.rerun()
        else:
            for g in goals:
                g_id = g["id"]
                prog = g.get("progress_percent", 0)
                status_lbl = g.get("status", "Assigned")
                status_col = "#10B981" if status_lbl == "Completed" else ("#00D2FF" if status_lbl == "In Progress" else "#F59E0B")
                activities = g.get("activities", [])

                with st.container(border=True):
                    col_gh1, col_gh2 = st.columns([4, 1.2])
                    with col_gh1:
                        render_html(f"""<div>
<div style="font-size: 0.76rem; font-weight: 700; color: #00D2FF; text-transform: uppercase;">SKILL FOCUS: {g.get('skill_name')}</div>
<h3 style="margin: 0.2rem 0 0.35rem 0; font-size: 1.2rem; color: #FFFFFF;">{g['title']}</h3>
<div style="font-size: 0.88rem; color: #CBD5E1; line-height: 1.45; margin-bottom: 0.5rem;">{g.get('description', '')}</div>
</div>""")
                    with col_gh2:
                        render_html(f"""<div style="text-align: right;">
<span style="background: rgba(0, 210, 255, 0.12); color: {status_col}; border: 1px solid {status_col}; border-radius: 6px; padding: 0.2rem 0.65rem; font-size: 0.78rem; font-weight: 700;">
    {status_lbl}
</span>
<div style="font-size: 1.4rem; font-weight: 800; color: #FFFFFF; margin-top: 0.35rem;">{prog}%</div>
</div>""")

                    # Progress Bar
                    render_html(f"""<div style="width: 100%; height: 8px; background: rgba(255, 255, 255, 0.08); border-radius: 4px; overflow: hidden; margin-bottom: 0.85rem;">
<div style="width: {min(100, int(prog))}%; height: 100%; background: linear-gradient(90deg, #00D2FF 0%, #10B981 100%);"></div>
</div>""")

                    # Recommended Activities Checklist
                    st.markdown("**Assigned Practice Activities:**")
                    for act_idx, act in enumerate(activities):
                        is_done = act.get("completed", False)
                        act_text = act.get("activity", "")
                        chk_key = f"chk_goal_{g_id}_act_{act_idx}"
                        checked = st.checkbox(
                            act_text,
                            value=is_done,
                            key=chk_key,
                        )
                        if checked != is_done:
                            services.core.toggle_goal_activity(g_id, uid, act_idx)
                            st.rerun()

    # =========================================================================
    # TAB 2: EVALUATED COMPETENCIES & SKILL GAPS
    # =========================================================================
    with tab_gaps:
        render_section_header(
            title="Evaluated Technical Competencies & Skill Gaps",
            subtitle="System-evaluated capabilities benchmarked against the 80.0% organizational standard.",
            badge_text="Objective Benchmark",
            badge_type="teal",
        )

        render_html("""<div style="padding: 0.75rem 1rem; background: rgba(0, 210, 255, 0.08); border-left: 3px solid #00D2FF; border-radius: 0 8px 8px 0; margin-bottom: 1.25rem; font-size: 0.88rem; color: #CBD5E1;">
ℹ️ <b>Automated Evaluation:</b> Competency proficiencies and skill gaps are determined strictly from assessment test scores. Employees cannot manually self-rate or add skills.
</div>""")

        if not evaluations:
            st.info("No evaluated competencies found. Complete your initial performance assessment.")
        else:
            for ev in evaluations:
                s_name = ev.get("skill_name", "")
                score = ev.get("score_percent", 0.0)
                status_tag = ev.get("status", "Proficient")
                prof_lvl = ev.get("proficiency_level", "Intermediate")

                tag_col = "#10B981" if status_tag == "Strength" else ("#00D2FF" if status_tag == "Proficient" else "#F59E0B")

                # Find associated gap
                gap_match = next((g for g in gaps if g["skill_name"] == s_name), None)
                gap_score = gap_match["gap_score"] if gap_match else 0.0

                render_html(f"""<div style="background: #161A29; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 12px; padding: 1.1rem 1.25rem; margin-bottom: 0.85rem; box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);">
<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.45rem;">
    <div>
        <span style="font-size: 1.05rem; font-weight: 700; color: #FFFFFF;">{s_name}</span>
        <span style="font-size: 0.8rem; color: #94A3B8; margin-left: 0.5rem;">({prof_lvl})</span>
    </div>
    <div style="display: flex; align-items: center; gap: 0.65rem;">
        <span style="background: rgba(0, 210, 255, 0.12); color: {tag_col}; border: 1px solid {tag_col}; border-radius: 6px; padding: 0.15rem 0.6rem; font-size: 0.78rem; font-weight: 700;">
            {status_tag}
        </span>
        <span style="font-size: 1.15rem; font-weight: 800; color: #FFFFFF;">{score}%</span>
    </div>
</div>
<div style="width: 100%; height: 7px; background: rgba(255, 255, 255, 0.08); border-radius: 4px; overflow: hidden; margin-bottom: 0.4rem;">
    <div style="width: {min(100, int(score))}%; height: 100%; background: {tag_col};"></div>
</div>
<div style="display: flex; justify-content: space-between; font-size: 0.78rem; color: #94A3B8;">
    <span>Standard Role Benchmark: 80.0%</span>
    <span>{f"Skill Gap: -{gap_score}% (Action Required)" if gap_score > 0 else "Benchmark Satisfied"}</span>
</div>
</div>""")

    # =========================================================================
    # TAB 3: PERSONALIZED LEARNING RESOURCES
    # =========================================================================
    with tab_learning:
        render_section_header(
            title="Personalized Learning Recommendations",
            subtitle="Curated courses, sandboxes, and documentation automatically assigned to address verified weaknesses.",
            badge_text="Targeted Curriculum",
            badge_type="teal",
        )

        if not recs:
            st.info("No personalized learning resources assigned yet.")
        else:
            for r in recs:
                r_id = r["id"]
                r_type = r.get("resource_type", "Course")
                is_done = bool(r.get("is_completed", 0))

                with st.container(border=True):
                    col_r1, col_r2 = st.columns([4, 1.2])
                    with col_r1:
                        render_html(f"""<div>
<span style="font-size: 0.75rem; font-weight: 700; color: #00D2FF; text-transform: uppercase;">{r_type} · {r.get('skill_name')}</span>
<div style="font-size: 1rem; font-weight: 700; color: #FFFFFF; margin: 0.2rem 0;">{r['title']}</div>
<div style="font-size: 0.85rem; color: #CBD5E1; line-height: 1.45;">{r.get('description', '')}</div>
</div>""")
                    with col_r2:
                        st.write("")
                        btn_lbl = "✓ Completed" if is_done else "Mark Done"
                        if st.button(btn_lbl, key=f"btn_rec_{r_id}", use_container_width=True):
                            services.core.toggle_recommendation_status(r_id, uid)
                            st.rerun()

        st.markdown("---")
        render_html("""<div style="padding: 1rem; background: #161A29; border: 1px solid rgba(168,85,247,0.25); border-radius: 12px; display: flex; justify-content: space-between; align-items: center;">
<div>
    <div style="font-weight: 700; color: #FFFFFF; font-size: 1rem;">Ready to verify your improvement with a role-specific assessment?</div>
    <div style="font-size: 0.85rem; color: #CBD5E1;">Take the Final Assessment to evaluate your competencies against your target role requirements and update your gap analysis.</div>
</div>
</div>""")
        c_btn1, c_btn2 = st.columns(2)
        with c_btn1:
            if st.button("Take Final Assessment ➔", key="btn_goto_final_assessment_from_learning", type="primary", use_container_width=True):
                st.session_state["current_page"] = "Final Assessment"
                st.rerun()
        with c_btn2:
            if st.button("View Career Gap Analysis ➔", key="btn_goto_career_from_learning", type="secondary", use_container_width=True):
                st.session_state["current_page"] = "Career Development"
                st.rerun()
