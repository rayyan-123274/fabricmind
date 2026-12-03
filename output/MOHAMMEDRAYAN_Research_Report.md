# MOHAMMEDRAYAN

Intelligent Textile Quality & Predictive Manufacturing System

**College Mini-Project Research Report**

**Student name:** ______________________________________________

**USN:** ____________________________

**Team members:** ____________________________________________

**Project guide:** ______________________________________________

**Institution / department:** _____________________________________

**Submission date:** __________________

The supplied software bundle is branded FabricMind AI. MOHAMMEDRAYAN is the academic report title for that same implementation.

---

# Abstract

This project studies whether a laptop-based prototype can connect textile inspection, simulated loom monitoring, energy anomaly estimation, and source-cited operator guidance in one workflow. A loom interlaces warp and weft yarns to make fabric; inspectors, loom operators, maintenance leads, and supervisors need different evidence before acting. FabricMind AI accepts images or sampled video and camera frames, detects four synthetic defect classes, ranks simulated machine failure risk from five sensor values, flags unusual power residuals, and retrieves a procedure with its source and section. The vision checkpoint was evaluated on 64 generated holdout frames: 60 frames met a strict exact-frame rule (93.75%); box precision and recall were each 96.15%. A deterministic rerun of the maintenance experiment reproduced 849 true negatives, 21 false positives, 48 false negatives, and 132 true positives at a 50% cutoff on 1,050 simulated test records. One saved energy replay row estimates 31.5 kWh of conditional eight-hour savings for LM-08; this is a projection, not metered savings. These results establish reproducible behavior on synthetic fixtures, not factory reliability. Missing robustness and retrieval audit files limit claims about altered imaging conditions and assistant accuracy. External roll-level tests, later work orders, calibrated meters, and approved manuals are the next evidence required.

# 1. Problem, users, and objectives

At the start of a shift, an inspector sees a broken thread on a fabric roll. The inspector needs a marked image, defect label, confidence, location, and a way to distinguish an actual defect from a false alert. A maintenance lead receives a vibration alert from another loom and needs recent sensor values, an understandable risk estimate, and the approved isolation and inspection procedure. A supervisor sees a third loom drawing excess power and needs a speed-matched baseline, the measured difference, and evidence that any saving estimate is conditional until metered.

A loom is a machine that interlaces lengthwise warp yarns with crosswise weft yarns. Small yarn discontinuities, contamination, and structure changes can lower quality or require intervention. The project objective is to connect inspection, monitoring, and cited operator guidance through a dashboard. Its central research question is: *How reliably can a laptop-based prototype detect visible textile defects, identify simulated looms requiring attention, estimate excess energy use and retrieve the relevant operator procedure? Under which conditions does each module fail?*

Success evidence would include independent, real-roll defect annotations; prospective maintenance predictions tied to later failure work orders; energy savings measured under comparable production conditions; and a held-out procedure retrieval test reviewed by qualified operators. Until then, the report labels the prototype metrics as synthetic measurements or simulation calculations.

## 1.1 Evidence labels and scope

| Label | Meaning in this report |
| --- | --- |
| Measured on synthetic data | Metrics calculated by the supplied evaluation code or a deterministic rerun over its synthetic generator. |
| Calculated from simulation | Arithmetic based on saved synthetic telemetry, such as expected power and a conditional shift projection. |
| Published evidence | Design facts taken from peer-reviewed papers or official dataset and technical documentation. |
| Proposed for future validation | A test or control that has not been conducted on factory data. |

**Verification boundary.** I inspected the supplied project ZIP, including its README, model and API code, training/evaluation scripts, saved evaluation and timeline JSON, UI source, and five demo procedures. I personally reran the deterministic tabular simulation and its threshold comparisons for this report. I did not rerun YOLO training or the saved 64-frame evaluation. The separately referenced research-evidence ZIP, `run_audit.py`, `audit_results.json`, and deep research draft were not present in the accessible attachments or the project ZIP. Therefore the claimed 100-scene lighting results and 14-question assistant scores cannot be verified here; they are not reported as measured findings.

# 2. Literature review and research gap

| Source / evidence | What it contributes | Design or evaluation implication here |
| --- | --- | --- |
| AITEX AFID, 2019 [1] | 245 fabric images across seven fabrics: 140 defect-free and 105 defective, with 4096 x 256 image size and pixel masks; listed classes include broken yarn, contamination, knots and other defects. | Good candidate for long-strip evaluation and mask-derived regions. Its image scale, fabric patterns, defect taxonomy, and original partitions differ from the prototype's 256 x 224 generated single-box frames. |
| ZJU-Leaper [2] | A benchmark built for fabric-defect detection and comparative study, with diverse fabric categories and defect labels. | Useful external detection candidate after explicit class remapping. Report the dataset's own split and label convention; never compare its mAP directly with this prototype's custom frame accuracy. |
| MVTec AD [3] | 5,354 high-resolution images in 15 object and texture categories, with normal-only training and defective test examples and pixel-accurate masks. | Useful to test anomaly localization and general industrial transfer. It is not a textile-specific four-class detection benchmark, and its one-class anomaly framing differs from class-labeled YOLO boxes. |
| YOLO [4] and Ultralytics inference documentation [5] | Single-stage object detection predicts classes and bounding boxes; inference settings include image size, confidence filtering, and overlap suppression. | The project uses a small four-class YOLO model at 224 pixels. Confidence 0.22 is a prediction inclusion cutoff; NMS IoU 0.45 suppresses overlapping duplicates. The evaluation's IoU 0.50 is a separate box-match requirement. |
| PatchCore [6] | Industrial anomaly localization using representative nominal patch-feature memory, evaluated with image-level and localization metrics. | A future unsupervised baseline could use real clean fabric images and pixel masks. It answers “is this region unusual?” rather than “which of four named defect classes is this?” |
| Random Forest [7] | Ensemble of randomized tree predictors. | The simulator's five inputs include non-linear vibration and RPM relationships. The resulting probability is a model score on constructed labels, not a calibrated failure likelihood unless separately calibrated against field outcomes. |
| Isolation Forest [8] | Unsupervised anomaly method that isolates sparse observations through random partitioning. | It motivates a healthy-baseline anomaly module. It does not establish energy savings; the output must first be checked against meter data and a speed-matched baseline. |
| UCI AI4I 2020 [9] | Official 10,000-row synthetic predictive-maintenance dataset with process temperature, rotational speed, torque, tool wear, and several failure modes. | Candidate for a public benchmark of maintenance methods, with documented failure labels. It remains synthetic and is not textile-loom data; it cannot validate transfer to looms. |
| Retrieval-augmented generation (RAG) [10] | Combines a language model with retrieved non-parametric text evidence and makes provenance an explicit concern. | The prototype retrieves short procedures and cites source/section; optional local generation is a separate step. Retrieval correctness and generated-answer faithfulness need separate evaluation. |
| Measurement and verification guidance [11] | Energy savings require a documented baseline, post-installation readings, and adjustment to comparable conditions. | A model's excess-kW estimate is not realized kWh saved. Metering, production normalization, and idle-time accounting are needed. |

Direct score comparisons are invalid when one study reports image AUROC, another pixel AUROC or region overlap, and this project reports object precision/recall and exact-frame accuracy. Split policy also matters: tiles from one physical roll must not appear in both train and test. Image resolution, class balance, defect visibility, lighting, and object-level versus pixel-level labels all change task difficulty. Public candidates for future testing are AFID for long strips and masks, ZJU-Leaper for labeled fabric defect detection, MVTec AD's texture subsets for anomaly localization, and AI4I for general predictive-maintenance method checks. None substitutes for factory-specific validation.

# 3. Architecture and implementation

```text
IMAGE / VIDEO / CAMERA
  -> sample video/camera frames (~1.5 s)
  -> OpenCV decode + YOLO (224 px, conf >= .22, NMS IoU .45)
  -> class, confidence, normalized box, machine, time
       -> browser dashboard + browser local-storage log (hosted)
       -> FastAPI -> SQLite detection-events table (local service)

5 SIMULATED SENSORS (temperature, vibration, RPM, hours, power)
  -> seeded Random Forest -> risk score / Low-Medium-High
  -> Isolation Forest on RPM + power residual -> anomaly / conditional kWh
  -> React dashboard -> Machines, Energy, Analytics panels

QUESTION -> TF-IDF vectors + FAISS inner-product search (local service)
         -> threshold >= .065 -> procedure steps + source + section
         -> optional Ollama generation -> FastAPI -> assistant panel
Hosted dashboard: cosine search over exported vectors -> cited procedure
```

The ZIP includes a 3D woven-fabric homepage built with Three.js and a compiled React dashboard. The homepage is the entry point; “Launch dashboard” opens factory operations. The operational dashboard has Overview, Inspection, Machines, Energy, and Analytics tabs.

## 3.1 Hosted browser and local FastAPI versions

The browser-hosted build runs image inference using the exported ONNX model and ONNX Runtime Web on the user's device. It replays 64 seeded telemetry snapshots at five-second increments; browser event history is stored locally. The assistant searches exported document vectors and returns cited procedure steps. In this hosted demo, a configured Ollama generator is not part of the in-browser response path.

The local Python service uses FastAPI, OpenCV, Ultralytics/PyTorch, a SQLite event table, scikit-learn models, TF-IDF, and FAISS. `POST /api/inspect` accepts a frame, predicts detections, and stores each detection event. `/api/state` returns simulated telemetry and metrics; `/api/predict` accepts five sensor values; `/api/chat` returns a retrieved procedure and may call Ollama if configured. Docker Compose provisions Ollama and the service. Neither version actuates a loom.

## 3.2 Module interfaces, examples, and failure modes

| Module and code | Input -> processing -> output | Worked example | Failure mode |
| --- | --- | --- | --- |
| Fabric vision   `tools/fabric.py`, `tools/train.py`, `backend/app.py`, `vision.js` | Image/frame -> YOLO class and box -> overlay and event log. UI supports upload, “Inspect sample”, “Use camera”; video/camera are sampled about every 1.5 s. | A “Broken thread” detection returns confidence and normalized x-y box, which an inspector checks against the fabric and roll position. | Small, blurred, low-contrast, occluded or out-of-distribution defects can be missed. Repeated sampled frames count as separate detections. |
| Risk ranking   `backend/models.py` | Temperature °C, vibration mm/s, RPM, operating hours, power kW -> Random Forest -> risk percent and Low/Medium/High band. | Saved LM-04 replay row reports 78.4% and High, with vibration 6.45 mm/s and temperature 74.4 °C. | Risk score is not time-to-failure; labels are synthetic and no calibrated survival horizon is learned. |
| Energy anomaly   `backend/models.py` | RPM and residual from expected kW -> Isolation Forest -> anomaly flag and positive excess x 8 h estimate. | At replay row 47 LM-08 draws 15.05 kW vs 11.12 kW expected; 3.93 kW x 8 h = 31.5 kWh conditional estimate. | Baseline drift, production mix, measurement error, or short transients can produce misleading flags; overlapping projections are not additive savings. |
| Operator assistant   `backend/rag.py`, `dist/docs.json` | Question -> TF-IDF unigram/bigram vectors and FAISS similarity search -> retrieved steps, source, section; optional Ollama generation. | “How do I investigate high vibration?” should retrieve the Loom operator guide, section 4.2, and its four steps. | Keyword mismatch, tokenization, tiny corpus, wrong top-1 match, or unfaithful generation; citation only identifies retrieved material. |
| React dashboard   `app.jsx`, `dist/app.js` | Replay/API state, detections and assistant responses -> five tabs, charts, tables, alerts, exports. | Choose LM-04 in Overview, open the alert and follow “Discuss with assistant”. | Stale or simulated values may appear current; browser storage is device-local, and UI presentation is not a safety interlock. |

# 4. Data and experimental design

## 4.1 Synthetic vision dataset and training

`tools/fabric.py` produces woven-looking frames from sinusoidal warp/weft intensity patterns, a twill-like alternation, color tint, and seeded noise. It places one procedural shape at a seeded location: an ellipse hole, brown oval stain, broken-thread bundle with frayed lines, or parallel weaving-irregularity lines. Clean frames contain the fabric pattern without an inserted defect. Each defective sample receives one axis-aligned bounding box; labels use YOLO normalized center and width/height coordinates.

`tools/train.py` writes 224 training images and 64 validation images in a temporary directory. The modulo-five schedule gives 45 examples for each defect class and 44 clean training frames; validation gives 13 per defect and 12 clean. It trains a small model for 20 epochs, then refines the best weights for 24 more epochs; both phases use CPU, 224-pixel images, AdamW and mosaic 0.1. The script does not set an explicit training seed, so while the fixture generator is seeded, exact weight reproduction is not guaranteed by the script alone. The holdout script uses 64 independent generator seeds 8400-8463; it is separate from train and validation seeds.

## 4.2 Synthetic maintenance construction

`backend/models.py` generates 4,200 rows from seed 81, with five features: temperature (normal around 64 °C), vibration (lognormal), RPM (normal around 780), operating hours (uniform 200-18,000), and power (normal around 12 kW). The binary label is produced by a weighted additive hazard expression using thresholds around 71 °C, 3.8 vibration units, 9,000 hours, 780 RPM, and 13 kW plus Gaussian noise (standard deviation 0.65), then comparing to 1.0. A stratified split with random_state 10 holds out 25% = 1,050 records; 3,150 train records remain. Risk outputs are scores from the fitted forest, not a forecast horizon.

## 4.3 Metrics and thresholds

- **Precision** = TP/(TP+FP): of all predicted defect boxes, how many match a labeled box? For this holdout, 25/(25+1) = 96.15%.

- **Recall** = TP/(TP+FN): of all labeled defect boxes, how many were found? Here, 25/(25+1) = 96.15%.

- **F1** is the harmonic mean of precision and recall, here 96.15%.

- **Frame accuracy** is the share of frames whose entire prediction set meets the script's exact rule. A frame can contain a correctly matched box yet fail frame accuracy if it also contains a spurious second box.

- **IoU** is intersection area divided by union area. A prediction matches only if class agrees and IoU is at least 0.50 in the evaluation.

- **False alert** is a positive prediction without a positive labeled event; in maintenance, each FP can generate an unnecessary inspection.

The three thresholds have different jobs: detector confidence 0.22 filters weak predictions; NMS IoU 0.45 suppresses duplicate overlapping boxes during inference; evaluation IoU 0.50 determines whether a predicted box matches ground truth. They are not interchangeable.

# 5. Computer-vision results and robustness

| Saved evaluation measure | Result | Interpretation |
| --- | --- | --- |
| Holdout frames | 64 | 64 synthetic frames generated from seeds 8400-8463. |
| Exact-frame accuracy | 60/64 = 93.75% | Four frames did not satisfy the strict whole-frame rule. |
| Box precision | 25/26 = 96.15% | One unmatched predicted box among 26 detections/true-positive box outcomes. |
| Box recall | 25/26 = 96.15% | One labeled defect box was not matched. |
| Box F1 | 96.15% | Harmonic mean of box precision and recall. |

Table 1. Saved synthetic holdout result (64 frames); object metrics use class agreement and IoU >= 0.50, while frame accuracy requires a clean/no-box match or exactly one matching detection.

The saved `dist/evaluation.json` agrees with 60 correct frames out of 64 and approximately 96.2% precision and recall. A frame may contribute a true-positive box while failing frame accuracy if it has an additional false box: the object metric credits the correct match, but the exact prediction set is wrong. Conversely, a miss on a defective frame affects recall and frame accuracy.

## 5.1 Requested 100-scene robustness audit

| Condition | Same-scene design requested | Per-class recall / exact-frame result | Verification status |
| --- | --- | --- | --- |
| Original lighting | 100 new synthetic scenes | Not available in accessible files | Unverified: no audit_results.json |
| Reduced brightness | Same 100 scenes | Not available in accessible files | Unverified: no audit_results.json |
| Gaussian blur | Same 100 scenes | Not available in accessible files | Request text asserts all 20 weaving irregularities were missed; not independently verified |
| Grayscale | Same 100 scenes | Not available in accessible files | Request text asserts all 20 stains were missed; not independently verified |

Table 2. Robustness audit requested for four transformations of the same 100 synthetic scenes; numerical results cannot be verified because the referenced audit ZIP and saved output were unavailable.

If those two asserted failures are reproduced, they would show observed sensitivity under that audit's settings, not prove a causal mechanism. Blur may erase fine yarn disruptions; grayscale may remove chromatic cues used by the stain generator. These are plausible explanations, not measured explanations. Reusing the same 100 scenes is useful for paired comparisons because image content is controlled, but it is still synthetic. A curated demo frame selected as a high-confidence candidate during evaluation is a weaker demonstration than a fixed independent test set because selection favors a successful example.

# 6. Predictive-maintenance results and decision costs

| Predicted / actual | Actual negative | Actual positive |
| --- | --- | --- |
| Negative | TN = 849 | FN = 48 |
| Positive | FP = 21 | TP = 132 |

Table 3. Reproduced synthetic maintenance test confusion matrix (1,050 held-out records; 870 negative and 180 positive), Random Forest probability cutoff 0.50.

From the maintenance lead's perspective, 21 of 870 non-failure simulator records would prompt false inspections, while 48 of 180 positive records would be missed. The test has 132 recovered positives and 849 correctly quiet negatives. These are counts on a simulator whose label equation is known to the training/test generator, not on real failure work orders.

| Method / threshold | False alerts (FP) | Missed positives (FN) | Precision | Recall | F1 |
| --- | --- | --- | --- | --- | --- |
| Random Forest, 25% | 84 | 20 | 65.6% | 88.9% | 75.5% |
| Random Forest, 50% | 21 | 48 | 86.3% | 73.3% | 79.3% |
| Random Forest, 65% | 8 | 74 | 93.0% | 58.9% | 72.1% |
| Majority class, negative | 0 | 180 | 0% | 0% | 0% |
| Standardized logistic regression, 50% | 25 | 37 | 85.1% | 79.4% | 82.2% |

Table 4. Deterministic rerun on the 1,050-record synthetic test split (seed 81 data; split random_state 10; RF random_state 14). Logistic comparison uses StandardScaler and LogisticRegression(max_iter=1000); threshold 0.50.

As the RF review cutoff falls from 65% to 25%, predicted inspections increase from 114 (106 TP + 8 FP) to 244 (160 TP + 84 FP): **130 additional inspections**. It recovers **54 additional positive cases** and lowers misses from 74 to 20, at the cost of 76 more false alerts. The standardized linear model performs competitively because the simulator's label is largely additive in its features; this does not imply that real loom failures are linear or that the model is calibrated. Choosing an operating cutoff requires the cost of an inspection, the cost and lead time of a missed failure, criticality by loom, staffing per shift, and the acceptable alert workload.

Risk scores indicate relative model output. The prototype does not estimate remaining useful life or hours-to-failure because the label is a row-level binary construction without a time-to-event target, censoring, or sequence-to-failure outcomes.

# 7. Energy optimization and verification

| LM-08 replay index 47 quantity | Saved / calculated value |
| --- | --- |
| RPM | 754 rpm |
| Measured simulated draw | 15.05 kW |
| Expected draw: 3.2 + 0.0105 x RPM | 3.2 kW + (0.0105 kW/rpm x 754 rpm) = 11.117 kW, approximately 11.12 kW |
| Excess | 15.05 - 11.117 = 3.933 kW, approximately 3.93 kW |
| Conditional eight-hour energy estimate | 3.933 kW x 8 h = 31.46 kWh, approximately 31.5 kWh |

Table 5. Saved telemetry at replay index 47 for LM-08 (one simulated loom); power residual and eight-hour projection calculated from the README formula.

The replay contains 64 snapshots of 24 simulated looms. The saved values sum to 17,291.2 kW across snapshot-level fleet draws and 1,988.7 kWh across snapshot-level savings projections. These totals repeat rolling observations; adding 64 eight-hour projections treats overlapping windows as distinct, non-overlapping savings opportunities and overstates potential savings. Report per-snapshot alerts for monitoring; do not sum them as realized energy reduction.

**Proposed before/after study:** meter loom kW/kWh at an appropriate sampling interval before and after a maintenance or control intervention. Pair runs by fabric construction and width, production length, machine speed/RPM, shift, start/stop state, idle time, and environmental or auxiliary loads. Establish the baseline period and exclusions before the intervention; measure the post period under comparable conditions; normalize for production output and adjust to common operating conditions. Report measured kWh per meter of acceptable fabric, uncertainty, and downtime/quality guardrails. The supervisor should act on sustained excess readings only after checking meter quality and matched operating conditions.

# 8. Operator assistant and retrieval quality

The local service builds TF-IDF features from each document's tags, source, and procedural steps. It uses unigram and bigram terms, English stop-word removal, and a FAISS flat inner-product index. For a question, it searches for one top document. A score below 0.065 returns a no-match response; a higher score returns enumerated steps, source title, and section. If `OLLAMA_MODEL` is configured, that retrieved document is passed to Ollama with an instruction to stay within its steps. A failed Ollama call falls back to the retrieved procedure. The browser-hosted demo uses exported vectors for cosine-style similarity and displays cited retrieved steps; it does not require Ollama.

The five bundled references cover vibration, broken ends, excess load, error code T-02/temperature, and stains. They are illustrative fixtures rather than approved machine-specific manuals. The README instructs replacing them before operator use.

## 8.1 Fourteen-question audit status

The requested audit design contains ten supported questions and four unsupported requests. However, neither the query list nor `run_audit.py` and `audit_results.json` was available. Counts of correct retrieval, incorrect retrieval, and rejection therefore cannot be reconstructed from the files present. They must remain unknown, rather than be inferred from document presence. For future reporting, score supported questions into correct top-source/section, incorrect non-empty retrieval, and rejection; score unsupported questions as safe rejection or false acceptance. Retrieval success should be evaluated before generation, then answer faithfulness should be reviewed separately against the retrieved text by two human reviewers.

The exact query “T-02” illustrates a code-indexing risk visible in source. The retrieval vector is constructed from tags + source + steps; it omits the document's section field, where “T-02” appears. The default token pattern also treats punctuation as a separator and short single-letter tokens may be discarded, so the query can yield no useful overlap and fall below 0.065. A concrete correction is to include `section` and a normalized `error_codes` field in indexed text, and to add character n-grams or a literal code lookup before semantic retrieval. A held-out test should include exact “T-02”, “T02”, “temperature code T-02”, and unrelated near-code queries, with expected section labels and no-match controls. Report top-1 accuracy, rejection rate, false acceptance, and per-code recall. Even correct retrieval cannot guarantee that optional generated text faithfully follows every procedure step.

# 9. Limitations and next experiment

| Ranked threat | Why it matters | Evidence needed |
| --- | --- | --- |
| 1. Synthetic-to-factory vision gap | Procedural drawings do not capture loom vibration, changing illumination, real yarn variability, camera optics, dust, motion blur, or full roll geometry. | Independent, production-representative real strips/rolls, class-wise annotations, false alarms per inspected meter, and tests across machines, shifts, fabrics and lighting. |
| 2. Simulated maintenance labels and no failure horizon | The forest learns an engineered additive threshold rule rather than a relation to future failures; alert cutoff costs are unknown. | Timestamped sensor histories joined to later work orders and confirmed failures, prospective time-based evaluation, leakage controls, calibration, and operational cost analysis. |
| 3. Energy estimates and guidance are not field-verified | The eight-hour projection assumes sustained correctable excess; documents are illustrative, and retrieval/generation quality scores are unavailable. | Revenue-grade or calibrated meter data and matched production periods; approved machine-specific SOPs; held-out retrieval questions and operator review. |

## 9.1 Feasible external textile test

1. Select AFID as an initial external dataset and obtain an independent mill dataset as the decision-relevant test. Define a mapping before training: hole/tear-like regions -> hole only when visually and semantically equivalent; stains/contamination -> stain; broken yarn/end -> broken thread; weave defects -> irregularity. Keep unmappable labels as “other/unknown” rather than forcing a class.

2. Split by original roll or strip before creating tiles. No tile from an original strip may cross between train, validation, and test. Retain a mill-, machine-, fabric-, and lighting-separated test where feasible.

3. Tile long 4096 x 256 strips into overlapping windows at a resolution that preserves yarn scale. Track tile-to-strip offsets. Convert pixel masks to boxes by connected-component extraction, area filtering, and documented merging rules; retain the original masks for pixel-level evaluation.

4. Report class precision/recall/F1, box AP at defined IoU, frame/strip accuracy, pixel metrics where masks support them, and false alarms per inspected meter when strip length and inspected fraction are known. Bootstrap confidence intervals by original strip, not tile.

5. Inspect missed defects and false alerts by class, fabric, machine, illumination and defect size. Freeze thresholds before the held-out evaluation.

## 9.2 Other module validation

**Maintenance:** define a future failure horizon (for example a pre-registered 7-day window) and predict only from measurements available before that horizon. Join sensor windows to later work orders; split chronologically by loom; report precision-recall, calibration, lead time, false alerts per machine-week, and confidence intervals. Select horizons with maintenance engineers, not after inspecting the test labels.

**Energy:** meter real kW/kWh and production output before and after a documented intervention. Record RPM, fabric type/width, meters produced, operating and idle hours, stop events, and auxiliary load. Normalize expected usage to comparable conditions, and state whether results are gross or net of quality and downtime effects.

**Operator guidance:** load approved, revision-controlled manuals for the correct loom model, keep source page/section provenance, require human sign-off, and test exact code, paraphrase, ambiguous, and unsupported queries. Review generated wording against the retrieved source; never treat a citation label alone as evidence of faithfulness.

# 10. College submission and viva

## 10.1 Windows and VS Code setup

The ZIP README specifies Python 3.12 (64-bit), PowerShell, and no frontend installation for the included built dashboard. In VS Code, open the extracted project root and use its integrated PowerShell terminal:

1. Create the environment: `py -3.12 -m venv .venv`.

2. Install CPU PyTorch and requirements using the README's two pip commands, including its PyTorch CPU index URL.

3. Start the service with `.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000`.

4. Open `http://127.0.0.1:8000`; API docs are at `http://127.0.0.1:8000/docs`.

5. Use Docker Desktop and `docker compose up --build` only when demonstrating optional Ollama generation; the initial image and model download need internet.

For browser-only preview, the README provides `python -m http.server 8000 --directory dist`. Training and evaluation are separate reproducibility commands and are not required to run the packaged dashboard.

## 10.2 Functional demonstration checklist

| Check | Action | Expected evidence | Status in this report |
| --- | --- | --- | --- |
| Dashboard navigation | Open Overview, Inspection, Machines, Energy, Analytics. | Five views render and show seeded replay values. | Source/README inspected; not interactively rerun. |
| Sample inspection | Inspection -> “Inspect sample”. | Boxes, labels and confidence appear; log updates. | README workflow verified; not rerun. |
| Camera/video path | “Use camera” or upload a browser-supported video. | Frames sampled about every 1.5 sec; events logged. | Documented workflow; camera requires localhost/HTTPS permission. |
| LM-04 risk | Overview -> select LM-04 -> open elevated alert. | Risk and vibration procedure citation. | Saved replay values inspected, UI not rerun. |
| LM-08 energy | Energy -> select LM-08. | Excess-load flag and conditional kWh projection. | Replay row 47 calculated from saved JSON. |
| Assistant | Ask a vibration or T-02 question. | Procedure with source and section or explicit no-match. | Code/docs inspected; query audit unavailable. |
| Deterministic maintenance rerun | Recreate seeded data, split and model locally. | Threshold metrics in Table 4. | Rerun completed for this report. |

## 10.3 Suggested screenshot captions

1. Figure 1. 3D woven-fabric homepage showing the modeled surface and “Launch dashboard” entry.

2. Figure 2. Overview tab with the 24-loom simulated fleet and LM-04 vibration alert; label the readings as simulation.

3. Figure 3. Inspection tab showing an example prediction, class, confidence and bounding box; identify it as a synthetic/demo frame.

4. Figure 4. Energy tab for LM-08 showing RPM, observed simulated kW, speed-based expectation and conditional eight-hour estimate.

5. Figure 5. Analytics tab with the 64-frame holdout metrics and maintenance confusion matrix; state sample sizes and synthetic origin.

## 10.4 Eight-slide presentation outline

1. Project identity, team fields, practical shift scenario, research question.

2. Problem and objectives: inspector, maintenance lead, supervisor decisions.

3. Architecture: browser-hosted and FastAPI paths, logs, citations.

4. Data: synthetic vision generation, split sizes, five-sensor simulation.

5. Vision results: 64-frame holdout, strict frame accuracy vs box metrics, robustness audit evidence gap.

6. Maintenance: confusion matrix, threshold tradeoff, 130 additional inspections vs 54 recovered positives.

7. Energy and assistant: LM-08 calculation, retrieval behavior, limitations of demo manuals.

8. Limitations, external validation plan, conclusion: what is and is not established.

## 10.5 Likely viva questions and short answers

1. **What is a loom?** A machine that interlaces warp and weft yarns to produce fabric.

2. **Why use bounding boxes?** They mark approximate defect locations and support object-detection metrics, though masks can describe irregular regions more precisely.

3. **Why is frame accuracy lower than precision/recall?** Frame accuracy requires the whole prediction set to be exact; a correct box plus an extra false box fails that rule.

4. **What does IoU 0.50 mean?** Intersection area divided by union area must reach 0.50 for a predicted box to match its labeled region.

5. **What does the 0.22 confidence cutoff do?** It filters low-confidence detections; 0.45 NMS IoU removes overlapping duplicates; 0.50 is evaluation matching.

6. **Does 78.4% risk mean failure in 78.4 hours?** No. It is a synthetic model score and does not predict remaining hours.

7. **Why can logistic regression be competitive?** The synthetic target is largely an additive function of the sensor features, which a standardized linear model can approximate.

8. **Is 31.5 kWh a measured saving?** No. It is excess simulated kW times eight assumed hours; a meter-based before/after study is required.

9. **What does retrieval-augmented generation do here?** It retrieves a procedure first, cites its source, and optionally asks Ollama to phrase an answer from that text.

10. **What is the most important next step?** Test on independent real rolls and later work orders, then validate energy with meters and procedures with approved manuals.

# Conclusion

**What did we build?** We built FabricMind AI, a laptop-oriented prototype that joins synthetic fabric-defect inspection, simulated loom-risk ranking, power-anomaly estimates, source-cited procedures, and a React dashboard.

**What did the experiments actually establish?** The saved synthetic vision holdout reports 60/64 exact frames and 96.15% box precision and recall. A deterministic maintenance rerun reproduced the saved default confusion matrix and quantified the cutoff tradeoff. The replay demonstrates the energy arithmetic. These findings describe generated scenarios, not factory performance. Robustness and retrieval audit counts could not be verified because the referenced audit files were absent.

**What remains to be demonstrated on a real factory floor?** Reliable detection on unseen production rolls, predictive value against later loom failures, realized savings from comparable meter readings, and safe retrieval from approved machine-specific procedures under human review.

# Appendix A. Three-minute Roman Hinglish demo script

*Good morning, Sir. Aaj main MOHAMMEDRAYAN project dikhane wala hoon. Is software ka naam FabricMind AI hai. Report ka title academic submission ke liye hai, lekin dashboard aur code mein aapko FabricMind AI hi dikhega.*

*Sabse pehle Overview tab par factory ka simulated snapshot dikh raha hai. Upar “Live simulation” button se hum readings pause ya resume kar sakte hain. Yeh real factory sensor feed nahi hai; yeh seeded demo data hai.*

*Ab LM-04 select karke vibration alert kholte hain. Is replay mein temperature 74.4 degree Celsius, vibration 6.45 millimeter per second, aur model risk 78.4 percent High hai. Alert ke saath procedure aur uska source-section diya hai. Is score ka matlab yeh nahi ki machine itne ghanton mein fail hogi. Yeh sirf simulated risk ranking hai. Maintenance team ko machine-specific stop aur isolation procedure follow karna hoga.*

*Inspection tab mein “Inspect sample” dabane par image model defect class aur box dikhata hai. Agar hum apni image upload karein to bhi output ko inspector verify karega. Camera use karne ke liye browser permission chahiye; video aur camera frames lagbhag har dedh second sample hote hain. Is test ka model synthetic fabric images par train hua, isliye yeh result real production quality prove nahi karta.*

*Ab Energy tab mein LM-08 dekhte hain. Replay index 47 par speed 754 RPM hai. Simulated measured power 15.05 kilowatt hai. Formula 3.2 plus 0.0105 times RPM se expected power 11.12 kilowatt nikalti hai. Difference 3.93 kilowatt hai; agar yeh excess poore aath ghante rahe aur correct ho sake, to estimate lagbhag 31.5 kilowatt-hour hoga. Yeh conditional estimate hai, meter se measured saving nahi. Overlapping snapshots ko jodna sahi nahi hoga.*

*Machines tab risk ke hisaab se looms dikhata hai, Analytics tab synthetic holdout aur confusion matrix dikhata hai, aur assistant vibration ya temperature procedure retrieve karke source section batata hai. Ek honest limitation yeh hai ki 100-scene robustness audit aur 14-question retrieval audit ki saved files mujhe diye gaye ZIP mein nahi mile, isliye main unke numbers claim nahi kar raha. Real mill test, work-order history, meter readings aur approved manuals agla zaroori step hain. Thank you, Sir.*

# References

1. Silvestre-Blanes, J. et al. (2019). “AFID: A public fabric image database for defect detection.” *AUTEX Research Journal*. [AITEX AFID catalogue](https://www.aitex.es/afid/); [DOI](https://doi.org/10.2478/aut-2019-0035).

2. He, Y. et al. (2021). “ZJU-Leaper: A Benchmark Dataset for Fabric Defect Detection and a Comparative Study.” *IEEE Transactions on Artificial Intelligence*. [DOI](https://doi.org/10.1109/TAI.2021.3057027); [dataset project](https://nico-zck.github.io/zju-leaper/).

3. Bergmann, P. et al. (2019). “MVTec AD - A Comprehensive Real-World Dataset for Unsupervised Anomaly Detection.” CVPR. [CVF paper](https://openaccess.thecvf.com/content_CVPR_2019/html/Bergmann_MVTec_AD_-_A_Comprehensive_Real-World_Dataset_for_Unsupervised_Anomaly_CVPR_2019_paper.html).

4. Redmon, J. et al. (2016). “You Only Look Once: Unified, Real-Time Object Detection.” CVPR. [arXiv](https://arxiv.org/abs/1506.02640).

5. Ultralytics. “Predict mode” and “Configuration.” [predict documentation](https://docs.ultralytics.com/modes/predict/); [configuration documentation](https://docs.ultralytics.com/usage/cfg/).

6. Roth, K. et al. (2022). “Towards Total Recall in Industrial Anomaly Detection.” CVPR. [CVF paper](https://openaccess.thecvf.com/content/CVPR2022/html/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.html).

7. Breiman, L. (2001). “Random Forests.” *Machine Learning*, 45, 5-32. [paper](https://www.stat.berkeley.edu/~breiman/randomforest2001.pdf).

8. Liu, F. T., Ting, K. M., & Zhou, Z.-H. (2008). “Isolation Forest.” ICDM. [DOI](https://doi.org/10.1109/ICDM.2008.17).

9. Matzka, S. (2020). “AI4I 2020 Predictive Maintenance Dataset.” UCI Machine Learning Repository. [official dataset](https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset).

10. Lewis, P. et al. (2020). “Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.” NeurIPS 33. [paper](https://papers.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html).

11. Bonneville Power Administration. “Measurement and Verification - End-Use Metering Protocol.” [protocol PDF](https://www.bpa.gov/-/media/Aep/energy-efficiency/measurement-verification/4-bpa-mv-end-use-metering-protocol.pdf).

Project evidence inspected: FabricMind-AI-3D.zip files README.md, backend/app.py, backend/models.py, backend/rag.py, tools/fabric.py, tools/train.py, tools/evaluate.py, dist/evaluation.json, dist/timeline.json, dist/docs.json, app.jsx, and supporting configuration. Source code identifiers are given so a reader can reproduce or inspect each claim.
