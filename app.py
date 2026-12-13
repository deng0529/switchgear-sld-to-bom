from contextlib import closing
from dataclasses import replace
from io import BytesIO

import streamlit as st
from PIL import Image

from switchgear.offline_snapshot import snapshot_path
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

def future_strategy(key, content, *, tags):
    if st.button("**Future Project Strategy**", key=key, width="content"):
        st.dialog(f"Future Project Strategy ({tags})", width="large")(content)()


def strategy_panels(*panels):
    for column, (title, body) in zip(st.columns(len(panels), gap="medium", border=True), panels, strict=True):
        column.markdown(f"### {title}\n\n{body}")


def strategy_summary(text):
    st.info(f"**Strategy Summary**\n\n{text}")


def research_strategy(title, strategy, resources, summary):
    strategy_panels((title, strategy), ("Research & Technology Resources", resources))
    strategy_summary(summary)


def technical_strategy():
    research_strategy(
        "Research-driven Technical Innovation",
        "1. **Advanced AI Research** · Benchmark VLMs, object detectors and OCR with academic partners.\n"
        "2. **Complex Drawing Understanding** · Parse CAD and vector PDFs, link symbols to labels and model topology.\n"
        "3. **Model Optimisation & Benchmarking** · Fine-tuning, transfer learning, active learning and systematic evaluation.\n"
        "4. **Secure & Modular Architecture** · Hybrid methods, replaceable models and secure integration.",
        "**Top 3 Journals**\n\n"
        "1. [IEEE Transactions on Pattern Analysis and Machine Intelligence](https://www.computer.org/csdl/journal/tp)\n"
        "2. [International Journal of Computer Vision](https://link.springer.com/journal/11263)\n"
        "3. [Pattern Recognition](https://www.sciencedirect.com/journal/pattern-recognition)\n\n"
        "**Top 2 Conferences**\n\n"
        "1. [IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)](https://cvpr.thecvf.com/)\n"
        "2. [International Conference on Document Analysis and Recognition (ICDAR)](https://www.icdar.org/about/)\n\n"
        "**Technology Platforms**  \n"
        '[arXiv](https://arxiv.org/list/cs.CV/recent "arXiv Computer Vision and Pattern Recognition") · '
        '[Hugging Face](https://huggingface.co/papers "Hugging Face Daily Papers") · '
        "[GitHub](https://github.com/)",
        "I would follow the latest research in computer vision and multimodal AI through leading journals, conferences and technology platforms. "
        "I would evaluate, combine and optimise different methods to improve the accuracy and efficiency of engineering drawing interpretation.",
    )


def initial_technical_exploration():
    st.markdown("### Initial Technical Exploration")
    methods = (
        ("blue", "GPT Vision", "Reads drawings and extracts attributes."),
        ("green", "Fine-tuned YOLO", "Detects electrical symbols."),
        ("violet", "Fine-tuned YOLO + RapidOCR", "Detects symbols and reads nearby labels."),
        ("orange", "Tuned Grounding DINO", "Finds symbols using text prompts."),
    )
    card, focus = st.columns([3, 2], gap="medium")
    with card, st.container(border=True, gap="small"):
        st.markdown("**Methods Investigated**")
        for row in (methods[:2], methods[2:]):
            for column, (colour, method, description) in zip(st.columns(2, gap="small"), row):
                column.markdown(f":{colour}[**{method}**]  \n{description}")

    focus.markdown(
        "**Experimental Focus**\n\n"
        "- I extracted a small set of circuit breaker attributes.\n"
        "- I compared GPT Vision with YOLO + RapidOCR.\n"
        "- I checked both methods against reference values I verified by hand."
    )


def evidence_validation_strategy():
    research_strategy(
        "Trustworthy AI & Explainable Decision-making",
        "1. **Confidence Calibration & Uncertainty** · Engineer-validated confidence, review thresholds and robustness.\n"
        "2. **Engineering Knowledge & Rules** · Expert knowledge, engineering constraints and cross-document checks.\n"
        "3. **ER & BRB Reasoning** · Investigate evidence fusion and explainable decisions under uncertainty.\n"
        "4. **AI Safety & Cybersecurity** · Mandatory safety checks, human oversight, secure access and auditability.",
        "**Top 3 Journals**\n\n"
        "1. [Nature Machine Intelligence](https://www.nature.com/natmachintell/)\n"
        "2. [Reliability Engineering & System Safety](https://www.sciencedirect.com/journal/reliability-engineering-and-system-safety)\n"
        "3. [IEEE Transactions on Dependable and Secure Computing](https://www.computer.org/csdl/journal/tq)\n\n"
        "**Top 2 Conferences**\n\n"
        "1. [IEEE Conference on Secure and Trustworthy Machine Learning (SaTML)](https://satml.org/)\n"
        "2. [IEEE Symposium on Security and Privacy (S&P)](https://www.ieee-security.org/TC/SP-Index.html)\n\n"
        "**Technology Platforms**  \n"
        '[AISI](https://www.aisi.gov.uk/ "UK AI Security Institute") · '
        '[NIST](https://www.nist.gov/itl/ai-risk-management-framework "NIST AI Risk Management Framework") · '
        '[NCSC](https://www.ncsc.gov.uk/ "UK National Cyber Security Centre") · '
        '[OWASP](https://genai.owasp.org/ "OWASP GenAI Security Project")',
        "I would explore explainable AI, uncertainty modelling and evidence-based reasoning to improve trustworthiness. "
        "I would also follow the latest research and industry guidance on AI safety and cybersecurity, while keeping engineering rules and human oversight at the centre.",
    )


def initial_evidence_validation():
    st.subheader("Initial Evidence Validation")
    st.markdown(
        "1. **Specification & Engineering Rule Checks** · Compare breaker type and current with requirements.\n"
        "2. **Evidence Traceability & Conflict Detection** · Inspect the symbol and label and flag discrepancies.\n"
        "3. **Estimator Review & Confirmation** · Confirm passing breakers before preparing the BOM."
    )


def bom_engineering_strategy():
    research_strategy(
        "Engineering Intelligence & Business Value",
        "1. **Intelligent Product Matching** · Approved catalogues and compatible alternatives.\n"
        "2. **Constraint-based Optimisation** · Research MILP and constraint programming for commercial objectives within mandatory engineering constraints.\n"
        "3. **Dynamic Costing & ERP Integration** · Supplier prices, availability, lead times and business systems.\n"
        "4. **Trustworthy & Secure Quotation** · Pricing accuracy, traceability, secure access, stakeholder involvement and human approval.",
        "**Top 3 Journals**\n\n"
        "1. [Engineering Applications of Artificial Intelligence](https://www.sciencedirect.com/journal/engineering-applications-of-artificial-intelligence)\n"
        "2. [IEEE Transactions on Industrial Informatics](https://www.ieee-ies.org/pubs/transactions-on-industrial-informatics)\n"
        "3. [European Journal of Operational Research](https://www.sciencedirect.com/journal/european-journal-of-operational-research)\n\n"
        "**Top 2 Conferences**\n\n"
        "1. [IEEE International Conference on Automation Science and Engineering (CASE)](https://www.ieee-ras.org/conferences-workshops/fully-sponsored/case/)\n"
        "2. [International Conference on Principles and Practice of Constraint Programming (CP)](https://a4cp.org/events/cp-conference-series/)\n\n"
        "**Technology Platforms**  \n"
        '[INFORMS](https://www.informs.org/ "Institute for Operations Research and the Management Sciences") · '
        '[OR-Tools](https://developers.google.com/optimization "Google OR-Tools") · '
        '[Gurobi](https://www.gurobi.com/ "Gurobi Optimizer") · '
        '[NCSC](https://www.ncsc.gov.uk/collection/guidelines-secure-ai-system-development/about-this-document "NCSC Guidelines for Secure AI System Development")',
        "I would explore industrial AI and constraint-based optimisation through academic research and technology platforms. "
        "The aim is to improve product selection, costing and system integration, and turn AI recognition results into accurate, secure and commercially viable quotations.",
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


def overview_strategy():
    strategy_panels(
        ("R&D Scope",
         "1. Data Engineering\n"
         "2. Computer Vision & Multimodal AI\n"
         "3. Trustworthy AI & Cybersecurity\n"
         "4. Engineering Intelligence & Optimisation"),
        ("Project Objectives",
         "1. Automated SLD-to-BOM & Quotation\n"
         "2. Accurate, Safe & Secure AI\n"
         "3. Efficiency & Business Value\n"
         "4. Sustainable AI Capabilities"),
        ("Key Challenges",
         "1. Data Diversity & Complexity\n"
         "2. Recognition & Interpretation Accuracy\n"
         "3. Uncertainty, Safety & Security\n"
         "4. System Integration & Adoption"),
    )
    st.markdown("**Strategic Direction** · SLD-to-BOM → Reusable AI Capabilities → Wider AI Adoption")
    strategy_summary(
        "The project brings together data engineering, computer vision, trustworthy AI and engineering optimisation. "
        "The aim is to deliver a reliable AI system, create measurable business value and build long-term AI capabilities for R&B."
    )


def overview():
    st.header("Project Overview")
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
    research_strategy(
        "Industrial Data Engineering",
        "1. **Data Diversity & Preparation** · CAD, PDFs, images and automated preprocessing.\n"
        "2. **Ground Truth & Data Quality** · Representative datasets and engineer-validated annotations.\n"
        "3. **Data & Knowledge Architecture** · Scalable storage, engineering knowledge and versioning.\n"
        "4. **Data Governance & Cybersecurity** · Traceability, access control, encryption and secure credentials.",
        "**Top 3 Journals**\n\n"
        "1. [IEEE Transactions on Knowledge and Data Engineering](https://www.computer.org/csdl/journal/tk)\n"
        "2. [The VLDB Journal](https://link.springer.com/journal/778)\n"
        "3. [Advanced Engineering Informatics](https://www.sciencedirect.com/journal/advanced-engineering-informatics)\n\n"
        "**Top 2 Conferences**\n\n"
        "1. [IEEE International Conference on Data Engineering (ICDE)](https://tc.computer.org/tcde/icde-steering-committee/)\n"
        "2. [ACM SIGMOD International Conference on Management of Data](https://sigmod.org/)\n\n"
        "**Technology Platforms**  \n"
        '[Hugging Face](https://huggingface.co/datasets "Hugging Face Datasets") · '
        '[Apache](https://apache.org/ "Apache Software Foundation") · '
        '[CVAT](https://www.cvat.ai/ "Computer Vision Annotation Tool") · '
        '[NCSC](https://www.ncsc.gov.uk/ "UK National Cyber Security Centre")',
        "I would work closely with engineers to build representative, high-quality and secure datasets. "
        "I would explore advanced data engineering methods through academic research and technology platforms to build a reliable data foundation for AI development.",
    )


def data_engineering_intro():
    with st.container(border=True, gap="small"):
        sources, protection = st.columns(2, gap="small")
        sources.markdown("**Data Sources**  \nI used single-line diagrams, specifications and engineering rules.")
        protection.markdown("**Data Protection**  \nI anonymised the drawings to protect confidential information.")
        storage, access = st.columns(2, gap="small")
        storage.markdown("**Data Preparation & Storage**  \nI stored drawings in Cloudflare R2 and structured records in Turso.")
        access.markdown("**Secure Access**  \nI used access keys and authentication tokens to control access.")


def render_pdf_page(content, page, page_count, rotation=0):
    import pypdfium2

    with closing(pypdfium2.PdfDocument(content)) as document:
        if len(document) != page_count or not 1 <= page <= len(document):
            raise ValueError("The configured page is invalid for this PDF.")
        with closing(document[page - 1]) as pdf_page, closing(pdf_page.render(scale=2, rotation=rotation)) as bitmap:
            output = BytesIO()
            with bitmap.to_pil() as image:
                image.thumbnail((1200, 540))
                image.save(output, format="PNG")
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
    loaded_status = "Loaded from local snapshot" if snapshot_path() else "Loaded from R2"
    cached = st.session_state.get("drawing_preview")
    if cached is None or cached[0] != drawing or cached[1] != loaded_status:
        preview = None
        status = loaded_status
        try:
            preview = render_pdf_page(published_pdf(drawing), drawing.preferred_page,
                                      drawing.page_count, drawing.preview_rotation)
        except ValueError as error:
            status = str(error)
        except RuntimeError:
            status = "The PDF could not be rendered."
        cached = (drawing, status, preview)
        if preview is not None:
            st.session_state["drawing_preview"] = cached
    _, status, preview = cached[:3]
    st.caption(f"Anonymized sheet 1 of 1 · {status}")
    if preview is None:
        st.warning("Anonymized preview unavailable.")
    else:
        with Image.open(BytesIO(preview)) as image:
            width = min(262, max(1, round(image.width * 122 / image.height)))
        st.image(preview, width=width, alt=f"{drawing.title} symbols and rating annotations")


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
    drawing_col, specification_col, rules_col = st.columns([1, 1.35, 1], border=True, gap="small")
    with drawing_col:
        st.markdown("**Anonymized SLD**")
        show_pdf(pack)
    with specification_col:
        st.markdown("**Technical Specification**")
        if reference is None:
            st.info("Reference not prepared")
        else:
            st.dataframe(breaker_requirements(reference, pack.source_pages[0]), height=148, hide_index=True,
                         alt="Circuit breaker requirements with feeder, type, current, poles and source.")
    with rules_col:
        st.markdown("**Validation Rules**")
        if rules is None:
            st.info("No validation rules published in Turso for this example.")
        else:
            st.dataframe(rules, height=148, hide_index=True, alt="Breaker counting, label, rating and review rules.")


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
    timeline, notes = st.columns([3, 2], gap="medium")
    timeline.caption("Proposed 36-month roadmap, subject to discovery and stakeholder agreement.")
    timeline.echarts_chart(
        {
            "grid": {"left": 8, "right": 24, "top": 4, "bottom": 12, "containLabel": True},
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
        height=240,
        alt="Proposed work through month 36. Safety and knowledge transfer run throughout, with an early pilot in year one.",
    )
    notes.markdown(
        "**Year 1 · Discover, Develop & Validate**  \n"
        "We build and test a prototype with engineers.  \n"
        "**Year 2 · Industrialise & Integrate**  \n"
        "We integrate AI into a controlled engineering workflow.  \n"
        "**Year 3 · Scale, Embed & Sustain**  \n"
        "We expand coverage and hand over to engineers.\n\n"
        "**Knowledge Transfer & Adoption**\n\n"
        "- **Co-design & Pilot Deployment** · We design and run pilots with engineers.\n"
        "- **Training & Documentation** · We train staff and document how the system works.\n"
        "- **Continuous Improvement & Ownership** · The team uses feedback to improve the system."
    )


def show_pilot_plan():
    measures, calculator = st.columns([2, 3], gap="medium")
    with measures:
        st.subheader("Project Success Measures")
        st.markdown(
            "**Accuracy** · Precision, recall, F1, BOM errors  \n"
            "**Efficiency** · Time saved, rework  \n"
            "**Business Value** · Capacity value, savings, ROI  \n"
            "**Trust & Safety** · Critical errors, auditability, security  \n"
            "**Adoption** · Usage, acceptance  \n"
            "**Knowledge Transfer** · Training, internal capability"
        )
        st.markdown("We’ll agree baselines and targets with suppliers, and accept only solutions that meet mandatory engineering safety requirements.")

    with calculator:
        st.subheader("Business Value Calculator")
        show_capacity_calculator()


def show_capacity_calculator():
    st.markdown(
        "**Illustrative example**\n\n"
        "- We handle 100 quotes a month in this example.\n"
        "- Halving the time per quote frees 3,000 engineering hours a year.\n"
        "- After £20,000 in annual AI costs, that capacity is worth £100,000 a year."
    )
    with st.container(gap="xxsmall"):
        first, second, third = st.columns(3)
        monthly = first.number_input("Quotes per month", min_value=0, value=100, step=1)
        manual = second.number_input("Manual hours per quote", min_value=0.0, value=5.0, step=0.5)
        assisted = third.number_input("AI hours per quote (with review)", min_value=0.0, value=2.5, step=0.5)
        first, second, third = st.columns(3)
        rate = first.number_input("Engineering cost (£/hour)", min_value=0.0, value=40.0)
        annual_cost = second.number_input("Annual AI operating cost (£)", min_value=0, value=20000, step=1000)
        coverage = third.number_input("AI adoption rate (%)", min_value=0, max_value=100, value=100)

    annual_quotes = monthly * 12 * coverage / 100
    hours = annual_quotes * (manual - assisted)
    value = hours * rate
    net = value - annual_cost
    reduction = f"{(manual - assisted) / manual:.0%}" if manual else "Unavailable"
    st.markdown(
        f"**£{net:,.0f} net annual capacity value** ( £{value:,.0f} − £{annual_cost:,.0f} )  \n"
        f"{annual_quotes:,.0f} assisted quotes/year · {reduction} time reduction · {hours:,.0f} engineering hours/year"
    )


APP_TITLE = "Trustworthy AI for R&B Switchgear"
st.set_page_config(page_title=APP_TITLE, layout="wide")
with st.container(gap="xxsmall"):
    st.title(APP_TITLE)
    st.markdown("### From SLD-to-BOM Exploration to Industrial AI Strategy")
    st.markdown("**Dr Weihua Deng**")
    st.caption("Offline demo · Read-only snapshot. Use online mode to save approvals." if snapshot_path()
               else "Exploratory Study · Technical Innovation · Business Value · Knowledge Transfer")

destination = st.session_state.pop("breaker-next-tab", None)
if destination:
    st.session_state["workspace_tab"] = destination

active_tab = st.session_state.get("workspace_tab", "1. Project Overview")
if active_tab != st.session_state.get("previous-workspace-tab"):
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
    future_strategy(
        "overview-strategy", overview_strategy,
        tags=":orange-badge[Business Rationale] · :blue-badge[Technical Approach] · "
             ":green-badge[Trustworthiness] · :violet-badge[Adoption]",
    )

packs = load_evidence_packs()

with drawings_tab:
    if not st.session_state.get("drawing"):
        st.header("Initial Data Engineering Exploration")
        data_engineering_intro()
    drawing_pack = packs.get(example_selector(packs, "drawing"))
    if drawing_pack is not None and drawings_tab.open:
        records = database_evidence(drawing_pack, "specification", "breaker_rules")
        show_evidence_pack(drawing_pack, records.get("specification"), records.get("breaker_rules"))
    future_strategy(
        "data-strategy", data_exploration_strategy,
        tags=":blue-badge[Technical Approach] · :violet-badge[Stakeholder Engagement] · "
             ":green-badge[Trustworthiness] · :orange-badge[Accuracy]",
    )

with compare_tab:
    if compare_tab.open:
        if not st.session_state.get("compare_drawing"):
            initial_technical_exploration()
        selection = st.selectbox(
            "SLD example", ("", *packs, "all"),
            format_func=lambda item: "Select an SLD example" if not item else (
                "All three examples" if item == "all" else packs[item].drawing.title),
            key="compare_drawing", label_visibility="collapsed",
        )
        if selection == "all":
            show_all_comparisons(packs)
        elif selection:
            if st.session_state.get("selected_example") != selection:
                st.session_state["selected_example"] = selection
                st.session_state.pop("drawing_preview", None)
            show_comparison(packs[selection])
    future_strategy(
        "technical-strategy", technical_strategy,
        tags=":blue-badge[Technical Approach] · :violet-badge[Stakeholder Engagement] · "
             ":orange-badge[Accuracy] · :green-badge[Trustworthiness]",
    )

with review_tab:
    if review_tab.open:
        if not st.session_state.get("review_drawing"):
            initial_evidence_validation()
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
    future_strategy(
        "evidence-strategy", evidence_validation_strategy,
        tags=":blue-badge[Technical Approach] · :orange-badge[Accuracy] · :green-badge[Trustworthiness] · "
             ":violet-badge[Stakeholder Engagement] · :violet-badge[Adoption]",
    )

with bom_tab, st.container(gap="xxsmall"):
    if bom_tab.open:
        if not st.session_state.get("bom_drawing"):
            initial_bom_automation()
        selection = st.selectbox(
            "Engineering example", ("", *packs), label_visibility="collapsed", key="bom_drawing",
            format_func=lambda item: packs[item].drawing.title if item else "Select an engineering example",
        )
        if selection:
            show_confirmed_bom(packs[selection])
    future_strategy(
        "bom-strategy", bom_engineering_strategy,
        tags=":orange-badge[Business Rationale] · :blue-badge[Technical Approach] · :orange-badge[Accuracy] · "
             ":green-badge[Trustworthiness] · :violet-badge[Stakeholder Engagement] · :violet-badge[Adoption]",
    )

with delivery_tab:
    delivery()

with pilot_tab:
    show_pilot_plan()


with portfolio_tab:
    st.header("Relevant Experience & Project Portfolio")
    if portfolio_tab.open:
        show_portfolio()
