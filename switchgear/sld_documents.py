"""Local public SLD catalogue and offline page assets."""

import hashlib
import json
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "sld"
MANIFEST = DATA / "manifest.json"


@dataclass(frozen=True)
class PdfDrawing:
    id: str
    title: str
    revision: str
    filename: str
    preferred_page: int
    page_count: int
    source_url: str
    sha256: str
    r2_key: str | None = None
    label: str | None = None
    label_note: str = ""
    preview_rotation: int = 0

    @property
    def display_name(self):
        return self.label or self.title

    @property
    def destination_key(self):
        return f"sld/originals/{self.sha256}/{self.filename}"

    def validate_bytes(self, content):
        if not content.startswith(b"%PDF-") or hashlib.sha256(content).hexdigest() != self.sha256:
            raise ValueError(f"{self.filename} does not match the manifest PDF hash.")
        return content

    @property
    def original(self):
        return DATA / "originals" / self.filename

    def preview(self, page):
        return DATA / "previews" / f"{self.id}-p{page}.png"


def load_public_drawings():
    entries = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))
    return tuple(PdfDrawing(**entry) for entry in entries["drawings"])


def prepare(drawings):
    """Restore missing originals, then validate and render all manifest pages with Poppler."""
    (DATA / "originals").mkdir(exist_ok=True)
    (DATA / "previews").mkdir(exist_ok=True)
    for drawing in drawings:
        with tempfile.TemporaryDirectory(dir=DATA) as directory:
            staging = Path(directory)
            downloaded = not drawing.original.is_file()
            original = staging / drawing.filename if downloaded else drawing.original
            if downloaded:
                with urlopen(drawing.source_url, timeout=30) as response:
                    original.write_bytes(response.read())
            drawing.validate_bytes(original.read_bytes())
            info = subprocess.check_output(["pdfinfo", str(original)], text=True)
            page_count = next(int(line.split(":", 1)[1]) for line in info.splitlines()
                              if line.startswith("Pages:"))
            if page_count != drawing.page_count or not 1 <= drawing.preferred_page <= page_count:
                raise ValueError(f"{drawing.filename}: {page_count} PDF pages disagree with the manifest.")
            for page in range(1, page_count + 1):
                prefix = staging / f"preview-{page}"
                subprocess.run(
                    ["pdftoppm", "-f", str(page), "-l", str(page), "-r", "150",
                     "-png", "-singlefile", str(original), str(prefix)], check=True,
                )
            if downloaded:
                original.replace(drawing.original)
            for page in range(1, page_count + 1):
                (staging / f"preview-{page}.png").replace(drawing.preview(page))
            print(f"{drawing.id}: validated {page_count} PDF page(s); preferred page {drawing.preferred_page}")


if __name__ == "__main__":
    prepare(load_public_drawings())
