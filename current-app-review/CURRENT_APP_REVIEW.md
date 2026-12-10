# Current application review

**Target:** http://127.0.0.1:8501  
**Inspection:** 10 December 2026, Europe/London · Microsoft Edge · 1366 × 768 interaction viewport  
**Scope:** Read-only browser review of the live local app. Screenshots use the same 1366 px width with enough height to capture the content. No source, configuration, records, commits or deployment settings were changed. The inspection used saved results and did not click either approval button.

## Observed application

The application header reads **SLD to BOM**, with **R&B Switchgear | Estimator workspace | Phase 1 demo** underneath. The top navigation has eight tabs. The browser also exposes Streamlit’s app chrome. It was left untouched. The transcript appendix records visible text and widget labels for each captured state. Canvas-based charts and virtualised grids are best read in the corresponding screenshots.

| Tab | Default view and controls | Live demo steps |
|---|---|---|
| 1. Project Overview | **Project Overview**, a collapsed **Future Project Strategy**, exploratory study objectives and three selected examples. The strategy shows coloured focus labels, project objectives, key challenges and strategic direction. | Open the strategy once if needed. Introduce the SLD-to-BOM use case and why wider reuse matters. |
| 2. Data Exploration | **Exploratory Data Engineering** with four blocks, **Data Sources**, **Data Protection**, **Data Preparation & Storage** and **Secure Access**. A collapsed strategy and a dropdown reading **Please select the engineering example**. | Select **415 V Main Switchboard**. Point to the anonymised SLD, technical specification and validation rules. Use the PDF download only if a close-up is needed. |
| 3. Technical Approach | **Initial Technical Exploration**, four method cards, and **Experimental Focus**. The dropdown starts at **Select an SLD example**. **Run all four methods** is disabled at this stage. The strategy is collapsed. | Select the Main Switchboard and click **Run all four methods** to load saved results. Use the GPT and YOLO + OCR comparison as the narrative. Switch to **All three examples** for the aggregate chart and conclusion. |
| 4. Evidence & Validation | **Initial Evidence Validation**, six numbered items and a collapsed strategy. The dropdown starts at **Select an engineering example**. | Select the same example. Show one spec or rule outcome and open **Find drawing evidence** for the underlying symbol and label. Select an extraction source to reveal the estimator decision controls. For a live approval, review flags and notes before clicking **Confirm passing breakers and continue**. |
| 5. BOM & Quotation Engineering | **Initial BOM & Quotation Automation**, five numbered items and a collapsed strategy. The dropdown starts at **Select an engineering example**. | Use the selected handover example after approval, or select the Main Switchboard directly for the saved/demo draft. Show one matched line and the illustrative estimate. **Download BOM CSV** is available. |
| 6. Roadmap & Adoption | **36-month implementation roadmap** with a Gantt chart, three annual milestones and **Knowledge Transfer & Adoption**. The chart has hover details and native download/fullscreen controls. | Explain the three annual milestones. Hover one workstream if a specific month range matters. |
| 7. Success Measures | **Project Success Measures** and **Business Value Calculator**, both directly visible. The seven numeric fields have increment/decrement controls. | Point to one accuracy measure, one time measure and the engineering acceptance gate. Scroll to the estimate and explain the distinction between capacity value and cash savings. |
| 8. Relevant Experience | **Relevant Experience & Project Portfolio**. Six projects with a counter and **Previous project** / **Next project** controls. Each project has an automatically playing GIF and two text blocks for key technologies and KTP relevance. | Pick two projects for the live narrative and keep the remaining four available for questions. |

### Roadmap, calculator and portfolio observations

- **Gantt:** The chart spans months 0–36 on its axis, with the workstream bars representing the proposed 36-month plan. The annual milestones name a validated pilot prototype, a controlled operational AI system and sustainable internal AI capability. Hovering the first workstream displayed **Discovery & baseline · Months 1–3**. The longest workstream label is truncated at this viewport width, as shown in the screenshot.
- **Calculator baseline:** 100 monthly quotations, 5.00 manual hours, 2.50 AI-assisted hours including review, £40.00 per hour, £20,000 annual AI operating cost and 100% adoption. The initial investment input is blank. The displayed results are 1,200 assisted quotes per year, 50% less time per quote, 3,000 hours of capacity, £120,000 gross capacity value and £100,000 net annual capacity value. In a disposable browser session, decreasing monthly quotes to 99 changed the net value to £98,800. No calculator input was saved. The on-screen caveat separates capacity from cash savings.
- **Portfolio:** Each topic shows a separate loaded local animation. The exact project title, context, technology labels and relevance copy are reproduced in the transcript. Screenshots capture a frame of each GIF. The GIFs remain dynamic in the running app.

### 415 V Main Switchboard walkthrough observed in the browser

1. **Data Exploration** — selected the Main Switchboard and the anonymised first SLD, specification table and rules table loaded together. The drawing preview and **Download anonymized SLD PDF** control were visible.
2. **Technical Approach** — selected the same example and clicked **Run all four methods**. The app displayed GPT Vision, Fine-tuned YOLO, Fine-tuned YOLO + OCR and Tuned Grounding DINO with saved results. The single-example summary is below the method panels. The aggregate view showed GPT Vision at **26/26 complete (100%)** and YOLO + OCR at **24/26 complete (92.3%)**, with **14 extra or unmatched** YOLO + OCR candidates.
3. **Evidence & Validation** — selected the same example. The source identifier reads **Anonymized SLD · Sheet 1 · Source PDF page 4**. Opened **Find drawing evidence** and viewed **B1 · 1F1**. The GPT description and YOLO + OCR evidence both displayed **250A FP MCCB**. Selecting **GPT Vision** in the estimator control showed **6 breakers are ready to confirm. 0 selected for follow-up.** The separate aggregate view showed GPT Vision **26/26** and YOLO + OCR **24/26** for both specification checks and automatic rules.
4. **BOM & Quotation Engineering** — selected the Main Switchboard directly. The existing draft labelled its source **User-confirmed engineering data · validated scope from Evidence & Validation.** The six lines comprised four MCCBs and two ACBs. The illustrative estimate was **£5,976.00**, with **two provisional allowances**. At the default horizontal scroll position, the grid cuts off the pricing columns to the right. For the live talk, scroll within the grid to the price columns or point to the visible total.
5. **Approval boundary** — the existing confirmation buttons were visible. A new Tab 4 → Tab 5 handover and a BOM approval would write records, so neither was submitted. The quotation inspection used the already-confirmed saved scope.

## Suggestions for a 9:30 walkthrough

These are presentation suggestions only. The reported 14–15 minute run is the planning baseline, not a duration independently measured in this inspection. The targets below total **9 minutes 30 seconds**.

| Segment | Target | Cut or defer |
|---|---:|---|
| Project Overview | 0:40 | Give the business objective in one sentence. Treat the full objectives and challenges lists as Q&A material. |
| Data Exploration | 0:50 | Use one drawing, one requirement and one rule. Skip the four introductory blocks and the strategy detail in the live narration. |
| Technical Approach | 1:50 | Mention the four methods once. Show one evidence view and the aggregate result. Defer the raw method panels, settings and full reference definitions. |
| Evidence & Validation | 1:35 | Show a single linked breaker and one discrepancy or hold. Explain confirmation once. Leave detailed Python checks and ER/BRB research for questions. |
| BOM & Quotation Engineering | 1:15 | Trace one line from evidence to the price list, then show the total and provisional allowance. Skip the introductory list and CSV download. |
| Roadmap & Adoption | 1:10 | Speak to one milestone per year and one handover outcome. Avoid reading individual Gantt rows and adoption bullets. |
| Success Measures | 1:05 | State the quality gate and two measures. Show the default calculation once and explain what capacity value means. |
| Relevant Experience | 0:50 | Show two GIFs and give one sentence linking each to the role. Keep the other four ready for questions. |
| Close | 0:15 | End with a pilot success criterion and estimator accountability. |
| **Total** | **9:30** | |

### Repetition and time risks observed

- The first five strategy expanders add full lists beyond the default views. Opening all five duplicates the narrative and increases scrolling.
- Tabs 2–5 repeat the engineering flow in different language. Introduce it once with the Main Switchboard, then let each tab show the next piece of evidence.
- Technical Approach and Evidence & Validation both have aggregate charts and adjacent conclusions. Use the first for extraction quality and the second for engineering checks, without re-explaining the method names.
- The selected technical comparison is the longest view because it contains multiple saved-result panels. The selected review can also grow with evidence and decision controls.
- The Success Measures list pushes calculator results below the initial viewport. Pre-plan that scroll and avoid reading all six metrics.
- The portfolio has six topics and animated content. Two selected examples are enough for the main presentation. Use the counter to navigate during questions.

## Git snapshot

Commit: `691a6ce3199ef888bc15ae6e1753c4d7f1aadd3b`  
Branch: `codex/data-exploration`

The tracked working tree and index had no modifications. The project already contained the untracked files and folders below. Review outputs are excluded from this status.

```text
?? .streamlit/
?? README.md
?? breaker_evidence.py
?? comparison_detectors.py
?? data/
?? estimating.py
?? extraction_comparison.py
?? ingest_sld_r2.py
?? pilot.py
?? pilot_ui.py
?? refresh_breakers.py
?? refresh_dino.py
?? requirements.txt
?? reviews.py
?? sld_documents.py
?? sld_examples.py
?? sld_r2.py
?? sld_reference.py
?? sld_turso.py
?? sync_sld_turso.py
?? yolo_ocr.py
```

## Screenshot index and timings

Times are single browser observations from navigation or control interaction to the expected text appearing. They include rerun and network time where applicable, exclude screenshot time, and do not measure inference. Fast tab values can reflect client-side rendering of already present content. A dash indicates an untimed capture.

| Screenshot | Captured size | Time |
|---|---:|---:|
| [01-project-overview-default.png](screenshots/01-project-overview-default.png) | 1366 × 776 | 0.94 s |
| [01-project-overview-strategy.png](screenshots/01-project-overview-strategy.png) | 1366 × 1110 | — |
| [02-data-exploration-default.png](screenshots/02-data-exploration-default.png) | 1366 × 891 | 0.03 s |
| [02-data-exploration-strategy.png](screenshots/02-data-exploration-strategy.png) | 1366 × 1281 | — |
| [03-technical-approach-default.png](screenshots/03-technical-approach-default.png) | 1366 × 1216 | 0.28 s |
| [03-technical-approach-strategy.png](screenshots/03-technical-approach-strategy.png) | 1366 × 1558 | — |
| [04-evidence-validation-default.png](screenshots/04-evidence-validation-default.png) | 1366 × 910 | 0.28 s |
| [04-evidence-validation-strategy.png](screenshots/04-evidence-validation-strategy.png) | 1366 × 1278 | — |
| [05-bom-quotation-engineering-default.png](screenshots/05-bom-quotation-engineering-default.png) | 1366 × 881 | 0.27 s |
| [05-bom-quotation-engineering-strategy.png](screenshots/05-bom-quotation-engineering-strategy.png) | 1366 × 1213 | — |
| [06-roadmap-adoption-default.png](screenshots/06-roadmap-adoption-default.png) | 1366 × 1332 | 0.02 s |
| [07-success-measures-default.png](screenshots/07-success-measures-default.png) | 1366 × 1517 | 0.03 s |
| [08-relevant-experience-default.png](screenshots/08-relevant-experience-default.png) | 1366 × 1002 | 0.27 s |
| [08-relevant-experience-project-2.png](screenshots/08-relevant-experience-project-2.png) | 1366 × 1107 | 0.25 s |
| [08-relevant-experience-project-3.png](screenshots/08-relevant-experience-project-3.png) | 1366 × 1107 | 0.25 s |
| [08-relevant-experience-project-4.png](screenshots/08-relevant-experience-project-4.png) | 1366 × 1166 | 0.25 s |
| [08-relevant-experience-project-5.png](screenshots/08-relevant-experience-project-5.png) | 1366 × 1093 | 0.25 s |
| [08-relevant-experience-project-6.png](screenshots/08-relevant-experience-project-6.png) | 1366 × 1093 | 0.25 s |
| [09-main-switchboard-data.png](screenshots/09-main-switchboard-data.png) | 1366 × 1128 | 1.81 s |
| [10-main-switchboard-comparison-ready.png](screenshots/10-main-switchboard-comparison-ready.png) | 1366 × 776 | 0.34 s |
| [11-main-switchboard-comparison.png](screenshots/11-main-switchboard-comparison.png) | 1366 × 3142 | 1.25 s |
| [12-technical-aggregate.png](screenshots/12-technical-aggregate.png) | 1366 × 1241 | 0.89 s |
| [13-main-switchboard-validation.png](screenshots/13-main-switchboard-validation.png) | 1366 × 2221 | 0.59 s |
| [14-main-switchboard-drawing-evidence.png](screenshots/14-main-switchboard-drawing-evidence.png) | 1366 × 2616 | — |
| [15-main-switchboard-review-ready.png](screenshots/15-main-switchboard-review-ready.png) | 1366 × 2622 | 0.18 s |
| [16-validation-aggregate.png](screenshots/16-validation-aggregate.png) | 1366 × 1216 | 0.84 s |
| [17-main-switchboard-bom-quotation.png](screenshots/17-main-switchboard-bom-quotation.png) | 1366 × 1388 | 0.41 s |
| [18-calculator-99-quotes-transient.png](screenshots/18-calculator-99-quotes-transient.png) | 1366 × 1517 | 0.41 s |
| [19-roadmap-workstream-tooltip.png](screenshots/19-roadmap-workstream-tooltip.png) | 1366 × 1332 | — |

## Visible text and control inventory

Text below is from the visible browser panel for each screenshot. Expand/collapse glyph names are omitted. The screenshot preserves list numbering, chart labels and grid cells drawn outside the DOM text layer. Controls listed include accessibility names for icon-only widgets.

### 01-project-overview-default

Headings: Project Overview

```text
Project Overview
Future Project Strategy

Exploratory study objectives

Locate devices and read their labels.
Compare extraction methods and check the results against technical requirements.
Present source evidence for estimator review before draft BOM preparation.

Selected examples · 415 V Main Switchboard · Indoor Lighting Panel · 250 V DC Distribution Board
```

Controls

- `Future Project Strategy` (summary) · expanded `false`

### 01-project-overview-strategy

Headings: Project Overview

```text
Project Overview
Future Project Strategy

Strategic Focus · Business Rationale Technical Approach Trustworthiness Adoption

Project Objectives

Automated SLD and specification interpretation.
Trustworthy BOM and quotation generation.
Reduced estimation time and engineering effort.
Sustainable and reusable industrial AI capabilities.
Explore wider AI applications across engineering, manufacturing and asset maintenance.

Key Challenges

Diverse and complex engineering documents.
Accurate symbol, attribute and topology recognition.
Conflicting evidence, uncertainty and engineering constraints.
Cybersecurity, system integration and user adoption.

Strategic Direction

SLD-to-BOM → Reusable AI Capabilities → Wider AI Adoption

Exploratory study objectives

Locate devices and read their labels.
Compare extraction methods and check the results against technical requirements.
Present source evidence for estimator review before draft BOM preparation.

Selected examples · 415 V Main Switchboard · Indoor Lighting Panel · 250 V DC Distribution Board
```

Controls

- `Future Project Strategy` (summary) · expanded `true`

### 02-data-exploration-default

Headings: Data Exploration · Exploratory Data Engineering

```text
Data Exploration
Future Project Strategy

Exploratory Data Engineering

Data Sources
Three selected engineering examples.
SLDs · Specifications · Domain Rules

Data Protection
Demo sheets retain the circuit area and omit source margins with company identifiers, title blocks and stamps.
Anonymisation · Confidentiality

Data Preparation & Storage
Crop and rebuild the first sheets, then separate document files from structured data.
Cloudflare R2 — Raw Documents (anonymised PDFs) · Turso — Structured Records

Secure Access
Credential-based authentication using application secrets kept outside the UI.
R2 Access Keys · Turso Auth Tokens
```

Controls

- `Future Project Strategy` (summary) · expanded `false`
- `Engineering example` (input) · value `Please select the engineering example` · expanded `false`
- `Open` (button) · expanded `false`

### 02-data-exploration-strategy

Headings: Data Exploration · Exploratory Data Engineering

```text
Data Exploration
Future Project Strategy

Strategic Focus · Technical Approach Stakeholder Engagement Trustworthiness Accuracy

Data Diversity & Complexity · Build representative DWG, DXF, vector/scanned PDF and image datasets.
Automated Data Preparation · Test deskewing, denoising, contrast, adaptive thresholding and tiling.
Ground Truth & Data Quality · Validate symbols, attributes, linked labels, connectivity and BOMs.
Domain Knowledge & Rules · Version engineering constraints and acceptance criteria.
Scalable Data Architecture · Link document versions and structured evidence with stable IDs and checksums.
Data Governance & Cybersecurity · Plan least privilege, RBAC, encryption, secrets management, credential rotation and audit logging.

Acquire → Classify → Preprocess → Annotate → Validate → Store

Co-design datasets, annotation standards and validation criteria with estimators and electrical engineers.

Reliable AI starts with reliable, secure and representative engineering data.

Exploratory Data Engineering

Data Sources
Three selected engineering examples.
SLDs · Specifications · Domain Rules

Data Protection
Demo sheets retain the circuit area and omit source margins with company identifiers, title blocks and stamps.
Anonymisation · Confidentiality

Data Preparation & Storage
Crop and rebuild the first sheets, then separate document files from structured data.
Cloudflare R2 — Raw Documents (anonymised PDFs) · Turso — Structured Records

Secure Access
Credential-based authentication using application secrets kept outside the UI.
R2 Access Keys · Turso Auth Tokens
```

Controls

- `Future Project Strategy` (summary) · expanded `true`
- `Engineering example` (input) · value `Please select the engineering example` · expanded `false`
- `Open` (button) · expanded `false`

### 03-technical-approach-default

Headings: Technical Approach · Initial Technical Exploration

```text
Technical Approach
Future Project Strategy

Run all four methods

Initial Technical Exploration

Exploratory experiments to understand the problem, assess existing AI capabilities and inform future research.

Methods Investigated

GPT Vision
Multimodal understanding

Fine-tuned YOLO
Electrical symbol detection

Fine-tuned YOLO + RapidOCR
Symbol and label extraction

Tuned Grounding DINO
Prompt-based object detection

Experimental Focus

Circuit breaker detection and localisation
Breaker type, rated current and label association
Detailed quantitative comparison of GPT Vision vs. YOLO + OCR
Benchmarking against manually verified references
Identification of limitations and research opportunities
```

Controls

- `Future Project Strategy` (summary) · expanded `false`
- `SLD example` (input) · value `Select an SLD example` · expanded `false`
- `Open` (button) · expanded `false`
- `Run all four methods` (button) · disabled

### 03-technical-approach-strategy

Headings: Technical Approach · Research-driven Technical Innovation · Future Development · Initial Technical Exploration

```text
Technical Approach
Future Project Strategy

Research-driven Technical Innovation

Technical Approach Stakeholder Engagement Accuracy Trustworthiness

Future Development
Research & Academic Collaboration · Track emerging AI and academic research. Work with university and industry supervisors.
Advanced Vision & Document Understanding · Investigate VLMs (GPT Vision, Gemini), detectors (YOLO, DETR, Grounding DINO) and OCR (CRNN, TrOCR, PaddleOCR).
Complex Drawing & Topology Understanding · Extend to diverse symbols, CAD and vector parsing, symbol–label association and graph-based connectivity.
Model Optimisation & Benchmarking · Test fine-tuning, transfer learning, active learning and hyperparameter optimisation against systematic benchmarks.
Secure & Model-agnostic AI Architecture · Combine interchangeable methods and protect customer data with approved enterprise APIs, redaction and controlled access.

Run all four methods

Initial Technical Exploration

Exploratory experiments to understand the problem, assess existing AI capabilities and inform future research.

Methods Investigated

GPT Vision
Multimodal understanding

Fine-tuned YOLO
Electrical symbol detection

Fine-tuned YOLO + RapidOCR
Symbol and label extraction

Tuned Grounding DINO
Prompt-based object detection

Experimental Focus

Circuit breaker detection and localisation
Breaker type, rated current and label association
Detailed quantitative comparison of GPT Vision vs. YOLO + OCR
Benchmarking against manually verified references
Identification of limitations and research opportunities
```

Controls

- `Future Project Strategy` (summary) · expanded `true`
- `SLD example` (input) · value `Select an SLD example` · expanded `false`
- `Open` (button) · expanded `false`
- `Run all four methods` (button) · disabled

### 04-evidence-validation-default

Headings: Evidence & Validation · Initial Evidence Validation

```text
Evidence & Validation
Future Project Strategy

Initial Evidence Validation

Evidence-based verification and human review before BOM generation.

Evidence Traceability · Inspect the drawing symbol and linked label where available.
Cross-document Validation · Compare extracted breaker type and current with the technical specification.
Domain Rule Validation · Use Python checks to assess location, label evidence and rated current.
Discrepancy & Uncertainty Flagging · Highlight conflicts, missing evidence and unmatched candidates.
Human-in-the-loop Review · The estimator selects an extraction source, records notes and flags issues.
Controlled BOM Generation · Only confirmed breakers proceed to the draft BOM.
```

Controls

- `Future Project Strategy` (summary) · expanded `false`
- `Engineering example` (input) · value `Select an engineering example` · expanded `false`
- `Open` (button) · expanded `false`

### 04-evidence-validation-strategy

Headings: Evidence & Validation · Trustworthy AI & Explainable Decision-making · Future Development · Initial Evidence Validation

```text
Evidence & Validation
Future Project Strategy

Trustworthy AI & Explainable Decision-making

Technical Approach Accuracy Trustworthiness Stakeholder Engagement Adoption

Future Development
Confidence Calibration & Uncertainty · Calibrate confidence against engineer-validated ground truth and set thresholds for review.
Engineering Knowledge & Rule Base · Work with electrical engineers and estimators to version engineering constraints and acceptance criteria.
Evidence Fusion & Explainable Reasoning · Investigate Evidential Reasoning (ER) and Belief Rule Base (BRB) to combine evidence, encode expert knowledge and explain uncertainty. Mandatory safety rules remain binding.
Cross-document Validation & AI Assurance · Detect contradictions, missing attributes and unsupported claims. Test accuracy, robustness and failure modes.
Human Oversight, AI Safety & Cybersecurity · Design risk-based review, secure approvals, role-based access and auditable decision records.
Initial Evidence Validation

Evidence-based verification and human review before BOM generation.

Evidence Traceability · Inspect the drawing symbol and linked label where available.
Cross-document Validation · Compare extracted breaker type and current with the technical specification.
Domain Rule Validation · Use Python checks to assess location, label evidence and rated current.
Discrepancy & Uncertainty Flagging · Highlight conflicts, missing evidence and unmatched candidates.
Human-in-the-loop Review · The estimator selects an extraction source, records notes and flags issues.
Controlled BOM Generation · Only confirmed breakers proceed to the draft BOM.
```

Controls

- `Future Project Strategy` (summary) · expanded `true`
- `Engineering example` (input) · value `Select an engineering example` · expanded `false`
- `Open` (button) · expanded `false`

### 05-bom-quotation-engineering-default

Headings: BOM & Quotation Engineering · Initial BOM & Quotation Automation

```text
BOM & Quotation Engineering
Future Project Strategy

Initial BOM & Quotation Automation

Transform validated engineering information into structured BOMs and draft quotations.

Validated Engineering Inputs · Use estimator-confirmed breakers or a labelled, manually verified demo reference.
Python-based Matching · Match equipment to catalogue entries by type, current, poles and protection rating.
Price List Integration · Apply illustrative unit prices and flag missing or provisional matches.
Automated BOM Generation · List equipment, quantities and source evidence.
Draft Quotation · Calculate line costs and estimate the total for human review.
```

Controls

- `Future Project Strategy` (summary) · expanded `false`
- `Engineering example` (input) · value `Select an engineering example` · expanded `false`
- `Open` (button) · expanded `false`

### 05-bom-quotation-engineering-strategy

Headings: BOM & Quotation Engineering · Engineering Intelligence & Business Value · Initial BOM & Quotation Automation

```text
BOM & Quotation Engineering
Future Project Strategy

Engineering Intelligence & Business Value

Business Rationale Technical Approach Accuracy Trustworthiness Stakeholder Engagement Adoption

Intelligent Product Matching · Link approved catalogues and versioned prices to engineering attributes. Flag stale prices, gaps and incompatible options.
Constraint-based Configuration & Optimisation · Where multiple feasible configurations compete, investigate MILP, constraint programming and multi-objective optimisation. Enforce electrical safety and compatibility before ranking options.
Dynamic Costing & Commercial Intelligence · Include supplier prices, stock, lead times, labour, overheads and margins in reproducible calculations.
Trustworthy & Secure Quotation · Trace each line to validated evidence. Protect customer files and price lists with role-based access, audit trails and human approval before release. UK NCSC secure AI guidance
Business Integration & Adoption · Co-design with estimators, engineers and procurement. Integrate with ERP and measure estimating time, quote quality and adoption.
Initial BOM & Quotation Automation

Transform validated engineering information into structured BOMs and draft quotations.

Validated Engineering Inputs · Use estimator-confirmed breakers or a labelled, manually verified demo reference.
Python-based Matching · Match equipment to catalogue entries by type, current, poles and protection rating.
Price List Integration · Apply illustrative unit prices and flag missing or provisional matches.
Automated BOM Generation · List equipment, quantities and source evidence.
Draft Quotation · Calculate line costs and estimate the total for human review.
```

Controls

- `Future Project Strategy` (summary) · expanded `true`
- `Engineering example` (input) · value `Select an engineering example` · expanded `false`
- `Open` (button) · expanded `false`

### 06-roadmap-adoption-default

Headings: Roadmap & Adoption · 36-month implementation roadmap · Knowledge Transfer & Adoption

```text
Roadmap & Adoption
36-month implementation roadmap

Proposed plan, subject to discovery and stakeholder agreement. Release value through staged milestones.

Deliver early value. Transfer knowledge. Build sustainable AI capability.

Year 1 · Discover, Develop & Validate
Baseline, data, benchmarks and shadow pilot
Validated pilot prototype

Year 2 · Industrialise & Integrate
Multimodal AI, product data and controlled integration
Controlled operational AI system

Year 3 · Scale, Embed & Sustain
Extend coverage, monitor and hand over
Sustainable internal AI capability

Knowledge Transfer & Adoption
Co-design & Early Engagement · Involve estimators and engineers throughout development.
Incremental Deployment · Introduce AI through controlled pilots and existing workflows.
Training & Knowledge Transfer · Provide practical training, documentation and knowledge sharing.
Feedback & Continuous Improvement · Capture user feedback and refine the system.
Long-term Ownership · Build internal AI capability to maintain the solution and develop future applications.

The KTP should deliver a practical AI solution and leave R&B Switchgear able to own and develop it.
```

Controls

- `Download as PNG: Proposed work through month 36. Safety and knowledge transfer run throughout, with an early pilot in year one.` (button)
- `Fullscreen: Proposed work through month 36. Safety and knowledge transfer run throughout, with an early pilot in year one.` (button)

### 07-success-measures-default

Headings: Success Measures · Project Success Measures · Business Value Calculator

```text
Success Measures
Project Success Measures

Baseline → Agreed Targets → Pilot Evaluation → Business Impact

Technical Accuracy · Measure symbol and attribute extraction, BOM completeness and quotation accuracy with precision, recall, F1, field accuracy and BOM error rate.
Operational Efficiency · Track estimation time saved per quote, rework rate and turnaround time.
Business Value · Track annual capacity value, realised cash savings and ROI separately.
Trustworthiness, Safety & Cybersecurity · Check critical errors, confidence calibration, evidence traceability, auditability and security. Mandatory engineering safety requirements are acceptance gates.
User Adoption · Measure usage, estimator acceptance and user satisfaction.
Knowledge Transfer & Sustainability · Record training completion, demonstrated staff capability and technical handover.

Establish baselines and agree measurable acceptance criteria with academic and industrial supervisors.

Business Value Calculator

Illustrative assumptions only — not actual R&B Switchgear business data.

Quotes per month

Manual hours per quote

AI-assisted hours including review

Engineering cost (£/hour)

Annual AI operating cost (£)

AI adoption rate (%)

Annual assisted quotes

1,200

Time reduction per quote

50%

Annual engineering hours released

3,000

Annual Engineering Capacity Value

£120,000

Net Annual Capacity Value

£100,000

Annual Capacity Value − AI Operating Cost = Net Annual Capacity Value

£120,000 − £20,000 = £100,000

Capacity value does not necessarily represent direct cash savings. Initial investment is excluded.

Initial investment (£, optional for payback)
```

Controls

- `Quotes per month` (input) · value `100`
- `Decrement` (button)
- `Increment` (button)
- `Manual hours per quote` (input) · value `5.00`
- `Decrement` (button)
- `Increment` (button)
- `AI-assisted hours including review` (input) · value `2.50`
- `Decrement` (button)
- `Increment` (button)
- `Engineering cost (£/hour)` (input) · value `40.00`
- `Decrement` (button)
- `Increment` (button)
- `Annual AI operating cost (£)` (input) · value `20000`
- `Decrement` (button)
- `Increment` (button)
- `AI adoption rate (%)` (input) · value `100`
- `Decrement` (button)
- `Increment` (button) · disabled
- `Initial investment (£, optional for payback)` (input)
- `Decrement` (button) · disabled
- `Increment` (button) · disabled

### 08-relevant-experience-default

Headings: Relevant Experience & Project Portfolio · Battery Voltage & Health Modelling

```text
Relevant Experience & Project Portfolio

Previous project

Project 1 / 6

Next project

Battery Voltage & Health Modelling

Battery R&D AI Platform · independent research prototype

Key Technologies

Predictive modelling · Neural networks · Physics-guided machine learning · Battery time series

Relevance to the 36-month R&B Switchgear KTP

Applies machine learning to engineering measurements. The same model comparison and validation skills support learning from R&B’s technical datasets.
```

Controls

- `Previous project` (button) · disabled
- `Next project` (button)
- `Fullscreen: Battery R&D platform showing model inputs and time-series predictions.` (button)
- Image: Battery R&D platform showing model inputs and time-series predictions. · loaded.

### 08-relevant-experience-project-2

Headings: Relevant Experience & Project Portfolio · BatteryFlex · Energy Flexibility Optimisation

```text
Relevant Experience & Project Portfolio

Previous project

Project 2 / 6

Next project

BatteryFlex · Energy Flexibility Optimisation

Distributed battery dispatch · independent engineering prototype

Key Technologies

Python · SciPy MILP · Model Predictive Control · Rule-based control · Time-series data

Relevance to the 36-month R&B Switchgear KTP

Compares optimisation and rule-based methods under operating constraints. This informs future equipment configuration within electrical limits.
```

Controls

- `Previous project` (button)
- `Next project` (button)
- `Fullscreen: BatteryFlex walkthrough showing dispatch architecture and historical experiment results.` (button)
- Image: BatteryFlex walkthrough showing dispatch architecture and historical experiment results. · loaded.

### 08-relevant-experience-project-3

Headings: Relevant Experience & Project Portfolio · Fermentation Analytics · Ethanol Monitoring

```text
Relevant Experience & Project Portfolio

Previous project

Project 3 / 6

Next project

Fermentation Analytics · Ethanol Monitoring

Spectral calibration and process forecasting · independent research prototype

Key Technologies

Python · scikit-learn · Spectral preprocessing · PLS and RBF SVR · Ridge forecasting

Relevance to the 36-month R&B Switchgear KTP

Shows how to prepare complex sensor data, validate models on held-out samples and integrate predictions into a monitoring workflow.
```

Controls

- `Previous project` (button)
- `Next project` (button)
- `Fullscreen: Fermentation Analytics walkthrough showing near-infrared spectra and data exploration.` (button)
- Image: Fermentation Analytics walkthrough showing near-infrared spectra and data exploration. · loaded.

### 08-relevant-experience-project-4

Headings: Relevant Experience & Project Portfolio · Evidence-Grounded Company Risk Intelligence

```text
Relevant Experience & Project Portfolio

Previous project

Project 4 / 6

Next project

Evidence-Grounded Company Risk Intelligence

Independent prototype · public company filings

Key Technologies

Companies House and OpenAI APIs · LLM extraction · Evidential Reasoning · Cloudflare R2 · Turso · Streamlit deployment

Relevance to the 36-month R&B Switchgear KTP

Connects document ingestion, structured evidence, explainable results and deployment. The approach supports traceable extraction and system integration at R&B.
```

Controls

- `Previous project` (button)
- `Next project` (button)
- `Fullscreen: Company Risk walkthrough showing the published assessment dashboard and its evidence trail.` (button)
- Image: Company Risk walkthrough showing the published assessment dashboard and its evidence trail. · loaded.

### 08-relevant-experience-project-5

Headings: Relevant Experience & Project Portfolio · Smart Claim · Liability Decision Support

```text
Relevant Experience & Project Portfolio

Previous project

Project 5 / 6

Next project

Smart Claim · Liability Decision Support

Kennedys IQ · published decision-tree excerpt

Key Technologies

Information extraction · Decision trees · Evidential Reasoning · Dash

Relevance to the 36-month R&B Switchgear KTP

Shows how document-derived evidence can feed an interpretable decision that a reviewer can check. Relevant to reviewing OCR and extraction outputs before BOM approval.
```

Controls

- `Previous project` (button)
- `Next project` (button)
- `Fullscreen: Public Smart Claim decision-tree demonstration, focused on the model visualisation.` (button)
- Image: Public Smart Claim decision-tree demonstration, focused on the model visualisation. · loaded.

### 08-relevant-experience-project-6

Headings: Relevant Experience & Project Portfolio · ESG & Reputation Risk Monitoring

```text
Relevant Experience & Project Portfolio

Previous project

Project 6 / 6

Next project

ESG & Reputation Risk Monitoring

Kennedys IQ · published chart excerpt

Key Technologies

GPT-assisted extraction · Structured risk indicators · Evidential Reasoning · Belief Rule Base

Relevance to the 36-month R&B Switchgear KTP

Combines multiple evidence sources and makes individual factors visible for review. Relevant to explainability and uncertainty in engineering validation.
```

Controls

- `Previous project` (button)
- `Next project` (button) · disabled
- `Fullscreen: Published reputation risk walkthrough showing the overall and category-level risk charts.` (button)
- Image: Published reputation risk walkthrough showing the overall and category-level risk charts. · loaded.

### 09-main-switchboard-data

Headings: Data Exploration · 415 V Main Switchboard · Anonymized SLD · Technical Specification · Validation Rules

```text
Data Exploration
Future Project Strategy

415 V Main Switchboard

AC switchboard with two incomers, a bus coupler and outgoing feeders.

Anonymized SLD

Anonymized sheet 1 of 1 · Loaded from R2

Download anonymized SLD PDF

Technical Specification

Requirements for the example. The verified SLD counts record what is drawn.

Feeder or device

	

Breaker type

	

Current

	

Poles

	

Source




Incomer 1, incomer 2 and bus coupler

	

ACB

	

630 A

	

3P

	

BOM sheet 6, A1




Outgoing feeders 1F1 / 1F2 on both sheets

	

MCCB

	

250 A

	

4P

	

BOM sheet 6, C1




Outgoing feeders 1F3 on both sheets and 1F4 on sheet 4

	

MCCB

	

63 A

	

4P

	

BOM sheet 6, C3

Validation Rules

Check

	

Rule




Assembly count

	

Count a visibly linked multipole breaker once.




Feeder and label

	

Match each breaker and its rating to its own feeder or device tag.




Rating

	

Check the linked current against the specification. Keep busbar voltage separate.




Review

	

Send missing labels, uncertain matches and rating conflicts for estimator review.
```

Controls

- `Future Project Strategy` (summary) · expanded `false`
- `Engineering example` (input) · value `415 V Main Switchboard` · expanded `false`
- `Open` (button) · expanded `false`
- `Fullscreen: 415 V Main Switchboard symbols and rating annotations` (button)
- `Download anonymized SLD PDF` (button)
- Image: 415 V Main Switchboard symbols and rating annotations · loaded.

### 10-main-switchboard-comparison-ready

Headings: Technical Approach

```text
Technical Approach
Future Project Strategy

Run all four methods

This comparison covers circuit breakers on the first SLD page of each example. Counts and labels are shown with their drawing evidence.
```

Controls

- `Future Project Strategy` (summary) · expanded `false`
- `SLD example` (input) · value `415 V Main Switchboard` · expanded `false`
- `Open` (button) · expanded `false`
- `Run all four methods` (button)

### 11-main-switchboard-comparison

Headings: Technical Approach · GPT Vision · Fine-tuned YOLO · Fine-tuned YOLO + OCR · Tuned Grounding DINO · GPT Vision vs Fine-tuned YOLO + OCR

```text
Technical Approach
Future Project Strategy

Run all four methods

This comparison covers circuit breakers on the first SLD page of each example. Counts and labels are shown with their drawing evidence.

Method

	

Breaker candidates

	

Visible labels

	

Runtime

	

Status




Manually verified reference

	

6

	

6

	

—

	

User verified




GPT Vision

	

6

	

6

	

10.53 s (API)

	

Saved in Turso




Fine-tuned YOLO

	

9

	

Not extracted

	

10.80 s

	

Saved in Turso




Fine-tuned YOLO + OCR

	

9

	

6

	

32.24 s (local replay)

	

5 OCR-supported · 4 need review




Tuned Grounding DINO

	

1

	

Not extracted

	

114.72 s (local crop)

	

Saved in Turso

GPT Vision shows the saved API request time. YOLO + OCR shows the measured local pipeline time. Both timings come from the saved Turso records.

GPT Vision

Completed · 10.53 s (API) · Saved result · gpt-5.2-2025-12-11 · Anonymized electrical sheet · Variant B

Breaker candidates · 6

GPT Vision drawing evidence

GPT Vision model and run settings

Fine-tuned YOLO

Completed · 10.80 s · Saved result · YOLO11 · experiment 2 · sha256:bd2b69cc1a40087d43dfa4df2a62f36ce5f7dc8cbc87b5fe0224babe6a6d83fd

Breaker candidates · 9

Device

	

Candidates

	

Original detector boxes




Breaker

	

9

	

9

Fine-tuned YOLO drawing evidence

Fine-tuned YOLO model and run settings

Fine-tuned YOLO + OCR

Sheet 1 · RapidOCR 1.4.4

Measured local replay · 16.67 s YOLO + 15.57 s OCR, matching and overlay generation

9 breaker candidates · 5 OCR-supported · 4 need review

OCR-supported types · ACB: 2 · MCCB: 3

YOLO locates the breaker, OCR reads nearby text, and feeder position or a leader line links the label.

Drawing evidence

Model and run settings

Tuned Grounding DINO

Completed · 114.72 s (local crop) · Saved result · IDEA-Research/grounding-dino-tiny · sha256:1a2412ef99bd74bcd3c2a246fa1e48581f8889a1300c9051974741314fc042f3 · Electrical circuit crop (1430 × 580 px)

Breaker candidates · 1

Some candidate boxes cover large areas of the circuit. Check the drawing evidence before treating them as individual devices.

Tuned Grounding DINO drawing evidence

Tuned Grounding DINO model and run settings

GPT Vision vs Fine-tuned YOLO + OCR

Measure

	

Manually verified reference

	

GPT Vision

	

Fine-tuned YOLO + OCR




Breakers shown / candidates

	

6

	

6

	

9




Breakers with readable reference labels / candidates with extracted labels

	

6

	

6

	

6




Correctly located

	

6

	

6

	

6




Missed or unlocated

	

0

	

0

	

0




Extra or unmatched

	

0

	

0

	

3




Complete records

	

6

	

6/6 (100%)

	

5/6 (83.3%)

A complete record matches the breaker location, type and rated current. Review Evidence shows the individual checks and exceptions.
```

Controls

- `Future Project Strategy` (summary) · expanded `false`
- `SLD example` (input) · value `415 V Main Switchboard` · expanded `false`
- `Open` (button) · expanded `false`
- `Run all four methods` (button)
- `Show/hide columns: GPT Vision counts grouped by device type and rating, with drawing locations.` (button)
- `Download as CSV: GPT Vision counts grouped by device type and rating, with drawing locations.` (button)
- `Search: GPT Vision counts grouped by device type and rating, with drawing locations.` (button)
- `Fullscreen: GPT Vision counts grouped by device type and rating, with drawing locations.` (button)
- `GPT Vision drawing evidence` (summary) · expanded `false`
- `Fullscreen: First SLD sheet with numbered GPT Vision boxes.` (button)
- `Show/hide columns: Individual GPT Vision detections and their drawing locations.` (button)
- `Download as CSV: Individual GPT Vision detections and their drawing locations.` (button)
- `Search: Individual GPT Vision detections and their drawing locations.` (button)
- `Fullscreen: Individual GPT Vision detections and their drawing locations.` (button)
- `GPT Vision model and run settings` (summary) · expanded `false`
- `Fine-tuned YOLO drawing evidence` (summary) · expanded `false`
- `Fullscreen: Source sheet with blue YOLO breaker boxes.` (button)
- `Show/hide columns: Raw YOLO detector IDs, scores and breaker boxes.` (button)
- `Download as CSV: Raw YOLO detector IDs, scores and breaker boxes.` (button)
- `Search: Raw YOLO detector IDs, scores and breaker boxes.` (button)
- `Fullscreen: Raw YOLO detector IDs, scores and breaker boxes.` (button)
- `Fine-tuned YOLO model and run settings` (summary) · expanded `false`
- `Show/hide columns: Breaker candidates with linked OCR labels and review status.` (button)
- `Download as CSV: Breaker candidates with linked OCR labels and review status.` (button)
- `Search: Breaker candidates with linked OCR labels and review status.` (button)
- `Fullscreen: Breaker candidates with linked OCR labels and review status.` (button)
- `Drawing evidence` (summary) · expanded `false`
- `Model and run settings` (summary) · expanded `false`
- `Show/hide columns: Tuned Grounding DINO counts grouped by device type and rating, with drawing locations.` (button)
- `Download as CSV: Tuned Grounding DINO counts grouped by device type and rating, with drawing locations.` (button)
- `Search: Tuned Grounding DINO counts grouped by device type and rating, with drawing locations.` (button)
- `Fullscreen: Tuned Grounding DINO counts grouped by device type and rating, with drawing locations.` (button)
- `Tuned Grounding DINO drawing evidence` (summary) · expanded `false`
- `Fullscreen: First SLD sheet with numbered Tuned Grounding DINO boxes.` (button)
- `Show/hide columns: Individual Tuned Grounding DINO detections and their drawing locations.` (button)
- `Download as CSV: Individual Tuned Grounding DINO detections and their drawing locations.` (button)
- `Search: Individual Tuned Grounding DINO detections and their drawing locations.` (button)
- `Fullscreen: Individual Tuned Grounding DINO detections and their drawing locations.` (button)
- `Tuned Grounding DINO model and run settings` (summary) · expanded `false`
- Image: First SLD sheet with numbered GPT Vision boxes. · loaded.
- Image: Source sheet with blue YOLO breaker boxes. · loaded.
- Image: First SLD sheet with numbered Tuned Grounding DINO boxes. · loaded.

### 12-technical-aggregate

Headings: Technical Approach · Comparison across all three examples

```text
Technical Approach
Future Project Strategy

Comparison across all three examples

What the tests showed

GPT Vision · 26/26 (100%) complete records, with 0 missed or unlocated and 0 extra or unmatched. It finds the breaker, reads its label and links the two in one pass.
Fine-tuned YOLO + OCR · 24/26 (92.3%) complete records, with 0 missed or unlocated and 14 extra or unmatched. YOLO finds breaker candidates, OCR reads nearby labels, and a separate step matches the labels to the candidates.
Test scope · A complete record matches the breaker location, type and rated current. These results cover the three example sheets. Test on unseen drawings before relying on either method.
```

Controls

- `Future Project Strategy` (summary) · expanded `false`
- `SLD example` (input) · value `All three examples` · expanded `false`
- `Open` (button) · expanded `false`
- `Download as PNG: Percentage of complete breaker records for GPT Vision and YOLO plus OCR by example and overall.` (button)
- `Fullscreen: Percentage of complete breaker records for GPT Vision and YOLO plus OCR by example and overall.` (button)

### 13-main-switchboard-validation

Headings: Evidence & Validation · Specification and Rule Checks · Technical specification checks · Validation rule checks · Estimator decision

```text
Evidence & Validation
Future Project Strategy

Specification and Rule Checks

Anonymized SLD · Sheet 1 · Source PDF page 4

How the Python checks work

Technical specification checks
Validation rule checks
Find drawing evidence

Estimator decision

Extraction results to use for the draft BOM

Flag breakers or extra candidates for follow-up

Estimator note

6 breakers are ready to confirm. 0 selected for follow-up.

Confirm passing breakers and continue
```

Controls

- `Future Project Strategy` (summary) · expanded `false`
- `Engineering example` (input) · value `415 V Main Switchboard` · expanded `false`
- `Open` (button) · expanded `false`
- `How the Python checks work` (summary) · expanded `false`
- `Show/hide columns: Required values and field checks for both methods by breaker.` (button)
- `Download as CSV: Required values and field checks for both methods by breaker.` (button)
- `Search: Required values and field checks for both methods by breaker.` (button)
- `Fullscreen: Required values and field checks for both methods by breaker.` (button)
- `Show/hide columns: Both methods’ rule outcomes and evidence by breaker.` (button)
- `Download as CSV: Both methods’ rule outcomes and evidence by breaker.` (button)
- `Search: Both methods’ rule outcomes and evidence by breaker.` (button)
- `Fullscreen: Both methods’ rule outcomes and evidence by breaker.` (button)
- `Find drawing evidence` (summary) · expanded `false`
- `Extraction results to use for the draft BOM` (input) · value `GPT Vision` · expanded `false`
- `Open` (button) · expanded `false`
- `Flag breakers or extra candidates for follow-up` (input) · disabled · expanded `false`
- `Open` (button) · disabled · expanded `false`
- `Estimator note` (textarea) · value `all pass`
- `Confirm passing breakers and continue` (button)

### 14-main-switchboard-drawing-evidence

Headings: Evidence & Validation · Specification and Rule Checks · Technical specification checks · Validation rule checks · Estimator decision

```text
Evidence & Validation
Future Project Strategy

Specification and Rule Checks

Anonymized SLD · Sheet 1 · Source PDF page 4

How the Python checks work

Technical specification checks
Validation rule checks
Find drawing evidence

Breaker or extra candidate

GPT Vision

Breaker symbol on vertical feeder (pair of opposing semicircles/contact symbol) with printed label '250A FP MCCB' beside it.

Fine-tuned YOLO + OCR

250A FP MCCB

Open drawing PDF

Estimator decision

Extraction results to use for the draft BOM

Flag breakers or extra candidates for follow-up

Estimator note

6 breakers are ready to confirm. 0 selected for follow-up.

Confirm passing breakers and continue
```

Controls

- `Future Project Strategy` (summary) · expanded `false`
- `Engineering example` (input) · value `415 V Main Switchboard` · expanded `false`
- `Open` (button) · expanded `false`
- `How the Python checks work` (summary) · expanded `false`
- `Show/hide columns: Required values and field checks for both methods by breaker.` (button)
- `Download as CSV: Required values and field checks for both methods by breaker.` (button)
- `Search: Required values and field checks for both methods by breaker.` (button)
- `Fullscreen: Required values and field checks for both methods by breaker.` (button)
- `Show/hide columns: Both methods’ rule outcomes and evidence by breaker.` (button)
- `Download as CSV: Both methods’ rule outcomes and evidence by breaker.` (button)
- `Search: Both methods’ rule outcomes and evidence by breaker.` (button)
- `Fullscreen: Both methods’ rule outcomes and evidence by breaker.` (button)
- `Find drawing evidence` (summary) · expanded `true`
- `Breaker or extra candidate` (input) · value `B1 · 1F1` · expanded `false`
- `Open` (button) · expanded `false`
- `Fullscreen: B1 symbol and label evidence from GPT Vision.` (button)
- `Fullscreen: B1 symbol and label evidence from Fine-tuned YOLO + OCR.` (button)
- `Open drawing PDF` (button)
- `Extraction results to use for the draft BOM` (input) · value `GPT Vision` · expanded `false`
- `Open` (button) · expanded `false`
- `Flag breakers or extra candidates for follow-up` (input) · disabled · expanded `false`
- `Open` (button) · disabled · expanded `false`
- `Estimator note` (textarea) · value `all pass`
- `Confirm passing breakers and continue` (button)
- Image: B1 symbol and label evidence from GPT Vision. · loaded.
- Image: B1 symbol and label evidence from Fine-tuned YOLO + OCR. · loaded.

### 15-main-switchboard-review-ready

Headings: Evidence & Validation · Specification and Rule Checks · Technical specification checks · Validation rule checks · Estimator decision

```text
Evidence & Validation
Future Project Strategy

Specification and Rule Checks

Anonymized SLD · Sheet 1 · Source PDF page 4

How the Python checks work

Technical specification checks
Validation rule checks
Find drawing evidence

Breaker or extra candidate

GPT Vision

Breaker symbol on vertical feeder (pair of opposing semicircles/contact symbol) with printed label '250A FP MCCB' beside it.

Fine-tuned YOLO + OCR

250A FP MCCB

Open drawing PDF

Estimator decision

Extraction results to use for the draft BOM

Flag breakers or extra candidates for follow-up

Estimator note

6 breakers are ready to confirm. 0 selected for follow-up.

Confirm passing breakers and continue
```

Controls

- `Future Project Strategy` (summary) · expanded `false`
- `Engineering example` (input) · value `415 V Main Switchboard` · expanded `false`
- `Open` (button) · expanded `false`
- `How the Python checks work` (summary) · expanded `false`
- `Show/hide columns: Required values and field checks for both methods by breaker.` (button)
- `Download as CSV: Required values and field checks for both methods by breaker.` (button)
- `Search: Required values and field checks for both methods by breaker.` (button)
- `Fullscreen: Required values and field checks for both methods by breaker.` (button)
- `Show/hide columns: Both methods’ rule outcomes and evidence by breaker.` (button)
- `Download as CSV: Both methods’ rule outcomes and evidence by breaker.` (button)
- `Search: Both methods’ rule outcomes and evidence by breaker.` (button)
- `Fullscreen: Both methods’ rule outcomes and evidence by breaker.` (button)
- `Find drawing evidence` (summary) · expanded `true`
- `Breaker or extra candidate` (input) · value `B1 · 1F1` · expanded `false`
- `Open` (button) · expanded `false`
- `Fullscreen: B1 symbol and label evidence from GPT Vision.` (button)
- `Fullscreen: B1 symbol and label evidence from Fine-tuned YOLO + OCR.` (button)
- `Open drawing PDF` (button)
- `Extraction results to use for the draft BOM` (input) · value `GPT Vision` · expanded `false`
- `Open` (button) · expanded `false`
- `Flag breakers or extra candidates for follow-up` (input) · disabled · expanded `false`
- `Open` (button) · disabled · expanded `false`
- `Estimator note` (textarea) · value `all pass`
- `Confirm passing breakers and continue` (button)
- Image: B1 symbol and label evidence from GPT Vision. · loaded.
- Image: B1 symbol and label evidence from Fine-tuned YOLO + OCR. · loaded.

### 16-validation-aggregate

Headings: Evidence & Validation · Specification and rule checks across all three examples

```text
Evidence & Validation
Future Project Strategy

Specification and rule checks across all three examples

What the checks showed

GPT Vision · 26/26 verified breakers met the checked specification requirements and 26/26 passed every automatic rule.
Fine-tuned YOLO + OCR · 24/26 verified breakers met the checked specification requirements and 24/26 passed every automatic rule. A candidate was matched to 26 of 26 breaker locations, but some records did not pass all checks. 14 extra candidates remained unmatched.
Estimator sign-off · These checks cover the three first sheets. Estimator confirmation is still required before a breaker enters the draft BOM.
```

Controls

- `Future Project Strategy` (summary) · expanded `false`
- `Engineering example` (input) · value `All three examples` · expanded `false`
- `Open` (button) · expanded `false`
- `Download as PNG: Counts of verified breakers meeting the specification and passing all rules for each method.` (button)
- `Fullscreen: Counts of verified breakers meeting the specification and passing all rules for each method.` (button)

### 17-main-switchboard-bom-quotation

Headings: BOM & Quotation Engineering · 415 V Main Switchboard · Draft BOM and quotation

```text
BOM & Quotation Engineering
Future Project Strategy

415 V Main Switchboard

User-confirmed engineering data · validated scope from Evidence & Validation.

Draft BOM and quotation

Price-list matching uses the selected example, breaker type, rated current, poles and required breaking capacity or residual-current rating where applicable. All prices are illustrative. The draft requires human approval before release.

Total estimated cost

£5,976.00

The estimate includes 2 provisional allowance(s). Resolve the checks listed before product selection.

Estimator note · all pass

Download BOM CSV

Confirm BOM and continue
```

Controls

- `Future Project Strategy` (summary) · expanded `false`
- `Engineering example` (input) · value `415 V Main Switchboard` · expanded `false`
- `Open` (button) · expanded `false`
- `Show/hide columns: Breaker quantities, drawing and specification sources, and illustrative line prices.` (button)
- `Download as CSV: Breaker quantities, drawing and specification sources, and illustrative line prices.` (button)
- `Search: Breaker quantities, drawing and specification sources, and illustrative line prices.` (button)
- `Fullscreen: Breaker quantities, drawing and specification sources, and illustrative line prices.` (button)
- `Download BOM CSV` (button)
- `Confirm BOM and continue` (button)

### 18-calculator-99-quotes-transient

Headings: Success Measures · Project Success Measures · Business Value Calculator

```text
Success Measures
Project Success Measures

Baseline → Agreed Targets → Pilot Evaluation → Business Impact

Technical Accuracy · Measure symbol and attribute extraction, BOM completeness and quotation accuracy with precision, recall, F1, field accuracy and BOM error rate.
Operational Efficiency · Track estimation time saved per quote, rework rate and turnaround time.
Business Value · Track annual capacity value, realised cash savings and ROI separately.
Trustworthiness, Safety & Cybersecurity · Check critical errors, confidence calibration, evidence traceability, auditability and security. Mandatory engineering safety requirements are acceptance gates.
User Adoption · Measure usage, estimator acceptance and user satisfaction.
Knowledge Transfer & Sustainability · Record training completion, demonstrated staff capability and technical handover.

Establish baselines and agree measurable acceptance criteria with academic and industrial supervisors.

Business Value Calculator

Illustrative assumptions only — not actual R&B Switchgear business data.

Quotes per month

Manual hours per quote

AI-assisted hours including review

Engineering cost (£/hour)

Annual AI operating cost (£)

AI adoption rate (%)

Annual assisted quotes

1,188

Time reduction per quote

50%

Annual engineering hours released

2,970

Annual Engineering Capacity Value

£118,800

Net Annual Capacity Value

£98,800

Annual Capacity Value − AI Operating Cost = Net Annual Capacity Value

£118,800 − £20,000 = £98,800

Capacity value does not necessarily represent direct cash savings. Initial investment is excluded.

Initial investment (£, optional for payback)
```

Controls

- `Quotes per month` (input) · value `99`
- `Decrement` (button)
- `Increment` (button)
- `Manual hours per quote` (input) · value `5.00`
- `Decrement` (button)
- `Increment` (button)
- `AI-assisted hours including review` (input) · value `2.50`
- `Decrement` (button)
- `Increment` (button)
- `Engineering cost (£/hour)` (input) · value `40.00`
- `Decrement` (button)
- `Increment` (button)
- `Annual AI operating cost (£)` (input) · value `20000`
- `Decrement` (button)
- `Increment` (button)
- `AI adoption rate (%)` (input) · value `100`
- `Decrement` (button)
- `Increment` (button) · disabled
- `Initial investment (£, optional for payback)` (input)
- `Decrement` (button) · disabled
- `Increment` (button) · disabled

### 19-roadmap-workstream-tooltip

Headings: Roadmap & Adoption · 36-month implementation roadmap · Knowledge Transfer & Adoption

```text
Roadmap & Adoption
36-month implementation roadmap

Proposed plan, subject to discovery and stakeholder agreement. Release value through staged milestones.

Deliver early value. Transfer knowledge. Build sustainable AI capability.

Discovery & baseline · Months 1–3

Year 1 · Discover, Develop & Validate
Baseline, data, benchmarks and shadow pilot
Validated pilot prototype

Year 2 · Industrialise & Integrate
Multimodal AI, product data and controlled integration
Controlled operational AI system

Year 3 · Scale, Embed & Sustain
Extend coverage, monitor and hand over
Sustainable internal AI capability

Knowledge Transfer & Adoption
Co-design & Early Engagement · Involve estimators and engineers throughout development.
Incremental Deployment · Introduce AI through controlled pilots and existing workflows.
Training & Knowledge Transfer · Provide practical training, documentation and knowledge sharing.
Feedback & Continuous Improvement · Capture user feedback and refine the system.
Long-term Ownership · Build internal AI capability to maintain the solution and develop future applications.

The KTP should deliver a practical AI solution and leave R&B Switchgear able to own and develop it.
```

Controls

- `Download as PNG: Proposed work through month 36. Safety and knowledge transfer run throughout, with an early pilot in year one.` (button)
- `Fullscreen: Proposed work through month 36. Safety and knowledge transfer run throughout, with an early pilot in year one.` (button)
