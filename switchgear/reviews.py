"""Session review records and fictional catalogue matching."""

import re
from dataclasses import dataclass, field, replace

from switchgear.estimating import CATALOGUE, PRICE_VERSION, TRANSFORMER, Detection, Prediction, iou


CONFIRMED = "Confirmed"
EXCLUDED = ("Out of scope", "False detection removed")


@dataclass(frozen=True)
class Review:
    kind: str
    evidence: str | None = None
    tag: str | None = None
    feeder: str | None = None
    current: int | None = None
    voltage: str | None = None
    poles: int | None = None
    duty: str | None = None
    status: str = "Needs review"
    note: str = ""


@dataclass
class Draft:
    decisions: dict[str, Review] = field(default_factory=dict)
    added: dict[str, Prediction] = field(default_factory=dict)
    history: list[tuple[str, Review]] = field(default_factory=list)
    page_confirmed: bool = False
    bom_approved: bool = False
    quotation: str | None = None

    def invalidate(self):
        self.page_confirmed = self.bom_approved = False
        self.quotation = None

    def record(self, item, review):
        if self.decisions.get(item) != review:
            self.decisions[item] = review
            self.history.append((item, review))
            self.invalidate()

    def reopen(self):
        for item, review in list(self.decisions.items()):
            if review.status in (CONFIRMED, *EXCLUDED):
                self.record(item, replace(review, status="Reconfirmation required"))
        self.invalidate()


def add_from_drawing(device):
    return Prediction(f"Added-{device.tag}", Detection(device.kind, device.x, device.y),
                      (device.tag,), device.tag)


def from_label(kind, label):
    if label is None:
        return Review(kind)
    return Review(
        kind, label.tag, label.tag, label.feeder, label.current, label.voltage,
        label.poles, label.duty or None, "Needs review" if label.duty else "Missing rating",
    )


def initial_review(prediction, labels):
    review = from_label(prediction.symbol.kind, labels.get(prediction.suggested_label))
    if not review.evidence:
        return replace(review, status="Ambiguous link" if len(prediction.evidence) > 1 else "Missing label")
    return review


def review_issues(review, prediction, source):
    issues = []
    if not source:
        issues.append("Link a source label.")
    elif iou(prediction.symbol, Detection(source.kind, source.x, source.y)) < .5:
        issues.append("The linked label sits beside a different symbol.")
    elif source.kind != review.kind:
        issues.append("The selected class conflicts with the source symbol.")
    if source:
        critical = (
            ("voltage", normalized(source.voltage), normalized(review.voltage)),
            ("rated current", source.current, review.current),
            ("pole count", source.poles, review.poles),
            ("duty / rating", normalized(source.duty), normalized(review.duty)),
        )
        conflicts = [label for label, printed, entered in critical if printed and entered and printed != entered]
        if conflicts:
            issues.append("Conflicts with the printed source: " + ", ".join(conflicts) + ".")
    if not all((review.tag, review.feeder, review.voltage, review.duty)):
        issues.append("Complete the tag, feeder, voltage and duty / rating.")
    if review.kind != TRANSFORMER:
        if not (review.current and review.poles):
            issues.append("Complete the rated current and pole count.")
        duty_current = re.match(r"\s*(\d+)\s*A\b", review.duty or "", re.IGNORECASE)
        if duty_current and int(duty_current[1]) != review.current:
            issues.append("Rated current conflicts with the current in the duty / rating field.")
    return issues


def catalogue_rows():
    return [
        {
            "Part": part, "Class": kind, "Voltage": voltage, "Duty / rating": duty,
            "Rated current (A)": None if kind == TRANSFORMER else 630,
            "Poles": None if kind == TRANSFORMER else 3, "Unit cost (GBP)": price,
        }
        for kind, (part, voltage, duty, price) in CATALOGUE.items()
    ]


def normalized(value):
    return (value or "").strip().casefold()


def bom(drawing, method, predictions, decisions, *, include_excluded=False):
    labels = {device.tag: device for device in drawing.devices}
    priced = {}
    rows = []
    catalogue = catalogue_rows()
    for prediction in predictions:
        review = decisions.get(prediction.id) or initial_review(prediction, labels)
        excluded = review.status in EXCLUDED
        if excluded and not include_excluded:
            continue
        status = review.status
        candidate = None
        if status == CONFIRMED:
            matches = [
                part for part in catalogue if (
                    review.kind, normalized(review.voltage), normalized(review.duty), review.current, review.poles
                ) == (
                    part["Class"], normalized(part["Voltage"]), normalized(part["Duty / rating"]),
                    part["Rated current (A)"], part["Poles"],
                )
            ]
            if review_issues(review, prediction, labels.get(review.evidence)):
                status = "Missing or conflicting evidence"
            elif len(matches) > 1:
                status = "Ambiguous catalogue match"
            elif not matches:
                status = "No catalogue match"
            elif matches[0]["Unit cost (GBP)"] is None:
                status = "Catalogue price missing"
            else:
                candidate, status = matches[0], "Priced"
        part = candidate["Part"] if candidate else None
        cost = candidate["Unit cost (GBP)"] if candidate else None
        tag = review.tag or prediction.id
        if part in priced:
            line = priced[part]
            line["Devices"] += f", {tag}"
            line["Feeder"] += f", {review.feeder}"
            line["Qty"] += 1
            line["Line cost (GBP)"] += cost
            continue
        line = {
            "Part": part, "Devices": tag, "Class": review.kind, "Feeder": review.feeder,
            "Voltage": review.voltage, "Rated current (A)": review.current, "Poles": review.poles,
            "Duty / rating": review.duty, "Qty": 0 if excluded else 1, "Unit cost (GBP)": cost,
            "Line cost (GBP)": cost, "Review status": review.status, "Pricing status": status,
            "Drawing": drawing.id, "Page": drawing.page, "Method": method, "Currency": "GBP",
            "Price list": PRICE_VERSION, "Data": "Demo data",
        }
        rows.append(line)
        if part:
            priced[part] = line
    return rows


def quotation_text(drawing, method, rows, subtotal):
    lines = [
        "Draft quotation — demonstration prices", "",
        f"{drawing.title} | {drawing.id} | Page {drawing.page}",
        f"Reviewed method: {method}",
        f"Fictional GBP catalogue: {PRICE_VERSION}", "",
        "Part | Equipment | Quantity | GBP unit cost | GBP line cost",
    ]
    lines.extend(
        f"{row['Part']} | {row['Devices']} | {row['Qty']} | "
        f"{row['Unit cost (GBP)']:,.2f} | {row['Line cost (GBP)']:,.2f}"
        for row in rows
    )
    lines.extend(("", f"Parts subtotal: GBP {subtotal:,.2f}", ""))
    return "\n".join(lines)
