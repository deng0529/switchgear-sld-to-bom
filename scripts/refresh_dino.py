"""Refresh Grounding DINO on the electrical region of the three anonymized sheets."""
from collections import Counter
from dataclasses import replace
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import perf_counter

from PIL import Image

from switchgear.comparison_ui import comparison_sheet
from switchgear.extraction_comparison import CIRCUIT_BOUNDS, options, run_local, run_record
from switchgear.sld_examples import anonymized_drawings, load_evidence_packs

RESULT_NAME = "dino-anonymized-circuit.json"


def refresh(pack, public, config):
    stat = public.original.stat()
    sheet = comparison_sheet(pack, (stat.st_size, stat.st_mtime_ns), public)
    bounds = CIRCUIT_BOUNDS[pack.drawing.id]
    left, top, right, bottom = bounds
    record = run_record(pack, sheet, "dino", config)
    record.update(drawing_id=public.id, document_number=public.id, source_sha256=public.sha256,
                  page=1, render_sha256=sha256(sheet.visible_png).hexdigest())
    record["coordinates"]["rotation"] = 0
    record["settings"].update(input="Anonymized electrical circuit crop",
                              input_bounds_xyxy=bounds, input_size_px=[right-left,bottom-top])
    started = datetime.now(timezone.utc).isoformat()
    start = perf_counter()
    with Image.open(BytesIO(sheet.visible_png)) as source:
        output = BytesIO()
        source.crop(tuple(bounds)).save(output, format="PNG")
    crop = output.getvalue()
    cropped = replace(sheet, png=crop, size=(right-left,bottom-top), page=1,
                      rotation=0, display_png=None, archived_render_hash=None)
    output = run_local(cropped, record, config)
    def page_box(box):
        return [box[0]+left, box[1]+top, box[2]+left, box[3]+top]
    for key in ("candidates", "raw"):
        for row in output[key]:
            row["box"] = page_box(row["box"])
    output["tiles"] = [page_box(box) for box in output["tiles"]]
    result = {**record, **output, "status": "Completed", "seconds": round(perf_counter()-start,3),
              "input_sha256": sha256(crop).hexdigest(), "started_utc": started}
    folder = pack.folder / "comparison"
    with NamedTemporaryFile(dir=folder, mode="w", encoding="utf-8", delete=False) as staged:
        path = Path(staged.name)
        try:
            json.dump(result, staged, indent=2, allow_nan=False)
            staged.close()
            path.replace(folder / RESULT_NAME)
        finally:
            staged.close()
            path.unlink(missing_ok=True)
    print(public.id, result["seconds"], dict(Counter(row["class_name"] for row in result["candidates"])),
          "input", record["settings"]["input_size_px"], flush=True)


if __name__ == "__main__":
    config = options()
    public_drawings = anonymized_drawings()
    for key, pack in load_evidence_packs().items():
        refresh(pack, public_drawings[key], config)
