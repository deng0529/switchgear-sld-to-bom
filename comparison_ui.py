"""Stage 1 comparison in the estimator workspace."""
from collections import Counter
from contextlib import closing
import hashlib
from io import BytesIO
from pathlib import Path
import json
import re

import streamlit as st
from PIL import Image, ImageChops, ImageDraw

from extraction_comparison import (
    CLASSES, DEMO, METHODS, Sheet, detection_location, device_summary, options,
    render_sheet, run_record,
)

from sld_examples import EXAMPLES, anonymized_drawings
from sld_r2 import read_published_pdf
from sld_turso import DatabaseError, read_records
from yolo_ocr import paint_overlay
from breaker_evidence import candidates_from_run, match_records, score, targets_from_records

COLORS = {"Breaker": "#005eae"}
# Reviewed linked pole regions from the second-experiment replay on ACP-1 (B1 and B2).
LINKED = [(260, 350, 426, 418), (260, 482, 389, 552)]


def center_in(box, region):
    x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    return region[0] <= x <= region[2] and region[1] <= y <= region[3]


def display_candidates(run):
    rows = [dict(row, id=str(index)) for index, row in enumerate(run.get("candidates", []), 1)
            if row["class_name"] == "Breaker"]
    if run["page"] != 54 or run["method"] == "gpt":
        return rows
    for region in LINKED:
        poles = [row for row in rows if row["class_name"] == "Breaker"
                 and row.get("box") and center_in(row["box"], region)]
        if len(poles) < 2:
            continue
        boxes = list(zip(*(row["box"] for row in poles)))
        rows = [row for row in rows if row not in poles]
        rows.append({
            "id": "+".join(row["id"] for row in poles), "class_name": "Breaker",
            "box": [min(boxes[0]), min(boxes[1]), max(boxes[2]), max(boxes[3])],
            "evidence": f"{len(poles)} detections in one visually documented linked assembly; box spans the detections.",
        })
    return rows


def tally(run, label):
    if run["status"] != "Completed":
        return "Not run"
    if label not in run["supported"]:
        return "Not extracted"
    rows = display_candidates(run)
    if label == "Visible labels":
        return sum(bool(row.get("tag") or row.get("abbreviation") or row.get("rating_a") is not None) for row in rows)
    return sum(row["class_name"] == label for row in rows)


def manual_reference(pack, sheet=None):
    records = json.loads((EXAMPLES / "manual_comparison_reference.json").read_text(encoding="utf-8"))
    return next((record for record in records if (
        record["drawing_id"], record["document_number"], record["source_sha256"], record["source_page"]
    ) == (pack.drawing.id, pack.document_number, pack.drawing.sha256, pack.source_pages[0])
        and (sheet is None or record["overlay"]["render_sha256"] == sheet.render_hash)), None)


METHOD_ORDER = ("gpt", "yolo", "yolo_ocr", "dino")


def runtime_text(method, run):
    if method == "gpt" and run.get("api_latency_seconds") is not None:
        return f"{run['api_latency_seconds']:.2f} s (API)"
    if method == "yolo_ocr":
        timing = run.get("runtime_measurement")
        return f"{timing['total_seconds']:.2f} s (local replay)" if timing else "Not measured"
    if method == "dino" and run["settings"].get("input_size_px") and run.get("seconds") is not None:
        return f"{run['seconds']:.2f} s (local crop)"
    return f"{run['seconds']:.2f} s" if run.get("seconds") is not None else "Not measured"


def summary(results):
    reference = Counter()
    for row in results["manual_reference"]["counts"]:
        reference[row["class_name"]] += row["count"]
    rows = [{"Method": "Manually verified reference", "Breaker candidates": str(reference["Breaker"]),
             "Visible labels": str(readable_reference_labels(results)), "Runtime": "—", "Status": "User verified"}]
    for method in METHOD_ORDER:
        run = results[method]
        if method == "yolo_ocr":
            supported, review, _ = ocr_breakdown(run)
            rows.append({"Method": "Fine-tuned YOLO + OCR", "Breaker candidates": str(len(run["devices"])),
                         "Visible labels": str(ocr_label_count(run)),
                         "Runtime": runtime_text(method, run),
                         "Status": f"{supported} OCR-supported · {review} need review"})
            continue
        rows.append({"Method": METHODS[method], "Breaker candidates": str(tally(run, "Breaker")),
                     "Visible labels": str(tally(run, "Visible labels")),
                     "Runtime": runtime_text(method, run),
                     "Status": "Saved in Turso" if run["status"] == "Completed" else "Not run"})
    st.table(rows, hide_index=True, alt="User-verified counts followed by saved candidates from the four methods.")
    st.caption("GPT Vision shows the saved API request time. YOLO + OCR shows the measured local pipeline time. "
               "Both timings come from the saved Turso records.")


def overlay(sheet, rows, region=None):
    with Image.open(BytesIO(sheet.visible_png)) as source:
        image = source.copy()
    draw = ImageDraw.Draw(image)
    for row in rows:
        if row.get("box"):
            box = tuple(row["box"])
            color = row.get("color", COLORS[row["class_name"]])
            draw.rectangle(box, outline=color, width=3)
            draw.text((box[0], max(0, box[1] - 16)), row["id"], fill=color,
                      stroke_width=2, stroke_fill="white")
    if region:
        image = image.crop(region)
    output = BytesIO()
    image.save(output, "PNG")
    return output.getvalue()


def show_method(sheet, method, run):
    name = METHODS[method]
    st.subheader(name)
    if run is None:
        st.caption("Select a drawing and run the comparison." if sheet is None else "Ready to run.")
        return
    model = run.get("actual_model") or run["model"]
    status = "Pending hosted clearance" if run["status"].startswith("Pending hosted clearance") else run["status"]
    runtime = f" · {runtime_text(method, run)}" if run["status"] == "Completed" else ""
    cached = " · Saved result" if run.get("cached") else ""
    image_mode = ""
    if method == "gpt" and run["status"] == "Completed":
        image_mode = f" · {run['settings']['input']} · Variant {run['settings']['variant']}"
    elif method == "dino" and run["settings"].get("input_size_px"):
        width, height = run["settings"]["input_size_px"]
        image_mode = f" · Electrical circuit crop ({width} × {height} px)"
    st.caption(f"{status}{runtime}{cached} · {model}{image_mode}")
    if run["status"] != "Completed":
        if run["status"].startswith("Pending hosted clearance"):
            st.info("GPT Vision — drawing clearance pending.")
        if run.get("detail"):
            st.error(run["detail"])
        return

    rows = display_candidates(run)
    missing = "Not extracted"
    st.caption(f"Breaker candidates · {tally(run, 'Breaker')}")
    if method == "dino" and run["settings"].get("input_size_px"):
        width, height = run["settings"]["input_size_px"]
        tile = run["settings"]["tile"]
        half_tile_area = min(width, tile) * min(height, tile) / 2
        if any((right - left) * (bottom - top) >= half_tile_area
               for row in rows if row.get("box") for left, top, right, bottom in (row["box"],)):
            st.caption("Some candidate boxes cover large areas of the circuit. Check the drawing evidence before "
                       "treating them as individual devices.")
    if method == "yolo":
        raw = [dict(row, id=f"B{i}") for i, row in enumerate(run["candidates"], 1)]
        st.table([{"Device": "Breaker", "Candidates": len(rows), "Original detector boxes": len(raw)}],
                 hide_index=True, alt="YOLO breaker candidates and original detection count.")
        with st.expander("Fine-tuned YOLO drawing evidence"):
            st.image(overlay(sheet, raw), width="stretch", alt="Source sheet with blue YOLO breaker boxes.")
            if raw:
                st.dataframe([
                    {"ID": row["id"], "Device": row["class_name"], "Score": row["score"], "Box": row["box"]}
                    for row in raw
                ], hide_index=True, alt="Raw YOLO detector IDs, scores and breaker boxes.")
        show_method_settings(name, run, sheet.display_png is not None)
        return
    if rows:
        grouped = device_summary(rows, method)
        st.dataframe(grouped, hide_index=True,
                     alt=f"{name} counts grouped by device type and rating, with drawing locations.")
    else:
        st.caption("This method returned zero candidates for its supported classes.")
    with st.expander(f"{name} drawing evidence"):
        if any(row.get("box") for row in rows):
            st.image(overlay(sheet, rows), width="stretch",
                     alt=f"First SLD sheet with numbered {name} boxes.")
            if method == "gpt":
                st.caption("GPT boxes can be offset from the drawn symbols. Cross-check them against the branch "
                           "descriptions and visible evidence below.")
        if sheet.page == 54 and method != "gpt":
            st.caption("Detections within each of the two reviewed linked breaker assemblies are grouped in "
                       "the display. The saved predictions retain the original boxes.")
        if rows:
            details = []
            for row in rows:
                entry = {"Detection": row["id"], "Device": row["class_name"],
                         "Abbreviation": row.get("abbreviation") or missing,
                         "Full name": row.get("full_name") or missing,
                         "Feeder or device ID": row.get("tag") or missing,
                         "Rating": f"{row['rating_a']:g} A" if row.get("rating_a") is not None else missing,
                         "Where to look": detection_location(row)}
                if method == "gpt":
                    entry["Visible evidence"] = row.get("evidence") or "Not extracted"
                details.append(entry)
            st.dataframe(details, hide_index=True, alt=f"Individual {name} detections and their drawing locations.")
    show_method_settings(name, run, sheet.display_png is not None)


def show_method_settings(name, run, anonymized):
    with st.expander(f"{name} model and run settings"):
        fields = ("model", "settings", "coordinates") if anonymized else (
            "model", "settings", "page", "source_sha256", "render_sha256", "coordinates")
        st.json({key: run[key] for key in fields})
        st.json({key: run[key] for key in ("actual_model", "versions", "tiles", "processor_sizes_hw",
                                         "inference_seconds", "seconds", "api_latency_seconds", "usage",
                                         "input_sha256") if key in run})


@st.cache_data(max_entries=4, show_spinner=False)
def comparison_sheet(pack, original_revision, public_drawing=None):
    if public_drawing is None:
        return render_sheet(pack)

    content = public_drawing.validate_bytes(public_drawing.original.read_bytes())
    return render_published_sheet(pack, content, manual_reference(pack))


@st.cache_data(max_entries=4, ttl=300, show_spinner=False)
def published_pdf(drawing):
    return read_published_pdf(drawing)


@st.cache_data(max_entries=4, show_spinner=False)
def render_published_sheet(pack, content, reference):
    import pypdfium2

    if (not reference or (reference.get("drawing_id"), reference.get("source_sha256"), reference.get("source_page"))
            != (pack.drawing.id, pack.drawing.sha256, pack.source_pages[0])):
        raise ValueError("The verified reference does not match this drawing.")
    with closing(pypdfium2.PdfDocument(content)) as pdf:
        if len(pdf) != 1:
            raise ValueError("Expected a one-page anonymized drawing.")
        with closing(pdf[0]) as page, closing(page.render(scale=1)) as bitmap:
            image = bitmap.to_pil().convert("RGB")
    if image.size != (1800, 1273):
        raise ValueError("Anonymized drawing dimensions differ from the archived coordinate system.")
    output = BytesIO()
    image.save(output, format="PNG")
    image_bytes = output.getvalue()
    return Sheet(pack.source_pages[0], pack.document_number, pack.drawing.sha256, image.size, image_bytes,
                 pack.drawing.preview_rotation, display_png=image_bytes,
                 archived_render_hash=reference["overlay"]["render_sha256"])


def ocr_breakdown(result):
    devices = result["devices"]
    types = Counter(row["subtype"] for row in devices if row["status"] == "OCR-supported")
    supported = sum(types.values())
    return supported, len(devices) - supported, types


def ocr_device_rows(devices):
    return [
        {"ID": row["id"], "Device": row["subtype"] or "Breaker candidate",
         "Current": f"{row['current_a']:g} A" if row["current_a"] is not None else "Not extracted",
         "Poles": row["poles"] or "Not extracted", "Raw label": row.get("raw_label") or "Not extracted",
         "Where to look": " · ".join([*row["label_ids"], row["explanation"]]), "Match status": row["status"]}
        for row in devices
    ]


def load_yolo_ocr(pack, sheet, config):
    if sheet.display_png is not None:
        from yolo_ocr import __file__ as worker_file

        association_hash = hashlib.sha256(Path(worker_file).read_bytes()).hexdigest()
        expected = run_record(pack, sheet, "yolo", config)
        for path in (pack.folder / "comparison").glob("yolo-ocr-*.json"):
            record = json.loads(path.read_text(encoding="utf-8"))
            if (record.get("render_sha256"), record.get("source_sha256"), record.get("page"),
                    record.get("association_sha256"), record.get("yolo_model"), record.get("yolo_settings")) == (
                    sheet.render_hash, sheet.source_hash, sheet.page, association_hash,
                    expected["model"], expected["settings"]):
                return {**record, "cached": True}
        return {"error": "No saved YOLO + OCR result matches this anonymized example."}
    return {"error": "No saved YOLO + OCR result matches this example."}


def show_yolo_ocr(pack, sheet, result):
    st.subheader("Fine-tuned YOLO + OCR")
    devices = result["devices"]
    supported, review, types = ocr_breakdown(result)
    st.caption(f"Sheet 1 · RapidOCR {result['ocr_version']}")
    if timing := result.get("runtime_measurement"):
        st.caption(f"Measured local replay · {timing['yolo_seconds']:.2f} s YOLO + "
                   f"{timing['ocr_seconds']:.2f} s OCR, matching and overlay generation")
    if devices:
        st.dataframe(ocr_device_rows(devices), hide_index=True,
                     alt="Breaker candidates with linked OCR labels and review status.")
    st.caption(f"{len(devices)} breaker candidates · {supported} OCR-supported · {review} need review")
    if types:
        st.caption("OCR-supported types · " + " · ".join(f"{kind}: {count}" for kind, count in sorted(types.items())))
    st.caption("YOLO locates the breaker, OCR reads nearby text, and feeder position or a leader line links the label.")
    with st.expander("Drawing evidence", key="yolo-ocr-drawing-evidence", on_change="rerun") as evidence:
        if evidence.open:
            with Image.open(BytesIO(sheet.visible_png)) as source:
                image = paint_overlay(source.convert("RGB"), result)
            st.image(image, width="stretch", alt="Blue breaker boxes and orange associated label boxes.")
    with st.expander("Model and run settings"):
        st.json({"checkpoint": result["yolo_model"], "detector settings": result["yolo_settings"],
                 "OCR engine": f"RapidOCR {result['ocr_version']}",
                 "matching": "Visible horizontal leader or same feeder, then vertical alignment and distance. "
                             "Competing labels require review.",
                 "association version": result["association_sha256"]})


def readable_reference_labels(results):
    reference = results["manual_reference"]
    baseline = results["review_observations"].get("Manual SLD baseline", {})
    page = reference["source_page"]
    devices = [r for r in baseline.get("devices", []) if r["sheet"] == page
               and r["kind"].upper() in {"ACB", "MCCB", "MCB", "RCCB", "CIRCUIT BREAKER"}]
    expected = sum(r["count"] for r in reference["counts"] if r["class_name"] == "Breaker")
    if page not in baseline.get("complete_device_sheets", []) or len(devices) != expected:
        return "Reference not verified"
    return sum(r.get("current_a") is not None or bool(r.get("subtype")) for r in devices)


def ocr_label_count(run):
    return sum(bool(re.search(r"\b(?:ACB|MCCB|MCB|RCCB)\b", r.get("raw_label") or "", re.I))
               for r in run["devices"])


def head_to_head_scores(records):
    expected, targets = targets_from_records(records)
    page = records["manual_reference"]["source_page"]
    methods = (("GPT Vision", "gpt", records.get("gpt_breaker_v1") or records.get("gpt")),
               ("Fine-tuned YOLO + OCR", "ocr", records.get("yolo_ocr")))
    comparisons = []
    for name, method, run in methods:
        candidates = candidates_from_run(method, run)
        matched, extra = match_records(page, targets, candidates)
        comparisons.append((name, score(targets, candidates, matched, extra),
                            "Not run" if candidates is None else len(candidates)))
    return expected, comparisons


def complete_score(metrics, expected):
    if metrics is None or expected == 0:
        return "Not scored"
    complete = metrics["complete"]
    percent = f"{100 * complete / expected:.1f}".removesuffix(".0")
    return f"{complete}/{expected} ({percent}%)"


def show_head_to_head(results):
    st.subheader("GPT Vision vs Fine-tuned YOLO + OCR")
    expected, comparisons = head_to_head_scores(results)
    rows = [
        {"Measure": "Breakers shown / candidates", "Manually verified reference": str(expected),
         **{name: str(detected) for name, _, detected in comparisons}},
        {"Measure": "Breakers with readable reference labels / candidates with extracted labels",
         "Manually verified reference": str(readable_reference_labels(results)),
         "GPT Vision": str(tally(results["gpt"], "Visible labels")),
         "Fine-tuned YOLO + OCR": str(ocr_label_count(results["yolo_ocr"]))},
    ]
    for title, key in (("Correctly located", "located"), ("Missed or unlocated", "missed"),
                       ("Extra or unmatched", "extra"), ("Complete records", "complete")):
        row = {"Measure": title, "Manually verified reference": str(expected if key in ("located", "complete") else 0)}
        for name, metrics, detected in comparisons:
            row[name] = ("Not run" if detected == "Not run" else "Not scored") if metrics is None else (
                complete_score(metrics, expected) if key == "complete" else str(metrics[key]))
        rows.append(row)
    rows.insert(0, rows.pop())  # Lead with the complete-record score.
    st.table(rows, hide_index=True, alt="Reference counts and summary scores for GPT Vision and YOLO plus OCR.")
    st.caption("A complete record matches the breaker location, type and rated current. Evidence & Validation shows "
               "the individual checks and exceptions.")


def show_all_comparisons(packs):
    st.subheader("Comparison across all three examples")
    totals, chart_points = {}, {}
    try:
        for ident, pack in packs.items():
            public = anonymized_drawings()[ident]
            records = read_records(public.id, ("manual_reference", "review_observations", "gpt_breaker_v1", "yolo_ocr"))
            reference = records["manual_reference"]
            if (reference["drawing_id"], reference["source_page"]) != (ident, pack.source_pages[0]):
                raise DatabaseError("The saved reference does not match the selected sheet.")
            expected, comparisons = head_to_head_scores(records)
            for name, metrics, _ in comparisons:
                if metrics:
                    totals.setdefault(name, Counter()).update({**metrics, "verified": expected, "sheets": 1})
                    if expected:
                        chart_points[(public.title, name)] = round(100 * metrics["complete"] / expected, 1)
        for name, metrics in totals.items():
            if metrics["sheets"] == len(packs):
                if metrics["verified"]:
                    chart_points[("All three · total", name)] = round(100 * metrics["complete"] / metrics["verified"], 1)
    except (DatabaseError, KeyError) as error:
        st.error(str(error))
        return
    categories = [anonymized_drawings()[ident].title for ident in packs] + ["All three · total"]
    render_grouped_bars(categories, ("GPT Vision", "Fine-tuned YOLO + OCR"), chart_points, percent=True,
                        alt="Percentage of complete breaker records for GPT Vision and YOLO plus OCR by example and overall.")
    st.markdown("**What the tests showed**")
    conclusions = []
    for name, approach in (
        ("GPT Vision", "It finds the breaker, reads its label and links the two in one pass."),
        ("Fine-tuned YOLO + OCR", "YOLO finds breaker candidates, OCR reads nearby labels, "
         "and a separate step matches the labels to the candidates."),
    ):
        metrics = totals.get(name)
        if metrics and metrics["sheets"] == len(packs) and metrics["verified"]:
            outcome = complete_score(metrics, metrics["verified"])
            result = (f"{outcome} complete records, with {metrics['missed']} missed or unlocated "
                      f"and {metrics['extra']} extra or unmatched.")
        else:
            result = "An overall score requires scored results for all three sheets."
        conclusions.append(f"- **{name}** · {result} {approach}")
    conclusions.append("- **Test scope** · A complete record matches the breaker location, type and rated current. "
                       "These results cover the three example sheets. Test on unseen drawings before relying on either method.")
    st.markdown("\n".join(conclusions))


def render_grouped_bars(categories, series, points, *, percent=False, alt):
    axis = {"type": "value", "min": 0}
    if percent:
        axis.update(max=110, axisLabel={"formatter": "{value}%"})
    else:
        axis["minInterval"] = 1
    st.echarts_chart({
        "tooltip": {"trigger": "axis"}, "legend": {"bottom": 0},
        "grid": {"bottom": 76, "left": 48, "right": 25},
        "xAxis": {"type": "category", "data": categories, "axisLabel": {"width": 165, "overflow": "break"}},
        "yAxis": axis,
        "series": [
            {"name": name, "type": "bar", "data": [points.get((category, name)) for category in categories],
             "label": {"show": True, "position": "top", "formatter": "{c}%" if percent else "{c}"}}
            for name in series
        ],
    }, alt=alt)


def show_comparison(pack):
    public = anonymized_drawings()[pack.drawing.id] if pack else None
    clicked = st.button("Run all four methods", key="run-extraction-comparison", type="primary",
                        disabled=public is None)
    if public is None:
        return
    st.caption("This comparison covers circuit breakers on the first SLD page of each example. "
               "Counts and labels are shown with their drawing evidence.")
    selection = public.id
    if st.session_state.get("comparison-selection") != selection:
        st.session_state["comparison-selection"] = selection
        st.session_state.pop("comparison-results", None)
    if clicked:
        st.session_state.pop("comparison-results", None)
        try:
            with st.spinner("Loading four saved results from Turso"):
                keys = ("manual_reference", "review_observations", "yolo", "yolo_ocr", "gpt_breaker_v1", "dino_breaker_v1")
                records = read_records(public.id, keys)
                missing = set(keys[:4]) - records.keys()
                for method in ("gpt", "dino"):
                    current = records.pop(f"{method}_breaker_v1", None)
                    records[method] = current or {"status": "Not run", "method": method,
                        "model": "Breaker-only configuration", "settings": {}, "supported": ["Breaker"]}
                if missing:
                    raise DatabaseError("Saved results are missing for " + ", ".join(sorted(missing)) + ".")
                st.session_state["comparison-results"] = records
        except DatabaseError as error:
            st.error(str(error))

    results = st.session_state.get("comparison-results")
    if results is None:
        return
    try:
        sheet = render_published_sheet(pack, published_pdf(public), results["manual_reference"])
        for method in METHOD_ORDER:
            run = results[method]
            if run.get("status") == "Not run":
                continue
            if (method in ("gpt", "dino") and run.get("source_sha256") == public.sha256
                    and run.get("settings", {}).get("scope_version") == "breaker-v1"):
                matches = (run.get("drawing_id"), run.get("page"), run.get("coordinates", {}).get("size")) == (
                    public.id, 1, list(sheet.size))
            else:
                matches = (run.get("source_sha256"), run.get("page"), run.get("render_sha256")) == (
                    sheet.source_hash, sheet.page, sheet.render_hash)
            if not matches:
                st.error("A saved result does not match this drawing.")
                return
    except (OSError, ValueError, RuntimeError) as error:
        st.error(f"Anonymized drawing unavailable. {error}")
        return
    st.caption("Saved results from Turso. Loading this view does not run inference.")
    scores, evidence = st.columns([1.55, 1])
    with scores:
        show_head_to_head(results)
    with evidence:
        st.markdown("**YOLO + OCR drawing evidence**")
        with Image.open(BytesIO(sheet.visible_png)) as source:
            drawing = source.convert("RGB")
        bounds = ImageChops.difference(drawing, Image.new("RGB", drawing.size, "white")).getbbox()
        st.image(paint_overlay(drawing, results["yolo_ocr"]).crop(bounds or (0, 0, *drawing.size)),
                 alt="Anonymised first SLD sheet with saved YOLO breaker boxes and associated OCR labels.")
        st.caption("Blue shows breaker candidates. Orange shows OCR labels.")
    with st.expander("Candidate counts and saved runtimes"):
        summary(results)
    for method in METHOD_ORDER:
        label = "Fine-tuned YOLO + RapidOCR" if method == "yolo_ocr" else METHODS[method]
        with st.expander(f"{label} details", key=f"comparison-details-{method}", on_change="rerun") as details:
            if details.open:
                if method == "yolo_ocr":
                    show_yolo_ocr(pack, sheet, results[method])
                else:
                    run = results[method]
                    show_method(sheet, method, {**run, "cached": method == "yolo" or run["status"] == "Completed"})
