"""Run the Stage 1 comparison and reopen immutable predictions from the evidence pack."""
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing
from dataclasses import dataclass, field
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import tempfile
from time import perf_counter
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from dotenv import dotenv_values
from PIL import Image
import pypdfium2 as pdfium

from switchgear.sld_documents import ROOT, PdfDrawing
from switchgear.sld_examples import EvidencePack, load_evidence_packs

SHEETS = {
    "BSPTCL-MSB": (4, "ASPL/LIPL/22076A"),
    "BSPTCL-ACP1": (54, "ASPL/LIPL/22076I"),
    "BSPTCL-DC": (31, "ASPL/LIPL/22076E"),
}
SOURCE_HASH = "113db958a054c27a17f7b2ff0a04c7d703897cc64df82a0e07224b098ba286bb"
DEMO_HASH = "e3303a5d6f9ca99c6123b6d3fd3b99a60e989d07edd99b680e8a383fb8570db7"
DEMO = EvidencePack(
    PdfDrawing("DEMO-SLD-01", "Synthetic distribution board", "", "synthetic-comparison-demo.pdf",
               1, 1, "", DEMO_HASH),
    ROOT / "data" / "sld_mvp_examples" / "synthetic_comparison_demo",
    "Self-authored fictional drawing", [1], "DEMO-SLD-01", 0, 0,
)
METHODS = {"gpt": "GPT Vision", "yolo": "Fine-tuned YOLO", "dino": "Tuned Grounding DINO"}
CLASSES = ("Breaker", "Fuse group")
SUPPORT = {"gpt": (*CLASSES, "Visible labels"), "yolo": ("Breaker",), "dino": CLASSES}
YOLO_WEIGHTS = "bd2b69cc1a40087d43dfa4df2a62f36ce5f7dc8cbc87b5fe0224babe6a6d83fd"
DINO_FILES = {
    "model.safetensors": "1a2412ef99bd74bcd3c2a246fa1e48581f8889a1300c9051974741314fc042f3",
    "config.json": "eec82c5ab66e16df12a9a212e68ac011779927c2536cf9078658e35d85f0c67a",
    "preprocessor_config.json": "8454179ba95e2ad22947835aad7b45862a601fc0055ab88bf1ee70892d3aea60",
    "tokenizer.json": "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
    "tokenizer_config.json": "d40ab645b68211910b9170d22433d43186a6ec8ee6fd10ba170524b25bf4fb56",
    "special_tokens_map.json": "b6d346be366a7d1d48332dbc9fdf3bf8960b5d879522b7799ddba59e76237ee3",
    "vocab.txt": "07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3",
}
GPT_PROMPT = (
    "Inspect only the supplied single-line diagram image. Return a JSON object with a detections array. "
    "Return one record per drawn circuit breaker or functional fuse group. Count mechanically linked "
    "poles as one breaker and linked fuse elements as one group. Exclude lookalikes, schedules and "
    "devices mentioned only in text. Each record has class_name (Breaker or Fuse group), abbreviation, "
    "full_name, rating_a (a number in amperes), tag (printed feeder or device ID), and location "
    "(a plain-English description of where the symbol appears on the page). Use null for any unreadable "
    "or uncertain abbreviation, name, rating or tag. Include fuse_elements as a positive integer only "
    "if a label explicitly states the quantity of individual fuse elements in that group, otherwise null. "
    "Include box only if you can locate the device reliably, as [left,top,right,bottom] on a 0–1000 grid "
    "from the image's top-left corner. Omit box or use null if the location is verbal only. "
    "Use visible linked evidence for labels and ratings and never infer them from repetition."
)
REVISED_GPT_PROMPT = """Identify the circuit breakers and functional fuse groups actually drawn
in the supplied single-line diagram. Inspect the circuit systematically:
trace each busbar branch from left to right, including incoming, outgoing,
battery, metering, relay, indication and voltage-transformer branches
where present. Make a second pass for small fuse symbols on auxiliary
branches and for repeated feeders that may have been skipped.

Return one record per physical breaker shown or functional fuse group.
Count mechanically linked poles as one breaker. Exclude load-break
switches, disconnectors, line-end marks and schedule-only entries.
Distinguish a drawn spare breaker from a spare position with no breaker.
Treat a single standalone fuse as a group of one where the symbol clearly
shows one element. Record the element count only when explicit labels
or separately visible elements establish it.

For every record, identify the symbol location and give the visible
evidence for its class, tag and rating. Read each rating from its own
linked text. Use null for unreadable or ambiguous fields. Do not infer
identical ratings just because feeder symbols repeat. Return the existing
detections JSON schema, with an optional evidence field if supported.
Return a bounding box only where you can locate the device reliably.

Return only a JSON object with a detections array. Each record has
class_name (Breaker or Fuse group), abbreviation, full_name, rating_a
(numeric amperes), tag, location (plain English), fuse_elements (positive
integer or null), and optional evidence (plain English). If present, box
is [left,top,right,bottom] on a 0–1000 grid relative to the supplied image,
with origin at its top-left."""
CIRCUIT_BOUNDS = {
    "BSPTCL-DC": [205, 93, 1630, 673],
    "BSPTCL-MSB": [190, 90, 1620, 670],
    "BSPTCL-ACP1": [177, 91, 1679, 706],
}
SELECTED_GPT_VARIANT = "B"
GPT_VARIANT_BY_DRAWING = {"BSPTCL-DC": "C"}
DEFAULT_VISION_MODEL = "gpt-5.2-2025-12-11"
RUNNER = Path(__file__).with_name("comparison_detectors.py")
YOLO_RUNNER_HASH = "07b880222921125149d7319eb4ea6b2dd9276070aad4190fe5da16c0e2f9eab8"
YOLO_SETTINGS_HASH = "889b4ecfcb1e7769614b0987ba12aeca8457f9b77bf870060628d09efc5b4548"


@dataclass(frozen=True)
class Sheet:
    page: int
    document: str
    source_hash: str
    size: tuple[int, int]
    png: bytes = field(repr=False)
    rotation: int = 90
    display_png: bytes | None = field(default=None, repr=False)
    archived_render_hash: str | None = None

    @property
    def render_hash(self):
        return self.archived_render_hash or hashlib.sha256(self.png).hexdigest()

    @property
    def visible_png(self):
        return self.display_png if self.display_png is not None else self.png


def render_sheet(pack):
    drawing = pack.drawing
    page, document = pack.source_pages[0], pack.document_number
    is_demo = pack == DEMO
    if not is_demo and ((page, document) != SHEETS[drawing.id] or drawing.preferred_page != page
            or drawing.sha256 != SOURCE_HASH):
        raise ValueError("Drawing catalogue does not match the verified benchmark mapping.")
    content = drawing.validate_bytes(drawing.original.read_bytes())
    with closing(pdfium.PdfDocument(content)) as pdf:
        if len(pdf) != drawing.page_count:
            raise ValueError("Original PDF page count differs from its manifest.")
        with closing(pdf[page - 1]) as source:
            rotation = 0 if is_demo else 90
            dimension = source.get_width() if is_demo else source.get_height()
            with closing(source.render(scale=1800 / dimension, rotation=rotation)) as bitmap:
                image = bitmap.to_pil().convert("RGB")
    if image.width != 1800:
        image = image.resize((1800, round(1800 * image.height / image.width)), Image.Resampling.LANCZOS)
    if image.size != (1800, 1273):
        raise ValueError("Unexpected canonical drawing dimensions.")
    output = BytesIO()
    image.save(output, "PNG")
    return Sheet(page, document, drawing.sha256, image.size, output.getvalue(), rotation)


def options():
    env = ROOT / ".env"
    return {**(dotenv_values(env, interpolate=False) if env.exists() else {}), **os.environ}


def configuration(method, config):
    if method == "gpt":
        model = config.get("OPENAI_VISION_MODEL") or config.get("OPENAI_MODEL") or DEFAULT_VISION_MODEL
        return model, {"provider": "OpenAI Responses", "detail": "high", "input": "full-page PNG",
                       "store": False, "max_output_tokens": 7000, "prompt": GPT_PROMPT}
    if method == "yolo":
        return f"YOLO11 · experiment 2 · sha256:{YOLO_WEIGHTS}", {
            "tile": 512, "stride": 384, "confidence": .50, "page_nms": .30,
            "tile_nms": .40, "imgsz": 512, "batch": 8, "threads": 8, "device": "cpu",
            "runner_sha256": YOLO_RUNNER_HASH, "frozen_settings_sha256": YOLO_SETTINGS_HASH,
        }
    return f"IDEA-Research/grounding-dino-tiny · sha256:{DINO_FILES['model.safetensors']}", {
        "experiment": "Grounding DINO Tuning Smoke Test · selected on p4",
        "tile": 768, "stride": 576, "page_nms": .40, "nms_scope": "per query and class",
        "layout": "recovered baseline; edge-aligned final tiles", "threads": 8, "device": "cpu",
        "queries": {"Breaker": {"prompt": "circuit breaker symbol.", "box": .40, "text": .25, "token": "breaker"},
                    "Fuse group": {"prompt": "fuse symbol.", "box": .40, "text": .25, "token": "fuse"}},
        "snapshot_sha256": DINO_FILES,
    }


def run_record(pack, sheet, method, config, *, gpt_variant=None):
    model, settings = configuration(method, config)
    if method == "gpt":
        variant = gpt_variant or GPT_VARIANT_BY_DRAWING.get(pack.drawing.id, SELECTED_GPT_VARIANT)
        if variant not in ("A", "B", "C"):
            raise ValueError("Unknown GPT image/prompt variant.")
        bounds = CIRCUIT_BOUNDS.get(pack.drawing.id) if variant == "C" else None
        if variant == "C" and bounds is None:
            variant = "B"
        bounds = bounds or [0, 0, *sheet.size]
        scale = 2 if variant == "C" else 1
        x0, y0, x1, y1 = bounds
        settings.update({
            "variant": variant, "prompt": GPT_PROMPT if variant == "A" else REVISED_GPT_PROMPT,
            "input": "PDF circuit crop (2×)" if variant == "C" else "full-page PNG",
            "image_bounds_xyxy": bounds, "input_size_px": [(x1 - x0) * scale, (y1 - y0) * scale],
            "render_scale_relative": scale, "render_pipeline": "canonical-png-or-pdfium-rerender-v1",
        })
    return {"version": 1, "drawing_id": pack.drawing.id, "document_number": sheet.document,
            "source_sha256": sheet.source_hash, "page": sheet.page, "render_sha256": sheet.render_hash,
            "coordinates": {"origin": "top-left", "unit": "pixel", "size": list(sheet.size),
                            "rotation": sheet.rotation},
            "method": method, "model": model, "settings": settings, "supported": list(SUPPORT[method])}


def record_path(pack, record):
    encoded = json.dumps(record, sort_keys=True).encode()
    return pack.folder / "comparison" / f"{record['method']}-{hashlib.sha256(encoded).hexdigest()[:24]}.json"


def cached_record(path, record):
    if not path.is_file():
        return None
    saved = json.loads(path.read_text(encoding="utf-8"))
    if saved.get("status") != "Completed" or any(saved.get(key) != value for key, value in record.items()):
        raise ValueError("Saved result does not match this source page and method configuration.")
    return saved


def hosted_pending(sheet, record, config):
    # The margin of each benchmark sheet requires written permission from Asian Switchgear.
    approvals = ROOT / "data" / "sld_mvp_examples" / "openai_clearance.json"
    rows = json.loads(approvals.read_text(encoding="utf-8")) if approvals.is_file() else []
    allowed = (sheet.source_hash, sheet.page) == (DEMO_HASH, 1) or any(
                  row.get("source_sha256") == sheet.source_hash and row.get("page") == sheet.page
                  and row.get("provider") == "OpenAI Responses" and row.get("status") == "approved"
                  and str(row.get("approval_reference") or "").strip() for row in rows)
    if not allowed:
        return (f"Pending hosted clearance for source PDF page {sheet.page}. The drawing margin "
                "identifies the sheet as confidential property of Asian Switchgear Pvt. Ltd. "
                "and requires its written permission for disclosure. No written permission "
                "covering OpenAI processing of this sheet is on file.")
    if not record["model"]:
        return "Pending vision model configuration"
    if not config.get("OPENAI_API_KEY"):
        return "Pending OpenAI credentials"
    return None


def detection_location(row):
    text = row.get("location") or ""
    tag = row.get("tag")
    if tag and tag.casefold() != "unknown" and tag.casefold() not in text.casefold():
        text = f"{text} ({tag})" if text else tag
    if row.get("box"):
        box = ", ".join(str(round(value)) for value in row["box"])
        locator = f"Box {row['id']} [{box}]"
        return f"{text} · {locator}" if text else locator
    return text or "Unknown"


def device_summary(rows, method):
    grouped = {}
    missing = "Not extracted"
    for row in rows:
        amperes = row.get("rating_a")
        rating = f"{amperes:g} A" if amperes is not None else missing
        key = (row["class_name"], row.get("abbreviation") or missing,
               row.get("full_name") or missing, rating)
        grouped.setdefault(key, []).append(detection_location(row))
    return [{"Device": kind, "Abbreviation": abbr, "Full name": name,
             "Rating": rating, "Count": len(locations), "Where to look": " · ".join(locations)}
            for (kind, abbr, name, rating), locations in grouped.items()]


def gpt_input(pack, sheet, settings):
    if settings["render_scale_relative"] == 1:
        return sheet.png
    scale = settings["render_scale_relative"]
    content = pack.drawing.validate_bytes(pack.drawing.original.read_bytes())
    with closing(pdfium.PdfDocument(content)) as pdf, closing(pdf[sheet.page - 1]) as page:
        side = page.get_height() if sheet.rotation else page.get_width()
        with closing(page.render(scale=sheet.size[0] * scale / side, rotation=sheet.rotation)) as bitmap:
            image = bitmap.to_pil().convert("RGB")
    size = tuple(value * scale for value in sheet.size)
    if image.size != size:
        image = image.resize(size, Image.Resampling.LANCZOS)
    cropped = image.crop(tuple(value * scale for value in settings["image_bounds_xyxy"]))
    output = BytesIO()
    cropped.save(output, "PNG")
    return output.getvalue()


def gpt(pack, sheet, record, config):
    settings = record["settings"]
    image = gpt_input(pack, sheet, settings)
    payload = {"model": record["model"], "store": settings["store"],
               "max_output_tokens": settings["max_output_tokens"],
               "text": {"format": {"type": "json_object"}},
               "input": [{"role": "user", "content": [
                   {"type": "input_text", "text": settings["prompt"]},
                   {"type": "input_image", "detail": settings["detail"],
                    "image_url": "data:image/png;base64," + base64.b64encode(image).decode("ascii")},
               ]}]}
    request = Request("https://api.openai.com/v1/responses", json.dumps(payload).encode(),
                      {"Authorization": "Bearer " + config["OPENAI_API_KEY"], "Content-Type": "application/json"})
    start = perf_counter()
    with urlopen(request, timeout=180) as response:
        body = json.load(response)
    latency = round(perf_counter() - start, 3)
    if body.get("status") != "completed":
        raise ValueError("OpenAI returned an incomplete response.")
    output = "".join(part["text"] for row in body.get("output", []) for part in row.get("content", [])
                     if part["type"] == "output_text")
    candidates = []
    detections = json.loads(output)["detections"]
    if not isinstance(detections, list):
        raise ValueError("GPT detections must be an array.")
    x0, y0, x1, y1 = settings["image_bounds_xyxy"]
    for row in detections:
        box = row.get("box")
        if (isinstance(box, list) and len(box) == 4 and all(type(v) in (int, float) for v in box)
                and 0 <= box[0] < box[2] <= 1000 and 0 <= box[1] < box[3] <= 1000):
            box = [origin + v * span / 1000 for v, origin, span in zip(
                box, (x0, y0, x0, y0), (x1 - x0, y1 - y0, x1 - x0, y1 - y0)
            )]
        else:
            box = None
        kind = row.get("class_name")
        rating = row.get("rating_a")
        fuse_elements = row.get("fuse_elements")
        candidates.append({
            "class_name": kind if kind in CLASSES else "Ambiguous",
            "box": box,
            "rating_a": rating if type(rating) in (int, float) and 0 < rating < float("inf") else None,
            "fuse_elements": fuse_elements if kind == "Fuse group" and type(fuse_elements) is int
            and fuse_elements > 0 else None,
            **{k: row[k].strip() or None if isinstance(row.get(k), str) else None
               for k in ("abbreviation", "full_name", "tag", "location", "evidence")},
        })
    grouped = device_summary([dict(row, id=str(i)) for i, row in enumerate(candidates, 1)], "gpt")
    return {"actual_model": body.get("model"), "raw": body, "candidates": candidates,
            "grouped_rows": grouped, "usage": body.get("usage"), "api_latency_seconds": latency,
            "input_sha256": hashlib.sha256(image).hexdigest(), "tiles": [settings["image_bounds_xyxy"]]}


def local_inputs(method, config):
    home = Path.home()
    legacy = home / "AppData" / "Local" / "Temp" / "rnb-sld-smoke-dec08"
    python = Path(config.get("SLD_DETECTOR_PYTHON") or legacy / "venv/Scripts/python.exe")
    if method == "yolo":
        folder = Path(config.get("SLD_YOLO_EXPERIMENT") or home / "Downloads/RNB_YOLO_Second_Experiment")
        paths = {"runner": str(folder / "inference.py"), "weights": str(folder / "best.pt")}
        hashes = {paths["runner"]: YOLO_RUNNER_HASH, paths["weights"]: YOLO_WEIGHTS,
                  str(folder / "new-settings.json"): YOLO_SETTINGS_HASH}
    else:
        folder = Path(config.get("SLD_DINO_SNAPSHOT") or legacy / "model")
        paths = {"model": str(folder)}
        hashes = {str(folder / name): digest for name, digest in DINO_FILES.items()}
    missing = [Path(path).name for path in (python, *hashes) if not Path(path).is_file()]
    if missing:
        raise ValueError("Missing local experiment artifacts: " + ", ".join(missing))
    return python, paths, hashes


def run_local(sheet, record, config):
    method = record["method"]
    python, paths, hashes = local_inputs(method, config)
    with tempfile.TemporaryDirectory(prefix="sld-compare-") as temporary:
        folder = Path(temporary)
        request, image, output = (folder / name for name in ("job.json", "sheet.png", "output.json"))
        request.write_text(json.dumps({"method": method, "settings": record["settings"],
                                       "paths": paths, "hashes": hashes}), encoding="utf-8")
        image.write_bytes(sheet.png)
        completed = subprocess.run(
            [str(python), str(RUNNER), str(request), str(image), str(output)], cwd=folder,
            env={**os.environ, "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
                 "HF_HUB_DISABLE_TELEMETRY": "1", "PYTHONDONTWRITEBYTECODE": "1",
                 "YOLO_CONFIG_DIR": str(folder), "MPLCONFIGDIR": str(folder), "OMP_NUM_THREADS": "8"},
            capture_output=True, text=True, timeout=900, check=False,
        )
        if completed.returncode:
            message = (completed.stderr.strip().splitlines() or ["Detector exited without a result."])[-1]
            raise ValueError(message)
        return json.loads(output.read_text(encoding="utf-8"))


def run_method(pack, sheet, method, config, *, gpt_variant=None):
    record = run_record(pack, sheet, method, config, gpt_variant=gpt_variant)
    path = record_path(pack, record)
    start = perf_counter()
    try:
        pending = hosted_pending(sheet, record, config) if method == "gpt" else None
        if pending:
            return {**record, "status": pending}
        saved = cached_record(path, record)
        if saved is not None:
            return {**saved, "cached": True}
        output = gpt(pack, sheet, record, config) if method == "gpt" else run_local(sheet, record, config)
        saved = {**record, **output, "status": "Completed", "seconds": round(perf_counter() - start, 3),
                 "adapter_sha256": hashlib.sha256(RUNNER.read_bytes()).hexdigest() if method != "gpt" else None}
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as staged:
            try:
                json.dump(saved, staged, indent=2, allow_nan=False)
                staged.close()
                try:
                    if os.name == "nt":
                        os.rename(staged.name, path)
                    else:
                        os.link(staged.name, path)
                except FileExistsError:
                    saved = cached_record(path, record)
            finally:
                staged.close()
                Path(staged.name).unlink(missing_ok=True)
        return saved
    except HTTPError as error:
        detail = f"OpenAI returned HTTP {error.code}."
    except Exception as error:
        detail = str(error)
    return {**record, "status": "Failed", "detail": detail, "seconds": round(perf_counter() - start, 3)}


def available_results(pack, sheet, config):
    results = {}
    for method in METHODS:
        record = run_record(pack, sheet, method, config)
        try:
            pending = hosted_pending(sheet, record, config) if method == "gpt" else None
            saved = None if pending else cached_record(record_path(pack, record), record)
            results[method] = {**saved, "cached": True} if saved else {**record, "status": pending or "Ready to run"}
        except (OSError, ValueError) as error:
            results[method] = {**record, "status": "Failed", "detail": str(error)}
    return results


def run_comparison(pack, sheet, config):
    """Yield independent results as they finish. Local workers share the CPU budget."""
    local_workers = 2 if (os.cpu_count() or 1) >= 16 else 1
    with ThreadPoolExecutor(max_workers=local_workers) as local, ThreadPoolExecutor(max_workers=1) as hosted:
        tasks = {hosted.submit(run_method, pack, sheet, "gpt", config): "gpt"}
        tasks.update({local.submit(run_method, pack, sheet, method, config): method
                      for method in ("yolo", "dino")})
        for task in as_completed(tasks):
            yield tasks[task], task.result()


def main():
    for pack in load_evidence_packs().values():
        sheet = render_sheet(pack)
        for method, result in run_comparison(pack, sheet, options()):
            print(pack.drawing.id, sheet.page, method, result["status"], result.get("seconds"),
                  result.get("detail", ""), flush=True)



if __name__ == "__main__":
    main()
