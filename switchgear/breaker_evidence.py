"""Location-first matching for the three breaker benchmark sheets."""
from collections import Counter
import math
import re


BREAKER_RULES = [
    {"Check": "Assembly count", "Rule": "Count a visibly linked multipole breaker once."},
    {"Check": "Feeder and label", "Rule": "Match each breaker and its rating to its own feeder or device tag."},
    {"Check": "Rating", "Rule": "Check the linked current against the specification. Keep busbar voltage separate."},
    {"Check": "Review", "Rule": "Send missing labels, uncertain matches and rating conflicts for estimator review."},
]


TYPES = r"\b(?:RCCB|MCCB|MCB|ACB)\b"
ORDINALS = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth")
PAGE_LOCATIONS = {
    4: ("1F1", "1F2", "1F3", "1F4", "2F1/2F2/2F3", "3F1/3F2/3F3"),
    54: ("Incomer 1F RCCB", "Incomer 1F MCB", *(f"Outgoing 1F branch #{n}" for n in range(1, 9))),
    31: (*(f"Incoming and battery branch #{n}" for n in range(1, 4)),
         *(f"Outgoing branch #{n}" for n in range(1, 8))),
}


def subtype(value):
    match = re.search(TYPES, str(value or ""), flags=re.I)
    return match.group().upper() if match else None


def amperes(value):
    if isinstance(value, bool):
        return None
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(?:a|amps?)?\s*", str(value), re.I)
    current = float(match[1]) if match else None
    return current if current and math.isfinite(current) else None


def current_label(value):
    return f"{value:g} A" if value is not None else "Not extracted"


def targets_from_records(records):
    reference = records["manual_reference"]
    page = reference["source_page"]
    baseline = records.get("review_observations", {}).get("Manual SLD baseline", {})
    original = {r["circuit"]: r for r in baseline.get("devices", []) if r["sheet"] == page and subtype(r["kind"])}
    locations = PAGE_LOCATIONS.get(page, ())
    expected = sum(r["count"] for r in reference["counts"] if r["class_name"] == "Breaker")
    if (len(locations) != expected or len(original) != expected
            or any(loc not in original for loc in locations)):
        return expected, []
    # These archived locators were visually checked against each anonymized symbol.
    # The original overlay retains its separate provisional status and provenance.
    boxes = {row["id"]: row["box"] for row in reference.get("overlay", {}).get("boxes", [])
             if row["class_name"] == "Breaker"}
    if any(f"B{i}" not in boxes for i in range(1, expected + 1)):
        return expected, []
    targets = []
    for i, location in enumerate(locations, 1):
        key = f"B{i}"
        targets.append({"id": key, "location": location, "box": boxes[key],
                        "type": subtype(original[location]["kind"]), "current": amperes(original[location].get("current_a")),
                        "poles": original[location].get("pole_label")})
    return expected, targets


def candidates_from_run(method, run):
    if not run or run.get("status") == "Not run":
        return None
    if method == "gpt":
        return [
            {"id": f"G{i}", "location": r.get("location"), "tag": r.get("tag"), "box": r.get("box"),
             "type": subtype(r.get("abbreviation")), "current": amperes(r.get("rating_a")),
             "label": r.get("evidence"), "label_boxes": [], "original": r}
            for i, r in enumerate(run.get("candidates", []), 1) if r["class_name"] == "Breaker"
        ]
    labels = {r["id"]: r["box"] for r in run.get("label_blocks", [])}
    return [
        {"id": r["id"], "location": None, "tag": r.get("tag"), "box": r["box"],
         "type": subtype(r.get("subtype")), "current": amperes(r.get("current_a")),
         "label": r.get("raw_label"), "label_boxes": [labels[label] for label in r.get("label_ids", []) if label in labels],
         "reason": r.get("explanation"), "label_review": r.get("status") != "OCR-supported", "original": r}
        for r in run["devices"]
    ]


def text_locator(page, candidate):
    text = (candidate.get("location") or "").casefold()
    tag = (candidate.get("tag") or "").casefold()
    ordinal = [i for i, token in enumerate(ORDINALS, 1) if re.search(rf"\b{token}\b", text)]
    rank = ordinal[0] if len(ordinal) == 1 else None
    if page == 4:
        if re.fullmatch(r"1f[1-4]", tag):
            return int(tag[-1])
        if rank in (1, 2, 3, 4) and "feeder" in text and "left" in text:
            return rank
        if "far right" in text and ("branch" in text or "coupler" in text):
            return 6
        if "main incomer" in text and ("middle-right" in text or "meter" in text):
            return 5
    if page == 54:
        if "below the rccb" in text and "left" in text:
            return 2
        if "main incomer" in text and ("upstream" in text or "far left" in text):
            return 1
        if "outgoing feeder" in text:
            if rank:
                return rank + 2
            if "last" in text and "right" in text:
                return 10
    if page == 31:
        if rank and rank <= 3 and ("from the left" in text or "far left" in text):
            return rank
        if (rank and rank <= 7 and "outgoing feeder" in text
                and any(anchor in text for anchor in ("right", "top busbar", "copper busbar"))):
            return rank + 3
    return None


def intersection_over_union(a, b):
    common = max(0, min(a[2], b[2])-max(a[0], b[0])) * max(0, min(a[3], b[3])-max(a[1], b[1]))
    area = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - common
    return common / area if area else 0


def match_records(page, targets, candidates):
    matches, unmatched, proposals = {}, [], {}
    for c in candidates or []:
        named = text_locator(page, c)
        if named and any(t["id"] == f"B{named}" for t in targets):
            proposals.setdefault(f"B{named}", []).append((1.0, c, "Unique branch description"))
            continue
        locations = sorted(((intersection_over_union(c["box"], t["box"]), t["id"]) for t in targets
                            if c.get("box")), reverse=True)
        if not locations or locations[0][0] < .25:
            unmatched.append((c, "No matching breaker location"))
        elif len(locations) > 1 and locations[1][0] >= .25 and locations[0][0] - locations[1][0] < .12:
            unmatched.append((c, "Ambiguous location · needs review"))
        else:
            score, key = locations[0]
            proposals.setdefault(key, []).append((score, c, "Symbol-box overlap"))
    for key, options in proposals.items():
        options.sort(key=lambda item: item[0], reverse=True)
        score, winner, evidence = options[0]
        if len(options) > 1 and score - options[1][0] < .12:
            unmatched.extend((c, f"Competing predictions at {key} · needs review") for _, c, _ in options)
            continue
        matches[key] = (winner, evidence)
        unmatched.extend((c, f"Additional prediction at {key}") for _, c, _ in options[1:])
    return matches, unmatched


def field_status(candidate, reference, field):
    if reference.get(field) is None:
        return "Reference value unavailable"
    if candidate.get(field) is None:
        return "Not extracted"
    if candidate.get("label_review"):
        return "Needs review"
    return "Matches" if candidate[field] == reference[field] else "Mismatch"


def score(targets, candidates, matches, unmatched):
    if candidates is None or not targets:
        return None
    complete = sum(all(field_status(matches[t["id"]][0], t, field) == "Matches" for field in ("type", "current"))
                   for t in targets if t["id"] in matches)
    return {"detected": len(candidates), "located": len(matches), "missed": len(targets)-len(matches),
            "extra": len(unmatched), "complete": complete}
