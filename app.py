from contextlib import closing
from dataclasses import replace
from io import BytesIO

import streamlit as st

from comparison_ui import show_all_comparisons, show_comparison
from breaker_evidence import BREAKER_RULES
from breaker_review_ui import show_all_review_checks, show_confirmed_bom, show_specification_checks
from estimating import CLASSES, METHODS, TRANSFORMER, comparison, diagram, iou, to_csv
from sld_examples import anonymized_drawings, load_evidence_packs
from sld_r2 import load_original
from sld_turso import DatabaseError, read_records
from reviews import (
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

STRATEGY_DETAILS = {
    "Draft BOM and Quotation": (
        "Engineering Intelligence & Business Value", ("Business Rationale", "Technical Approach", "Trustworthiness", "Adoption"),
        "- Convert confirmed detections into structured breaker records. Python matches type, current, pole evidence "
        "and breaking or residual-current rating against a test price list.\n"
        "- Show an estimator-controlled draft BOM with **illustrative prices**. Separate provisional allowances "
        "from eligible matches.",
        "- Normalise approved catalogues and supplier updates. Match by SKU or manufacturer part number, then filter "
        "by voltage, current, poles, capacity and standards.\n"
        "- Rank feasible alternatives by cost, stock and lead time. Explore **constraint programming or MILP** for "
        "complex configurations and integrate with ERP and quote approval.",
        "**Proposed commercial workflow** · Recognise → Structure requirements → Match products → Validate → "
        "Optimise feasible options → Draft BOM and quotation → Approve",
        "From component recognition to technically valid and commercially viable quotations.",
    ),
}


def technical_strategy():
    st.header("Technical Approach")
    with st.expander("Future Project Strategy", expanded=False):
        st.markdown("### Research-driven Technical Innovation")
        st.markdown(
            ":blue-badge[Technical Approach] :violet-badge[Stakeholder Engagement] "
            ":orange-badge[Accuracy] :green-badge[Trustworthiness]"
        )
        st.markdown(
            "### Future Development\n\n"
            "1. **Research & Academic Collaboration** · Track emerging AI and academic research. "
            "Work with university and industry supervisors.\n"
            "2. **Advanced Vision & Document Understanding** · Investigate VLMs (GPT Vision, Gemini), "
            "detectors (YOLO, DETR, Grounding DINO) and OCR (CRNN, TrOCR, PaddleOCR).\n"
            "3. **Complex Drawing & Topology Understanding** · Extend to diverse symbols, CAD and vector parsing, "
            "symbol–label association and graph-based connectivity.\n"
            "4. **Model Optimisation & Benchmarking** · Test fine-tuning, transfer learning, active learning "
            "and hyperparameter optimisation against systematic benchmarks.\n"
            "5. **Secure & Model-agnostic AI Architecture** · Combine interchangeable methods and protect "
            "customer data with approved enterprise APIs, redaction and controlled access."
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
        "- Circuit breaker detection and localisation\n"
        "- Breaker type, rated current and label association\n"
        "- Detailed quantitative comparison of **GPT Vision vs. YOLO + OCR**\n"
        "- Benchmarking against manually verified references\n"
        "- Identification of limitations and research opportunities"
    )


def evidence_validation_strategy():
    st.header("Evidence & Validation")
    with st.expander("Future Project Strategy", expanded=False):
        st.markdown("### Trustworthy AI & Explainable Decision-making")
        st.markdown(
            ":blue-badge[Technical Approach] :orange-badge[Accuracy] :green-badge[Trustworthiness] "
            ":violet-badge[Stakeholder Engagement] :violet-badge[Adoption]"
        )
        st.markdown(
            "### Future Development\n\n"
            "1. **Confidence Calibration & Uncertainty** · Calibrate confidence against engineer-validated "
            "ground truth and set thresholds for review.\n"
            "2. **Engineering Knowledge & Rule Base** · Work with electrical engineers and estimators "
            "to version engineering constraints and acceptance criteria.\n"
            "3. **Evidence Fusion & Explainable Reasoning** · Investigate **Evidential Reasoning (ER)** "
            "and **Belief Rule Base (BRB)** to combine evidence, encode expert knowledge and explain "
            "uncertainty. Mandatory safety rules remain binding.\n"
            "4. **Cross-document Validation & AI Assurance** · Detect contradictions, missing attributes "
            "and unsupported claims. Test accuracy, robustness and failure modes.\n"
            "5. **Human Oversight, AI Safety & Cybersecurity** · Design risk-based review, secure approvals, "
            "role-based access and auditable decision records."
        )


def initial_evidence_validation():
    st.subheader("Initial Evidence Validation")
    st.write("Evidence-based verification and human review before BOM generation.")
    st.markdown(
        "1. **Evidence Traceability** · Inspect the drawing symbol and linked label where available.\n"
        "2. **Cross-document Validation** · Compare extracted breaker type and current with the technical specification.\n"
        "3. **Domain Rule Validation** · Use Python checks to assess location, label evidence and rated current.\n"
        "4. **Discrepancy & Uncertainty Flagging** · Highlight conflicts, missing evidence and unmatched candidates.\n"
        "5. **Human-in-the-loop Review** · The estimator selects an extraction source, records notes and flags issues.\n"
        "6. **Controlled BOM Generation** · Only confirmed breakers proceed to the draft BOM."
    )


def show_strategy_details(title):
    topic, tags, current, future, framework, takeaway = STRATEGY_DETAILS[title]
    colours = {
        "Technical Approach": "blue", "Stakeholder Engagement": "violet", "Trustworthiness": "green",
        "Accuracy": "orange", "Implementation Roadmap": "blue", "Business Rationale": "orange", "Adoption": "violet",
    }
    with st.expander(f"Strategy & Next Steps — {topic}", expanded=False):
        st.markdown("**Strategic Focus** · " + " ".join(f":{colours[tag]}-badge[{tag}]" for tag in tags))
        left, right = st.columns(2)
        left.markdown(f"**Current Design Approach**\n\n{current}")
        right.markdown(f"**Future Development**\n\n{future}")
        st.markdown(framework)
        st.info(takeaway)
        with st.expander("Catalogue matching, optimisation and adoption"):
            st.markdown(
                "- **Exact → Attributes → Selection** · Resolve SKU first, filter by engineering requirements, "
                "then compare eligible alternatives. Research semantic matching for inconsistent descriptions and "
                "validate every proposed match.\n"
                "- **Complex configurations** · Apply constraint programming, mixed-integer linear programming "
                "or multi-objective optimisation after enforcing safety and compatibility constraints.\n"
                "- **Trust and adoption** · Approved catalogues, versioned pricing and traceable calculations. "
                "Co-design editable BOMs and approval with estimators in existing business systems."
            )


def page_heading(title):
    st.header(title)
    show_strategy_details(title)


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
    with st.expander("Future Project Strategy", expanded=False):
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
            "4. Sustainable and reusable industrial AI capabilities.\n"
            "5. **Explore wider AI applications across engineering, manufacturing and asset maintenance.**"
        )
        challenges.markdown(
            "**Key Challenges**\n\n"
            "1. Diverse and complex engineering documents.\n"
            "2. Accurate symbol, attribute and topology recognition.\n"
            "3. Conflicting evidence, uncertainty and engineering constraints.\n"
            "4. Cybersecurity, system integration and user adoption."
        )
        st.markdown("**Strategic Direction**")
        st.markdown("**SLD-to-BOM → Reusable AI Capabilities → Wider AI Adoption**")

    st.markdown(
        "**Exploratory study objectives**\n\n"
        "- Locate devices and read their labels.\n"
        "- Compare extraction methods and check the results against technical requirements.\n"
        "- Present source evidence for estimator review before draft BOM preparation."
    )
    st.markdown("**Selected examples** · 415 V Main Switchboard · Indoor Lighting Panel · 250 V DC Distribution Board")


def data_exploration_strategy():
    st.header("Data Exploration")
    with st.expander("Future Project Strategy", expanded=False):
        st.markdown(
            "**Strategic Focus** · :blue-badge[Technical Approach] :violet-badge[Stakeholder Engagement] "
            ":green-badge[Trustworthiness] :orange-badge[Accuracy]"
        )
        preparation, governance = st.columns(2)
        preparation.markdown(
            "1. **Data Diversity & Complexity** · Build representative DWG, DXF, vector/scanned PDF and image datasets.\n"
            "2. **Automated Data Preparation** · Test deskewing, denoising, contrast, adaptive thresholding and tiling.\n"
            "3. **Ground Truth & Data Quality** · Validate symbols, attributes, linked labels, connectivity and BOMs."
        )
        governance.markdown(
            "4. **Domain Knowledge & Rules** · Version engineering constraints and acceptance criteria.\n"
            "5. **Scalable Data Architecture** · Link document versions and structured evidence with stable IDs and checksums.\n"
            "6. **Data Governance & Cybersecurity** · Plan least privilege, RBAC, encryption, secrets management, "
            "credential rotation and audit logging."
        )
        st.markdown("**Acquire → Classify → Preprocess → Annotate → Validate → Store**")
        st.caption("Co-design datasets, annotation standards and validation criteria with estimators and electrical engineers.")
        st.info("Reliable AI starts with reliable, secure and representative engineering data.")


def data_engineering_intro():
    st.subheader("Exploratory Data Engineering")
    sources, protection = st.columns(2)
    sources.markdown("**Data Sources**  \nThree selected engineering examples.  \n**SLDs · Specifications · Domain Rules**")
    protection.markdown(
        "**Data Protection**  \nDemo sheets retain the circuit area and omit source margins with company identifiers, "
        "title blocks and stamps.  \n**Anonymisation · Confidentiality**"
    )
    storage, access = st.columns(2)
    storage.markdown(
        "**Data Preparation & Storage**  \nCrop and rebuild the first sheets, then separate document files from structured data.  \n"
        "**Cloudflare R2 — Raw Documents** (anonymised PDFs) · **Turso — Structured Records**"
    )
    access.markdown(
        "**Secure Access**  \nCredential-based authentication using application secrets kept outside the UI.  \n"
        "**R2 Access Keys · Turso Auth Tokens**"
    )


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
    if cached is None or cached[0] != drawing:
        result = load_original(drawing)
        preview = None
        download = result.content
        status = result.status
        try:
            if result.content is not None:
                preview = render_pdf_page(
                    result.content, drawing.preferred_page, drawing.page_count, drawing.preview_rotation,
                )
        except (ValueError, RuntimeError):
            pass
        cached = st.session_state["drawing_preview"] = (drawing, status, preview, download)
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


def show_evidence_pack(pack, reference):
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
        st.table(BREAKER_RULES, hide_index=True, alt="Breaker counting, label, rating and review rules.")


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
                      "axisLabel": {"width": 185, "overflow": "truncate"}},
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

    stakeholders, transfer = st.columns([1.2, 1])
    with stakeholders:
        st.subheader("Stakeholder engagement")
        st.table([
            {"Stakeholder": role, "Responsibility": duty}
            for role, duty in (
                ("Estimators", "Co-design and usability"),
                ("Electrical engineers", "Validation rules and technical approval"),
                ("IT / Digital", "Security, integration and deployment"),
                ("Finance", "Pricing controls and ROI"),
                ("Procurement", "Catalogue and supplier availability"),
                ("Senior leadership", "Priorities, resources and outcomes"),
                ("University of Salford", "Research, validation and KTP training"),
            )
        ], hide_index=True, alt="Responsibilities across R&B Switchgear and the University of Salford.")
    with transfer:
        st.subheader("Knowledge transfer & adoption")
        st.markdown("**From day one**  \nCo-design → Co-development → Training → Documentation → Internal ownership")
        st.caption("Pair with internal staff. Maintain model cards, user guides and runbooks. Use feedback and monitoring to guide updates.")
        with st.expander("Programme controls"):
            st.write("Agree milestones and acceptance criteria. Review risks, dependencies and feedback at regular progress reviews. "
                     "Control scope and releases. Plan professional development and KTP training.")
        with st.expander("Beyond SLD-to-BOM: Future AI Opportunities"):
            st.markdown("**SLD-to-BOM → Reusable vision, NLP, data and governance → Candidate applications**")
            st.markdown(
                "- **Near term** · Tender analysis, design assistance, engineering knowledge assistant\n"
                "- **Longer term** · Quality inspection, production scheduling, inventory optimisation and predictive maintenance where data supports it"
            )
            st.caption("Prioritise by value, feasibility, data and organisational readiness, cost, risk and reuse. "
                       "Any new use case requires separate approval and scope.")


def show_pilot_plan():
    st.table([
        {"Dimension": dimension, "Key measures": measures}
        for dimension, measures in (
            ("Business value", "Estimation time, turnaround, capacity, throughput, rework and ROI"),
            ("Technical accuracy", "Detection precision, recall and F1, label association, product match, BOM and quote accuracy"),
            ("Trustworthiness", "Critical errors, traceability, conflict and missing-data detection, auditability"),
            ("Adoption", "Eligible usage, satisfaction, engineering acceptance and correction time"),
            ("Knowledge transfer", "Staff competency, documentation, internal ownership and maintenance"),
        )
    ], hide_index=True, alt="Five dimensions for evaluating the pilot from business outcomes to internal ownership.")
    st.markdown("**Baseline → Pilot → Measure → Improve → Scale**")
    st.caption("Compare manual and assisted work on unseen, engineer-validated packs. Measure modules and final outputs. Include human review and corrections.")
    st.info("Measure business outcomes, not just model accuracy.")
    with st.expander("Illustrative business value calculator"):
        show_capacity_calculator()
    with st.expander("Pilot acceptance and continuous improvement"):
        st.write("Agree time, quality and adoption criteria after measuring the baseline. Require approval for safety-critical decisions. "
                 "Scale with evidence and approval. Monitor performance, collect feedback and regression-test controlled updates.")
    st.markdown(
        "**Deliver measurable business value through a focused AI application, establish trustworthy and "
        "reusable AI capabilities, and embed sustainable digital innovation within R&B Switchgear.**"
    )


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


st.set_page_config(page_title="R&B Switchgear | SLD to BOM", layout="wide")
st.title("SLD to BOM")
st.caption("R&B Switchgear | Estimator workspace | Phase 1 demo")

destination = st.session_state.pop("breaker-next-tab", None)
if destination:
    st.session_state["workspace_tab"] = destination

active_tab = st.session_state.get("workspace_tab", "1. Project Overview")
if active_tab != st.session_state.get("previous-workspace-tab"):
    selector_key = {
        "2. Data Exploration": "drawing",
        "3. Technical Approach": "compare_drawing",
        "4. Evidence & Validation": "review_drawing",
    }.get(active_tab)
    if selector_key:
        st.session_state[selector_key] = ""
    st.session_state["previous-workspace-tab"] = active_tab

overview_tab, drawings_tab, compare_tab, review_tab, bom_tab, delivery_tab, pilot_tab = st.tabs(
    ["1. Project Overview", "2. Data Exploration", "3. Technical Approach", "4. Evidence & Validation",
     "5. Draft BOM and Quotation", "6. Delivery & Adoption", "7. Pilot Measures"],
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
        records = database_evidence(drawing_pack, "specification")
        show_evidence_pack(drawing_pack, records.get("specification"))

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
    page_heading("Draft BOM and Quotation")
    if bom_tab.open:
        bom_pack = packs.get(st.session_state.get("breaker-bom-example"))
        if bom_pack:
            st.subheader(bom_pack.drawing.title)
            show_confirmed_bom(bom_pack)
        else:
            st.caption("Confirm passing breakers in Review Evidence to open the draft BOM for that example.")

with delivery_tab:
    st.header("Delivery & Adoption")
    delivery()

with pilot_tab:
    st.header("Pilot Measures")
    show_pilot_plan()
