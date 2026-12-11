"""Publish the saved results and structured evidence for the three examples."""
from argparse import ArgumentParser
from csv import DictReader
import json
import re

from switchgear.breaker_evidence import BREAKER_RULES
from switchgear.comparison_ui import comparison_sheet, load_yolo_ocr, manual_reference
from switchgear.extraction_comparison import CIRCUIT_BOUNDS, available_results, configuration, options
from scripts.refresh_dino import RESULT_NAME
from switchgear.sld_examples import BREAKER_PRICE_GROUPS, EXAMPLES, anonymized_drawings, load_evidence_packs
from switchgear.sld_reference import load_extractions, load_reference, validation_rows
from switchgear.sld_turso import DatabaseError, publish, read_records


def structured_run(run):
    return {key: val for key, val in run.items() if key not in ("cached", "overlay_file")
            and not (key == "raw" and run.get("method") == "gpt")}


def cropped_dino(pack, public):
    path = pack.folder / "comparison" / RESULT_NAME
    if not path.is_file():
        return None
    run = json.loads(path.read_text(encoding="utf-8"))
    if (run.get("drawing_id"), run.get("source_sha256"), run.get("page"), run.get("method"),
            run.get("status")) != (public.id, public.sha256, 1, "dino", "Completed"):
        raise DatabaseError(f"The cropped DINO result does not match {public.id}.")
    model, settings = configuration("dino", {})
    if (run.get("model") != model or any(run["settings"].get(key) != value for key, value in settings.items())
            or run["settings"].get("input_bounds_xyxy") != CIRCUIT_BOUNDS[pack.drawing.id]):
        raise DatabaseError(f"The cropped DINO settings do not match {public.id}.")
    return run


def breaker_only_records(pack, public):
    records = {}
    for method in ("gpt", "dino"):
        path = pack.folder / "comparison" / f"{method}-breaker-v1.json"
        if not path.is_file():
            continue
        run = json.loads(path.read_text(encoding="utf-8"))
        if (run.get("drawing_id"), run.get("source_sha256"), run.get("page"), run.get("method"),
                run.get("status"), run.get("settings", {}).get("scope_version")) != (
                public.id, public.sha256, 1, method, "Completed", "breaker-v1"):
            raise DatabaseError(f"The breaker-only {method} result does not match {public.id}.")
        records[f"{method}_breaker_v1"] = structured_run(run)
    return records


def pricing_and_rules(pack, price_rows):
    group = BREAKER_PRICE_GROUPS[pack.source_pages[0]]
    rows = [row for row in price_rows if row["example_id"] == group]
    if not rows or any(row["price_origin"] != "SYNTHETIC_TEST_ONLY" for row in rows):
        raise DatabaseError(f"Expected an illustrative price list for {pack.drawing.title}.")
    return {"breaker_rules": BREAKER_RULES, "breaker_price_list": rows}


def main(presentation_data_only=False):
    with (EXAMPLES / "SYNTHETIC_TEST_PRICES.csv").open(encoding="utf-8-sig", newline="") as source:
        price_rows = list(DictReader(source))
    public_drawings = anonymized_drawings()
    for id_, pack in load_evidence_packs().items():
        public = public_drawings[id_]
        presentation_records = pricing_and_rules(pack, price_rows)
        if presentation_data_only:
            publish(public.id, presentation_records)
            if read_records(public.id, tuple(presentation_records)) != presentation_records:
                raise DatabaseError(f"Verification failed for {public.id} pricing and rules.")
            print(f"Published and verified illustrative pricing and breaker rules for {public.id}.", flush=True)
            continue
        config = options()
        stat = public.original.stat()
        sheet = comparison_sheet(pack, (stat.st_size, stat.st_mtime_ns), public)
        spec = load_reference(pack)
        runs = available_results(pack, sheet, config)
        if cropped := cropped_dino(pack, public):
            runs["dino"] = cropped
        ocr = load_yolo_ocr(pack, sheet, config)
        if any(run["status"] != "Completed" for run in runs.values()) or "error" in ocr:
            raise DatabaseError(f"Saved extraction results are missing for {public.id}.")
        records = {
            **presentation_records,
            "specification": spec,
            "rules": validation_rows(spec),
            "manual_reference": manual_reference(pack, sheet),
            "review_observations": load_extractions(pack.folder, id_),
            "yolo_ocr": structured_run(ocr),
            **{method: structured_run(result) for method, result in runs.items()},
            **breaker_only_records(pack, public),
        }
        domain_notes = (pack.folder / "domain_rules.txt").read_text(encoding="utf-8")
        records["domain_rules"] = [
            {"id": code, "rule": " ".join(text.split())}
            for code, text in re.findall(r"^([A-Z0-9]+-\d+)\.\s+(.*?)(?=^[A-Z0-9]+-\d+\.|\Z)",
                                         domain_notes, flags=re.M | re.S)
        ]
        transcription = pack.folder / "reference.v1.json"
        if transcription.is_file():
            records["specification_transcription"] = json.loads(transcription.read_text(encoding="utf-8"))
        for path in sorted((pack.folder / "comparison").glob("gpt-*.json")):
            history = json.loads(path.read_text(encoding="utf-8"))
            if history["status"] == "Completed" and history["page"] == sheet.page:
                records[f"gpt_history:{path.stem}"] = structured_run(history)
        publish(public.id, records)
        assert read_records(public.id, tuple(records)) == records
        print(f"Published and verified {public.id}: {len(records)} structured records.", flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--presentation-data-only", action="store_true",
                        help="Publish only the illustrative price list and displayed breaker rules.")
    try:
        main(parser.parse_args().presentation_data_only)
    except DatabaseError as error:
        raise SystemExit(str(error)) from None
