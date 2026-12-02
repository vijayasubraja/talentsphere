"""Employee Profile view for TalentSphere platform.

Simplified, clean, minimal, and user-friendly employee work profile:
- Section 1: Employee Information (ID, Name, Designation, Department, Reporting Manager, Joining Date, Work Location)
- Section 2: Current Work Profile (Process Name, Process Description, Key Responsibilities, Expected Deliverables)
- Section 3: Task Management (In Progress, Pending, Completed with Add/Edit/Delete actions)
- Section 4: Challenges & Support (Compact challenges faced and support required)
- Section 5: Overall Work Progress (Total Tasks, Completed Tasks, Pending Tasks, Overall Completion Percentage)
- Section 6: Resume & Profile Completeness (Resume Upload, Text Extraction, Profile Completion Percentage)
All HTML is rendered via render_html (st.html) to eliminate raw code parsing.
"""

from __future__ import annotations
from datetime import date
import json
from typing import Any
import streamlit as st
import services.core
from components.cards import (
    render_html,
    render_section_header,
    render_badge,
    render_progress_bar,
)


def _init_work_draft(work_details: dict[str, Any], user: dict[str, Any], profile: dict[str, Any] | None = None) -> dict[str, Any]:
    """Initializes edit draft for employee work profile."""
    prof = profile or {}
    return {
        "name": user.get("name") or prof.get("name") or work_details.get("name", "Employee"),
        "employee_id_code": work_details.get("employee_id_code", ""),
        "designation": work_details.get("designation") or prof.get("job_title", ""),
        "department": work_details.get("department") or prof.get("department", ""),
        "reporting_manager": work_details.get("reporting_manager", ""),
        "joining_date": work_details.get("joining_date", ""),
        "work_location": work_details.get("work_location") or prof.get("location", ""),
        "phone": prof.get("phone", ""),
        "linkedin": prof.get("linkedin", ""),
        "portfolio": prof.get("portfolio") or prof.get("github", ""),
        "process_name": work_details.get("process_name", ""),
        "process_description": work_details.get("process_description") or prof.get("summary", ""),
        "assigned_responsibilities": work_details.get("assigned_responsibilities", ""),
        "short_term_goals": work_details.get("short_term_goals", ""),
        "long_term_goals": work_details.get("long_term_goals", ""),
        "expected_deliverables": work_details.get("expected_deliverables", ""),
        "target_completion_date": work_details.get("target_completion_date", ""),
        "challenges_faced": work_details.get("challenges_faced", ""),
        "reason_for_delay": work_details.get("reason_for_delay", ""),
        "support_required": work_details.get("support_required", ""),
        "manager_remarks": work_details.get("manager_remarks", ""),
    }


def render_profile_page() -> None:
    """Renders the simplified Employee Work Profile page."""
    uid = st.session_state.get("user_id")
    if not uid:
        st.error("Please sign in to view and manage your employee profile.")
        st.stop()

    # Authoritative records from SQLite
    user = services.core.get_user_by_id(uid) or {}
    profile = services.core.get_profile(uid) or {}
    work_details = services.core.get_employee_work_details(uid)
    tasks = services.core.get_employee_tasks(uid)
    skills = services.core.list_skills(uid) or []
    comp_details = services.core.calculate_profile_completion_details(profile, skills, user)

    # Dynamic metrics calculation
    metrics = services.core.calculate_work_metrics(tasks)
    total_tasks = metrics["total_tasks"]
    completed_tasks = metrics["completed_tasks"]
    in_prog_tasks = metrics["in_progress_tasks"]
    pending_tasks = metrics["pending_tasks"]
    completion_pct = metrics["completion_percentage"]

    user_name = user.get("name") or work_details.get("name", "Employee")
    designation = work_details.get("designation") or profile.get("job_title") or "Senior Cloud & DevOps Engineer"
    department = work_details.get("department") or profile.get("department") or "Platform Engineering & Infrastructure"
    location = work_details.get("work_location") or profile.get("location") or "Austin, TX (Hybrid)"
    exp_yrs = work_details.get("years_experience", 5.0)

    # Mode toggle state
    if "is_editing_profile" not in st.session_state:
        st.session_state["is_editing_profile"] = False

    # Initialize edit draft state
    if st.session_state["is_editing_profile"] and "work_profile_draft" not in st.session_state:
        st.session_state["work_profile_draft"] = _init_work_draft(work_details, user, profile)

    # =========================================================================
    # TOP HEADER: EMPLOYEE BANNER & ACTIONS
    # =========================================================================
    with st.container(border=True):
        col_avatar, col_details, col_meta = st.columns([1, 4, 1.8])

        name_parts = user_name.split()
        initials = "".join([p[0].upper() for p in name_parts[:2]]) if name_parts else "EV"

        with col_avatar:
            render_html(f"""<div style="display: flex; justify-content: center; align-items: center; height: 100%;">
<div class="ts-avatar" style="width: 76px; height: 76px; font-size: 24px; box-shadow: 0 0 14px rgba(0, 210, 255, 0.4); border: 2px solid rgba(0, 210, 255, 0.5);">
{initials}
</div>
</div>""")

        with col_details:
            emp_id = work_details.get("employee_id_code") or f"EMP-{uid:04d}"
            render_html(f"""<div style="margin-left: 0.25rem;">
<h2 style="margin: 0 0 0.2rem 0; font-size: 26px; color: #FFFFFF; font-weight: 800; letter-spacing: -0.02em;">
{user_name}
</h2>
<div style="font-size: 16px; font-weight: 600; color: #00D2FF; margin-bottom: 0.35rem;">
{designation} · <span style="color: #CBD5E1; font-weight: 500;">{department}</span>
</div>
<div style="display: flex; flex-wrap: wrap; gap: 0.4rem; align-items: center;">
<span class="ts-badge ts-badge-navy" style="font-size: 13px;">ID: {emp_id}</span>
<span class="ts-badge ts-badge-teal" style="font-size: 13px;">📍 {location}</span>
<span class="ts-badge ts-badge-success" style="font-size: 13px;">{completed_tasks}/{total_tasks} Tasks Completed</span>
<span class="ts-badge ts-badge-info" style="font-size: 13px;">⏱ {exp_yrs} yrs experience</span>
</div>
</div>""")

        with col_meta:
            render_html("""<div style="height: 6px;"></div>""")
            if not st.session_state["is_editing_profile"]:
                if st.button("✏️ Edit Profile", type="primary", use_container_width=True, key="btn_enter_edit_mode"):
                    st.session_state["work_profile_draft"] = _init_work_draft(work_details, user, profile)
                    st.session_state["is_editing_profile"] = True
                    st.rerun()

                render_html("""<div style="height: 4px;"></div>""")
                try:
                    export_json_bytes = json.dumps(services.core.export_user_data(uid), indent=2).encode("utf-8")
                    st.download_button(
                        label="💾 Export JSON",
                        data=export_json_bytes,
                        file_name=f"talentsphere_export_{user_name.replace(' ', '_')}.json",
                        mime="application/json",
                        key="btn_profile_export_json",
                        use_container_width=True,
                    )
                except Exception:
                    pass
            else:
                c_save_top, c_cancel_top = st.columns(2)
                with c_save_top:
                    if st.button("💾 Save", type="primary", use_container_width=True, key="btn_save_top_quick"):
                        st.session_state["trigger_profile_save"] = True
                with c_cancel_top:
                    if st.button("✖️ Cancel", type="secondary", use_container_width=True, key="btn_cancel_top_quick"):
                        st.session_state.pop("work_profile_draft", None)
                        st.session_state["is_editing_profile"] = False
                        st.toast("Edits discarded.", icon="ℹ️")
                        st.rerun()

    render_html("""<div style="height: 10px;"></div>""")

    # =========================================================================
    # VIEW MODE VS. EDIT MODE
    # =========================================================================
    if not st.session_state["is_editing_profile"]:

        # =====================================================================
        # SECTION 1: EMPLOYEE INFORMATION
        # =====================================================================
        with st.container(border=True):
            render_section_header(
                title="Section 1: Employee Information",
                subtitle="Section A: Employee Details, organizational position, reporting hierarchy, and official workstation.",
            )
            col_a1, col_a2, col_a3 = st.columns(3)

            emp_code = work_details.get("employee_id_code") or f"EMP-{uid:04d}"
            dept_val = work_details.get("department") or department
            rep_mgr = work_details.get("reporting_manager") or "Marcus Vance (VP, Platform Engineering)"
            join_dt = work_details.get("joining_date") or "2022-03-15"
            loc_val = work_details.get("work_location") or location

            with col_a1:
                render_html(f"""<div style="line-height: 1.6; font-size: 15px;">
<div>🆔 <strong style="color: #FFFFFF;">Employee ID:</strong><br><span style="color: #00D2FF; font-weight: 700;">{emp_code}</span></div>
<div style="margin-top: 0.5rem;">👤 <strong style="color: #FFFFFF;">Employee Name:</strong><br><span style="color: #E2E8F0;">{user_name}</span></div>
</div>""")

            with col_a2:
                render_html(f"""<div style="line-height: 1.6; font-size: 15px;">
<div>💼 <strong style="color: #FFFFFF;">Designation:</strong><br><span style="color: #E2E8F0;">{designation}</span></div>
<div style="margin-top: 0.5rem;">🏢 <strong style="color: #FFFFFF;">Department:</strong><br><span style="color: #E2E8F0;">{dept_val}</span></div>
</div>""")

            with col_a3:
                render_html(f"""<div style="line-height: 1.6; font-size: 15px;">
<div>👔 <strong style="color: #FFFFFF;">Reporting Manager:</strong><br><span style="color: #00D2FF; font-weight: 600;">{rep_mgr}</span></div>
<div style="margin-top: 0.5rem;">📅 <strong style="color: #FFFFFF;">Joining Date:</strong> <span style="color: #CBD5E1;">{join_dt}</span> · 📍 <strong style="color: #FFFFFF;">Work Location:</strong> <span style="color: #CBD5E1;">{loc_val}</span></div>
</div>""")

        render_html("""<div style="height: 10px;"></div>""")

        # =====================================================================
        # SECTION 2: CURRENT WORK PROFILE
        # =====================================================================
        with st.container(border=True):
            render_section_header(
                title="Section 2: Current Work Profile",
                subtitle="Section B: Process & Goals — Active business process, key responsibilities, and expected deliverables.",
            )

            p_name = work_details.get("process_name") or "Cloud Infrastructure Modernization & Kubernetes GitOps"
            p_desc = work_details.get("process_description") or "Architecting and migrating multi-region Kubernetes clusters to GitOps workflows with automated security compliance and disaster recovery."
            resp = work_details.get("assigned_responsibilities") or "• Lead migration of core cluster orchestration to ArgoCD\n• Enforce zero-trust IAM policies across EKS workloads\n• Mentor junior DevOps engineers on Terraform modules\n• Maintain 99.95% cluster availability SLAs"
            deliv = work_details.get("expected_deliverables") or "1. Multi-cluster GitOps orchestration blueprint\n2. Real-time Prometheus/Grafana infrastructure alerting dashboards\n3. Zero-downtime rollback automation runbook"
            t_comp_date = work_details.get("target_completion_date") or ""
            s_goals = work_details.get("short_term_goals") or ""
            l_goals = work_details.get("long_term_goals") or ""

            # Compact headline banner
            render_html(f"""<div style="background: #141826; border: 1px solid rgba(0, 210, 255, 0.25); border-left: 3.5px solid #00D2FF; border-radius: 10px; padding: 0.95rem 1.15rem; margin-bottom: 0.85rem;">
<div style="font-size: 17px; font-weight: 800; color: #FFFFFF; margin-bottom: 0.25rem;">⚙️ Current Process: {p_name}</div>
<div style="font-size: 14.5px; color: #CBD5E1; line-height: 1.5;">{p_desc}</div>
<div style="margin-top: 0.55rem; font-size: 13.5px; color: #94A3B8;">🎯 Target Completion Date: <strong style="color: #00D2FF;">{t_comp_date or 'Not specified'}</strong></div>
</div>""")

            if resp or deliv:
                col_resp, col_deliv = st.columns(2)
                with col_resp:
                    if resp:
                        render_html(f"""<div style="background: #121624; border: 1px solid rgba(255,255,255,0.08); border-radius: 8px; padding: 0.75rem 0.9rem; margin-bottom: 0.6rem;">
<div style="font-size: 13px; font-weight: 700; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.4rem;">Assigned Responsibilities</div>
<div style="font-size: 13.5px; color: #CBD5E1; line-height: 1.6; white-space: pre-line;">{resp}</div>
</div>""")
                with col_deliv:
                    if deliv:
                        render_html(f"""<div style="background: #121624; border: 1px solid rgba(255,255,255,0.08); border-radius: 8px; padding: 0.75rem 0.9rem; margin-bottom: 0.6rem;">
<div style="font-size: 13px; font-weight: 700; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.4rem;">Expected Deliverables</div>
<div style="font-size: 13.5px; color: #CBD5E1; line-height: 1.6; white-space: pre-line;">{deliv}</div>
</div>""")

            if s_goals or l_goals:
                col_sg, col_lg = st.columns(2)
                with col_sg:
                    if s_goals:
                        render_html(f"""<div style="background: #121624; border: 1px solid rgba(16,185,129,0.2); border-radius: 8px; padding: 0.75rem 0.9rem;">
<div style="font-size: 13px; font-weight: 700; color: #10B981; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.4rem;">Short-Term Goals</div>
<div style="font-size: 13.5px; color: #CBD5E1; line-height: 1.5; white-space: pre-line;">{s_goals}</div>
</div>""")
                with col_lg:
                    if l_goals:
                        render_html(f"""<div style="background: #121624; border: 1px solid rgba(0,210,255,0.18); border-radius: 8px; padding: 0.75rem 0.9rem;">
<div style="font-size: 13px; font-weight: 700; color: #00D2FF; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.4rem;">Long-Term Goals</div>
<div style="font-size: 13.5px; color: #CBD5E1; line-height: 1.5; white-space: pre-line;">{l_goals}</div>
</div>""")

        render_html("""<div style="height: 10px;"></div>""")

        # =====================================================================
        # SECTION 3: TASK MANAGEMENT
        # =====================================================================
        with st.container(border=True):
            render_section_header(
                title="Section 3: Task Management",
                subtitle="Section C: Task Management — Track, update, and manage your operational tasks.",
                badge_text=f"{total_tasks} Tasks",
                badge_type="teal",
            )

            # Quick Task Creation Expander
            with st.expander("➕ Add New Task", expanded=False):
                with st.form(key="form_add_task_clean", clear_on_submit=True):
                    c_t1, c_t2 = st.columns([2.5, 1.5])
                    with c_t1:
                        new_task_title = st.text_input("Task Name *", placeholder="e.g. Implement Prometheus alerting rules", key="new_task_title_in")
                    with c_t2:
                        new_task_status = st.selectbox("Task Status", options=["In Progress", "Not Started", "Completed"], index=0, key="new_task_status_in")

                    c_t3, c_t4 = st.columns([2.5, 1.5])
                    with c_t3:
                        new_task_desc = st.text_input("Task Description / Remarks", placeholder="Scope, deliverable notes...", key="new_task_desc_in")
                    with c_t4:
                        new_task_due = st.date_input("Due Date", value=date.today(), key="new_task_due_in")

                    if st.form_submit_button("✅ Create Task", type="primary", use_container_width=True):
                        if not new_task_title.strip():
                            st.error("Task Name cannot be blank.")
                        else:
                            remarks_col = "completion_remarks" if new_task_status == "Completed" else ("work_remarks" if new_task_status == "In Progress" else "pending_reason")
                            task_payload = {
                                "title": new_task_title.strip(),
                                "description": new_task_desc.strip(),
                                "status": new_task_status,
                                "priority": "Medium",
                                "due_date": new_task_due.isoformat() if new_task_due else "",
                                "progress_percent": 100 if new_task_status == "Completed" else (50 if new_task_status == "In Progress" else 0),
                                remarks_col: new_task_desc.strip(),
                            }
                            services.core.add_employee_task(uid, task_payload)
                            st.toast("Task created successfully!", icon="✅")
                            st.rerun()

            # Categorized Task Tabs
            completed_list = [t for t in tasks if t.get("status") == "Completed"]
            in_prog_list = [t for t in tasks if t.get("status") == "In Progress"]
            pending_list = [t for t in tasks if t.get("status") == "Not Started"]

            tab_in_prog, tab_pending, tab_completed, tab_all = st.tabs([
                f"⏳ In Progress ({len(in_prog_list)})",
                f"⚪ Pending ({len(pending_list)})",
                f"✅ Completed ({len(completed_list)})",
                f"📋 All Tasks ({total_tasks})",
            ])

            # In Progress
            with tab_in_prog:
                if not in_prog_list:
                    st.info("No tasks currently in progress.")
                else:
                    for t in in_prog_list:
                        tid = t["id"]
                        title = t["title"]
                        deadline = t.get("due_date") or "N/A"
                        prog = t.get("progress_percent", 50)
                        render_html(f"""<div style="background: #172338; border: 1px solid rgba(0, 210, 255, 0.35); border-left: 3.5px solid #00D2FF; border-radius: 8px; padding: 0.75rem 1rem; margin-bottom: 0.5rem; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.4rem;">
<div>
    <div style="font-size: 15.5px; font-weight: 700; color: #FFFFFF;">⏳ {title}</div>
    <div style="font-size: 13px; color: #94A3B8;">Due: <strong style="color: #00D2FF;">{deadline}</strong> · Progress: {prog}%</div>
</div>
<span class="ts-badge ts-badge-teal" style="font-size: 12.5px;">In Progress</span>
</div>""")
                        c_m1, c_m2 = st.columns([3, 1])
                        with c_m1:
                            def _make_st_cb(task_id: int, key_name: str):
                                def _cb():
                                    val = st.session_state.get(key_name)
                                    if val:
                                        services.core.update_task_status(task_id, uid, val)
                                return _cb
                            st.selectbox("Change Status", options=["In Progress", "Completed", "Not Started"], index=0, key=f"sel_st_prog_{tid}", on_change=_make_st_cb(tid, f"sel_st_prog_{tid}"), label_visibility="collapsed")
                        with c_m2:
                            with st.popover("🗑️ Delete"):
                                if st.button("Delete Task", key=f"btn_del_task_{tid}", type="primary"):
                                    services.core.delete_employee_task(tid, uid)
                                    st.toast("Task deleted.", icon="🗑️")
                                    st.rerun()

            # Pending
            with tab_pending:
                if not pending_list:
                    st.info("No pending tasks! All items initiated or finished.")
                else:
                    for t in pending_list:
                        tid = t["id"]
                        title = t["title"]
                        due = t.get("due_date") or "N/A"
                        render_html(f"""<div style="background: #1B2032; border: 1px solid rgba(255, 255, 255, 0.08); border-left: 3.5px solid #F59E0B; border-radius: 8px; padding: 0.75rem 1rem; margin-bottom: 0.5rem; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.4rem;">
<div>
    <div style="font-size: 15.5px; font-weight: 700; color: #FFFFFF;">⚪ {title}</div>
    <div style="font-size: 13px; color: #94A3B8;">Due: <strong style="color: #CBD5E1;">{due}</strong></div>
</div>
<span class="ts-badge ts-badge-warning" style="font-size: 12.5px;">Pending</span>
</div>""")
                        c_p1, c_p2 = st.columns([3, 1])
                        with c_p1:
                            st.selectbox("Change Status", options=["Not Started", "In Progress", "Completed"], index=0, key=f"sel_st_pend_{tid}", on_change=_make_st_cb(tid, f"sel_st_pend_{tid}"), label_visibility="collapsed")
                        with c_p2:
                            with st.popover("🗑️ Delete"):
                                if st.button("Delete Task", key=f"btn_del_pend_{tid}", type="primary"):
                                    services.core.delete_employee_task(tid, uid)
                                    st.toast("Task deleted.", icon="🗑️")
                                    st.rerun()

            # Completed
            with tab_completed:
                if not completed_list:
                    st.info("No completed tasks recorded yet.")
                else:
                    for t in completed_list:
                        tid = t["id"]
                        title = t["title"]
                        comp_dt = t.get("completion_date") or t.get("due_date") or "Recently"
                        render_html(f"""<div style="background: #152428; border: 1px solid rgba(16, 185, 129, 0.35); border-left: 3.5px solid #10B981; border-radius: 8px; padding: 0.75rem 1rem; margin-bottom: 0.5rem; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.4rem;">
<div>
    <div style="font-size: 15.5px; font-weight: 700; color: #FFFFFF;">✅ {title}</div>
    <div style="font-size: 13px; color: #CBD5E1;">Completed: <strong style="color: #10B981;">{comp_dt}</strong></div>
</div>
<span class="ts-badge ts-badge-success" style="font-size: 12.5px;">100% Completed</span>
</div>""")
                        c_c1, c_c2 = st.columns([3, 1])
                        with c_c1:
                            st.selectbox("Reopen / Change", options=["Completed", "In Progress", "Not Started"], index=0, key=f"sel_st_comp_{tid}", on_change=_make_st_cb(tid, f"sel_st_comp_{tid}"), label_visibility="collapsed")
                        with c_c2:
                            with st.popover("🗑️ Delete"):
                                if st.button("Delete Task", key=f"btn_del_comp_{tid}", type="primary"):
                                    services.core.delete_employee_task(tid, uid)
                                    st.toast("Task deleted.", icon="🗑️")
                                    st.rerun()

            # All Tasks
            with tab_all:
                if not tasks:
                    st.info("No tasks recorded yet.")
                else:
                    for t in tasks:
                        st_icon = "✅" if t["status"] == "Completed" else ("⏳" if t["status"] == "In Progress" else "⚪")
                        render_html(f"""<div style="display: flex; justify-content: space-between; align-items: center; padding: 0.5rem; border-bottom: 1px solid rgba(255, 255, 255, 0.06);">
<div>
    <div style="font-size: 14.5px; font-weight: 600; color: #FFFFFF;">{st_icon} {t['title']}</div>
    <div style="font-size: 12.5px; color: #94A3B8;">Due: {t.get('due_date') or 'N/A'} · Progress: {t.get('progress_percent', 0)}%</div>
</div>
<span class="ts-badge ts-badge-{'success' if t['status']=='Completed' else ('teal' if t['status']=='In Progress' else 'navy')}" style="font-size: 12px;">{t['status']}</span>
</div>""")

        render_html("""<div style="height: 10px;"></div>""")

        # =====================================================================
        # SECTION 4: CHALLENGES & SUPPORT
        # =====================================================================
        with st.container(border=True):
            render_section_header(
                title="Section 4: Challenges & Support",
                subtitle="Section D: Challenges & Support — Operational hurdles encountered and management support required.",
            )

            challs_val = work_details.get("challenges_faced") or "Intermittent network latency during cross-region state replication."
            support_val = work_details.get("support_required") or "Platform security architecture sign-off and access to staging VPC peering routes."

            col_d1, col_d2 = st.columns(2)
            with col_d1:
                render_html(f"""<div style="background: #1B2032; border: 1px solid rgba(255, 42, 117, 0.3); border-left: 3.5px solid #FF2A75; border-radius: 10px; padding: 0.95rem 1.15rem; height: 100%;">
<div style="font-size: 15px; font-weight: 700; color: #FF2A75; margin-bottom: 0.35rem;">⚠️ Current Work Challenges</div>
<div style="font-size: 14px; color: #E2E8F0; line-height: 1.5;">{challs_val}</div>
</div>""")

            with col_d2:
                render_html(f"""<div style="background: #1B2032; border: 1px solid rgba(0, 210, 255, 0.3); border-left: 3.5px solid #00D2FF; border-radius: 10px; padding: 0.95rem 1.15rem; height: 100%;">
<div style="font-size: 15px; font-weight: 700; color: #00D2FF; margin-bottom: 0.35rem;">🤝 Support Required</div>
<div style="font-size: 14px; color: #E2E8F0; line-height: 1.5;">{support_val}</div>
</div>""")

            with st.expander("✏️ Update Challenges & Support", expanded=False):
                with st.form(key="form_update_chall_clean"):
                    u_challs = st.text_area("Challenges Encountered", value=challs_val, height=75)
                    u_support = st.text_area("Support Required", value=support_val, height=75)
                    if st.form_submit_button("💾 Save Challenges & Support", type="primary", use_container_width=True):
                        services.core.save_employee_work_details(uid, {
                            "challenges_faced": u_challs.strip(),
                            "support_required": u_support.strip(),
                        })
                        st.toast("Challenges & support updated!", icon="✅")
                        st.rerun()

        render_html("""<div style="height: 10px;"></div>""")

        # =====================================================================
        # SECTION 5: OVERALL WORK PROGRESS
        # =====================================================================
        with st.container(border=True):
            render_section_header(
                title=f"Section 5: Employee Work Progress: {int(completion_pct)}%",
                subtitle="Section E: Overall Work Progress — Total tasks, completed deliverables, and completion rate.",
                badge_text="On Track" if completion_pct >= 60 else "In Progress",
                badge_type="teal" if completion_pct >= 60 else "warning",
            )

            # Single, sleek overall progress bar
            ov_bar_color = "linear-gradient(90deg, #00D2FF 0%, #10B981 100%)" if completion_pct >= 50 else "linear-gradient(90deg, #FF2A75 0%, #F59E0B 100%)"
            render_html(f"""<div style="margin: 0.2rem 0 0.85rem 0;">
<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.3rem;">
    <span style="font-size: 14.5px; font-weight: 700; color: #CBD5E1;">Overall Work Completion Rate</span>
    <span style="font-size: 15px; font-weight: 800; color: {'#10B981' if completion_pct >= 60 else '#00D2FF'};">{completion_pct}%</span>
</div>
<div style="height: 8px; background: #121624; border-radius: 9999px; overflow: hidden; border: 1px solid rgba(255, 255, 255, 0.08);">
    <div style="height: 100%; border-radius: 9999px; width: {completion_pct}%; background: {ov_bar_color}; transition: width 0.35s ease;"></div>
</div>
<div style="font-size: 13.5px; color: #94A3B8; margin-top: 0.35rem;">Task Completion Summary: {completed_tasks} completed, {in_prog_tasks} in progress, {pending_tasks} yet to complete.</div>
</div>""")

            # 4 Clean Metric Cards
            c_p1, c_p2, c_p3, c_p4 = st.columns(4)
            with c_p1:
                render_html(f"""<div style="background: #1B2032; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 0.85rem; text-align: center;">
<div style="font-size: 12px; color: #94A3B8; font-weight: 700; text-transform: uppercase;">Total Tasks</div>
<div style="font-size: 22px; font-weight: 800; color: #FFFFFF; margin-top: 0.2rem;">📋 {total_tasks}</div>
</div>""")
            with c_p2:
                render_html(f"""<div style="background: #1B2032; border: 1px solid rgba(16, 185, 129, 0.3); border-radius: 10px; padding: 0.85rem; text-align: center;">
<div style="font-size: 12px; color: #10B981; font-weight: 700; text-transform: uppercase;">Completed Tasks</div>
<div style="font-size: 22px; font-weight: 800; color: #10B981; margin-top: 0.2rem;">✅ {completed_tasks} <span style="font-size: 12px; color: #CBD5E1;">Completed</span></div>
</div>""")
            with c_p3:
                render_html(f"""<div style="background: #1B2032; border: 1px solid rgba(0, 210, 255, 0.3); border-radius: 10px; padding: 0.85rem; text-align: center;">
<div style="font-size: 12px; color: #00D2FF; font-weight: 700; text-transform: uppercase;">In Progress</div>
<div style="font-size: 22px; font-weight: 800; color: #00D2FF; margin-top: 0.2rem;">⏳ {in_prog_tasks}</div>
</div>""")
            with c_p4:
                render_html(f"""<div style="background: #1B2032; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 0.85rem; text-align: center;">
<div style="font-size: 12px; color: #CBD5E1; font-weight: 700; text-transform: uppercase;">Pending Tasks</div>
<div style="font-size: 22px; font-weight: 800; color: #CBD5E1; margin-top: 0.2rem;">⚪ {pending_tasks} <span style="font-size: 12px; color: #94A3B8;">Yet to Complete</span></div>
</div>""")

        render_html("""<div style="height: 10px;"></div>""")

        # =====================================================================
        # SECTION 6: RESUME & PROFILE COMPLETENESS
        # =====================================================================
        with st.container(border=True):
            comp_pct = comp_details.get("percentage", 85)
            badge_comp_type = "teal" if comp_pct >= 80 else "warning"
            render_section_header(
                title=f"Section 6: Resume & Profile Completeness — {comp_pct}%",
                subtitle="Section F: Resume Ingestion & Profile Completeness — Upload resume and manage file.",
                badge_text=f"{comp_pct}% Complete",
                badge_type=badge_comp_type,
            )

            # Profile completeness meter
            render_html(f"""<div style="margin-bottom: 1rem;">
<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.3rem;">
    <span style="font-size: 14.5px; font-weight: 700; color: #CBD5E1;">Profile Completion Score</span>
    <span style="font-size: 15px; font-weight: 800; color: #00D2FF;">{comp_pct}%</span>
</div>
<div style="height: 8px; background: #121624; border-radius: 9999px; overflow: hidden; border: 1px solid rgba(255, 255, 255, 0.08);">
    <div style="height: 100%; border-radius: 9999px; width: {comp_pct}%; background: linear-gradient(90deg, #00D2FF 0%, #10B981 100%); transition: width 0.35s ease;"></div>
</div>
</div>""")

            col_f1, col_f2 = st.columns([1.1, 0.9])
            with col_f1:
                uploaded_resume = st.file_uploader(
                    "Select Resume File",
                    type=["pdf", "docx", "txt"],
                    key="profile_resume_uploader",
                    help="Upload your resume document in PDF, DOCX, or TXT format.",
                )
                if uploaded_resume:
                    try:
                        extracted_text = services.core.extract_resume_text(uploaded_resume, uploaded_resume.name)
                        if extracted_text.strip():
                            st.session_state["profile_pending_resume_text"] = extracted_text.strip()
                            parsed_summary = services.core.parse_resume_data(extracted_text)
                            st.session_state["profile_pending_parsed"] = parsed_summary
                            st.success(f"Extracted {parsed_summary['word_count']} words from {uploaded_resume.name}!")
                        else:
                            st.warning("No readable text found in document.")
                    except Exception as exc:
                        st.error(f"Error parsing document: {exc}")

                pending_text = st.session_state.get("profile_pending_resume_text", "")
                if pending_text:
                    if st.button("💾 Save Extracted Resume to Profile", type="primary", use_container_width=True, key="btn_save_profile_resume"):
                        services.core.save_profile(uid, {"resume_text": pending_text})
                        st.session_state.pop("profile_pending_resume_text", None)
                        st.session_state.pop("profile_pending_parsed", None)
                        st.toast("Resume saved to Profile!", icon="✅")
                        st.rerun()

            with col_f2:
                current_resume_text = profile.get("resume_text", "")
                if current_resume_text and current_resume_text.strip():
                    cur_words = len(current_resume_text.strip().split())
                    render_html(f"""<div style="background: #141826; border: 1px solid rgba(16, 185, 129, 0.35); border-left: 3.5px solid #10B981; border-radius: 8px; padding: 0.85rem 1rem; margin-bottom: 0.6rem;">
<div style="font-size: 14.5px; font-weight: 700; color: #FFFFFF; margin-bottom: 0.2rem;">✅ Active Resume On File</div>
<div style="font-size: 13px; color: #CBD5E1;">• {cur_words} words stored<br>• Connected to ATS Resume Builder</div>
</div>""")
                    with st.expander("👁️ View Stored Resume Text", expanded=False):
                        st.text_area("Resume Content", value=current_resume_text, height=140, disabled=True, key="txt_area_master_resume")
                    if st.button("🗑️ Remove Stored Resume", key="btn_remove_profile_resume", use_container_width=True):
                        # Clear resume_text from the database
                        services.core.save_profile(uid, {"resume_text": ""})
                        # Clear all resume-related session state
                        st.session_state.pop("profile_pending_resume_text", None)
                        st.session_state.pop("profile_pending_parsed", None)
                        st.session_state.pop("extracted_resume_text", None)
                        st.session_state.pop("profile_resume_uploader", None)
                        st.toast("Resume removed. All stored resume information has been cleared.", icon="🗑️")
                        st.rerun()
                else:
                    render_html("""<div style="background: #1B2032; border: 1px dashed rgba(255, 255, 255, 0.15); border-radius: 8px; padding: 1rem; text-align: center;">
<div style="font-size: 14px; font-weight: 600; color: #CBD5E1;">No Resume Document On File</div>
<div style="font-size: 12.5px; color: #94A3B8;">Upload a resume to synchronize keywords with Resume Builder.</div>
</div>""")

    else:
        # =====================================================================
        # EDIT MODE: WORK PROFILE EDITOR
        # =====================================================================
        draft = st.session_state.get("work_profile_draft", {})

        with st.container(border=True):
            render_section_header(
                title="Edit Employee Work Profile",
                subtitle="Update organizational positioning, process details, and support requests. Saves directly to SQLite.",
                badge_text="Live Profile Editor",
                badge_type="warning",
            )

            c_save_btn, c_cancel_btn, _ = st.columns([1.2, 1.2, 3.6])
            with c_save_btn:
                save_clicked = st.button("💾 Save Changes", type="primary", use_container_width=True, key="btn_save_profile_main")
            with c_cancel_btn:
                cancel_clicked = st.button("✖️ Cancel", type="secondary", use_container_width=True, key="btn_cancel_profile_main")

            if save_clicked or st.session_state.pop("trigger_profile_save", False):
                val_name = draft.get("name", "").strip()
                if not val_name:
                    st.error("Validation Error: Employee Name cannot be empty.")
                else:
                    services.core.update_user_account(uid, val_name)
                    work_payload = {
                        "employee_id_code": draft.get("employee_id_code", "").strip(),
                        "designation": draft.get("designation", "").strip(),
                        "department": draft.get("department", "").strip(),
                        "reporting_manager": draft.get("reporting_manager", "").strip(),
                        "joining_date": draft.get("joining_date", "").strip(),
                        "work_location": draft.get("work_location", "").strip(),
                        "process_name": draft.get("process_name", "").strip(),
                        "process_description": draft.get("process_description", "").strip(),
                        "assigned_responsibilities": draft.get("assigned_responsibilities", "").strip(),
                        "short_term_goals": draft.get("short_term_goals", "").strip(),
                        "long_term_goals": draft.get("long_term_goals", "").strip(),
                        "expected_deliverables": draft.get("expected_deliverables", "").strip(),
                        "target_completion_date": draft.get("target_completion_date", "").strip(),
                        "challenges_faced": draft.get("challenges_faced", "").strip(),
                        "reason_for_delay": draft.get("reason_for_delay", "").strip(),
                        "support_required": draft.get("support_required", "").strip(),
                        "manager_remarks": draft.get("manager_remarks", "").strip(),
                    }
                    services.core.save_employee_work_details(uid, work_payload)

                    prof_payload = {
                        "job_title": work_payload["designation"],
                        "department": work_payload["department"],
                        "location": work_payload["work_location"],
                        "summary": draft.get("process_description", ""),
                        "phone": draft.get("phone", "").strip(),
                        "linkedin": draft.get("linkedin", "").strip(),
                        "portfolio": draft.get("portfolio", "").strip(),
                    }
                    services.core.save_profile(uid, prof_payload)

                    if "employee" not in st.session_state:
                        st.session_state["employee"] = {}
                    st.session_state["employee"]["name"] = val_name
                    st.session_state["employee"]["job_title"] = work_payload["designation"]
                    st.session_state["employee"]["department"] = work_payload["department"]
                    st.session_state["employee"]["location"] = work_payload["work_location"]

                    name_p = val_name.split()
                    st.session_state["employee"]["avatar_initials"] = "".join([p[0].upper() for p in name_p[:2]]) if name_p else "EV"

                    st.session_state["is_editing_profile"] = False
                    st.session_state.pop("work_profile_draft", None)
                    st.toast("Employee profile saved successfully!", icon="✅")
                    st.rerun()

            if cancel_clicked:
                st.session_state.pop("work_profile_draft", None)
                st.session_state["is_editing_profile"] = False
                st.toast("Edits discarded.", icon="ℹ️")
                st.rerun()

            render_html("""<div style="height: 10px;"></div>""")

            tab_e_emp, tab_e_proc, tab_e_chall, tab_e_contact = st.tabs([
                "👤 Employee Details",
                "🎯 Process & Goals",
                "⚠️ Challenges & Support",
                "🌐 Professional Links & Contact",
            ])

            with tab_e_emp:
                c_e1, c_e2 = st.columns(2)
                with c_e1:
                    draft["name"] = st.text_input("Employee Name *", value=draft.get("name", ""), key="draft_name_in")
                    draft["employee_id_code"] = st.text_input("Employee ID", value=draft.get("employee_id_code", ""), key="draft_emp_id_in")
                    draft["designation"] = st.text_input("Designation / Title", value=draft.get("designation", ""), key="draft_title_in")
                with c_e2:
                    draft["department"] = st.text_input("Department", value=draft.get("department", ""), key="draft_dept_in")
                    draft["reporting_manager"] = st.text_input("Reporting Manager", value=draft.get("reporting_manager", ""), key="draft_mgr_in")
                    draft["joining_date"] = st.text_input("Joining Date (YYYY-MM-DD)", value=draft.get("joining_date", ""), key="draft_join_in")
                draft["work_location"] = st.text_input("Work Location", value=draft.get("work_location", ""), key="draft_loc_in")

            with tab_e_proc:
                draft["process_name"] = st.text_input("Current Process Name", value=draft.get("process_name", ""), key="draft_proc_name_in")
                draft["process_description"] = st.text_area("Process Description", value=draft.get("process_description", ""), height=80, key="draft_proc_desc_in")
                c_g1, c_g2 = st.columns(2)
                with c_g1:
                    draft["assigned_responsibilities"] = st.text_area("Assigned Responsibilities", value=draft.get("assigned_responsibilities", ""), height=100, key="draft_resp_in")
                with c_g2:
                    draft["expected_deliverables"] = st.text_area("Expected Deliverables", value=draft.get("expected_deliverables", ""), height=100, key="draft_deliv_in")

            with tab_e_chall:
                draft["challenges_faced"] = st.text_area("Challenges Faced", value=draft.get("challenges_faced", ""), height=80, key="draft_challs_in")
                draft["support_required"] = st.text_area("Support Required", value=draft.get("support_required", ""), height=80, key="draft_supp_in")

            with tab_e_contact:
                c_c1, c_c2 = st.columns(2)
                with c_c1:
                    draft["phone"] = st.text_input("Phone Number", value=draft.get("phone", ""), key="draft_phone_in", placeholder="+1 (555) 012-3456")
                    draft["linkedin"] = st.text_input("LinkedIn Profile", value=draft.get("linkedin", ""), key="draft_linkedin_in", placeholder="https://linkedin.com/in/username")
                with c_c2:
                    draft["portfolio"] = st.text_input("Portfolio / GitHub URL", value=draft.get("portfolio", ""), key="draft_portfolio_in", placeholder="https://github.com/username")
