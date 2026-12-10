"""Estimator review against the selected sheet's specification."""
from datetime import datetime, timezone
from collections import Counter
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from io import BytesIO
from uuid import uuid4

from PIL import Image, ImageDraw
import streamlit as st

from breaker_evidence import (amperes, candidates_from_run, current_label, match_records,
                              subtype, targets_from_records)
from comparison_ui import published_pdf, render_grouped_bars, render_published_sheet
from estimating import to_csv
from sld_examples import BREAKER_PRICE_GROUPS, anonymized_drawings
from sld_turso import DatabaseError, encode, publish, read_records

METHODS = {"gpt": ("GPT Vision", "gpt_breaker_v1"), "ocr": ("Fine-tuned YOLO + OCR", "yolo_ocr")}


def checked_requirements(specification, page):
    return {str(i): row for i, row in enumerate(specification.get("requirements", []))
            if row["device"] == "Circuit breaker" and any(p["sheet"] == page for p in row["positions"])}


def spec_values(requirement):
    if not requirement:
        return None, None
    values = requirement["values"]
    return subtype(values.get("subtype")), amperes(values.get("current_a"))


def automatic_link(requirements, page, candidate, target):
    names = {(candidate.get("tag") or "").strip().casefold()}
    if target:
        names.add(target["location"].strip().casefold())
    matches = [key for key, row in requirements.items() if any(
        p["sheet"] == page and p["circuit"].strip().casefold() in names for p in row["positions"])]
    return matches[0] if len(matches) == 1 else None


def specification_comparison(candidate, requirement, link_resolved):
    expected_type, expected_current = spec_values(requirement)
    source = "No specification linked"
    if requirement:
        source = requirement["source"] if requirement["basis"] == "Source-backed" else "Illustrative MVP assumption"
    comparisons = []
    for field, observed, required, format_value in (
        ("Breaker type", candidate["type"], expected_type, str),
        ("Rated current", candidate["current"], expected_current, current_label),
    ):
        if not link_resolved or observed is None or required is None:
            status, reason = "Cannot check", "Resolve the feeder link or complete the missing value."
        elif candidate.get("label_review"):
            status, reason = "Needs review", "The associated label or rating is uncertain."
        elif observed == required:
            status, reason = "Matches requirement", "The normalized values agree."
        else:
            status, reason = "Discrepancy", "The normalized values differ."
        comparisons.append({"Field": field, "Extracted": format_value(observed) if observed is not None else "Not extracted",
                            "Required": format_value(required) if required is not None else "Not specified",
                            "Source": source, "Result": status, "Reason": reason})
    return comparisons


def validation_checks(candidate, target, matched_target, automatic_spec, selected_spec, competing):
    labelled = bool(candidate.get("label")) and not candidate.get("label_review")
    return [
        {"Rule": "One breaker assembly per location", "Result": "Pass" if target and not competing else "Needs review",
         "Evidence": ("Another candidate points to this location." if competing else
                      "One candidate is matched to this breaker location." if target else "Resolve the symbol location.")},
        {"Rule": "Link the requirement by its own feeder or tag",
         "Result": "Pass" if target and selected_spec is not None and selected_spec == automatic_spec else "Needs review",
         "Evidence": ("The selected row matches the feeder or tag on this sheet."
                      if target and selected_spec is not None and selected_spec == automatic_spec
                      else "Check the feeder or tag before relying on the selected row.")},
        {"Rule": "Use evidence from the symbol’s linked label",
         "Result": "Pass" if labelled and target and target == matched_target else "Needs review",
         "Evidence": ("The saved run supplies label evidence for the matched location."
                      if labelled and target and target == matched_target
                      else "Inspect the label or confirm its association at the selected location.")},
        {"Rule": "Compare rated current in amperes",
         "Result": "Pass" if candidate["current"] is not None else "Cannot check",
         "Evidence": (f"The extracted current normalizes to {current_label(candidate['current'])}."
                      if candidate["current"] is not None else "No usable current was extracted. Busbar voltage is separate.")},
    ]


def view_consistent_run(pack, public, records, method):
    run = records.get(METHODS[method][1])
    if not run:
        return None
    if method == "gpt":
        valid = (run.get("source_sha256"), run.get("page"), run.get("drawing_id")) == (public.sha256, 1, public.id)
    else:
        ref = records["manual_reference"]
        valid = (run.get("source_sha256"), run.get("page"), run.get("render_sha256")) == (
            pack.drawing.sha256, pack.source_pages[0], ref["overlay"]["render_sha256"])
    if not valid:
        raise DatabaseError("The saved extraction does not match this first SLD sheet.")
    return run


REVIEW_SCOPE = "confirmed_breaker_scope_v1"
BOM_APPROVAL = "breaker_bom_confirmation_v1"
BOM_TAB = "5. BOM & Quotation Engineering"
ROADMAP_TAB = "6. Roadmap & Adoption"
BREAKER_NAMES = {"ACB": "Air circuit breaker", "MCCB": "Moulded-case circuit breaker",
                 "MCB": "Miniature circuit breaker", "RCCB": "Residual-current circuit breaker"}


def scope_version(records):
    data = {key: records.get(key) for key in REVIEW_KEYS}
    return sha256(encode(data).encode()).hexdigest()


def evidence_image(sheet, candidate, target):
    with Image.open(BytesIO(sheet.visible_png)) as source:
        image = source.convert("RGB")
    symbol = target["box"] if target else candidate.get("box")
    if not symbol:
        return image
    labels = candidate["label_boxes"]
    draw = ImageDraw.Draw(image)
    draw.rectangle(symbol, outline="#005eae", width=4)
    for box in labels:
        draw.rectangle(box, outline="#b84600", width=4)
    boxes = [symbol, *labels]
    left = max(0, int(min(b[0] for b in boxes)) - 97)
    top = max(0, int(min(b[1] for b in boxes)) - 33)
    right = min(image.width, int(max(b[2] for b in boxes)) + 58)
    bottom = min(image.height, int(max(b[3] for b in boxes)) + 44)
    return image.crop((left, top, right, bottom))


REVIEW_KEYS = ("gpt_breaker_v1", "yolo_ocr", "specification", "manual_reference", "review_observations")


def review_cases(pack, records, runs):
    page = pack.source_pages[0]
    expected, targets = targets_from_records(records)
    requirements = checked_requirements(records.get("specification") or {}, page)
    cases = {target["id"]: {"target": target, "location": target["location"]} for target in targets}
    evaluated = {}
    for method, run in runs.items():
        matches, extras = match_records(page, targets, candidates_from_run(method, run))
        for key, (candidate, _) in matches.items():
            cases[key][method] = candidate
        for candidate, reason in extras:
            key = f"{method.upper()} extra {candidate['id']}"
            cases[key] = {"target": None, "location": reason, method: candidate}
    for key, case in cases.items():
        target = case["target"]
        for method in METHODS:
            candidate = case.get(method)
            if candidate is None:
                continue
            auto = automatic_link(requirements, page, candidate, target)
            fields = specification_comparison(candidate, requirements.get(auto), bool(target))
            rules = validation_checks(candidate, target, target, auto, auto, False)
            evaluated[(key, method)] = (auto, fields, rules)
    return expected, cases, evaluated, requirements


def show_all_review_checks(packs):
    st.subheader("Specification and rule checks across all three examples")
    totals, points = {}, {}
    categories = []
    chart_series = [f"{label} · {check}" for label, _ in METHODS.values() for check in ("Specification", "Rules")]
    try:
        for ident, pack in packs.items():
            public = anonymized_drawings()[ident]
            categories.append(public.title)
            records = read_records(public.id, REVIEW_KEYS)
            runs = {method: view_consistent_run(pack, public, records, method) for method in METHODS}
            expected, cases, evaluations, _ = review_cases(pack, records, runs)
            targets = [key for key, case in cases.items() if case["target"] is not None]
            for method, (label, _) in METHODS.items():
                applicable = [(fields, rules) for key in targets if (key, method) in evaluations
                              for _, fields, rules in (evaluations[(key, method)],)]
                specs = sum(all(row["Result"] == "Matches requirement" for row in fields) for fields, _ in applicable)
                rules = sum(all(row["Result"] == "Pass" for row in checks) for _, checks in applicable)
                extra = sum(case["target"] is None and method in case for case in cases.values())
                scored = runs[method] is not None and bool(targets)
                if scored:
                    totals.setdefault(label, Counter()).update(
                        {"sheets": 1, "verified": expected, "matched": len(applicable),
                         "spec": specs, "rules": rules, "extra": extra})
                    points[(public.title, f"{label} · Specification")] = specs
                    points[(public.title, f"{label} · Rules")] = rules
        categories.append("All three · total")
        for label, total in totals.items():
            if total["sheets"] != len(packs):
                continue
            points[(categories[-1], f"{label} · Specification")] = total["spec"]
            points[(categories[-1], f"{label} · Rules")] = total["rules"]
    except (DatabaseError, KeyError) as error:
        st.error(str(error))
        return
    render_grouped_bars(categories, chart_series, points,
                        alt="Counts of verified breakers meeting the specification and passing all rules for each method.")
    st.markdown("**What the checks showed**")
    findings = []
    for label, _ in METHODS.values():
        total = totals.get(label)
        if not total or total["sheets"] != len(packs):
            findings.append(f"- **{label}** · An overall result requires scored checks for all three sheets.")
            continue
        verified = total["verified"]
        result = (f"{total['spec']}/{verified} verified breakers met the checked specification requirements "
                  f"and {total['rules']}/{verified} passed every automatic rule.")
        if unmatched := verified - total["matched"]:
            result += f" {unmatched} verified breakers had no matched extraction."
        if total["matched"] > min(total["spec"], total["rules"]):
            result += f" A candidate was matched to {total['matched']} of {verified} breaker locations, but some records did not pass all checks."
        if total["extra"]:
            result += f" {total['extra']} extra candidates remained unmatched."
        findings.append(f"- **{label}** · {result}")
    findings.append("- **Estimator sign-off** · These checks cover the three first sheets. Estimator confirmation "
                    "is still required before a breaker enters the draft BOM.")
    st.markdown("\n".join(findings))


def show_specification_checks(pack):
    st.subheader("Specification and Rule Checks")
    public = anonymized_drawings()[pack.drawing.id]
    page = pack.source_pages[0]
    st.caption(f"Anonymized SLD · Sheet 1 · Source PDF page {page}")
    try:
        records = read_records(public.id, (*REVIEW_KEYS, REVIEW_SCOPE, "breaker_rules"))
        runs = {method: view_consistent_run(pack, public, records, method) for method in METHODS}
        data = published_pdf(public)
        sheet = render_published_sheet(pack, data, records["manual_reference"])
    except (DatabaseError, KeyError, OSError, ValueError) as error:
        st.error(str(error))
        return
    with st.expander("How the Python checks work"):
        st.write("Python checks symbol location, links the feeder to a specification row, and compares type and "
                 "numeric current. Ambiguous locations or labels require review.")
        if "breaker_rules" in records:
            st.table(records["breaker_rules"], hide_index=True, alt="Breaker assembly, feeder, rating and exception rules.")
        else:
            st.info("No validation rules published in Turso for this example.")
    expected_count, cases, evaluated, requirements = review_cases(pack, records, runs)
    if not any(case["target"] is not None for case in cases.values()):
        st.info("The stored reference lacks per-breaker locations for this sheet.")
        return

    results = {}
    spec_rows, rule_rows = [], []
    names = ("GPT Vision", "Fine-tuned YOLO + OCR")
    missing = {"type": None, "current": None}
    for key, case in cases.items():
        target = case["target"]
        identity = f"{key} · {case['location']}"
        baseline_link = automatic_link(requirements, page, {}, target)
        baselines = specification_comparison(missing, requirements.get(baseline_link), bool(target))
        spec_by_method, rules_by_method = {}, {}
        for method in METHODS:
            if (key, method) not in evaluated:
                continue
            auto, fields, rules = evaluated[(key, method)]
            spec_by_method[method], rules_by_method[method] = fields, rules
            results[(key, method)] = (auto, all(row["Result"] == "Matches requirement" for row in fields)
                                      and all(row["Result"] == "Pass" for row in rules))
        for i, expected in enumerate(baselines):
            row = {"Breaker / location": identity, "Field": expected["Field"], "Required": expected["Required"],
                   "Source": expected["Source"]}
            for method, name in zip(METHODS, names):
                fields = spec_by_method.get(method)
                row[f"{name} · Extracted"] = fields[i]["Extracted"] if fields else "—"
                row[f"{name} · Result and reason"] = (
                    f"{fields[i]['Result']} · {fields[i]['Reason']}" if fields
                    else "No matched candidate" if runs[method] else "Not run"
                )
            spec_rows.append(row)
        template = next(iter(rules_by_method.values()), validation_checks(
            {**missing, "label": None}, target, target, None, None, False))
        for i, rule in enumerate(template):
            row = {"Breaker / location": identity, "Rule": rule["Rule"]}
            for method, name in zip(METHODS, names):
                checked = rules_by_method.get(method)
                row[name] = (f"{checked[i]['Result']} · {checked[i]['Evidence']}" if checked
                             else "No matched candidate" if runs[method] else "Not run")
            rule_rows.append(row)

    outcomes = []
    for method, label in zip(METHODS, names):
        passed = sum(results.get((key, method), (None, False))[1] for key, case in cases.items() if case["target"] is not None)
        outcome = f"{passed}/{expected_count}" if runs[method] is not None else "Not run"
        outcomes.append(f"**{label}** {outcome}")
    st.markdown("Pass both specification and rule checks · " + " · ".join(outcomes))

    with st.expander("Find drawing evidence", key=f"case-evidence-{public.id}", on_change="rerun") as detail:
        if detail.open:
            selected = st.selectbox("Breaker or extra candidate", tuple(cases),
                                    format_func=lambda key: f"{key} · {cases[key]['location']}",
                                    key=f"evidence-case-{public.id}")
            case = cases[selected]
            for col, method in zip(st.columns(2), METHODS):
                with col:
                    st.markdown(f"**{METHODS[method][0]}**")
                    if candidate := case.get(method):
                        st.image(evidence_image(sheet, candidate, case["target"]), width=235,
                                 alt=f"{selected} symbol and label evidence from {METHODS[method][0]}.")
                        st.text(candidate["label"] or "No linked label text was extracted.")
                    else:
                        st.caption("No matched candidate.")
            st.download_button("Open drawing PDF", data, public.filename, "application/pdf", on_click="ignore")

    with st.expander("Detailed specification and rule checks", key=f"details-checks-{public.id}", on_change="rerun") as detail:
        if detail.open:
            st.markdown("#### Technical specification checks")
            st.dataframe(spec_rows, hide_index=True, alt="Required values and field checks for both methods by breaker.")
            st.markdown("#### Validation rule checks")
            st.dataframe(rule_rows, hide_index=True, alt="Both methods’ rule outcomes and evidence by breaker.")

    st.markdown("#### Estimator decision")
    version = scope_version(records)
    saved = records.get(REVIEW_SCOPE, {})
    if saved.get("version") != version:
        saved = {}
    available = tuple(method for method in METHODS if runs[method] is not None)
    if not available:
        st.info("Run GPT Vision or Fine-tuned YOLO + OCR in Compare Methods before confirming breakers.")
        return
    previous_method = saved.get("method")
    method = st.selectbox(
        "Extraction results to use for the draft BOM", available,
        index=available.index(previous_method) if previous_method in available else None,
        format_func=lambda choice: METHODS[choice][0],
        placeholder="Select an extraction method", key=f"estimator-method-{public.id}-{version}",
    )
    if method is None:
        return
    if previous_method != method:
        saved = {}
    follow_up = {}
    passing = {}
    for key, case in cases.items():
        candidate = case.get(method)
        target = case["target"]
        spec_id, passed = results.get((key, method), (None, False))
        if passed:
            passing[key] = {"id": key, "location_id": target["id"], "location": target["location"],
                            "specification_id": spec_id, "type": candidate["type"],
                            "current": candidate["current"], "tag": candidate.get("tag"),
                            "label": candidate.get("label"), "method": method, "original": candidate["original"]}
        elif target is None and candidate is not None:
            follow_up[key] = "Unmatched candidate"
        elif target is not None and candidate is None:
            follow_up[key] = "No matching detection"
        elif target is not None:
            follow_up[key] = "One or more checks need review"
    choices = tuple(follow_up)
    flagged = st.multiselect(
        "Flag breakers or extra candidates for follow-up", choices,
        default=[key for key in saved.get("flagged", []) if key in follow_up],
        format_func=lambda key: f"{key} · {cases[key]['location']} · {follow_up[key]}",
        key=f"flag-review-{public.id}-{version}-{method}",
    )
    note = st.text_area("Estimator note", value=saved.get("note", ""),
                        key=f"estimator-note-{public.id}-{version}-{method}")
    confirmed = [row for key, row in passing.items() if key not in flagged]
    st.caption(f"{len(confirmed)} breakers are ready to confirm. {len(flagged)} selected for follow-up.")
    if not st.button("Confirm passing breakers and continue", key=f"confirm-sheet-{public.id}",
                     type="primary", disabled=not (confirmed or flagged)):
        return
    stamp = datetime.now(timezone.utc).isoformat(timespec="microseconds")
    scope = {"version": version, "method": method, "confirmed": confirmed, "flagged": flagged, "note": note,
             "follow_up": [{"id": key, "location": cases[key]["location"], "reason": follow_up[key],
                            "predictions": {method: cases[key][method]["original"]}
                            if method in cases[key] else {}} for key in flagged],
             "recorded_utc": stamp}
    try:
        publish(public.id, {REVIEW_SCOPE: scope, f"breaker_scope_history:{stamp}:{uuid4().hex}": scope})
    except DatabaseError as error:
        st.error(str(error))
    else:
        st.session_state["breaker-bom-example"] = pack.drawing.id
        st.session_state["breaker-next-tab"] = BOM_TAB
        st.rerun()


def show_confirmed_bom(pack):
    public = anonymized_drawings()[pack.drawing.id]
    try:
        records = read_records(public.id, (*REVIEW_KEYS, REVIEW_SCOPE, "breaker_price_list"))
        scope = records.get(REVIEW_SCOPE, {})
        reference = records.get("manual_reference") or {}
        page = pack.source_pages[0]
        if (reference.get("drawing_id"), reference.get("source_page")) != (pack.drawing.id, page):
            st.error("The saved reference does not match this example's first SLD sheet.")
            return
    except DatabaseError as error:
        st.error(str(error))
        return
    expected, verified = targets_from_records(records)
    targets = {row["id"]: row for row in verified}
    requirements = checked_requirements(records.get("specification") or {}, page)
    user_confirmed = scope.get("version") == scope_version(records)
    if user_confirmed:
        equipment = scope.get("confirmed", [])
        st.caption("User-confirmed engineering data · validated scope from Evidence & Validation.")
    elif expected and len(verified) == expected:
        equipment = [
            {"id": target["id"], "location_id": target["id"], "location": target["location"],
             "type": target["type"], "current": target["current"],
             "specification_id": automatic_link(requirements, page, {}, target)}
            for target in verified
        ]
        scope = {}
        st.caption("Pre-validated demonstration data · manually verified drawing reference. "
                   "Estimator confirmation for this draft is pending.")
    else:
        st.info("A complete verified reference or an estimator-confirmed scope is required to prepare a draft.")
        return
    if not equipment:
        st.info("No breakers have been confirmed for this sheet.")
        return
    fixture_group = BREAKER_PRICE_GROUPS[page]
    if "breaker_price_list" not in records:
        st.warning("No price list published in Turso for this example. The draft will show unpriced lines.")
    prices = [p for p in records.get("breaker_price_list", [])
              if p["example_id"] == fixture_group and p["match_status"] in ("eligible", "allowance")
              and p["price_origin"] == "SYNTHETIC_TEST_ONLY"]
    rows = []
    subtotal = Decimal("0")
    priced = allowances = 0
    for record in equipment:
        target = targets.get(record["location_id"], {})
        requirement = requirements.get(record["specification_id"])
        part = None
        match_status = "Check the specification link"
        if requirement and requirement["basis"] == "Source-backed":
            match_status = "Breaker type or current conflicts with the specification"
        if (requirement and requirement["basis"] == "Source-backed"
                and (record["type"], record["current"]) == spec_values(requirement)):
            values = requirement["values"]
            options = [p for p in prices if (
                p["device_type"], amperes(p["rated_current_A"]), p["pole_configuration"],
                amperes(p["breaking_capacity_kA"]), amperes(p["residual_operating_current_mA"])
            ) == (
                record["type"], record["current"], values.get("pole_label"),
                values.get("breaking_capacity_ka"), values.get("residual_current_ma")
            ) and target.get("poles") == (p["drawing_pole_configuration"] or p["pole_configuration"])]
            part = options[0] if len(options) == 1 else None
            match_status = ("Exact eligible match" if part else "Check drawing and specification poles"
                            if target.get("poles") != values.get("pole_label") else "No unique eligible price")
            if part and part["match_status"] == "allowance":
                match_status = f"Illustrative allowance · {part['matching_notes']}"
        quantity = 1  # Each reviewed record or reference locator represents one breaker.
        unit_price = None
        if part:
            try:
                candidate_price = Decimal(part["unit_price"])
            except InvalidOperation:
                candidate_price = None
            if candidate_price is not None and candidate_price.is_finite() and candidate_price >= 0:
                unit_price = candidate_price
            else:
                match_status = f"{match_status} · Missing or invalid price"
        line_total = unit_price * quantity if unit_price is not None else None
        if line_total is not None:
            subtotal += line_total
            priced += 1
            allowances += part["match_status"] == "allowance"
        rows.append({"Breaker": record["id"], "Type": record["type"],
                     "Breaker name": BREAKER_NAMES.get(record["type"], record["type"]),
                     "Feeder or tag": record.get("tag") or record["location"],
                     "Drawing label": record.get("label") or "Not extracted",
                     "Rated current": current_label(record["current"]), "Poles": target.get("poles") or "Not verified",
                     "Quantity": quantity, "Catalogue part": part["fixture_sku"] if part else "Unmatched",
                     "Unit price (GBP)": f"{unit_price:,.2f}" if unit_price is not None else "Unpriced",
                     "Line total (GBP)": f"{line_total:,.2f}" if line_total is not None else "Unpriced",
                     "Price match": match_status,
                     "Engineering source": f"SLD p. {page} · {record['location']}" +
                     (f" · {requirement['source']}" if requirement and requirement["basis"] == "Source-backed" else ""),
                     "Pricing source": f"Illustrative test price list · {part['original_pdf_evidence']}" if part else "—"})
    st.subheader("Draft BOM and quotation")
    st.caption("Illustrative prices · Human approval required before release.")
    unpriced = len(rows) - priced
    if priced:
        st.metric("Priced subtotal" if unpriced else "Total estimated cost", f"£{subtotal:,.2f}")
    if unpriced:
        st.warning(f"{unpriced} unpriced line(s) require review. A complete estimate is unavailable.")
    if allowances:
        st.caption(f"The estimate includes {allowances} provisional allowance(s). Resolve the checks listed before product selection.")
    st.dataframe(rows, hide_index=True,
                 column_order=("Breaker", "Catalogue part", "Quantity", "Unit price (GBP)", "Line total (GBP)", "Price match"),
                 alt="Breaker product matches, quantities, illustrative costs and review status.")
    with st.expander("Detailed BOM and engineering sources", key=f"bom-sources-{public.id}", on_change="rerun") as detail:
        if detail.open:
            st.caption("Price matching uses breaker type, current, poles and breaking capacity or residual-current rating.")
            st.dataframe(rows, hide_index=True, alt="Full BOM with drawing evidence, specification and price-list sources.")
    if scope.get("flagged"):
        st.caption(f"{len(scope['flagged'])} flagged candidates are held for follow-up.")
    if scope.get("note"):
        st.write(f"Estimator note · {scope['note']}")
    st.download_button("Download BOM CSV", to_csv(rows, tuple(rows[0])), f"{public.id}-breaker-bom.csv",
                       "text/csv", on_click="ignore")
    if user_confirmed and st.button("Confirm BOM and continue", key=f"confirm-bom-{public.id}", type="primary"):
        try:
            publish(public.id, {BOM_APPROVAL: {"scope_recorded_utc": scope["recorded_utc"],
                                               "rows": rows, "recorded_utc": datetime.now(timezone.utc).isoformat()}})
        except DatabaseError as error:
            st.error(str(error))
        else:
            st.session_state["breaker-next-tab"] = ROADMAP_TAB
            st.rerun()
