from fastapi import APIRouter, HTTPException

try:
    from database import get_db_connection
except ImportError:
    from backend.database import get_db_connection

router = APIRouter(tags=["Predictive Maintenance"])


def _fmt_dt(val):
    return val.strftime("%Y-%m-%d %H:%M:%S") if val else None


@router.get("/api/maintenance/history")
def get_maintenance_history(limit: int = 40):
    connection = get_db_connection()
    if connection is None:
        return {"success": False, "history": [], "alerts": []}

    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT * FROM maintenance_history
            ORDER BY id DESC
            LIMIT %s
            """,
            (limit,)
        )
        history = cursor.fetchall()
        for h in history:
            h["created_at"] = _fmt_dt(h["created_at"])

        cursor.execute(
            """
            SELECT * FROM machine_alerts
            ORDER BY id DESC
            LIMIT %s
            """,
            (limit,)
        )
        alerts = cursor.fetchall()
        for a in alerts:
            a["acknowledged"] = bool(a["acknowledged"])
            a["created_at"] = _fmt_dt(a["created_at"])

        return {"success": True, "history": history, "alerts": alerts}
    finally:
        cursor.close()
        connection.close()


@router.post("/api/maintenance/alerts/{alert_id}/ack")
def acknowledge_alert(alert_id: int):
    connection = get_db_connection()
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")

    cursor = connection.cursor()
    try:
        cursor.execute("UPDATE machine_alerts SET acknowledged = TRUE WHERE id = %s", (alert_id,))
        connection.commit()
        return {"success": True, "alert_id": alert_id, "acknowledged": True}
    finally:
        cursor.close()
        connection.close()


@router.post("/api/maintenance/history/{record_id}/resolve")
def resolve_maintenance_record(record_id: int):
    connection = get_db_connection()
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")

    cursor = connection.cursor()
    try:
        cursor.execute(
            "UPDATE maintenance_history SET action_taken = 'Completed by Operator' WHERE id = %s",
            (record_id,)
        )
        connection.commit()
        return {"success": True, "record_id": record_id, "action_taken": "Completed by Operator"}
    finally:
        cursor.close()
        connection.close()
