"""Deterministic interview fixtures and estimating rules."""

import csv
import io
from dataclasses import dataclass
from html import escape


TRANSFORMER = "Power transformer"
BREAKER = "Circuit breaker"
SWITCH = "Switch/disconnector"
CLASSES = (TRANSFORMER, BREAKER, SWITCH)
METHODS = ("GPT direct interpretation", "Circuit Vision YOLO", "Grounding DINO")
PRICE_VERSION = "DEMO-GBP-01"
CATALOGUE = {
    TRANSFORMER: ("DEMO-TX-1000", "11/0.415 kV", "1000 kVA", 18500),
    BREAKER: ("DEMO-CB-630", "12 kV", "630 A / 25 kA", 4850),
    SWITCH: ("DEMO-DS-630", "12 kV", "630 A", 1750),
}


@dataclass(frozen=True)
class Device:
    tag: str
    kind: str
    feeder: str
    voltage: str
    duty: str
    column: int
    y: int
    poles: int | None = 3
    scope_note: str = ""

    @property
    def current(self):
        first = self.duty.split(" / ")[0]
        return int(first[:-2]) if first.endswith(" A") else None

    @property
    def x(self):
        return 165 + 285 * self.column

    @property
    def raw(self):
        return " · ".join(filter(None, (self.tag, self.voltage, self.duty, f"{self.poles}P" if self.poles else None)))


@dataclass(frozen=True)
class Drawing:
    id: str
    title: str
    bus: str
    devices: tuple[Device, ...]
    page: int = 1
    document_type: str = "Single-line diagram (SLD)"
    source: str = "Original illustrative schematic"


DRAWINGS = (
    Drawing("DEMO-SLD-101", "Main intake", "11 kV", (
        Device("DS-01", SWITCH, "Utility incomer", "12 kV", "630 A", 0, 200),
        Device("CB-01", BREAKER, "Utility incomer", "12 kV", "630 A / 25 kA", 0, 300),
        Device("CB-02", BREAKER, "Process supply", "12 kV", "800 A / 25 kA", 1, 200),
        Device("TX-01", TRANSFORMER, "Process supply", "11/0.415 kV", "1000 kVA", 1, 300, None),
        Device("CB-03", BREAKER, "Building services", "12 kV", "", 2, 200),
    )),
    Drawing("DEMO-SLD-202", "Sectionalised distribution", "11 kV", (
        Device("CB-11", BREAKER, "North feeder", "12 kV", "630 A / 25 kA", 0, 200),
        Device("DS-11", SWITCH, "North feeder", "12 kV", "630 A", 0, 300),
        Device("DS-12", SWITCH, "Bus section", "12 kV", "800 A", 1, 200),
        Device("CB-12", BREAKER, "South feeder", "12 kV", "630 A / 25 kA", 2, 200),
    )),
    Drawing("DEMO-SLD-303", "Workshop supply", "11 kV", (
        Device("CB-21", BREAKER, "Workshop A", "12 kV", "630 A / 25 kA", 0, 200),
        Device("TX-21", TRANSFORMER, "Workshop A", "11/0.415 kV", "1000 kVA", 0, 300, None),
        Device("CB-22", BREAKER, "Workshop B", "12 kV", "630 A / 25 kA", 1, 200),
        Device("TX-22", TRANSFORMER, "Workshop B", "11/0.415 kV", "800 kVA", 1, 300, None, "Existing - retain"),
        Device("DS-21", SWITCH, "Spare feeder", "12 kV", "630 A", 2, 200),
    )),
    Drawing("DEMO-SLD-303", "Workshop supply", "11 kV", (
        Device("DS-23", SWITCH, "Extension", "12 kV", "630 A", 0, 200),
        Device("CB-23", BREAKER, "Extension", "12 kV", "630 A / 25 kA", 0, 300),
    ), page=2),
)


@dataclass(frozen=True)
class Detection:
    kind: str
    x: int
    y: int

    @property
    def box(self):
        return self.x - 23, self.y - 24, self.x + 23, self.y + 24


def reference(drawing):
    return tuple(Detection(d.kind, d.x, d.y) for d in drawing.devices)


@dataclass(frozen=True)
class Prediction:
    id: str
    symbol: Detection
    evidence: tuple[str, ...] = ()
    suggested_label: str | None = None


def load_drawings():
    return DRAWINGS


def load_results(drawing):
    """Read the three saved demo runs for a single drawing page."""
    devices = drawing.devices
    truth = reference(drawing)
    # Workshop GPT links CB-21 to the neighbouring breaker label.
    gpt_links = {"CB-21": "CB-22"}
    gpt = tuple(
        Prediction(f"D{index + 1:02}", Detection(box.kind, box.x + 4, box.y + 2),
                   (device.tag,), gpt_links.get(device.tag, device.tag))
        for index, (box, device) in enumerate(zip(truth, devices))
        if index != len(devices) - 1 or len(devices) == 2
    )
    yolo = []
    for index, (box, device) in enumerate(zip(truth, devices)):
        candidates = (device.tag,)
        suggested = device.tag
        if device.tag == "CB-02":
            candidates = ("CB-02", "CB-03")
            suggested = None
        yolo.append(Prediction(f"D{index + 1:02}", box, candidates, suggested))
    yolo.append(Prediction("FP01", Detection(SWITCH, 735, 350)))
    dino = tuple(
        Prediction(f"D{index:02}", Detection(box.kind, box.x - 7, box.y + 4),
                   (device.tag,), device.tag)
        for index, (box, device) in enumerate(zip(truth, devices), 1)
    )
    return dict(zip(METHODS, (gpt, tuple(yolo), None if drawing.id == "DEMO-SLD-202" else dino)))


def iou(a, b):
    ax1, ay1, ax2, ay2 = a.box
    bx1, by1, bx2, by2 = b.box
    overlap = max(0, min(ax2, bx2) - max(ax1, bx1)) * max(0, min(ay2, by2) - max(ay1, by1))
    return overlap / ((ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - overlap)


def match(truth, predictions):
    """Maximum-cardinality, class-aware one-to-one matches at IoU >= 0.5."""
    owner = {}

    def assign(prediction_index, visited):
        prediction = predictions[prediction_index]
        for index, target in enumerate(truth):
            if index in visited or target.kind != prediction.kind or iou(target, prediction) < .5:
                continue
            visited.add(index)
            if index not in owner or assign(owner[index], visited):
                owner[index] = prediction_index
                return True
        return False

    for index in range(len(predictions)):
        assign(index, set())
    return owner


def comparison(drawing, runs):
    truth = reference(drawing)
    if not truth:
        return []
    rows = []
    for method, result in runs.items():
        if result is None:
            continue
        predictions = tuple(item.symbol for item in result)
        correct = len(match(truth, predictions))
        rows.append({
            "Method": method, "Matched": correct, "Missed": len(truth) - correct,
            "False": len(predictions) - correct,
            "Precision": correct / len(predictions) if predictions else None,
            "Recall": correct / len(truth),
        })
    return rows


def to_csv(rows, columns):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow({
            key: "'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")) else value
            for key, value in row.items()
        })
    return output.getvalue()


def diagram(drawing, predictions=(), selected=None, linked=None):
    """Draw all evidence and boxes in the same fixed page coordinate system."""
    label = f"{drawing.title}, page {drawing.page}"
    if selected:
        label += f", selected symbol at {selected.x}, {selected.y}"
    if linked:
        label += ", highlighted labels " + ", ".join(device.tag for device in linked)
    parts = [
        f'<svg role="img" aria-label="{escape(label)}" viewBox="0 0 940 450" width="100%" '
        'xmlns="http://www.w3.org/2000/svg" style="display:block;background:#fbfcfe;border-radius:10px">',
        '<defs><pattern id="paper-grid" width="20" height="20" patternUnits="userSpaceOnUse">'
        '<path d="M20 0H0V20" fill="none" stroke="#e9eef5" stroke-width="1"/></pattern></defs>',
        '<rect width="940" height="450" fill="url(#paper-grid)"/>',
        '<g font-family="Consolas, monospace" fill="#172a45">',
        f'<text x="30" y="39" font-size="20" font-weight="bold">{escape(drawing.id)} / {escape(drawing.title.upper())}</text>',
        f'<text x="30" y="83" font-size="14">{drawing.bus} SYSTEM BUS</text>',
        '<path d="M30 116H901" stroke="#244775" stroke-width="5"/>',
    ]
    for column in range(3):
        devices = [device for device in drawing.devices if device.column == column]
        if not devices:
            continue
        x = devices[0].x
        cursor = 116
        for device in devices:
            y = device.y
            parts.append(f'<path d="M{x} {cursor}V{y - 19}" stroke="#172a45" stroke-width="2"/>')
            if device.kind == TRANSFORMER:
                parts.extend(f'<circle cx="{x}" cy="{y + offset}" r="11" fill="none" stroke="#172a45" stroke-width="2"/>' for offset in (-8, 8))
            elif device.kind == BREAKER:
                parts.append(f'<rect x="{x - 11}" y="{y - 19}" width="22" height="38" fill="white" stroke="#172a45" stroke-width="2"/>')
            else:
                parts.append(f'<path d="M{x} {y + 19}l13 -28" stroke="#172a45" stroke-width="2"/>')
                parts.extend(f'<circle cx="{x}" cy="{y + offset}" r="3" fill="white" stroke="#172a45" stroke-width="2"/>' for offset in (-19, 19))
            if linked and device in linked:
                parts.append(f'<rect x="{x + 28}" y="{y - 21}" width="198" height="49" rx="4" fill="#d0f4df"/>')
            parts.append(f'<text x="{x + 34}" y="{y - 7}" font-size="15" font-weight="bold">{escape(device.tag)}</text>')
            parts.append(f'<text x="{x + 34}" y="{y + 10}" font-size="13">{escape(device.voltage)}</text>')
            parts.append(f'<text x="{x + 34}" y="{y + 25}" font-size="13">{escape(device.duty or "Rating missing")}{f" · {device.poles}P" if device.poles else ""}</text>')
            if device.scope_note:
                parts.append(f'<text x="{x + 34}" y="{y + 43}" font-size="13">{escape(device.scope_note)}</text>')
            cursor = y + 19
        parts.append(f'<path d="M{x} {cursor}V368l-5 -8m5 8l5 -8" fill="none" stroke="#172a45" stroke-width="2"/>')
        parts.append(f'<text x="{x}" y="395" text-anchor="middle" font-size="14">{escape(devices[0].feeder.upper())}</text>')
    for detection in predictions:
        x1, y1, x2, y2 = detection.box
        color = dict(zip(CLASSES, ("#8042b3", "#087d76", "#bd6100")))[detection.kind]
        parts.append(f'<rect x="{x1}" y="{y1}" width="{x2-x1}" height="{y2-y1}" fill="none" stroke="{color}" stroke-width="3"/>')
    if selected:
        x1, y1, x2, y2 = selected.box
        parts.append(f'<rect x="{x1}" y="{y1}" width="{x2-x1}" height="{y2-y1}" fill="none" '
                     'stroke="#0756a2" stroke-width="4" stroke-dasharray="7 3"/>')
    parts.append(f'<text x="30" y="428" font-size="12">PAGE {drawing.page}  /  ORIGINAL ILLUSTRATIVE SCHEMATIC</text></g></svg>')
    return "".join(parts)
