from contextlib import closing
from dataclasses import replace
from io import BytesIO

import streamlit as st

from switchgear.portfolio_ui import show_portfolio

from switchgear.comparison_ui import published_pdf, show_all_comparisons, show_comparison
from switchgear.breaker_review_ui import BOM_TAB, ROADMAP_TAB, show_all_review_checks, show_confirmed_bom, show_specification_checks
from switchgear.estimating import CLASSES, METHODS, TRANSFORMER, comparison, diagram, iou, to_csv
from switchgear.sld_examples import anonymized_drawings, load_evidence_packs
from switchgear.sld_turso import DatabaseError, read_records
from switchgear.reviews import (
    CONFIRMED, EXCLUDED, Draft, Review, add_from_drawing, bom, catalogue_rows,
    from_label, initial_review, quotation_text, review_issues,
)


PRINCIPLES = {
    "GPT direct interpretation": "A vision-language model reads the drawing and its text together. It proposes symbol locations and interprets nearby labels.",
    "Circuit Vision YOLO": "A detector trained on circuit drawings finds familiar symbol shapes. It returns classed boxes for a separate label-linking step.",
    "Grounding DINO": "A text-prompted detector looks for shapes described by class names. It returns candidate boxes for a separate label-linking step.",
}
BOM_COLUMNS = (
    "Part", "Devices", "Class", "Feeder", "Voltage", "Rated current (A)", "Poles",
    "Duty / rating", "Qty", "Unit cost (GBP)", "Line cost (GBP)", "Review status", "Pricing status",
)

def future_strategy(key):
    visit = st.session_state.get(f"{key}-visit", 0)
    return st.expander("Future Project Strategy", key=f"{key}-{visit}", on_change="rerun")


def technical_strategy():
    st.header("Technical Approach")
    with future_strategy("technical-strategy"):
        st.markdown("### Research-driven Technical Innovation")
        st.markdown(
            ":blue-badge[Technical Approach] :violet-badge[Stakeholder Engagement] "
            ":orange-badge[Accuracy] :green-badge[Trustworthiness]"
        )
        st.markdown(
            "### Future Development\n\n"
            "1. **Advanced AI Research** · Benchmark VLMs, object detectors and OCR with academic partners.\n"
            "2. **Complex Drawing Understanding** · Parse CAD and vector PDFs, link symbols to labels and model topology.\n"
            "3. **Model Optimisation & Benchmarking** · Fine-tuning, transfer learning, active learning and systematic evaluation.\n"
            "4. **Secure & Modular Architecture** · Hybrid methods, replaceable models and secure integration."
        )


def initial_technical_exploration():
    st.subheader("Initial Technical Exploration")
    st.write("Exploratory experiments to understand the problem, assess existing AI capabilities and inform future research.")
    st.markdown("**Methods Investigated**")
    methods = (
        ("GPT Vision", "Multimodal understanding"),
        ("Fine-tuned YOLO", "Electrical symbol detection"),
        ("Fine-tuned YOLO + RapidOCR", "Symbol and label extraction"),
        ("Tuned Grounding DINO", "Prompt-based object detection"),
    )
    for row in (methods[:2], methods[2:]):
        for column, (method, purpose) in zip(st.columns(2), row):
            with column.container(border=True):
                st.markdown(f"**{method}**  \n{purpose}")
    st.markdown(
        "**Experimental Focus**\n\n"
        "- Symbol detection and attribute extraction.\n"
        "- GPT Vision versus YOLO + OCR.\n"
        "- Benchmarking against manually verified references."
    )


def evidence_validation_strategy():
    st.header("Evidence & Validation")
    with future_strategy("evidence-strategy"):
        st.markdown("### Trustworthy AI & Explainable Decision-making")
        st.markdown(
            ":blue-badge[Technical Approach] :orange-badge[Accuracy] :green-badge[Trustworthiness] "
            ":violet-badge[Stakeholder Engagement] :violet-badge[Adoption]"
        )
        st.markdown(
            "### Future Development\n\n"
            "1. **Confidence Calibration & Uncertainty** · Engineer-validated confidence, review thresholds and robustness.\n"
            "2. **Engineering Knowledge & Rules** · Expert knowledge, engineering constraints and cross-document checks.\n"
            "3. **ER & BRB Reasoning** · Investigate evidence fusion and explainable decisions under uncertainty.\n"
            "4. **AI Safety & Cybersecurity** · Mandatory safety checks, human oversight, secure access and auditability."
        )


def initial_evidence_validation():
    st.subheader("Initial Evidence Validation")
    st.markdown(
        "1. **Specification & Engineering Rule Checks** · Compare breaker type and current with requirements.\n"
        "2. **Evidence Traceability & Conflict Detection** · Inspect the symbol and label and flag discrepancies.\n"
        "3. **Estimator Review & Confirmation** · Confirm passing breakers before preparing the BOM."
    )


def bom_engineering_strategy():
    st.header("BOM & Quotation Engineering")
    with future_strategy("bom-strategy"):
        st.markdown("### Engineering Intelligence & Business Value")
        st.markdown(
            ":orange-badge[Business Rationale] :blue-badge[Technical Approach] :orange-badge[Accuracy] "
            ":green-badge[Trustworthiness] :violet-badge[Stakeholder Engagement] :violet-badge[Adoption]"
        )
        st.markdown(
            "1. **Intelligent Product Matching** · Approved catalogues and compatible alternatives.\n"
            "2. **Constraint-based Optimisation** · Research MILP and constraint programming for commercial objectives within mandatory engineering constraints.\n"
            "3. **Dynamic Costing & ERP Integration** · Supplier prices, availability, lead times and business systems.\n"
            "4. **Trustworthy & Secure Quotation** · Pricing accuracy, traceability, secure access, stakeholder involvement and human approval. "
            "[UK NCSC secure AI guidance](https://www.ncsc.gov.uk/collection/guidelines-secure-ai-system-development/about-this-document)"
        )


def initial_bom_automation():
    st.subheader("Initial BOM & Quotation Automation")
    st.markdown(
        "1. **Validated Engineering Inputs** · Use estimator-confirmed breakers or a labelled demo reference.\n"
        "2. **Python-based Product & Price Matching** · Match attributes and flag gaps or provisional prices.\n"
        "3. **BOM & Draft Quotation** · Show quantities, source evidence and illustrative costs."
    )


def detection_table(result):
    if not result:
        st.caption("No detections on this page.")
        return
    st.dataframe(
        [{"Class": item.symbol.kind, "Centre (x, y)": f"{item.symbol.x}, {item.symbol.y}"}
         for item in result],
        hide_index=True, height="auto", alt="Detected symbol classes and page coordinates",
    )


def compare(drawing, scope, runs):
    st.caption("Demo data | Shared page coordinates | Purple: transformer | Teal: breaker | Amber: disconnector")
    st.caption("GPT can propose equipment attributes directly. Detector boxes need downstream text extraction and label matching.")
    for col, (method, result) in zip(st.columns(3), runs.items()):
        with col.container(border=True, height="stretch"):
            st.subheader(method)
            st.caption(PRINCIPLES[method])
            st.html(diagram(drawing, tuple(item.symbol for item in result or ())))
            if result is None:
                st.info("No saved result for this page.")
                continue
            st.caption("Saved result | Demo")
            counts = [sum(item.symbol.kind == kind for item in result) for kind in CLASSES]
            st.caption(f"Transformers {counts[0]} | Breakers {counts[1]} | Disconnectors {counts[2]}")
            detection_table(result)

    st.subheader("Full-width drawing detail")
    method = st.selectbox("Detail method", tuple(runs), key=f"detail-{scope}")
    result = runs[method]
    with st.container(border=True):
        st.html(diagram(drawing, tuple(item.symbol for item in result or ())))
        if result is None:
            st.info("No saved result for this page.")
    if rows := comparison(drawing, runs):
        with st.expander("Illustrative benchmark against fixture reference"):
            st.caption("Demo data | Illustrative symbol metrics | Same class and box overlap (IoU) of at least 50%")
            st.caption("These scores cover symbol detection. A correctly detected symbol can still be linked to the wrong label.")
            st.dataframe(
                rows, hide_index=True, alt="Illustrative matches, misses and false detections",
                column_config={name: st.column_config.NumberColumn(format="percent")
                               for name in ("Precision", "Recall")},
            )


def annotation(review, prediction, labels):
    if review.evidence:
        return labels[review.evidence].raw
    return " / ".join(labels[tag].raw for tag in prediction.evidence) or "No label found"



def active_draft(scope, runs):
    available = tuple(method for method, result in runs.items() if result is not None)
    method = None
    if available:
        choices = st.session_state.setdefault("draft_methods", {})
        previous_method = choices.get(scope)
        method = st.selectbox(
            "Method to use as draft", available, key=f"draft-{scope}",
            index=available.index(previous_method) if previous_method in available else None,
            placeholder="Choose a saved method result",
        )
        choices[scope] = method
    active = (scope, method) if method else None
    drafts = st.session_state.setdefault("review_drafts", {})
    previous = st.session_state.get("active_review")
    if previous and previous != active:
        drafts[previous].reopen()
    st.session_state["active_review"] = active
    return method, drafts.setdefault(active, Draft()) if active else None


def edit_record(drawing, item, saved, draft, labels, ident, original):
    diagram_col, controls = st.columns([3, 2])
    with controls:
        st.subheader(f"Review {item.id}")
        st.caption(f"{saved.status} | Symbol centre ({item.symbol.x}, {item.symbol.y})")
        options = (None, *labels)
        evidence = st.selectbox(
            "Source label", options, index=options.index(saved.evidence), key=f"evidence-{ident}",
            format_func=lambda tag: labels[tag].raw if tag else "No label linked",
        )
        source = labels.get(evidence)
        if source:
            st.caption(f"Source annotation | {source.raw} | {source.feeder}")
            if source.scope_note:
                st.caption(source.scope_note)
        elif item.evidence:
            st.caption("Candidate annotations | " + " / ".join(labels[tag].raw for tag in item.evidence))
        defaults = saved if evidence == saved.evidence else from_label(saved.kind, source)
        kind = st.selectbox("Device class", CLASSES, index=CLASSES.index(saved.kind), key=f"class-{ident}")
        prefix = f"{ident}-{evidence}"
        left, right = st.columns(2)
        tag = left.text_input("Device tag", value=defaults.tag or "", key=f"tag-{prefix}")
        feeder = right.text_input("Feeder", value=defaults.feeder or "", key=f"feeder-{prefix}")
        voltage = left.text_input("Voltage", value=defaults.voltage or "", key=f"voltage-{prefix}")
        duty = right.text_input("Duty / rating", value=defaults.duty or "", key=f"duty-{prefix}")
        amps = poles = None
        if kind != TRANSFORMER:
            amps = left.number_input("Rated current (A)", min_value=1, value=defaults.current, key=f"amps-{prefix}")
            poles = right.number_input("Pole count", min_value=1, value=defaults.poles, key=f"poles-{prefix}")
        note = st.text_input("Estimator note", value=saved.note, key=f"note-{ident}")
        edited = Review(
            kind, evidence, tag.strip() or None, feeder.strip() or None, amps,
            voltage.strip() or None, poles, duty.strip() or None, saved.status, note.strip(),
        )
        issues = review_issues(edited, item, source)
        if edited != saved:
            edited = replace(edited, status="Needs review")
            draft.record(item.id, edited)
            st.rerun()
        for issue in issues:
            st.warning(issue)
        if st.button("Confirm equipment", key=f"confirm-{ident}", disabled=bool(issues), type="primary"):
            draft.record(item.id, replace(edited, status=CONFIRMED))
            st.rerun()
        with st.popover("Other review actions"):
            for status, label in (
                ("Clarification needed", "Flag for clarification"),
                ("Out of scope", "Mark out of scope"),
                ("False detection removed", "Remove false detection"),
                ("Needs review", "Reopen equipment"),
            ):
                if st.button(label, key=f"action-{status}-{ident}"):
                    draft.record(item.id, replace(edited, status=status))
                    st.rerun()
        with st.expander("Original proposal and review history"):
            st.caption("Estimator-added equipment" if original is None else
                       "Fixture proposal | " + annotation(original, item, labels))
            st.caption("Edits and decisions stay in the current session.")
            revisions = ([("Original", original)] if original else []) + [
                ("Estimator", review) for item_id, review in draft.history if item_id == item.id
            ]
            if revisions:
                st.dataframe(
                    [{"Recorded by": origin, "Source": review.evidence, "Tag": review.tag,
                      "Class": review.kind, "Feeder": review.feeder, "Current (A)": review.current,
                      "Voltage": review.voltage, "Poles": review.poles, "Duty / rating": review.duty,
                      "Status": review.status, "Note": review.note} for origin, review in revisions],
                    hide_index=True, alt="Original proposal and recorded estimator revisions",
                )
    with diagram_col.container(border=True):
        highlighted = (source,) if source else tuple(labels[tag] for tag in item.evidence)
        st.html(diagram(drawing, selected=item.symbol, linked=highlighted))
        st.caption("Dashed outline marks the selected symbol. Shading marks the source label or candidates.")


def review_devices(drawing, scope, result, draft):
    labels = {device.tag: device for device in drawing.devices}
    items = (*result, *draft.added.values())
    originals = {item.id: initial_review(item, labels) for item in items}
    current = {**originals, **draft.decisions}

    candidates = {}
    for device in drawing.devices:
        added = add_from_drawing(device)
        if not any(
            iou(item.symbol, added.symbol) >= .5 and current[item.id].status != "False detection removed"
            for item in items
        ):
            candidates[device.tag] = added

    with st.expander("Add a missed device"):
        if candidates:
            pick = st.selectbox(
                "Drawing symbol to add", tuple(candidates), index=None, key=f"add-symbol-{scope}",
                format_func=lambda tag: f"{tag} | {labels[tag].feeder} | {labels[tag].kind}",
            )
            if st.button("Add device", disabled=pick is None, key=f"add-{scope}"):
                item = candidates[pick]
                draft.added[item.id] = item
                draft.record(item.id, initial_review(item, labels))
                st.rerun()
        else:
            st.caption("Each labelled fixture symbol already has an equipment row.")

    if items:
        st.caption("Select an equipment record to inspect its symbol and original label.")
        rows = [
            {"Record": item.id, "Raw annotation": annotation(current[item.id], item, labels),
             "Device tag": current[item.id].tag, "Class": current[item.id].kind,
             "Feeder": current[item.id].feeder, "Current (A)": current[item.id].current,
             "Voltage": current[item.id].voltage, "Poles": current[item.id].poles,
             "Review status": current[item.id].status} for item in items
        ]
        selection = st.dataframe(
            rows, hide_index=True, height="auto", key=f"devices-{scope}", on_select="rerun",
            selection_mode="single-row", alt="Select a record to review its evidence and interpreted fields",
        )
        selected = selection.selection.rows
        item = items[selected[0]] if selected and selected[0] < len(items) else items[0]
        edit_record(
            drawing, item, current[item.id], draft, labels, f"{scope}-{item.id}",
            None if item.id in draft.added else originals[item.id],
        )

    with st.container(border=True):
        st.subheader("Page completeness and scope")
        st.caption("Scan the full drawing for omissions and confirm which equipment belongs in this quote.")
        pending = sum(review.status not in (CONFIRMED, *EXCLUDED) for review in current.values())
        if draft.page_confirmed:
            st.success("Page completeness and scope confirmed.")
        if st.button("Confirm page completeness and scope", key=f"page-review-{scope}",
                     disabled=bool(pending or candidates) or not items or draft.page_confirmed):
            draft.page_confirmed = True
            st.rerun()
        if candidates:
            st.caption(f"{len(candidates)} labelled fixture symbol(s) have no equipment record. Inspect and add them above.")
        if pending:
            st.caption(f"Resolve {pending} equipment record(s) before confirming the page.")
    return items


def draft_bom(drawing, method, items, draft):
    st.caption("Demo data | Fictional catalogue | GBP")
    rows = bom(drawing, method, items, draft.decisions) if draft else []
    subtotal = sum(row["Line cost (GBP)"] or 0 for row in rows)
    unpriced = sum(row["Pricing status"] != "Priced" for row in rows)
    first, second = st.columns(2)
    first.metric("Working parts subtotal", f"£{subtotal:,.2f}", border=True)
    second.metric("Unresolved lines", unpriced, border=True)
    if rows:
        st.dataframe(
            rows, hide_index=True, column_order=BOM_COLUMNS, alt="Costed parts and unresolved in-scope lines",
            column_config={name: st.column_config.NumberColumn(format="£%.2f")
                           for name in ("Unit cost (GBP)", "Line cost (GBP)")},
        )
    if items:
        export = bom(drawing, method, items, draft.decisions, include_excluded=True)
        st.download_button(
            "Download working BOM CSV", to_csv(export, tuple(export[0])),
            f"{drawing.id}-p{drawing.page}-working-bom-demo.csv", "text/csv", on_click="ignore",
        )
    with st.expander("Fictional catalogue and exact match criteria"):
        st.dataframe(
            catalogue_rows(), hide_index=True,
            alt="Illustrative parts with exact matching attributes and GBP unit prices",
        )

    st.subheader("Quotation")
    if not draft:
        reason = "Choose a saved method in Compare Methods."
    elif unpriced:
        reason = f"Resolve {unpriced} in-scope line(s) with unconfirmed attributes or missing part matches or prices."
    elif not draft.page_confirmed:
        reason = "Confirm page completeness and scope in Review Evidence."
    elif not rows:
        reason = "The quotation needs at least one priced in-scope item."
    else:
        reason = None
    approved = bool(draft and draft.bom_approved)
    if st.button("Approve BOM and part matches", disabled=bool(reason) or approved):
        draft.bom_approved = True
        st.rerun()
    if approved:
        st.success("BOM and part matches approved.")
    if st.button("Generate draft quotation", disabled=bool(reason) or not approved, type="primary"):
        draft.quotation = quotation_text(drawing, method, rows, subtotal)
    if reason or not approved:
        st.caption(reason or "Approve the BOM and part matches to generate the draft.")
    if not reason and approved and draft.quotation:
        st.markdown("**Draft quotation — demonstration prices**")
        st.download_button(
            "Download draft quotation", draft.quotation,
            f"{drawing.id}-p{drawing.page}-draft-quotation.txt", "text/plain", on_click="ignore",
        )


def overview():
    st.header("Project Overview")
    with future_strategy("overview-strategy"):
        st.markdown(
            "**Strategic Focus** · :orange-badge[Business Rationale] :blue-badge[Technical Approach] "
            ":green-badge[Trustworthiness] :violet-badge[Adoption]"
        )
        objectives, challenges = st.columns(2)
        objectives.markdown(
            "**Project Objectives**\n\n"
            "1. Automated SLD and specification interpretation.\n"
            "2. Trustworthy BOM and quotation generation.\n"
            "3. Reduced estimation time and engineering effort.\n"
            "4. Reusable AI capabilities for wider industrial applications."
        )
        challenges.markdown(
            "**Key Challenges**\n\n"
            "1. Complex engineering documents and accurate extraction.\n"
            "2. Uncertainty, conflicting evidence and engineering constraints.\n"
            "3. Cybersecurity, integration and adoption."
        )
        st.markdown("**Strategic Direction**")
        st.markdown("**SLD-to-BOM → Reusable AI Capabilities → Wider AI Adoption**")

    purpose, method = st.columns([2, 3], border=True)
    purpose.markdown(
        "### Prototype purpose\n\n"
        "- Understand the project as a whole.\n"
        "- Explore an initial solution.\n"
        "- Show how I would develop an AI strategy for the KTP."
    )
    method.markdown(
        "### How it was built (circuit breakers only)\n\n"
        "1. Select three examples (415 V Main Switchboard, Indoor Lighting Panel, "
        "250 V DC Distribution Board).\n"
        "2. Detect circuit breaker symbols and extract attributes.\n"
        "3. Validate extracted data against source evidence.\n"
        "4. Automate BOM generation."
    )


def data_exploration_strategy():
    st.header("Data Exploration")
    with future_strategy("data-strategy"):
        st.markdown(
            "**Strategic Focus** · :blue-badge[Technical Approach] :violet-badge[Stakeholder Engagement] "
            ":green-badge[Trustworthiness] :orange-badge[Accuracy]"
        )
        preparation, governance = st.columns(2)
        preparation.markdown(
            "1. **Data Diversity & Automated Preparation** · CAD, vector/scanned PDFs, images and automated preprocessing.\n"
            "2. **Ground Truth & Engineering Knowledge** · Engineer-validated annotations, domain rules and acceptance criteria."
        )
        governance.markdown(
            "3. **Scalable Data Architecture** · Structured evidence, document versioning and traceability.\n"
            "4. **Data Governance & Cybersecurity** · RBAC, encryption, least privilege and secure credentials."
        )
        st.markdown("**Acquire → Classify → Preprocess → Annotate → Validate → Store**")
        st.caption("Co-design datasets, annotation standards and validation criteria with estimators and electrical engineers.")
        st.info("Reliable AI starts with reliable, secure and representative engineering data.")


def data_engineering_intro():
    st.subheader("Exploratory Data Engineering")
    sources, protection = st.columns(2)
    sources.markdown("**Data Sources**  \nSLDs · Specifications · Domain Rules")
    protection.markdown("**Data Protection**  \nAnonymisation · Confidentiality")
    storage, access = st.columns(2)
    storage.markdown("**Data Preparation & Storage**  \nCloudflare R2 · Turso")
    access.markdown("**Secure Access**  \nAccess Keys · Auth Tokens")


def render_pdf_page(content, page, page_count, rotation=0):
    import pypdfium2

    with closing(pypdfium2.PdfDocument(content)) as document:
        if len(document) != page_count or not 1 <= page <= len(document):
            raise ValueError("The configured page is invalid for this PDF.")
        with closing(document[page - 1]) as pdf_page, closing(pdf_page.render(scale=2, rotation=rotation)) as bitmap:
            output = BytesIO()
            bitmap.to_pil().save(output, format="PNG")
    return output.getvalue()


def select_example(key):
    st.session_state["selected_example"] = st.session_state[key] or None
    st.session_state.pop("drawing_preview", None)


def example_selector(packs, key):
    return st.selectbox(
        "Engineering example", ("", *packs), label_visibility="collapsed",
        format_func=lambda item: packs[item].drawing.title if item else "Please select the engineering example", key=key,
        on_change=select_example, args=(key,),
    )


def show_pdf(pack):
    drawing = anonymized_drawings()[pack.drawing.id]
    cached = st.session_state.get("drawing_preview")
    if cached is None or cached[0] != drawing or cached[1] != "Loaded from R2":
        preview = None
        download = None
        status = "Loaded from R2"
        try:
            download = published_pdf(drawing)
            preview = render_pdf_page(download, drawing.preferred_page, drawing.page_count, drawing.preview_rotation)
        except ValueError as error:
            status = str(error)
        except RuntimeError:
            status = "The R2 PDF could not be rendered."
        cached = (drawing, status, preview, download)
        if preview is not None:
            st.session_state["drawing_preview"] = cached
    _, status, preview, download = cached
    st.caption(f"Anonymized sheet 1 of 1 · {status}")
    if preview is None:
        st.warning("Anonymized preview unavailable.")
    else:
        st.image(preview, width="stretch", alt=f"{drawing.title} symbols and rating annotations")
    if download:
        st.download_button(
            "Download anonymized SLD PDF", download, drawing.filename, "application/pdf",
            on_click="ignore", width="stretch",
        )


def breaker_requirements(reference, page):
    return [
        {"Feeder or device": row["circuit_label"], "Breaker type": row["values"].get("subtype") or "—",
         "Current": f"{row['values']['current_a']:g} A" if row["values"].get("current_a") is not None else "—",
         "Poles": row["values"].get("pole_label") or "—",
         "Source": row["source"] if row["basis"] == "Source-backed" else "Illustrative MVP assumption"}
        for row in reference["requirements"] if row["device"] == "Circuit breaker"
        and (not row["positions"] or any(position["sheet"] == page for position in row["positions"]))
    ]


def show_evidence_pack(pack, reference, rules):
    st.subheader(pack.drawing.title)
    st.caption(pack.description)
    drawing_col, specification_col, rules_col = st.columns([1, 1.35, 1], border=True, gap="medium")
    with drawing_col:
        st.markdown("#### Anonymized SLD")
        show_pdf(pack)
    with specification_col:
        st.markdown("#### Technical Specification")
        if reference is None:
            st.info("Reference not prepared")
        else:
            st.caption("Requirements for the example. The verified SLD counts record what is drawn.")
            st.table(breaker_requirements(reference, pack.source_pages[0]), hide_index=True,
                     alt="Circuit breaker requirements with feeder, type, current, poles and source.")
    with rules_col:
        st.markdown("#### Validation Rules")
        if rules is None:
            st.info("No validation rules published in Turso for this example.")
        else:
            st.table(rules, hide_index=True, alt="Breaker counting, label, rating and review rules.")


def database_evidence(pack, *keys):
    try:
        return read_records(anonymized_drawings()[pack.drawing.id].id, keys)
    except DatabaseError as error:
        st.error(str(error))
        return {}


ROADMAP = (
    ("Discovery & baseline", 1, 3),
    ("Data & knowledge foundation", 1, 12),
    ("AI benchmarks & feasibility", 2, 9),
    ("MVP & early pilot", 3, 12),
    ("Multimodal AI & engineering knowledge", 6, 20),
    ("Safety, security & governance", 1, 36),
    ("Industrial validation", 10, 24),
    ("Integration & deployment", 12, 28),
    ("Scaling & adoption", 22, 36),
    ("Training & knowledge transfer", 1, 36),
    ("Future AI assessment", 26, 36),
)


def delivery():
    st.subheader("36-month implementation roadmap")
    st.caption("Proposed plan, subject to discovery and stakeholder agreement. Release value through staged milestones.")
    st.info("Deliver early value. Transfer knowledge. Build sustainable AI capability.")
    st.echarts_chart(
        {
            "grid": {"left": 8, "right": 32, "top": 4, "bottom": 24, "containLabel": True},
            "xAxis": {"type": "value", "min": 0, "max": 36, "interval": 6},
            "yAxis": {"type": "category", "inverse": True, "data": [name for name, _, _ in ROADMAP],
                      "axisLabel": {"width": 245, "overflow": "truncate"}},
            "series": [
                {"type": "bar", "stack": "schedule", "silent": True, "itemStyle": {"opacity": 0},
                 "data": [start - 1 for _, start, _ in ROADMAP]},
                {"type": "bar", "stack": "schedule", "barMaxWidth": 13,
                 "data": [
                     {"value": end - start + 1, "tooltip": {"formatter": f"{name} · Months {start}–{end}"}}
                     for name, start, end in ROADMAP
                 ]},
            ],
            "tooltip": {"trigger": "item"},
        },
        height=285,
        alt="Proposed work through month 36. Safety and knowledge transfer run throughout, with an early pilot in year one.",
    )
    for column, (year, activity, milestone) in zip(st.columns(3), (
        ("Year 1 · Discover, Develop & Validate", "Baseline, data, benchmarks and shadow pilot", "Validated pilot prototype"),
        ("Year 2 · Industrialise & Integrate", "Multimodal AI, product data and controlled integration", "Controlled operational AI system"),
        ("Year 3 · Scale, Embed & Sustain", "Extend coverage, monitor and hand over", "Sustainable internal AI capability"),
    )):
        column.markdown(f"**{year}**  \n{activity}  \n**{milestone}**")

    st.subheader("Knowledge Transfer & Adoption")
    st.markdown(
        "1. **Co-design & Pilot Deployment** · Work with engineers and introduce AI through controlled pilots.\n"
        "2. **Training & Knowledge Transfer** · Provide practical training and technical documentation.\n"
        "3. **Continuous Improvement & Long-term Ownership** · Capture feedback and build sustainable internal AI capability."
    )


def show_pilot_plan():
    st.subheader("Project Success Measures")
    st.table([
        {"Dimension": name, "Key measures": measures}
        for name, measures in (
            ("Accuracy", "Precision, recall, F1, BOM errors"),
            ("Efficiency", "Time saved, rework"),
            ("Business Value", "Capacity value, savings, ROI"),
            ("Trust & Safety", "Critical errors, auditability, security"),
            ("Adoption", "Usage, acceptance"),
            ("Knowledge Transfer", "Training, internal capability"),
        )
    ], hide_index=True, alt="Six evaluation dimensions with their key measures.")
    st.caption("Agree baselines and targets with supervisors. Mandatory engineering safety requirements remain acceptance gates.")
    st.subheader("Business Value Calculator")
    show_capacity_calculator()


def show_capacity_calculator():
    st.caption("Illustrative assumptions only — not actual R&B Switchgear business data.")
    first, second, third = st.columns(3)
    monthly = first.number_input("Quotes per month", min_value=0, value=100, step=1)
    manual = second.number_input("Manual hours per quote", min_value=0.0, value=5.0, step=0.5)
    assisted = third.number_input("AI-assisted hours including review", min_value=0.0, value=2.5, step=0.5)
    first, second, third = st.columns(3)
    rate = first.number_input("Engineering cost (£/hour)", min_value=0.0, value=40.0)
    annual_cost = second.number_input("Annual AI operating cost (£)", min_value=0, value=20000, step=1000)
    coverage = third.number_input("AI adoption rate (%)", min_value=0, max_value=100, value=100)

    annual_quotes = monthly * 12 * coverage / 100
    hours = annual_quotes * (manual - assisted)
    value = hours * rate
    net = value - annual_cost
    reduction = f"{(manual - assisted) / manual:.0%}" if manual else "Unavailable"
    first, second, third = st.columns(3)
    first.metric("Annual assisted quotes", f"{annual_quotes:,.0f}")
    second.metric("Time reduction per quote", reduction)
    third.metric("Annual engineering hours released", f"{hours:,.0f}")
    first, second = st.columns(2)
    first.metric("Annual Engineering Capacity Value", f"£{value:,.0f}")
    second.metric("Net Annual Capacity Value", f"£{net:,.0f}")
    st.caption("Annual Capacity Value − AI Operating Cost = Net Annual Capacity Value")
    st.markdown(f"**£{value:,.0f} − £{annual_cost:,.0f} = £{net:,.0f}**")
    st.caption("Capacity value does not necessarily represent direct cash savings. Initial investment is excluded.")

    first, second = st.columns(2)
    initial = first.number_input("Initial investment (£, optional for payback)", min_value=0, value=None, step=1000)
    if initial is not None and net > 0:
        second.metric("Indicative capacity-value payback", f"{initial / net:.2f} years")
    elif initial is not None:
        second.caption("Payback requires positive annual capacity value after operating cost.")


APP_TITLE = "Trustworthy AI for R&B Switchgear"
st.set_page_config(page_title=APP_TITLE, layout="wide")
with st.container(gap="xxsmall"):
    st.title(APP_TITLE)
    st.markdown("### From SLD-to-BOM Exploration to Industrial AI Strategy")
    st.markdown("**Dr Weihua Deng**")
    st.caption("Exploratory Study · Technical Innovation · Business Value · Knowledge Transfer")

destination = st.session_state.pop("breaker-next-tab", None)
if destination:
    st.session_state["workspace_tab"] = destination

active_tab = st.session_state.get("workspace_tab", "1. Project Overview")
if active_tab != st.session_state.get("previous-workspace-tab"):
    strategy_key = {
        "1. Project Overview": "overview-strategy",
        "2. Data Exploration": "data-strategy",
        "3. Technical Approach": "technical-strategy",
        "4. Evidence & Validation": "evidence-strategy",
        BOM_TAB: "bom-strategy",
    }.get(active_tab)
    if strategy_key:
        visit_key = f"{strategy_key}-visit"
        st.session_state[visit_key] = st.session_state.get(visit_key, 0) + 1
    selector_key = {
        "2. Data Exploration": "drawing",
        "3. Technical Approach": "compare_drawing",
        "4. Evidence & Validation": "review_drawing",
        BOM_TAB: "bom_drawing",
    }.get(active_tab)
    if selector_key:
        st.session_state[selector_key] = (st.session_state.get("breaker-bom-example", "")
                                          if destination == BOM_TAB else "")
    st.session_state["previous-workspace-tab"] = active_tab

overview_tab, drawings_tab, compare_tab, review_tab, bom_tab, delivery_tab, pilot_tab, portfolio_tab = st.tabs(
    ["1. Project Overview", "2. Data Exploration", "3. Technical Approach", "4. Evidence & Validation",
     BOM_TAB, ROADMAP_TAB, "7. Success Measures", "8. Relevant Experience"],
    key="workspace_tab", on_change="rerun",
)
with overview_tab:
    overview()

packs = load_evidence_packs()

with drawings_tab:
    data_exploration_strategy()
    drawing_pack = packs.get(example_selector(packs, "drawing"))
    if drawing_pack is None:
        data_engineering_intro()
    elif drawings_tab.open:
        records = database_evidence(drawing_pack, "specification", "breaker_rules")
        show_evidence_pack(drawing_pack, records.get("specification"), records.get("breaker_rules"))

with compare_tab:
    technical_strategy()
    if compare_tab.open:
        selection = st.selectbox(
            "SLD example", ("", *packs, "all"),
            format_func=lambda item: "Select an SLD example" if not item else (
                "All three examples" if item == "all" else packs[item].drawing.title),
            key="compare_drawing", label_visibility="collapsed",
        )
        if selection == "all":
            show_all_comparisons(packs)
        else:
            if selection and st.session_state.get("selected_example") != selection:
                st.session_state["selected_example"] = selection
                st.session_state.pop("drawing_preview", None)
            show_comparison(packs.get(selection))
            if not selection:
                initial_technical_exploration()

with review_tab:
    evidence_validation_strategy()
    if review_tab.open:
        selection = st.selectbox(
            "Engineering example", ("", *packs, "all"),
            format_func=lambda item: "Select an engineering example" if not item else (
                "All three examples" if item == "all" else packs[item].drawing.title),
            key="review_drawing", label_visibility="collapsed",
        )
        if selection == "all":
            show_all_review_checks(packs)
        elif selection:
            if st.session_state.get("selected_example") != selection:
                st.session_state["selected_example"] = selection
                st.session_state.pop("drawing_preview", None)
            show_specification_checks(packs[selection])
        else:
            initial_evidence_validation()

with bom_tab:
    bom_engineering_strategy()
    if bom_tab.open:
        selection = st.selectbox(
            "Engineering example", ("", *packs), label_visibility="collapsed", key="bom_drawing",
            format_func=lambda item: packs[item].drawing.title if item else "Select an engineering example",
        )
        if selection:
            bom_pack = packs[selection]
            st.subheader(bom_pack.drawing.title)
            show_confirmed_bom(bom_pack)
        else:
            initial_bom_automation()

with delivery_tab:
    st.header("Roadmap & Adoption")
    delivery()

with pilot_tab:
    st.header("Success Measures")
    show_pilot_plan()


with portfolio_tab:
    st.header("Relevant Experience & Project Portfolio")
    if portfolio_tab.open:
        show_portfolio()
