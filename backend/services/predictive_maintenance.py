"""
FabricMind AI - Predictive Maintenance Service
Analyzes historical sensor readings to identify abnormal operating patterns,
log maintenance alerts, and produce actionable operator recommendations
without claiming unverified exact failure dates.
"""

from typing import Dict, Any, List


def analyze_historical_patterns(
    connection,
    machine_id: str,
    latest_eval: Dict[str, Any],
    data_source: str = "simulated"
) -> Dict[str, Any]:
    """
    Inspect recent historical readings for a machine, update machine_alerts
    and maintenance_history when abnormal trends or threshold violations appear.
    """
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT temperature, vibration, current_amp, health_score, is_anomaly, recorded_at
            FROM machine_sensor_data
            WHERE machine_id = %s AND data_source = %s
            ORDER BY recorded_at DESC
            LIMIT 12
            """,
            (machine_id, data_source)
        )
        history: List[Dict[str, Any]] = cursor.fetchall()

        anomaly_count = sum(1 for row in history if row.get("is_anomaly"))
        avg_temp = (
            sum(float(row["temperature"]) for row in history) / len(history)
            if history else latest_eval["temperature"]
        )
        avg_vib = (
            sum(float(row["vibration"]) for row in history) / len(history)
            if history else latest_eval["vibration"]
        )

        status = latest_eval["status"]
        created_alert = None

        if status in ("Warning", "Critical") or anomaly_count >= 3:
            severity = "critical" if status == "Critical" else "warning"
            alert_type = (
                "High Vibration & Thermal Anomaly"
                if latest_eval["vibration"] >= 2.8 and latest_eval["temperature"] >= 60.0
                else ("Abnormal Vibration" if latest_eval["vibration"] >= 2.8 else "Elevated Temperature / Load")
            )

            message = (
                f"Machine {machine_id} ({data_source.upper()}): Temp {latest_eval['temperature']}°C, "
                f"Vibration {latest_eval['vibration']} mm/s, Current {latest_eval['current_amp']} A. "
                f"{latest_eval['ai_analysis']}"
            )

            cursor.execute(
                """
                INSERT INTO machine_alerts
                (machine_id, severity, alert_type, message, recommendation, data_source)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    machine_id,
                    severity,
                    alert_type,
                    message,
                    latest_eval["recommendation"],
                    data_source,
                )
            )
            alert_id = cursor.lastrowid

            cursor.execute(
                """
                INSERT INTO maintenance_history
                (machine_id, issue_summary, recommendation, action_taken, risk_level, data_source)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    machine_id,
                    f"{alert_type} (Avg Vib: {avg_vib:.2f} mm/s, Avg Temp: {avg_temp:.1f}°C)",
                    latest_eval["recommendation"],
                    "Inspection Required",
                    status,
                    data_source,
                )
            )
            connection.commit()

            created_alert = {
                "id": alert_id,
                "machine_id": machine_id,
                "severity": severity,
                "alert_type": alert_type,
                "message": message,
                "recommendation": latest_eval["recommendation"],
                "data_source": data_source,
            }

        return {
            "machine_id": machine_id,
            "samples_analyzed": len(history),
            "recent_anomalies": anomaly_count,
            "rolling_avg_temp": round(avg_temp, 2),
            "rolling_avg_vib": round(avg_vib, 2),
            "status": status,
            "ai_analysis": latest_eval["ai_analysis"],
            "recommendation": latest_eval["recommendation"],
            "alert_generated": created_alert,
        }
    finally:
        cursor.close()
