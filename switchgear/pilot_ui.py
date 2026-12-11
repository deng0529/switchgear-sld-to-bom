"""Streamlit controls for timing and the pilot register."""

from datetime import date
from time import monotonic

import streamlit as st

from switchgear.pilot import Issue, ReviewTimer, Tender


SESSION_NOTICE = "Pilot entries are session-only and reset when the session or server restarts."


def review_clock(records, scope):
    last = st.session_state.get("timing_scope")
    if last is not None and last != scope:
        records.timers[last].pause(monotonic())
    st.session_state["timing_scope"] = scope
    if scope is None:
        return
    timer = records.timers.setdefault(scope, ReviewTimer())
    ident = f"{scope.drawing}-{scope.page}-{scope.method}"
    with st.expander("Review time", expanded=True):
        st.caption(
            "Illustrative timing | excluded from pilot measures" if scope.illustrative else
            "Time the human review on this page. Pause for interruptions."
        )
        st.caption(SESSION_NOTICE)
        state = timer.status
        st.write(f"**{state}** | {timer.elapsed / 60:.2f} active minutes recorded")
        if state == "Running":
            st.caption("The current interval is added when paused or finished. Changing drawing, page or method pauses it.")
        start, pause, resume, finish = st.columns(4)
        if start.button("Start", key=f"start-{ident}", disabled=state != "Ready"):
            timer.start(monotonic())
            st.rerun()
        if pause.button("Pause", key=f"pause-{ident}", disabled=state != "Running"):
            timer.pause(monotonic())
            st.rerun()
        if resume.button("Resume", key=f"resume-{ident}", disabled=state != "Paused"):
            timer.start(monotonic())
            st.rerun()
        if finish.button("Finish", key=f"finish-{ident}", disabled=state not in ("Running", "Paused")):
            timer.finish(monotonic())
            st.rerun()
        timer.baseline_minutes = st.number_input(
            "Manual baseline (minutes)", min_value=0.01, value=timer.baseline_minutes,
            step=1.0, key=f"baseline-{ident}", placeholder="Enter a comparable manual review time",
        )
        st.caption("Model runtime | No measured runtime recorded. The review timer tracks staff time.")
        if timer.savings is not None:
            saved, percent = timer.savings
            st.write(f"**Time saved** | {saved:+.2f} minutes ({percent:+.1f}%)")


def timing_measures(records):
    st.subheader("Staff time")
    st.caption("Completed review times only. Enter a manual baseline in Review Evidence to compare workflows.")
    rows = []
    for scope, timer in records.timers.items():
        if scope.illustrative or not timer.finished:
            continue
        saved, percent = timer.savings if timer.savings is not None else (None, None)
        rows.append({
            "Drawing": scope.drawing, "Page": scope.page, "Method": scope.method,
            "Active review (min)": round(timer.elapsed / 60, 2), "Manual baseline (min)": timer.baseline_minutes,
            "Minutes saved": round(saved, 2) if saved is not None else None,
            "Percent saved": round(percent, 1) if percent is not None else None,
            "Model runtime": "Unavailable",
        })
    if rows:
        st.dataframe(rows, hide_index=True, alt="Completed staff times, manual baselines and available savings")
    else:
        st.caption("No completed pilot reviews recorded.")


def accuracy_measures(records, scope):
    st.subheader("Accuracy against a reviewed reference")
    issues = [issue for issue in records.issues.values() if not issue.scope.illustrative]
    first, second = st.columns(2)
    first.metric("Critical issues in AI drafts", sum(issue.in_ai_draft for issue in issues))
    second.metric("Critical issues unresolved in checked BOMs",
                  sum(issue.bom_status == "Unresolved" for issue in issues))
    if not issues:
        st.caption("No pilot issues logged. Issue counts reflect engineer entries against reviewed references.")
    visible = issues + [issue for issue in records.issues.values()
                        if scope and scope.illustrative and issue.scope == scope]
    if visible:
        st.dataframe([
            {"Drawing": issue.scope.drawing, "Page": issue.scope.page, "Method": issue.scope.method,
             "Reference": issue.reference, "Equipment / location": issue.equipment,
             "Issue": issue.kind, "In AI draft": issue.in_ai_draft, "Checked BOM": issue.bom_status,
             "Evidence": issue.evidence, "Data": "Illustrative" if issue.scope.illustrative else "Pilot"}
            for issue in visible
        ], hide_index=True, alt="Engineer issue log and checked BOM status")
    if scope is None:
        st.caption("Select a drawing to log a reference issue.")
        return
    st.caption(f"Log against selected drawing | {scope.drawing} | Page {scope.page} | {scope.method}")
    if scope.illustrative:
        st.caption("Issues entered against this illustrative drawing stay outside pilot totals.")
    with st.form(f"issue-{scope.drawing}-{scope.page}-{scope.method}"):
        reference = st.text_input("Reviewed reference (ID and revision)")
        equipment = st.text_input("Equipment tag or drawing location")
        kind = st.selectbox("Critical issue", ("Missing device", "Wrong rating"))
        in_draft = st.checkbox("Present in AI draft")
        bom_status = st.selectbox("Checked BOM status", ("Not checked", "Unresolved", "Resolved"))
        evidence = st.text_input("Evidence or correction")
        if st.form_submit_button("Save issue"):
            if not all(value.strip() for value in (reference, equipment, evidence)):
                st.error("Enter the reviewed reference, equipment or location, and evidence.")
            else:
                issue = Issue(scope, reference.strip(), equipment.strip(), kind, in_draft, bom_status, evidence.strip())
                records.issues[issue.key] = issue
                st.rerun()


def adoption_measures(records):
    st.subheader("Adoption")
    st.caption("Include eligible tenders reviewed manually. Saving an existing tender ID updates that entry.")
    with st.form("tender-register", clear_on_submit=True):
        tender_id = st.text_input("Tender ID")
        tender_date = st.date_input("Tender date")
        eligible = st.checkbox("Eligible for pilot", value=True)
        used = st.checkbox("Tool used for review")
        illustrative = st.checkbox("Illustrative entry")
        if st.form_submit_button("Save tender"):
            try:
                records.register(Tender(tender_id.strip(), tender_date, eligible, used, illustrative))
            except ValueError as error:
                st.error(str(error))
            else:
                st.rerun()
    today = date.today()
    first, second = st.columns(2)
    start = first.date_input("Period start", value=today.replace(day=1))
    end = second.date_input("Period end", value=today)
    if end < start:
        st.error("The period end must be on or after its start.")
        return
    used_count, eligible_count = records.adoption(start, end)
    if eligible_count:
        st.metric("Eligible tenders reviewed with the tool", f"{used_count} / {eligible_count} ({used_count / eligible_count:.0%})")
    else:
        st.info("No eligible tenders recorded")
    tenders = [tender for tender in records.tenders.values() if start <= tender.date <= end]
    if tenders:
        st.dataframe([
            {"Tender ID": tender.id, "Date": tender.date, "Eligible": tender.eligible,
             "Tool used": tender.used, "Data": "Illustrative" if tender.illustrative else "Pilot"}
            for tender in tenders
        ], hide_index=True, alt="Tender register for the selected period, including manual reviews")


def pilot_measures(records, scope):
    st.caption(SESSION_NOTICE)
    timing_measures(records)
    accuracy_measures(records, scope)
    adoption_measures(records)
