"""Local OCR over frozen YOLO breaker candidates and reviewable label association."""
import hashlib
from importlib.metadata import version
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont, ImageOps

from extraction_comparison import SOURCE_HASH, local_inputs, run_method

# Visually reviewed mechanical linkage regions on the exact ACP-1 first sheet.
ACP1_LINKAGES = ((260, 350, 426, 418), (260, 482, 389, 552))
BLUE, ORANGE = "#075fb8", "#b84600"


def center(box):
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


def bounds(boxes):
    axes = list(zip(*boxes))
    return [min(axes[0]), min(axes[1]), max(axes[2]), max(axes[3])]


def linked_candidates(raw, sheet_page, source_hash):
    devices = [dict(row, members=[row["id"]]) for row in raw]
    if (sheet_page, source_hash) != (54, SOURCE_HASH):
        return devices
    for left, top, right, bottom in ACP1_LINKAGES:
        poles = [r for r in devices if left <= center(r["box"])[0] <= right
                 and top <= center(r["box"])[1] <= bottom]
        if len(poles) >= 2:
            devices = [r for r in devices if r not in poles]
            members = [r["id"] for r in poles]
            devices.append({"id": "+".join(members), "members": members, "class_name": "Breaker",
                            "box": bounds([r["box"] for r in poles]),
                            "linkage": "Visible dashed mechanical linkage on the ACP-1 incomer."})
    return devices


def crop_bounds(box, size):
    l, t, r, b = box
    return [max(0, math.floor(l) - 82), max(0, math.floor(t) - 36),
            min(size[0], math.ceil(r) + 48), min(size[1], math.ceil(b) + 36)]


def overlap_fraction(a, b):
    shared = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    return shared / min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))


def read_lines(image, candidates, engine):
    import numpy as np

    crops, all_lines = {}, []
    scale, pad = 4, 8
    for row in candidates:
        crop = crop_bounds(row["box"], image.size)
        crops[row["id"]] = crop
        chip = ImageOps.autocontrast(image.crop(crop).convert("L"))
        chip = chip.resize((chip.width * scale, chip.height * scale), Image.Resampling.LANCZOS)
        chip = ImageOps.expand(chip, pad, fill=255)
        words, _ = engine(np.asarray(chip.convert("RGB")), use_det=True, use_cls=False, use_rec=True)
        for polygon, text, confidence in words or []:
            xs, ys = zip(*polygon)
            box = [crop[0] + (min(xs) - pad) / scale, crop[1] + (min(ys) - pad) / scale,
                   crop[0] + (max(xs) - pad) / scale, crop[1] + (max(ys) - pad) / scale]
            if box[0] < box[2] and box[1] < box[3] and text.strip():
                all_lines.append({"box": box, "text": text.strip(), "confidence": float(confidence)})
    kept = []
    for line in sorted(all_lines, key=lambda v: -v["confidence"]):
        if not any(overlap_fraction(line["box"], other["box"]) >= .70 for other in kept):
            kept.append(line)
    # The detector can clip a faint trailing A or B. Re-read that line using
    # the experiment's recognition-only path and a small horizontal margin.
    for line in kept:
        original = line["text"].upper()
        if not re.fullmatch(r"\d+(?:\.\d+)?|MCC", original):
            continue
        x0, y0, x1, y1 = line["box"]
        region = (max(0, math.floor(x0) - 2), max(0, math.ceil(y0)),
                  min(image.width, math.ceil(x1) + 13), min(image.height, math.floor(y1)))
        chip = ImageOps.autocontrast(image.crop(region).convert("L"))
        chip = chip.resize((chip.width * scale, chip.height * scale), Image.Resampling.LANCZOS)
        chip = ImageOps.expand(chip, pad, fill=255)
        reread, _ = engine(np.asarray(chip.convert("RGB")), use_det=False, use_cls=False, use_rec=True)
        expected = "MCCB" if original == "MCC" else original + "A"
        if reread and reread[0][0].upper().replace(" ", "") == expected and float(reread[0][1]) >= .80:
            line.update(text=reread[0][0], confidence=float(reread[0][1]),
                        recognition_crop=list(region), original_text=line["text"], box=list(region))
    return sorted(kept, key=lambda v: (v["box"][1], v["box"][0])), crops


def parse_label(text):
    value = text.upper()
    subtype = re.search(r"\b(?:RCCB|MCCB|MCB|ACB)\b", value)
    current = re.findall(r"\b(\d+(?:\.\d+)?)\s*A\b", value)
    poles = re.search(r"\b(?:[1-4]\s*P(?:\s*\+\s*N)?|TP(?:\s*\+\s*N)?|DPDC|SP|DP|FP)\b", value)
    pole_map = {"SP": "1", "DP": "2", "DPDC": "2", "TP": "3", "FP": "4", "TP+N": "3 + neutral"}
    pole_text = re.sub(r"\s+", "", poles.group()) if poles else ""
    return {"subtype": subtype.group() if subtype else None,
            "current_a": float(current[0]) if len(set(current)) == 1 else None,
            "poles": pole_map.get(pole_text, pole_text.replace("P+N", " + neutral").replace("P", "")) or None}


def aligned_blocks(lines):
    blocks = []
    for line in lines:
        x, y = center(line["box"])
        # Only stack vertically adjacent text lines in the same label column.
        peers = []
        for block in blocks:
            last = block[-1]["box"]
            lx, ly = center(last)
            if 2 <= y - ly <= 16 and (abs(x - lx) <= 8 or abs(line["box"][0] - last[0]) <= 7):
                peers.append((abs(x - lx), block))
        if peers:
            min(peers, key=lambda pair: pair[0])[1].append(line)
        else:
            blocks.append([line])
    return [
        {"id": f"L{i}", "box": bounds([row["box"] for row in lines]), "lines": lines,
         "text": " ".join(row["text"] for row in lines)}
        for i, lines in enumerate(blocks, 1)
    ]


def horizontal_leader(image, label, symbol):
    """Only count a clear horizontal ink bridge in the gap between the boxes."""
    left, right = sorted((label, symbol), key=lambda box: box[0])
    start, end = math.ceil(left[2]), math.floor(right[0])
    top, bottom = math.ceil(max(label[1], symbol[1], 0)), math.floor(min(label[3], symbol[3], image.height))
    if not 9 <= end - start <= 60 or bottom <= top:
        return False
    for y in range(top, bottom):
        ink = [image.getpixel((x, y)) < 95 for x in range(start, end)]
        if ink[0] and ink[-1] and sum(ink) >= .95 * len(ink):
            return True
    return False


def associate(image, devices, labels):
    grayscale = image.convert("L")
    choices = {row["id"]: [] for row in devices}
    for label in labels:
        fields = parse_label(label["text"])
        lookalike = bool(re.search(r"LOAD\s*BREAK|DISCONNECTOR|ISOLATOR", label["text"].upper()))
        if not (fields["subtype"] or fields["current_a"] is not None or lookalike):
            continue
        lx, ly = center(label["box"])
        ranked = []
        for row in devices:
            bx, by = center(row["box"])
            gap = max(0, row["box"][0] - label["box"][2], label["box"][0] - row["box"][2])
            dy = abs(ly - by)
            if gap > 62 or dy > max(36 if lookalike else 28, (row["box"][3] - row["box"][1]) / 2 + 7):
                continue
            if any(min(lx, bx) + 5 < center(other["box"])[0] < max(lx, bx) - 5
                   and abs(center(other["box"])[1] - by) < 24 for other in devices if other is not row):
                continue
            leader = horizontal_leader(grayscale, label["box"], row["box"])
            ranked.append(((not leader, dy > 14, gap + dy), row, leader))
        ranked.sort(key=lambda item: item[0])
        if not ranked:
            continue
        best = ranked[0]
        plausible = [r for r in ranked if r[0][:2] == best[0][:2] and r[0][2] <= best[0][2] + 12]
        for rank, row, leader in plausible:
            choices[row["id"]].append((label, fields, leader, len(plausible) > 1, rank))
    for row in devices:
        links = sorted(choices[row["id"]], key=lambda item: (
            item[2] is False, not bool(item[1]["subtype"]), item[4], item[0]["id"]))
        row.update(status="Needs review", subtype=None, current_a=None, poles=None,
                   label_ids=[], explanation="No legible breaker label in the same feeder region.")
        if not links:
            continue
        label, fields, leader, shared, rank = links[0]
        conflicting = len(links) > 1 and links[1][1]["subtype"] and links[1][1] != fields
        row.update(label_ids=[label["id"]], raw_label=label["text"])
        if shared or conflicting:
            row["explanation"] = "Competing symbol or label matches. Confirm the association on the drawing."
            continue
        if re.search(r"LOAD\s*BREAK|DISCONNECTOR|ISOLATOR", label["text"].upper()):
            row["explanation"] = "Nearby text names a switch or isolator. Check the symbol class on the drawing."
            continue
        if not fields["subtype"]:
            row["explanation"] = "Nearby text gives a rating without a breaker subtype. Check the symbol and linked text."
            continue
        row.update(fields)
        side = "left" if center(label["box"])[0] < center(row["box"])[0] else "right"
        basis = "A visible horizontal ink bridge links the boxes." if leader else (
            f"Label to the {side} of the symbol within the same feeder region"
            + (", at the same height." if not rank[1] else "."))
        row["explanation"] = basis + (" " + row["linkage"] if row.get("linkage") else "")
        if fields["current_a"] is not None and not fields["current_a"].is_integer():
            row["current_a"] = None
            row["explanation"] += " Check the decimal rating in the OCR transcription against the drawing."
        elif fields["current_a"] is not None:
            row["status"] = "OCR-supported"
        else:
            row["explanation"] += " The label alone does not establish both breaker type and current."
    return devices


def paint_overlay(image, result, selection=None, *, label_color=ORANGE):
    image = image.copy()
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=18)
    selected = next((row for row in result["devices"] if row["id"] == selection), None)
    linked = {label for row in result["devices"] for label in row["label_ids"]}
    for rows, color, field in ((result["raw_candidates"], BLUE, "members"),
                               ([row for row in result["label_blocks"] if row["id"] in linked], label_color, "label_ids")):
        for row in rows:
            box = row["box"]
            active = selected is not None and row["id"] in selected[field]
            draw.rectangle(box, outline=color, width=6 if active else 2)
            draw.text((box[0], max(0, box[1] - 18)), row["id"], fill=color, font=font,
                      stroke_width=2, stroke_fill="white")
    return image


def run_yolo_ocr(pack, sheet, config):
    yolo = run_method(pack, sheet, "yolo", config)
    if yolo["status"] != "Completed":
        raise ValueError(yolo.get("detail") or yolo["status"])
    python, _, _ = local_inputs("yolo", config)
    ocr_site = Path(config.get("SLD_OCR_SITE") or Path.home() / "AppData/Local/Temp/rnb-yolo2/ocr-site")
    if not (ocr_site / "rapidocr_onnxruntime").is_dir():
        raise ValueError("The retained RapidOCR integration is unavailable. Set SLD_OCR_SITE to its install directory.")
    packages = sorted(p.name for p in ocr_site.glob("*.dist-info"))
    provenance = {"source_sha256": sheet.source_hash, "render_sha256": sheet.render_hash, "page": sheet.page,
                  "yolo_model": yolo["model"], "yolo_settings": yolo["settings"], "ocr_packages": packages,
                  "association_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    key = hashlib.sha256(json.dumps(provenance, sort_keys=True).encode()).hexdigest()[:24]
    folder = pack.folder / "comparison"
    report = folder / f"yolo-ocr-{key}.json"
    overlay = folder / f"yolo-ocr-{key}.png"
    if report.is_file() and overlay.is_file():
        return {**json.loads(report.read_text(encoding="utf-8")), "cached": True}
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="sld-ocr-") as temp:
        work = Path(temp)
        (work / "sheet.png").write_bytes(sheet.png)
        (work / "job.json").write_text(json.dumps({
            **provenance, "ocr_site": str(ocr_site), "raw_candidates": yolo["candidates"],
        }), encoding="utf-8")
        completed = subprocess.run([str(python), "-B", str(Path(__file__).resolve()), str(work)],
                                   capture_output=True, text=True, timeout=180, check=False)
        if completed.returncode:
            raise ValueError((completed.stderr.strip().splitlines() or ["RapidOCR did not return results."])[-1])
        result = json.loads((work / "result.json").read_text(encoding="utf-8"))
        overlay.write_bytes((work / "overlay.png").read_bytes())
        result["overlay_file"] = overlay.name
        report.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        return result


def worker(work):
    job = json.loads((work / "job.json").read_text(encoding="utf-8"))
    sys.path.insert(0, job.pop("ocr_site"))
    from rapidocr_onnxruntime import RapidOCR

    raw = [dict(row, id=f"B{i}") for i, row in enumerate(job.pop("raw_candidates"), 1)]
    devices = linked_candidates(raw, job["page"], job["source_sha256"])
    with Image.open(work / "sheet.png") as source:
        image = source.convert("RGB")
    engine = RapidOCR(intra_op_num_threads=2, inter_op_num_threads=2, print_verbose=False)
    # Collect both tight-candidate neighbourhoods and assembly neighbourhoods.
    windows = {row["id"]: row for row in (*raw, *devices)}
    lines, crops = read_lines(image, windows.values(), engine)
    labels = aligned_blocks(lines)
    result = {**job, "ocr_version": version("rapidocr-onnxruntime"), "raw_candidates": raw,
              "ocr_lines": lines, "label_blocks": labels, "crop_bounds": crops,
              "devices": associate(image, devices, labels)}
    (work / "result.json").write_text(json.dumps(result), encoding="utf-8")
    paint_overlay(image, result).save(work / "overlay.png")


if __name__ == "__main__":
    worker(Path(sys.argv[1]))
