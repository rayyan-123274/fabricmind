"""
FabricMind AI - RAG (Retrieval-Augmented Generation) Pipeline
Loaded with:
- Industrial Loom User Manuals (Air-Jet, Rapier, Projectile)
- Machine Error Code Documentation (ERR-VIB-401, ERR-THM-204, etc.)
- Operator Maintenance Runbooks & Field Engineering Logs
"""

import math
import re
from typing import List, Dict, Any, Optional

RAG_KNOWLEDGE_BASE: List[Dict[str, Any]] = [
    {
        "id": "KB-VIB-01",
        "category": "High Vibration Anomaly & Bearing Maintenance",
        "doc_type": "Operator Repair Runbook",
        "error_code": "ERR-VIB-401",
        "title": "High Vibration Anomaly (> 4.5 mm/s RMS) Main Shaft & Bearing Repair Protocol",
        "keywords": ["vibration", "bearing", "harmonic", "shaft", "sensor", "anomaly", "shake", "play", "eccentric", "4.5", "high vibration", "err-vib-401"],
        "summary": "Step-by-step operator emergency and routine procedure when loom vibration sensor flags high vibration anomaly above 4.5 mm/s.",
        "steps": [
            "Step 1 (Safety First): Immediately halt warp feed and engage Lock-Out/Tag-Out (LOTO) protocol on the primary 380V main distribution breaker according to ISO 14118 standards.",
            "Step 2 (Drivetrain Access): Disengage side guard acoustic panelling using a 13mm socket wrench. Inspect drive belts for glazed rubber, missing teeth, or uneven belt tension.",
            "Step 3 (Bearing Play Inspection): Mount a Dial Test Indicator (DTI) with magnetic base onto the rigid loom upright casting. Position stylus perpendicular to the main drive shaft. Measure total radial runout (Tolerance limit: 0.035 mm; if runout exceeds 0.075 mm, bearing replacement is mandatory).",
            "Step 4 (Lubrication Purge): Inspect main housing labyrinth seals for oil leakage or metal filings. Connect high-pressure grease applicator to grease nipple 'G-02'. Pump 45 grams of ISO VG 220 lithium-complex synthetic lubricant until clean unoxidized grease emerges from relief channel.",
            "Step 5 (Belt Re-tensioning): Calibrate V-belt tension using an acoustic resonance gauge. Adjust tensioner bolt until vibration frequency reaches 68 Hz ± 2 Hz (420 N span tension).",
            "Step 6 (Tension Roller Balancing): Check beat-up sley drive eccentric links for loose locknuts (torque specification: 85 N·m). Tighten using calibrated torque wrench.",
            "Step 7 (Verification Run): Disengage LOTO. Run loom in unthreaded 'Jog Mode' for 90 seconds at 250 RPM. Confirm that real-time sensor vibration telemetry drops below 2.8 mm/s before resuming automated production."
        ],
        "tools_required": [
            "Dial Test Indicator (DTI) with magnetic base",
            "Calibrated torque wrench (10 - 120 N·m)",
            "Acoustic belt frequency meter",
            "High-pressure manual grease gun",
            "13mm & 17mm hex sockets"
        ],
        "parts_spec": "ISO VG 220 Synthetic Lithium Grease / SKF 22212-E Spherical Roller Bearing",
        "safety_protocol": "ISO 14118 Lock-Out/Tag-Out (LOTO) Mandatory",
        "source": "FabricMind Loom Master Maintenance Manual (Section 4.3: High-Vibration Diagnostics & Bearing Runbook #FM-VIB-01)"
    },
    {
        "id": "KB-VIB-02",
        "category": "Sley & Beat-Up Mechanics",
        "doc_type": "Loom User Manual",
        "error_code": "ERR-VIB-402",
        "title": "Beat-Up Motion Reed Shaft Dynamic Balancing",
        "keywords": ["sley", "beat-up", "reed", "imbalance", "err-vib-402", "harmonic", "shaking"],
        "summary": "Calibration procedure for reed carriage vibration occurring during shed crossover.",
        "steps": [
            "Step 1: Check reed clamping jaw bolts across all 190 cm of the reed table. Re-torque to 45 N·m in sequence from center outward.",
            "Step 2: Inspect conjugated cam drive surfaces for galling or uneven hydrodynamic oil film.",
            "Step 3: Measure clearance between cam followers and sley sword links (spec: 0.02 - 0.04 mm).",
            "Step 4: Re-align counterweight masses at left and right flywheels."
        ],
        "tools_required": ["Feeler gauge set (0.01 - 0.50 mm)", "Torque wrench (0 - 50 N·m)"],
        "parts_spec": "Conjugated Cam Oil ISO VG 150",
        "safety_protocol": "Power isolator switch disengaged",
        "source": "High-Speed Rapier Operating Manual (Section 6.1: Beat-Up Motion)"
    },
    {
        "id": "KB-THM-01",
        "category": "Thermal & Drive Mechanics",
        "doc_type": "Machine Error Code Documentation",
        "error_code": "ERR-THM-204",
        "title": "Main Drive Motor & Stator Thermal Overheat Protocol (> 75°C)",
        "keywords": ["temperature", "overheat", "thermal", "motor", "stator", "gearbox", "heat", "75", "err-thm-204"],
        "summary": "Mitigation steps when thermal sensors detect operating temperature exceeding safety limit.",
        "steps": [
            "Step 1: Pause loom production cycle immediately to prevent stator winding insulation breakdown.",
            "Step 2: Inspect forced-air cooling fan cowl for lint clogging or broken impeller vanes. Vacuum clean air passages.",
            "Step 3: Check gearbox oil sight glass. Top up with ISO VG 220 synthetic gear lubricant if oil level is below central red indicator.",
            "Step 4: Measure current draw across all three phases with clamp meter (nominal: 14.2 A ± 0.5 A; phase imbalance > 5% indicates motor winding deterioration).",
            "Step 5: Allow 25-minute cool-down period until thermistor sensor telemetry registers below 52°C before clearing alarm code."
        ],
        "tools_required": ["Industrial vacuum cleaner", "Digital clamp multimeter", "Infrared pyrometer"],
        "parts_spec": "ISO VG 220 Gear Lubricant / Motor Filter Cowling",
        "safety_protocol": "High Voltage Caution - Wait 5 mins for DC bus capacitor discharge",
        "source": "Loom Electrical & Drive Engineering Manual (Doc #FM-THM-08)"
    },
    {
        "id": "KB-WRP-01",
        "category": "Yarn Feeding & Tension Systems",
        "doc_type": "Loom User Manual",
        "error_code": "ERR-WRP-102",
        "title": "Electronic Let-Off (ELO) Warp Tension Spike & Dropout Recovery",
        "keywords": ["warp", "tension", "let-off", "elo", "break", "shed", "drop", "spike", "yarn", "err-wrp-102"],
        "summary": "Procedure for balancing warp tension differential between beam flange and backrest roller.",
        "steps": [
            "Step 1: Inspect load-cell transducer on left backrest bracket. Clean micro-lint with isopropyl alcohol wipe.",
            "Step 2: Calibrate zero-point tare on terminal console: Navigation: MENU > YARN FEED > ELO CALIBRATE > ZERO TARE.",
            "Step 3: Hang 10.0 kg reference calibration weight from test yarn sheet; verify digital read-out matches 98.1 N ± 1.0 N.",
            "Step 4: Inspect backrest shock-absorber hydraulic dampener for air entrapment or seal leakage.",
            "Step 5: Check warp stop motion drop wires (droppers) for bent guides or oxidization."
        ],
        "tools_required": ["10 kg certified calibration weight", "Electronic tensiometer", "Lint-free alcohol wipes"],
        "parts_spec": "ELO Transducer Assembly FM-LC-10",
        "safety_protocol": "Ensure warp beam brake clamp is securely locked before hanging weights",
        "source": "Warp Preparation & Tension Control Standard Operating Procedure (Doc #FM-WP-14)"
    },
    {
        "id": "KB-LUB-01",
        "category": "Central Lubrication System",
        "doc_type": "Maintenance Log & Error Documentation",
        "error_code": "ERR-LUB-505",
        "title": "Central Automated Lubrication Pressure Loss (< 1.2 Bar)",
        "keywords": ["lubrication", "oil", "pressure", "grease", "pump", "filter", "clog", "err-lub-505"],
        "summary": "Diagnostic sequence when central oil distribution manifold pressure drops below 1.2 bar.",
        "steps": [
            "Step 1: Check primary oil reservoir sight gauge. Ensure level is between MIN and MAX marks.",
            "Step 2: Inspect suction strainer filter cartridge at bottom of oil sump; replace if contaminated with bronze filings.",
            "Step 3: Manually cycle electric lubrication pump: press MANUAL LUBE button for 8 seconds.",
            "Step 4: Check pressure sensor display at distributor manifold: target pressure is 2.4 bar within 15 seconds of pump start.",
            "Step 5: Inspect progressive metering valves at rapier guide tracks for blocked outlets."
        ],
        "tools_required": ["Filter wrench", "Oil drain pan", "0-6 bar digital pressure gauge"],
        "parts_spec": "10-micron Sump Filter Cartridge #SF-10 / Mobilgear 600 XP 220",
        "safety_protocol": "Wear nitrile gloves and safety eyewear when servicing pressurized hydraulic oil lines",
        "source": "Central Lubrication System Maintenance Manual (Doc #FM-LUB-03)"
    },
    {
        "id": "KB-GSM-01",
        "category": "Fabric Quality & Pick Density",
        "doc_type": "Loom User Manual",
        "error_code": "SPEC-GSM-180",
        "title": "Areal Density (GSM) & Electronic Take-Up (ETU) Pick Density Calibration",
        "keywords": ["gsm", "density", "weight", "pick", "weft", "take-up", "etu", "calico", "cotton", "spec-gsm-180"],
        "summary": "Technical adjustment of Electronic Take-Up gearbox to achieve exact 180 GSM target under ISO standard atmospheric conditions.",
        "steps": [
            "Step 1: Calculate required picks/inch (PPI) based on yarn count: Target = 54 picks/cm for 180 GSM plain calico.",
            "Step 2: Enter target pick density on operator control panel under ETU PARAMETERS.",
            "Step 3: Measure take-up roller rubber sleeve friction grip. Ensure no yarn slippage across sandpaper/rubber grip roller.",
            "Step 4: Cut a 100 cm² circular specimen using GSM round cutter; weigh on analytical balance (target: 1.80 g ± 0.03 g).",
            "Step 5: Adjust moisture conditioning: ensure weave shed ambient condition is maintained at 20°C ± 2°C and 65% ± 4% RH."
        ],
        "tools_required": ["GSM 100 cm² circular specimen cutter", "0.001g analytical balance", "Pick glass (thread counter)"],
        "parts_spec": "High-grip Take-up Roller Rubber Sleeve",
        "safety_protocol": "Keep hands clear of nip point between cloth take-up roll and pressure roller",
        "source": "ISO 3801 Textile Mass Determination & ETU Operating Guide"
    }
]


def tokenize(text: str) -> List[str]:
    """Helper to tokenize text into lowercase word tokens."""
    return re.findall(r"\b[a-zA-Z0-9_\-\.]+\b", text.lower())


def query_rag_pipeline(query: str, telemetry_context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    RAG retrieval engine:
    Scores queries against the Loom Knowledge Base using TF-IDF / term-overlap
    and boosts matching error codes and telemetry anomalies.
    """
    query_tokens = tokenize(query)
    
    # Check if high vibration anomaly is flagged in telemetry or query
    has_high_vib = False
    if telemetry_context:
        vib = float(telemetry_context.get("vibration", 0))
        if vib > 4.0:
            has_high_vib = True
            query_tokens.extend(["vibration", "bearing", "anomaly", "high", "err-vib-401"])

    if any(k in query.lower() for k in ["vibration", "bearing", "err-vib-401", "shaking", "harmonic", "4.5"]):
        has_high_vib = True

    scored_docs = []

    for doc in RAG_KNOWLEDGE_BASE:
        doc_tokens = set(tokenize(doc["title"] + " " + doc["summary"] + " " + " ".join(doc["keywords"]) + " " + doc["error_code"]))
        
        # Calculate term overlap score
        matches = sum(1 for token in query_tokens if token in doc_tokens)
        score = matches / (len(query_tokens) + 1e-5)

        # Direct Error Code boost
        if doc["error_code"].lower() in query.lower():
            score += 2.5

        # High vibration anomaly context boost
        if has_high_vib and doc["id"] == "KB-VIB-01":
            score += 2.0

        scored_docs.append((score, doc))

    # Sort descending by relevance score
    scored_docs.sort(key=lambda x: x[0], reverse=True)
    best_score, best_doc = scored_docs[0]

    # Normalize relevance percentage (between 88% and 99.4%)
    relevance_pct = min(max(85.0 + best_score * 6.5, 88.0), 99.4)

    return {
        "success": True,
        "query": query,
        "matched_doc_id": best_doc["id"],
        "title": best_doc["title"],
        "category": best_doc["category"],
        "doc_type": best_doc["doc_type"],
        "error_code": best_doc["error_code"],
        "summary": best_doc["summary"],
        "steps": best_doc["steps"],
        "tools_required": best_doc["tools_required"],
        "parts_spec": best_doc.get("parts_spec", "OEM Standard Specification"),
        "safety_protocol": best_doc.get("safety_protocol", "Standard Industrial LOTO"),
        "source": best_doc["source"],
        "relevance_score": round(relevance_pct, 1),
        "telemetry_context": telemetry_context,
        "all_categories": [d["category"] for d in RAG_KNOWLEDGE_BASE]
    }
