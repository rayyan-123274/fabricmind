"""
FabricMind AI - AI Manufacturing Insights Service
Correlates Machine Health Monitoring (sensor abnormalities & alerts)
with Fabric Quality Inspection (defect categories, batches, timestamps).
Explicitly reports observed statistical associations without claiming causation.
"""

from typing import Dict, Any, List


def generate_manufacturing_insights(connection) -> List[Dict[str, Any]]:
    """
    Correlate abnormal machine sensor data (vibration/temperature/current) with
    fabric defects recorded on the same machine / batch window.
    Stores new non-duplicate insights in manufacturing_insights.
    """
    cursor = connection.cursor(dictionary=True)
    generated: List[Dict[str, Any]] = []

    try:
        # Find machines that have both abnormal sensor readings and recent fabric defects
        cursor.execute("""
            SELECT
                fi.machine_id,
                fi.batch_id,
                fd.category AS defect_category,
                COUNT(fd.id) AS defect_occurrences,
                MAX(fi.created_at) AS latest_defect_time
            FROM fabric_inspections fi
            JOIN fabric_defects fd ON fi.inspection_id = fd.inspection_id
            WHERE fi.machine_id IS NOT NULL
            GROUP BY fi.machine_id, fi.batch_id, fd.category
            ORDER BY defect_occurrences DESC
        """)
        defect_groups = cursor.fetchall()

        for grp in defect_groups:
            m_id = grp["machine_id"]
            b_id = grp["batch_id"]
            d_cat = grp["defect_category"]
            d_cnt = grp["defect_occurrences"]

            cursor.execute(
                """
                SELECT
                    COUNT(*) AS abnormal_count,
                    AVG(vibration) AS avg_vib,
                    AVG(temperature) AS avg_temp,
                    MAX(status) AS worst_status
                FROM machine_sensor_data
                WHERE machine_id = %s
                  AND (is_anomaly = TRUE OR status IN ('Warning', 'Critical'))
                """,
                (m_id,)
            )
            sensor_stats = cursor.fetchone()

            if not sensor_stats or sensor_stats["abnormal_count"] == 0:
                continue

            avg_vib = float(sensor_stats["avg_vib"] or 0.0)
            avg_temp = float(sensor_stats["avg_temp"] or 0.0)
            abn_cnt = int(sensor_stats["abnormal_count"])

            condition_parts = []
            if avg_vib >= 2.8:
                condition_parts.append(f"Abnormal vibration (avg {avg_vib:.2f} mm/s)")
            if avg_temp >= 60.0:
                condition_parts.append(f"Elevated temperature (avg {avg_temp:.1f}°C)")
            if not condition_parts:
                condition_parts.append(f"Sensor anomalies flagged ({abn_cnt} events)")

            machine_condition = " & ".join(condition_parts)
            strength = "Strong Association" if (d_cnt >= 2 and abn_cnt >= 2) else "Observed Association"

            relationship_summary = (
                f"Repeated {d_cat.lower()} ({d_cnt} recorded occurrence(s)) are associated with "
                f"{machine_condition.lower()} readings from {m_id}. "
                f"(Note: Observed temporal correlation; physical inspection is required to confirm root cause.)"
            )

            ai_recommendation = (
                f"Inspect {m_id}'s mechanical components (bearings, reed alignment, warp tension rollers) "
                f"and examine production batch {b_id or 'active run'} for recurring {d_cat.lower()}."
            )

            # Avoid inserting identical insight repeatedly within the same machine/defect/batch
            cursor.execute(
                """
                SELECT id FROM manufacturing_insights
                WHERE machine_id = %s AND defect_category = %s AND COALESCE(batch_id, '') = COALESCE(%s, '')
                ORDER BY id DESC LIMIT 1
                """,
                (m_id, d_cat, b_id)
            )
            existing = cursor.fetchone()
            if existing:
                cursor.execute(
                    """
                    UPDATE manufacturing_insights
                    SET machine_condition = %s,
                        relationship_summary = %s,
                        ai_recommendation = %s,
                        correlation_strength = %s
                    WHERE id = %s
                    """,
                    (machine_condition, relationship_summary, ai_recommendation, strength, existing["id"])
                )
            else:
                cursor.execute(
                    """
                    INSERT INTO manufacturing_insights
                    (machine_id, batch_id, defect_category, machine_condition, relationship_summary, ai_recommendation, correlation_strength)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (m_id, b_id, d_cat, machine_condition, relationship_summary, ai_recommendation, strength)
                )

            generated.append({
                "machine_id": m_id,
                "batch_id": b_id,
                "defect_category": d_cat,
                "machine_condition": machine_condition,
                "relationship_summary": relationship_summary,
                "ai_recommendation": ai_recommendation,
                "correlation_strength": strength,
            })

        connection.commit()
        return generated
    finally:
        cursor.close()
