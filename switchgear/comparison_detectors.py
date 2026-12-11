"""Offline detector adapters executed in the experiment Python environment."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
from time import perf_counter

from PIL import Image


def yolo(image, settings, paths):
    import torch
    import ultralytics
    import torchvision

    spec = importlib.util.spec_from_file_location("experiment_two", paths["runner"])
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    torch.set_num_threads(8)
    model = runner.YOLO(paths["weights"], task="detect")
    if dict(model.names) != {0: "circuit_breaker"}:
        raise ValueError("Unexpected YOLO checkpoint classes")
    raw, tiles = runner.predict(model, image, settings["tile"], settings["stride"], settings["confidence"])
    kept = runner.dedup(raw, settings["confidence"], settings["page_nms"])
    return {
        "raw": raw, "tiles": tiles,
        "candidates": [dict(class_name="Breaker", box=row["box"], score=row["score"]) for row in kept],
        "versions": {"torch": str(torch.__version__), "torchvision": torchvision.__version__,
                     "ultralytics": ultralytics.__version__},
    }


def tile_starts(length, tile, stride):
    last = max(0, length - tile)
    return sorted(set(range(0, last, stride)) | {last})


def dino(image, settings, paths):
    import torch
    import transformers
    from torchvision.ops import nms
    from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor

    torch.set_num_threads(8)
    processor = AutoProcessor.from_pretrained(paths["model"], local_files_only=True)
    model = AutoModelForZeroShotObjectDetection.from_pretrained(paths["model"], local_files_only=True).eval()
    tile, stride = settings["tile"], settings["stride"]
    tiles = [(x, y, min(x + tile, image.width), min(y + tile, image.height))
             for y in tile_starts(image.height, tile, stride)
             for x in tile_starts(image.width, tile, stride)]
    raw, kept = [], []
    processor_sizes = set()
    for class_name, query in settings["queries"].items():
        rows = []
        for tile_id, (x, y, right, bottom) in enumerate(tiles, 1):
            inputs = processor(images=image.crop((x, y, right, bottom)),
                               text=query["prompt"], return_tensors="pt")
            processor_sizes.add(tuple(inputs.pixel_values.shape[-2:]))
            with torch.inference_mode():
                output = model(**inputs)
            result = processor.post_process_grounded_object_detection(
                output, inputs.input_ids, threshold=query["box"], text_threshold=query["text"],
                target_sizes=[(bottom - y, right - x)],
            )[0]
            for box, score, phrase in zip(result["boxes"].tolist(), result["scores"].tolist(),
                                          result["text_labels"]):
                left, top, r, b = box
                mapped = [max(x, left + x), max(y, top + y), min(right, r + x), min(bottom, b + y)]
                if mapped[0] >= mapped[2] or mapped[1] >= mapped[3]:
                    continue
                tokens = set(phrase.lower().split()) & {"fuse", "breaker"}
                kind = class_name if tokens == {query["token"]} else "Ambiguous"
                rows.append(dict(class_name=kind, box=mapped, score=score, evidence=phrase, tile=tile_id))
        raw.extend(rows)
        for kind in (class_name, "Ambiguous"):
            group = [row for row in rows if row["class_name"] == kind]
            if group:
                indices = nms(torch.tensor([row["box"] for row in group]),
                              torch.tensor([row["score"] for row in group]), settings["page_nms"])
                kept.extend(group[index] for index in indices.tolist())
    return {"raw": raw, "tiles": tiles, "candidates": kept, "processor_sizes_hw": sorted(processor_sizes),
            "versions": {"torch": str(torch.__version__), "transformers": transformers.__version__}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("request", "image", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    job = json.loads(args.request.read_text(encoding="utf-8"))
    for path, expected in job["hashes"].items():
        with Path(path).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError(f"Experiment artifact hash mismatch: {Path(path).name}")
    with Image.open(args.image) as source:
        start = perf_counter()
        output = {"yolo": yolo, "dino": dino}[job["method"]](source.convert("RGB"), job["settings"], job["paths"])
        output["inference_seconds"] = perf_counter() - start
    args.output.write_text(json.dumps(output, allow_nan=False), encoding="utf-8")

