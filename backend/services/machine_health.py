"""
FabricMind AI - Machine Health & Isolation Forest Anomaly Detection Service
Monitors temperature, vibration, and electrical current abnormalities.
Separates Simulation Mode from Real Hardware Mode cleanly.
"""

import random
from typing import Dict, Any, Tuple
import numpy as np
from sklearn.ensemble import IsolationForest

# Configurable industrial baseline thresholds
THRESHOLDS = {
    "temp_warning": 60.0,
    "temp_critical": 75.0,
    "vib_warning": 2.8,
    "vib_critical": 4.5,
    "current_warning": 16.5,
    "current_critical": 21.0,
}


def _build_baseline_isolation_forest() -> IsolationForest:
    """
    Fit an IsolationForest on nominal textile loom operating envelopes:
    Temp: 38-56°C, Vibration: 0.8-2.4 mm/s RMS, Current: 9.0-14.8 A
    """
    rng = np.random.RandomState(42)
    temps = rng.normal(loc=47.0, scale=4.2, size=300)
    vibs = rng.normal(loc=1.6, scale=0.42, size=300)
    currents = rng.normal(loc=12.0, scale=1.4, size=300)
    X_train = np.column_stack([temps, vibs, currents])

    iso = IsolationForest(contamination=0.04, random_state=42)
    iso.fit(X_train)
    return iso


_ISOLATION_FOREST = _build_baseline_isolation_forest()


def evaluate_machine_health(
    machine_id: str,
    temperature: float,
    vibration: float,
    current_amp: float = 12.0
) -> Dict[str, Any]:
    """
    Analyze temperature, vibration, and current abnormalities using both
    configurable industrial thresholds and Isolation Forest anomaly detection.
    """
    features = np.array([[temperature, vibration, current_amp]])
    iso_pred = int(_ISOLATION_FOREST.predict(features)[0])  # -1 = anomaly, 1 = normal
    iso_score = float(_ISOLATION_FOREST.decision_function(features)[0])
    is_anomaly = iso_pred == -1

    # Threshold penalties
    issues = []
    recommendations = []
    penalty = 0.0

    if temperature >= THRESHOLDS["temp_critical"]:
        issues.append(f"Critical thermal reading ({temperature:.1f}°C >= {THRESHOLDS['temp_critical']}°C)")
        recommendations.append("Halt loom drive and inspect stator cooling fins, ventilation louvers, and gearbox oil level.")
        penalty += 38.0
    elif temperature >= THRESHOLDS["temp_warning"]:
        issues.append(f"Elevated temperature ({temperature:.1f}°C >= {THRESHOLDS['temp_warning']}°C)")
        recommendations.append("Monitor motor housing temperature and verify ISO VG 220 oil circulation.")
        penalty += 18.0

    if vibration >= THRESHOLDS["vib_critical"]:
        issues.append(f"Abnormal high vibration ({vibration:.2f} mm/s >= {THRESHOLDS['vib_critical']} mm/s)")
        recommendations.append("Inspect motor bearings, lubrication, shaft runout, and mechanical belt alignment.")
        penalty += 42.0
    elif vibration >= THRESHOLDS["vib_warning"]:
        issues.append(f"Moderate vibration drift ({vibration:.2f} mm/s >= {THRESHOLDS['vib_warning']} mm/s)")
        recommendations.append("Schedule tension roller balancing and drive belt tension check.")
        penalty += 20.0

    if current_amp >= THRESHOLDS["current_critical"]:
        issues.append(f"Overcurrent draw ({current_amp:.1f} A >= {THRESHOLDS['current_critical']} A)")
        recommendations.append("Check three-phase motor balance and mechanical binding along sley shaft.")
        penalty += 28.0
    elif current_amp >= THRESHOLDS["current_warning"]:
        issues.append(f"Elevated current load ({current_amp:.1f} A >= {THRESHOLDS['current_warning']} A)")
        recommendations.append("Verify warp tension load and drive friction.")
        penalty += 12.0

    if is_anomaly and penalty < 15.0:
        issues.append("Multivariate sensor pattern flagged by Isolation Forest anomaly model")
        recommendations.append("Perform routine preventive check across thermal, vibration, and load channels.")
        penalty += 15.0

    health_score = round(max(5.0, min(100.0, 100.0 - penalty)), 2)

    if health_score < 55.0 or temperature >= THRESHOLDS["temp_critical"] or vibration >= THRESHOLDS["vib_critical"]:
        status = "Critical"
    elif health_score < 80.0 or len(issues) > 0:
        status = "Warning"
    else:
        status = "Healthy"

    if not issues:
        ai_analysis = "All sensor channels fall within normal operating tolerances."
        recommendation_text = "No corrective maintenance needed. Continue standard scheduled servicing."
    else:
        ai_analysis = "; ".join(issues) + "."
        recommendation_text = " ".join(recommendations)

    return {
        "machine_id": machine_id,
        "temperature": round(temperature, 2),
        "vibration": round(vibration, 2),
        "current_amp": round(current_amp, 2),
        "health_score": health_score,
        "status": status,
        "is_anomaly": bool(is_anomaly or status != "Healthy"),
        "anomaly_score": round(iso_score, 4),
        "ai_analysis": ai_analysis,
        "recommendation": recommendation_text,
    }


def generate_simulated_reading(machine_id: str) -> Tuple[float, float, float]:
    """
    Generate realistic simulated readings per machine.
    LOOM-002 occasionally simulates bearing vibration/thermal drift so operators
    can test Warning/Critical workflows and AI Manufacturing Insights.
    """
    roll = random.random()
    if machine_id == "LOOM-002" and roll < 0.55:
        # Simulated abnormal vibration & elevated temp scenario
        temp = random.uniform(66.0, 81.0)
        vib = random.uniform(3.6, 5.8)
        curr = random.uniform(13.5, 18.2)
    elif roll < 0.18:
        # Occasional minor warning drift on other machines
        temp = random.uniform(58.0, 68.0)
        vib = random.uniform(2.6, 3.8)
        curr = random.uniform(12.5, 16.8)
    else:
        # Nominal healthy range
        temp = random.uniform(41.0, 54.0)
        vib = random.uniform(1.0, 2.2)
        curr = random.uniform(10.2, 14.0)

    return round(temp, 2), round(vib, 2), round(curr, 2)
