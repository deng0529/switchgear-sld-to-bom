# R&B Switchgear application architecture

![Switchgear application architecture](architecture.svg)

## Repository layout

```text
app.py                       Streamlit entry point and eight-tab navigation
switchgear/
  comparison_ui.py           Saved-method results and drawing overlays
  breaker_review_ui.py       Evidence validation, estimator decisions and draft quotes
  portfolio_ui.py            Six-project gallery and KTP skills summary
  breaker_evidence.py        Reference matching and engineering rules
  estimating.py, reviews.py  Estimating and review domain helpers
  sld_documents.py           Source manifest and PDF verification
  sld_examples.py            Example catalogue and first-sheet mappings
  sld_reference.py           Specifications and reference data loading
  sld_r2.py, sld_turso.py     R2 and Turso storage access
  extraction_comparison.py   Extraction orchestration and saved-run matching
  comparison_detectors.py    Local YOLO and Grounding DINO worker
  pilot.py, pilot_ui.py        Retained local pilot measurement helpers
scripts/                     Operator commands for publishing and refreshing data
yolo_ocr.py                   Standalone RapidOCR worker and overlay renderer
extraction_comparison.py      Compatibility entry point for that worker and the CLI
assets/portfolio/             Presentation GIFs and project metadata
data/sld/                     Manifest and verified anonymised PDF copies
data/sld_mvp_examples/        Structured publishing fixtures and result archives
docs/reviews/                 Historical application review and screenshots
.streamlit/config.toml        Theme and Streamlit settings
requirements.txt             Application dependencies
```

## Runtime and data flow

- **Presentation.** Run `streamlit run app.py` from the repository root. The application entry point and branch remain compatible with the existing Streamlit deployment. Portfolio GIFs are served from local presentation assets.
- **Drawing evidence.** The example catalogue resolves each first SLD sheet. Private Cloudflare R2 serves the published PDF. The app verifies the PDF digest and uses the saved drawing coordinates to render comparison overlays.
- **Structured records.** Turso serves the saved extraction runs, references, specifications, breaker rules and illustrative prices. Review outcomes and BOM confirmations are written only through the existing estimator controls. The comparison button reads saved data.
- **Maintenance.** Commands run separately from the app, using `python -m scripts.<module>` from the repository root. Offline or hosted inference is an explicit operator task. The OCR worker remains directly runnable because the retained detector environment launches it by file path.
- **Review archives.** The [historical UI review](reviews/current-app-review/CURRENT_APP_REVIEW.md) and its [downloadable ZIP](reviews/CURRENT_APP_REVIEW.zip) are reference materials.

Keep raw project recordings in local `data/previous_projects/`. Keep confidential originals and credentials outside published Git commits. The deployable portfolio contains the shortened GIFs. Published extraction results keep their existing checksums, settings and provenance.

The existing archived local OCR results carry an earlier worker digest. A full local republish requires a matching worker and artifacts or a reviewed refresh. The app uses the already-published Turso runs.
