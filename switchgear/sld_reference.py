"""Compare saved SLD-only observations against a drawing-package reference."""

import json
import re
from collections import defaultdict


MATCH = "Matches reference"
CONFLICT = "Conflict"
REFERENCE_ONLY = "Reference only"
NEEDS_REVIEW = "Needs review"

EXTRACTION_FILES = {
    "GPT direct interpretation": "gpt",
    "Circuit Vision YOLO": "yolo",
    "Grounding DINO": "dino",
    "Manual SLD baseline": "manual",
}


def load_reference(pack):
    path = pack.folder / "phase1.v1.json"
    if not path.is_file():
        return None
    reference = json.loads(path.read_text(encoding="utf-8"))
    if (reference["version"], reference["drawing_id"], reference["document_number"]) != (
        1, pack.drawing.id, pack.document_number,
    ):
        raise ValueError("The reference does not belong to this drawing package.")
    return reference


def load_extractions(folder, drawing_id):
    """Load completed observations independently of the specification and BOM."""
    runs = {}
    for method, slug in EXTRACTION_FILES.items():
        path = folder / f"extraction.{slug}.v1.json"
        if path.is_file():
            run = json.loads(path.read_text(encoding="utf-8"))
            if run["version"] != 1 or run["drawing_id"] != drawing_id:
                raise ValueError(f"The saved {method} extraction belongs to another drawing package.")
            runs[method] = run
    return runs



SOURCE = "Source-backed"
DEMO = "Demo assumption"
NO_REQUIREMENT = "No source-backed requirement available"
TABLE_LABEL = "Prepared from the original documents for this MVP test"
BREAKER_TYPES = {"ACB", "MCCB", "MCB", "RCCB"}
FIELDS = {
    "subtype": ("Subtype", ""),
    "current_a": ("Rated current", " A"),
    "pole_label": ("Poles", ""),
    "breaking_capacity_ka": ("Breaking capacity", " kA"),
    "residual_current_ma": ("Residual current", " mA"),
    "supply": ("Supply", ""),
    "fuse_type": ("Fuse type", ""),
    "link_current_a": ("Link current", " A"),
    "base_current_a": ("Base current", " A"),
}


def device_class(kind):
    token = kind.strip().upper()
    if token in BREAKER_TYPES or token == "CIRCUIT BREAKER":
        return "Circuit breaker"
    if token in {"FUSE", "FUSE LINK", "FUSE-WITH-BASE ASSEMBLY"}:
        return "Fuse"
    return None


def circuit_key(device):
    location = device.get("circuit") or device.get("feeder") or ""
    return device["sheet"], re.sub(r"[,/\s]+", "/", location.strip().casefold())


def display_value(field, value):
    return "" if value is None else f"{value}{FIELDS[field][1]}"


def specification_rows(reference):
    for row in reference["requirements"]:
        values = [
            f"{FIELDS[key][0]} {display_value(key, value)}"
            for key, value in row["values"].items()
        ]
        if row["quantity"] is not None:
            values.append(f"Qty {row['quantity']} ({row['counting_unit']})")
        if row["caveat"]:
            values.append(row["caveat"])
        yield {
            "Device / circuit": f"{row['device']} · {row['circuit_label']}",
            "Requirements": " · ".join(values) or NO_REQUIREMENT,
            "Basis": row["basis"], "Source": row["source"],
        }


def validation_rows(reference):
    return [
        {"Check": "Classify", "Rule": "Retain the breaker subtype. Use symbol and circuit context to separate fuse links, holders and disconnectors."},
        {"Check": "Match and compare", "Rule": "Match the device or circuit first. Check breaker current and breaking capacity separately, and fuse-link and fuse-base current separately."},
        {"Check": "Count", "Rule": "Require the same drawing scope and unit. Count individual links, sets and assemblies separately."},
        {"Check": "Review", "Rule": "Use Reference only for attributes unavailable from the SLD. Send gaps, ambiguous matches and conflicts to the estimator. Demo assumptions are test-only."},
        {"Check": "This board", "Rule": reference["board_rule"]},
    ]


def observed_subtype(device):
    kind = device["kind"].strip().upper()
    return device.get("subtype") or (kind if kind in BREAKER_TYPES else None)


def check_reference(reference, extraction):
    """Apply scoped reference data to already completed SLD-only observations."""
    if reference["drawing_id"] != extraction["drawing_id"]:
        raise ValueError("The extraction and reference belong to different drawings.")

    results = []

    def add(row, check, actual, expected, status):
        results.append({
            "Device / circuit": row["circuit_label"], "Check": check,
            "Extracted SLD value": actual, "Reference value": expected, "Basis": row["basis"],
            "Source": row["source"], "Check result": status,
            "Estimator": "Review evidence" if status in {NEEDS_REVIEW, CONFLICT, REFERENCE_ONLY} else "",
        })

    extracted = defaultdict(list)
    run_sheets = set(extraction["source_sheets"])
    for device in extraction["devices"]:
        if device["sheet"] in run_sheets:
            extracted[circuit_key(device)].append(device)
    scope = set(reference["source_sheets"])
    full_scope = run_sheets == scope and set(extraction.get("complete_device_sheets", ())) == scope
    mapped = set()

    for row in reference["requirements"]:
        keys = {circuit_key(position) for position in row["positions"]}
        mapped.update((row["device"], key) for key in keys)
        if not keys:
            add(row, "Device / circuit mapping", "", row["caveat"] or NO_REQUIREMENT, NEEDS_REVIEW)
            continue
        count = 0
        quantity_checkable = full_scope
        for position in row["positions"]:
            key = circuit_key(position)
            nearby = extracted.get(key, [])
            candidates = [d for d in nearby if device_class(d["kind"]) == row["device"]]
            locator = f"PDF p. {position['sheet']}, {position['circuit']}"
            if row["quantity"] == 0:
                count += len(candidates)
                quantity_checkable &= all(
                    d.get("counting_unit", "fuse symbol") == row["counting_unit"] for d in candidates
                ) and not any(d["kind"].casefold().startswith("unconfirmed fuse") for d in nearby)
                continue
            if len(candidates) != 1:
                add(row, f"{locator} · identity", ", ".join(d["kind"] for d in nearby),
                    row["device"] if row["basis"] == SOURCE else "Demo assumption requires a matched fuse",
                    NEEDS_REVIEW)
                quantity_checkable = False
                continue

            device = candidates[0]
            if row["device"] == "Fuse" and row["basis"] == SOURCE:
                add(row, f"{locator} · device class", device["kind"], "Fuse", MATCH)
            for field, expected in row["values"].items():
                actual = observed_subtype(device) if field == "subtype" else device.get(field)
                if field == "pole_label" and actual == "TP+N":
                    status = NEEDS_REVIEW
                elif row["basis"] == DEMO:
                    status = (NEEDS_REVIEW if actual is None else
                              "Matches demo assumption" if actual == expected else "Differs from demo assumption")
                elif actual is None:
                    status = REFERENCE_ONLY
                else:
                    status = MATCH if actual == expected else CONFLICT
                add(row, f"{locator} · {FIELDS[field][0]}", display_value(field, actual),
                    display_value(field, expected), status)

            if row["device"] == "Circuit breaker":
                countable = (
                    device.get("counting_unit", "breaker") == row["counting_unit"]
                    and observed_subtype(device) == row["values"].get("subtype")
                    and device.get("current_a") == row["values"].get("current_a")
                )
            else:
                countable = device.get("counting_unit") == row["counting_unit"]
                if countable and row["basis"] == SOURCE:
                    add(row, f"{locator} · assembly identity", device["counting_unit"],
                        row["counting_unit"], MATCH)
            count += int(countable)
            quantity_checkable &= countable

        expected_qty = row["quantity"]
        if expected_qty is not None:
            if row["device"] == "Circuit breaker":
                quantity_checkable &= not any(
                    device_class(device["kind"]) == "Circuit breaker"
                    and observed_subtype(device) in (None, row["values"].get("subtype"))
                    and device.get("current_a") in (None, row["values"].get("current_a"))
                    for key, devices in extracted.items() if key[0] in scope and key not in keys
                    for device in devices
                )
            label = "Absence" if expected_qty == 0 else "Quantity"
            actual = f"{count} ({row['counting_unit']})" if quantity_checkable else ""
            expected = f"{expected_qty} ({row['counting_unit']})"
            status = (MATCH if count == expected_qty else CONFLICT) if quantity_checkable else NEEDS_REVIEW
            add(row, label, actual, expected, status)

    for key, devices in extracted.items():
        for device in devices:
            kind = device_class(device["kind"])
            if kind and (kind, key) not in mapped:
                add({"circuit_label": f"PDF p. {key[0]}, {device.get('circuit') or device.get('feeder') or 'unidentified circuit'}",
                     "basis": "SLD only", "source": ""},
                    "Device / circuit mapping", device["kind"], NO_REQUIREMENT, NEEDS_REVIEW)
    return results
