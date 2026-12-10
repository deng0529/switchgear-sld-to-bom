# R&B Switchgear SLD-to-BOM | Phase 1

Local Streamlit prototype for an electrical estimator. Set up Python 3.10+ and install the requirements once.

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m streamlit run app.py --server.address=127.0.0.1
```

Run the app locally with private Cloudflare R2 and Turso access. The included anonymized PDFs and structured files are publishing inputs and backups.

## Drawings

`data/sld_mvp_examples/anonymized_drawings.json` maps the three examples to identity-neutral, single-sheet PDFs. Data Exploration, Technical Approach and Evidence & Validation read and verify those PDFs from private R2. Each PDF was rebuilt from the first sheet's circuit area alone. The page keeps the original coordinate canvas so that archived detection boxes still align. Company and project margins, title blocks, stamps, and schedules are outside the retained area.

Upload and verify only the three anonymized PDFs with `.venv/Scripts/python.exe ingest_sld_r2.py --upload --anonymized`. The original shared source pack is excluded from R2 ingest.

Each package has a `phase1.v1.json` with circuit breaker and fuse requirements, source locators, circuit mappings and separately labelled demo assumptions. The complete 415 V Main Switchboard transcription is preserved in `01_main_switchboard/reference.v1.json`.

Give an extraction method only the package's `sld.pdf`. After extraction, save its observations in the same package directory as `extraction.gpt.v1.json`, `extraction.yolo.v1.json`, or `extraction.dino.v1.json`. Follow the package's `extraction.manual.v1.json` for source page numbers, circuit locators, device kinds, counting units and SLD-observed values. Supply null or omit a value when the drawing does not state it. Declare complete coverage only for fully inspected source sheets. Preserve separate fuse link and base ratings, and preserve unknown or holder-only classifications. Phase 1 checks the completed observations against that package's reference. Reference checks and demo assumptions are separate from estimator approval and Draft BOM pricing.

To restore missing originals or refresh previews, install Poppler so `pdfinfo` and `pdftoppm` are on PATH, then run:

```powershell
.venv/Scripts/python sld_documents.py
```

This downloads only missing originals using the manifest's URLs, validates the PDF page counts and renders each page. The app itself does not need Poppler.

## Stage 1 extraction comparison

Open **Compare Methods**, select an anonymized example and click **Run all four methods** to load the saved breaker candidates and labels from Turso. GPT Vision and Tuned Grounding DINO use the versioned breaker-only records. Fine-tuned YOLO and Fine-tuned YOLO + OCR reuse their breaker-capable runs. Evidence uses anonymized drawing pixels in the saved 1,800 × 1,273 coordinate system. Expand **Drawing evidence** in the OCR panel to render the associated labels.

Use `.venv/Scripts/python.exe refresh_breakers.py gpt` or `.venv/Scripts/python.exe refresh_breakers.py dino` to regenerate the breaker-only records, then publish with the sync command. The GPT command sends the validated anonymized first sheets to the configured API. Earlier multi-device runs are retained separately. The head-to-head table uses the recorded first-sheet breaker observations for readable-label totals. Complete-record scores use the saved device-level references and visually checked symbol locators.

The app reads the database credentials from `switchgear_TURSO_DATABASE_URL` and `switchgear_TURSO_AUTH_TOKEN`. Use `.venv/Scripts/python.exe sync_sld_turso.py` to publish and verify structured records after generating revised extraction results. The sync is idempotent and versions the stored payloads by checksum. The comparison button only reads published results.

The app also reads the displayed breaker rules and illustrative price list from Turso. To publish only those records, run `.venv/Scripts/python.exe sync_sld_turso.py --presentation-data-only`. This leaves saved extraction results and estimator confirmations untouched.

The comparison summary matches location before checking type and current. Select **All three examples** for combined scores. **Review Evidence** aligns both methods by breaker in separate specification and rule tables. Open **Find drawing evidence** to inspect the symbol and label or open the anonymized PDF. Confirm passing records together and flag exceptions with an estimator note. Turso records the confirmed breaker scope, follow-up flags and estimator note against the current saved runs. The draft BOM reads confirmed records only, displays illustrative price-list matches, and offers a CSV export and handoff to Delivery & Adoption.

GPT Vision runtime is the saved Responses API request time for the displayed result. YOLO + OCR runtime is a single measured local replay of the frozen detector, OCR, matching and overlay generation on each archived first sheet. The replay timing was added after checking that it reproduced the saved detections and linked label records.

Run `.venv/Scripts/python.exe refresh_dino.py` to refresh Grounding DINO on the electrical regions of the anonymized PDF sheets. The script keeps the tuned detector settings, records crop dimensions and local elapsed time, and translates boxes back to the displayed sheet. `sync_sld_turso.py` publishes these cropped DINO records in preference to the older full-page records.

Complete predictions are stored under each evidence pack's `comparison/` subdirectory. They retain the original detections and the canonical page coordinates for manual scoring. The comparison display groups detections within two visually reviewed linked breaker assemblies on ACP-1. Other apparent partial or merged boxes remain candidates for manual review.

The bundled Streamlit environment reads saved results. To run local inference on a different installation, set `SLD_DETECTOR_PYTHON` to the experiment interpreter, `SLD_YOLO_EXPERIMENT` to the directory with the second experiment's `best.pt`, `new-settings.json` and `inference.py`, and `SLD_DINO_SNAPSHOT` to the local tuned experiment's Hugging Face snapshot. This machine can resolve the retained experiment paths automatically. The detector environment used Torch 2.15.0+cpu, torchvision 0.29.2+cpu, Ultralytics 8.4.230 and Transformers 4.57.3.

The BSPTCL drawings carry an Asian Switchgear disclosure notice. The project user authorized GPT Vision tests for source pages 4, 54 and 31 in this chat. The app records the user's authorization in `data/sld_mvp_examples/openai_clearance.json` and matches it by original PDF hash, page and provider. The provider adapter reads `OPENAI_VISION_MODEL` (or `OPENAI_MODEL`) and `OPENAI_API_KEY` from the project environment or `.env`. Its default model is `gpt-5.2-2025-12-11`.

### Fine-tuned YOLO + OCR

The **Fine-tuned YOLO + OCR** panel loads with the other three saved runs. For offline regeneration, set `SLD_OCR_SITE` to the retained `rapidocr_onnxruntime` installation directory if it has moved from the experiment's `rnb-yolo2/ocr-site` directory.

The saved JSON retains the original candidate boxes and scores, OCR crop bounds and text boxes, aligned label blocks, associations and review reasons. The YOLO panel shows blue detector boxes and their scores. The YOLO + OCR panel adds orange boxes for proposed linked text. Use the box IDs to find the associated row. The two visually reviewed linked incomer assemblies on ACP-1 have one record each with their original pole boxes preserved.

### GPT Vision development comparison

All nine calls used `gpt-5.2-2025-12-11`, image detail `high`, `store=false` and a 7,000 output-token limit. A used the original prompt and full-page PNG. B used the revised branch-by-branch prompt and the identical PNG. C used the revised prompt and a circuit crop rendered from the PDF at twice the canonical scale. The sheet references were used after extraction. These three examples were used for development and require an independent drawing for accuracy evaluation.

Each linked JSON includes the raw provider response, parsed device records, the final grouped rows, model ID, image bounds and dimensions, API latency and reported token counts. For all nine runs, raw detection count, parsed record count and the sum of grouped counts agreed.

| Source page | Variant | Breaker candidates | Fuse-group candidates | API seconds | Input / output tokens |
|---|---|---:|---:|---:|---:|
| 31 · DC | [A](data/sld_mvp_examples/03_dc_distribution_board/comparison/gpt-4d2c55d7e110900b0e55cacd.json) | 10 | 0 | 14.438 | 2,958 / 984 |
| 31 · DC | [B](data/sld_mvp_examples/03_dc_distribution_board/comparison/gpt-39f8d1ea251c0d7eee6991e4.json) | 9 | 0 | 20.886 | 3,088 / 1,350 |
| 31 · DC | [C · selected](data/sld_mvp_examples/03_dc_distribution_board/comparison/gpt-86794761250f0f77fbf6ab2e.json) | 9 | 1 | 17.362 | 2,425 / 1,337 |
| 4 · MSB | [A](data/sld_mvp_examples/01_main_switchboard/comparison/gpt-1979c016c79bd4b917cc4050.json) | 6 | 2 | 13.090 | 2,958 / 907 |
| 4 · MSB | [B · selected](data/sld_mvp_examples/01_main_switchboard/comparison/gpt-7e89877bd529ff985dc2eb8a.json) | 6 | 2 | 19.663 | 3,088 / 1,428 |
| 4 · MSB | [C](data/sld_mvp_examples/01_main_switchboard/comparison/gpt-69dcbe7c346a73136a4c9ad3.json) | 6 | 2 | 16.851 | 2,348 / 1,085 |
| 54 · ACP-1 | [A](data/sld_mvp_examples/02_indoor_lighting_acp1/comparison/gpt-614dc4d609af0a8c78304b47.json) | 10 | 0 | 12.337 | 2,958 / 875 |
| 54 · ACP-1 | [B · selected](data/sld_mvp_examples/02_indoor_lighting_acp1/comparison/gpt-4262dad2919b0f435471d407.json) | 10 | 1 | 20.690 | 3,088 / 1,476 |
| 54 · ACP-1 | [C](data/sld_mvp_examples/02_indoor_lighting_acp1/comparison/gpt-31fb2edb64ad1e7516529342.json) | 10 | 1 | 18.479 | 2,425 / 1,397 |

- **DC.** The provisional reference has three 100 A DP MCCBs on the left, seven 32 A DPDC MCBs on the right and a fuse on the meter/relay branch. A described all ten breaker branches at their expected ratings and missed the auxiliary fuse. B described the three left branches and six right-hand feeders and missed the fuse. C described those breaker groups and recovered the small fuse above the auxiliary switch. Its fuse rating was unreadable. B and C each omitted one 32 A feeder. Their offset boxes do not establish which physical feeder was missed. Across the descriptions, there were no clear duplicates, class errors among matched devices or incorrect breaker ratings. The load-break switch was excluded in all three outputs.
- **MSB.** Each run described the four left feeders, the incomer and bus coupler, and both PT fuse groups at the expected ratings. B retained the feeder IDs and specifically identified the drawn 63 A spare breaker. C dropped the four feeder IDs and reported the coupler tag as `20` instead of `2Q`.
- **ACP-1.** All three runs described the two linked 63 A incomer assemblies and eight 16 A outgoing breakers. B and C also located the auxiliary fuse group above the incomer; A missed it. The extra crop did not add device coverage over B.

The canonical page is 1,800 × 1,273 px with a top-left origin. C used these `[left, top, right, bottom]` bounds and actual request image sizes: DC `[205, 93, 1630, 673]` at 2,850 × 1,160 px, MSB `[190, 90, 1620, 670]` at 2,860 × 1,160 px, and ACP-1 `[177, 91, 1679, 706]` at 3,004 × 1,230 px. Boxes are mapped into canonical page coordinates. The transformation preserves the model's box geometry, which can be offset from the actual symbol. Use the verbal branch descriptions to review those cases.

## Pilot measures

- Open **Pilot Measures** from **Project Overview**. Start, pause, resume and finish in **Review Evidence**. Changing drawing, page or method pauses the current timer. Enter a comparable manual baseline to see minutes and percentage saved. Model runtime is listed separately and remains unavailable until a recorded run supplies it.
- Log critical missing devices or wrong ratings against the engineer-reviewed reference. Record whether each issue was present in the AI draft and whether it is unresolved, resolved or unchecked in the checked BOM. Saving the same issue updates it.
- Register each tender once, including eligible tenders reviewed manually. An existing ID updates its row regardless of capitalization. Adoption is tool-reviewed eligible tenders divided by all eligible tenders in the selected date range.
- Illustrative drawing sessions and register entries marked illustrative are excluded from pilot totals. Pilot records use Streamlit session state and reset when the session or server restarts.

## Private R2 originals

The manifest pins each original's SHA-256. The importer validates all three local PDFs and shows the destination keys without contacting R2:

```powershell
.venv/Scripts/python ingest_sld_r2.py --dry-run
```

The project reads `R2_ENDPOINT_URL`, `R2_BUCKET`, `R2_ACCESS_KEY_ID`, and `R2_SECRET_ACCESS_KEY` from the environment, `.env`, or `.streamlit/secrets.toml`. The project also recognizes its existing Switchgear credential aliases and can derive the endpoint from `R2_ACCOUNT_ID`. The default bucket is `switchgear-sld-mvp`. Keep secrets outside source control. For an explicit bulk ingest, run:

```powershell
.venv/Scripts/python ingest_sld_r2.py --upload
```

Objects use `sld/originals/<sha256>/<filename>`. The importer skips verified matches and records keys only after reading exact PDF bytes back from R2. On selection the app tries private R2 first, using the recorded key or the same hash-based key. An explicit missing-object response permits a conditional upload and read-back verification. Other R2 failures use the verified local PDF when available. The current selection's PDF and preview are reused on unrelated reruns. Selecting a drawing again checks R2 again.

## Implemented and planned

Implemented features include the seven-tab workspace, saved demo result comparison, original proposals and session edit history, symbol and label highlighting, omission and scope review, exact catalogue matching, working BOM CSV and a gated downloadable plain-text quotation. Symbol benchmark scores are illustrative and do not measure label-linking accuracy.

Planned work includes reference annotation, manual scoring of the Stage 1 comparison, downstream text extraction and label matching, pricing integration, structured records in Turso, and an internal pilot. The Delivery & Adoption tab describes the planned access, upload handling, external AI approval, pricing permissions and audit controls.
