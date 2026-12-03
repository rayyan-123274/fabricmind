from fastapi import APIRouter, HTTPException

try:
    from database import get_db_connection
except ImportError:
    from backend.database import get_db_connection

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


def _fmt_dt(val):
    return val.strftime("%Y-%m-%d %H:%M:%S") if val else None


@router.get("/stats")
def dashboard_stats():
    """
    Return real-time dashboard KPIs, analytics charts, recent inspections,
    recent alerts, and AI manufacturing insights directly from MySQL.
    Preserves legacy keys ('project', 'mode', 'message', 'modules') for compatibility.
    """
    connection = get_db_connection()
    if connection is None:
        return {
            "project": "FabricMind AI",
            "mode": "degraded",
            "operating_mode": "simulation",
            "db_connected": False,
            "message": "Database unavailable - operating in safe degraded state",
            "modules": [
                "Fabric Quality Prediction",
                "Fabric Defect Detection",
                "Predictive Maintenance",
                "RAG Maintenance Assistant",
            ],
            "kpis": {
                "total_production": 0,
                "total_machines": 0,
                "healthy_machines": 0,
                "warning_machines": 0,
                "critical_machines": 0,
                "total_inspections": 0,
                "defects_detected": 0,
                "production_quality_pct": 0.0,
            },
            "production_series": [],
            "machine_health_series": [],
            "defect_stats": [],
            "recent_inspections": [],
            "recent_alerts": [],
            "recent_insights": [],
        }

    cursor = connection.cursor(dictionary=True)
    try:
        # Operating mode
        cursor.execute("SELECT setting_value FROM system_settings WHERE setting_key = 'operating_mode'")
        mode_row = cursor.fetchone()
        operating_mode = mode_row["setting_value"] if mode_row else "simulation"

        # Production total from batches
        cursor.execute("SELECT COALESCE(SUM(produced_meters), 0) AS total_prod FROM production_batches")
        total_production = float(cursor.fetchone()["total_prod"] or 0)

        # Machine status counts
        cursor.execute("SELECT machine_id, name, status, health_score, data_source, last_updated FROM machines ORDER BY machine_id")
        machines = cursor.fetchall()
        total_machines = len(machines)
        healthy_machines = sum(1 for m in machines if m["status"] == "Healthy")
        warning_machines = sum(1 for m in machines if m["status"] == "Warning")
        critical_machines = sum(1 for m in machines if m["status"] == "Critical")

        # Fabric inspection counts (combining fabric_inspections + legacy defect_predictions count if fabric_inspections empty)
        cursor.execute("SELECT COUNT(*) AS cnt, COALESCE(SUM(defect_count), 0) AS defs, COALESCE(AVG(quality_score), 0) AS avg_q FROM fabric_inspections")
        insp_agg = cursor.fetchone()
        total_inspections = int(insp_agg["cnt"] or 0)
        defects_detected = int(insp_agg["defs"] or 0)
        avg_quality = float(insp_agg["avg_q"] or 0.0)

        # Also incorporate quality_predictions into production quality % if available
        cursor.execute("SELECT COUNT(*) AS cnt, SUM(CASE WHEN predicted_quality = 'Good' THEN 1 ELSE 0 END) AS good_cnt FROM quality_predictions")
        qp_agg = cursor.fetchone()
        qp_cnt = int(qp_agg["cnt"] or 0)
        qp_good = int(qp_agg["good_cnt"] or 0)

        if total_inspections > 0:
            production_quality_pct = round(avg_quality, 1)
        elif qp_cnt > 0:
            production_quality_pct = round((qp_good / qp_cnt) * 100.0, 1)
        else:
            production_quality_pct = 0.0

        # Production analytics by batch
        cursor.execute("""
            SELECT batch_id, machine_id, fabric_type, produced_meters, target_meters, quality_status
            FROM production_batches ORDER BY batch_id
        """)
        batches = cursor.fetchall()
        production_series = [
            {
                "batch": b["batch_id"],
                "machine": b["machine_id"],
                "fabric": b["fabric_type"],
                "produced": float(b["produced_meters"]),
                "target": float(b["target_meters"]),
            }
            for b in batches
        ]

        # Machine health series for Recharts
        machine_health_series = [
            {
                "machine_id": m["machine_id"],
                "name": m["name"],
                "health_score": float(m["health_score"]),
                "status": m["status"],
            }
            for m in machines
        ]

        # Defect category stats
        cursor.execute("""
            SELECT category, COUNT(*) AS count, ROUND(AVG(confidence), 1) AS avg_confidence
            FROM fabric_defects
            GROUP BY category
            ORDER BY count DESC
        """)
        defect_stats = [
            {
                "category": r["category"],
                "count": int(r["count"]),
                "avg_confidence": float(r["avg_confidence"] or 0),
            }
            for r in cursor.fetchall()
        ]

        # Recent inspections
        cursor.execute("""
            SELECT inspection_id, machine_id, batch_id, image_filename, fabric_type,
                   defect_count, quality_score, inspection_status, detection_mode, created_at
            FROM fabric_inspections
            ORDER BY inspection_id DESC
            LIMIT 6
        """)
        recent_inspections = cursor.fetchall()
        for r in recent_inspections:
            r["quality_score"] = float(r["quality_score"])
            r["created_at"] = _fmt_dt(r["created_at"])

        # Recent machine alerts
        cursor.execute("""
            SELECT id, machine_id, severity, alert_type, message, recommendation, data_source, acknowledged, created_at
            FROM machine_alerts
            ORDER BY id DESC
            LIMIT 6
        """)
        recent_alerts = cursor.fetchall()
        for a in recent_alerts:
            a["acknowledged"] = bool(a["acknowledged"])
            a["created_at"] = _fmt_dt(a["created_at"])

        # Recent AI insights
        cursor.execute("""
            SELECT id, machine_id, batch_id, defect_category, machine_condition,
                   relationship_summary, ai_recommendation, correlation_strength, created_at
            FROM manufacturing_insights
            ORDER BY id DESC
            LIMIT 5
        """)
        recent_insights = cursor.fetchall()
        for ins in recent_insights:
            ins["created_at"] = _fmt_dt(ins["created_at"])

        return {
            "project": "FabricMind AI",
            "mode": operating_mode,
            "operating_mode": operating_mode,
            "db_connected": True,
            "message": "Dashboard API connected to MySQL fabricmind",
            "modules": [
                "Fabric Quality Prediction",
                "Fabric Defect Detection",
                "Predictive Maintenance",
                "AI Manufacturing Insights",
                "RAG Maintenance Assistant",
            ],
            "kpis": {
                "total_production": round(total_production, 1),
                "total_machines": total_machines,
                "healthy_machines": healthy_machines,
                "warning_machines": warning_machines,
                "critical_machines": critical_machines,
                "total_inspections": total_inspections,
                "defects_detected": defects_detected,
                "production_quality_pct": production_quality_pct,
            },
            "production_series": production_series,
            "machine_health_series": machine_health_series,
            "defect_stats": defect_stats,
            "recent_inspections": recent_inspections,
            "recent_alerts": recent_alerts,
            "recent_insights": recent_insights,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Dashboard aggregation failed: {e}")
    finally:
        cursor.close()
        connection.close()
