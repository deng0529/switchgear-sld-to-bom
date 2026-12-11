"""Drawings catalogue backed by the three MVP evidence packs."""

import json
from dataclasses import dataclass, replace
from pathlib import Path

from switchgear.sld_documents import ROOT, PdfDrawing, load_public_drawings


EXAMPLES = ROOT / "data" / "sld_mvp_examples"
ANONYMIZED = EXAMPLES / "anonymized_drawings.json"
BREAKER_PRICE_GROUPS = {4: "MSB", 54: "ACP", 31: "DC"}


def anonymized_drawings():
    entries = json.loads(ANONYMIZED.read_text(encoding="utf-8"))
    return {key: PdfDrawing(**entry) for key, entry in entries.items()}


@dataclass(frozen=True)
class EvidencePack:
    drawing: PdfDrawing
    folder: Path
    description: str
    source_pages: list[int]
    document_number: str
    notes_source_page: int
    bom_source_page: int


def load_evidence_packs():
    original = next(drawing for drawing in load_public_drawings() if drawing.id == "BSPTCL-MSB")
    catalogue = json.loads((EXAMPLES / "catalogue.json").read_text(encoding="utf-8"))
    packs = {}
    anonymized = anonymized_drawings()
    for entry in catalogue:
        drawing = replace(
            original, id=entry["id"], title=anonymized[entry["id"]].title,
            label=anonymized[entry["id"]].title,
            preferred_page=entry["source_pages"][0],
        )
        packs[drawing.id] = EvidencePack(
            drawing, EXAMPLES / entry["folder"], entry["description"],
            entry["source_pages"], entry["document_number"],
            entry["notes_source_page"], entry["bom_source_page"],
        )
    return packs
