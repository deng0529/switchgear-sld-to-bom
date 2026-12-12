"""Save verified Turso and R2 runtime inputs for an offline demonstration."""

from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

from switchgear.offline_snapshot import snapshot_path
from switchgear.sld_examples import anonymized_drawings
from switchgear.sld_r2 import read_published_pdf
from switchgear.sld_turso import encode, read_records
from switchgear.sld_documents import ROOT


SNAPSHOT = ROOT / ".offline" / "switchgear-demo.zip"
REQUIRED = (
    "specification", "breaker_rules", "breaker_price_list", "manual_reference",
    "review_observations", "gpt_breaker_v1", "dino_breaker_v1", "yolo", "yolo_ocr",
)
OPTIONAL = ("confirmed_breaker_scope_v1", "breaker_bom_confirmation_v1")


def main():
    if snapshot_path() is not None:
        raise SystemExit("Unset SWITCHGEAR_OFFLINE_SNAPSHOT before refreshing the snapshot from Turso and R2.")
    SNAPSHOT.parent.mkdir(exist_ok=True)
    with NamedTemporaryFile(dir=SNAPSHOT.parent, suffix=".zip", delete=False) as temporary:
        temp_path = Path(temporary.name)
    try:
        with ZipFile(temp_path, "w", compression=ZIP_DEFLATED) as snapshot:
            for drawing in anonymized_drawings().values():
                records = read_records(drawing.id, (*REQUIRED, *OPTIONAL))
                missing = set(REQUIRED) - records.keys()
                if missing:
                    raise ValueError(f"{drawing.id} is missing Turso records: {', '.join(sorted(missing))}")
                snapshot.writestr(f"{drawing.id}.json", encode(records))
                snapshot.writestr(f"{drawing.id}.pdf", read_published_pdf(drawing))
        temp_path.replace(SNAPSHOT)
    finally:
        temp_path.unlink(missing_ok=True)
    print("Verified local demo snapshot created at .offline/switchgear-demo.zip")


if __name__ == "__main__":
    main()
