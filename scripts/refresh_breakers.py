"""Generate versioned, breaker-only predictions on anonymized sheets."""
import argparse
from collections import Counter
from dataclasses import replace
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from time import perf_counter

from PIL import Image

from switchgear.comparison_ui import comparison_sheet
from switchgear.extraction_comparison import CIRCUIT_BOUNDS, gpt, options, run_local, run_record
from switchgear.sld_examples import anonymized_drawings, load_evidence_packs

SCOPE = "breaker-v1"
GPT_BREAKER_PROMPT = """Identify only circuit breakers actually drawn in this single-line diagram.
Trace the busbar and branches from left to right. Review repeated and spare feeders in a second pass.
Count visibly linked poles as one breaker assembly. Exclude switches, disconnectors, line-end marks,
auxiliary protection symbols and schedule-only entries. Inspect the printed label linked to each
symbol and read its type and current separately. Keep busbar voltage separate from breaker current.
Return JSON with a detections array. Use class_name "Breaker", abbreviation, full_name, rating_a
(numeric amperes), tag, location (plain English), and evidence (visible symbol and label evidence).
Use null for unreadable or ambiguous fields. Give box only if reliably located, as
[left,top,right,bottom] on a 0–1000 grid with the top-left of the supplied image as origin."""


def generate(pack, public, method, config):
    stat = public.original.stat()
    display = comparison_sheet(pack, (stat.st_size, stat.st_mtime_ns), public)
    sheet = replace(display, png=display.visible_png, page=1, document=public.id,
                    source_hash=public.sha256, rotation=0, display_png=None, archived_render_hash=None)
    record = run_record(pack, sheet, method, config)
    record.update(drawing_id=public.id, supported=["Breaker", "Visible labels"] if method == "gpt" else ["Breaker"])
    settings = record["settings"]
    settings["scope_version"] = SCOPE
    start = perf_counter()
    if method == "gpt":
        settings.update(prompt=GPT_BREAKER_PROMPT, input="Anonymized electrical sheet" if settings["variant"] == "B"
                        else "Anonymized electrical circuit crop (2×)")
        result = gpt(replace(pack, drawing=public, source_pages=[1]), sheet, record, config)
    else:
        settings["queries"] = {"Breaker": settings["queries"]["Breaker"]}
        left, top, right, bottom = CIRCUIT_BOUNDS[pack.drawing.id]
        settings.update(input="Anonymized electrical circuit crop", input_bounds_xyxy=[left, top, right, bottom],
                        input_size_px=[right-left, bottom-top])
        with Image.open(BytesIO(sheet.png)) as image:
            buf = BytesIO()
            image.crop((left, top, right, bottom)).save(buf, format="PNG")
        png = buf.getvalue()
        result = run_local(replace(sheet, png=png, size=(right-left, bottom-top)), record, config)
        def absolute(box):
            return [box[0]+left, box[1]+top, box[2]+left, box[3]+top]
        for key in ("raw", "candidates"):
            for row in result[key]:
                row["box"] = absolute(row["box"])
        result["tiles"] = [absolute(box) for box in result["tiles"]]
        result["input_sha256"] = sha256(png).hexdigest()
    saved = {**record, **result, "status": "Completed", "seconds": round(perf_counter()-start,3),
             "recorded_utc": datetime.now(timezone.utc).isoformat()}
    path = pack.folder / "comparison" / f"{method}-{SCOPE}.json"
    path.write_text(json.dumps(saved, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    print(public.id, method, dict(Counter(x["class_name"] for x in saved["candidates"])), saved["seconds"], flush=True)


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("method", choices=("gpt", "dino"))
    method = args.parse_args().method
    config = options()
    for key, pack in load_evidence_packs().items():
        generate(pack, anonymized_drawings()[key], method, config)
