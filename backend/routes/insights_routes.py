from fastapi import APIRouter, HTTPException

try:
    from database import get_db_connection
    from services.manufacturing_insights import generate_manufacturing_insights
except ImportError:
    from backend.database import get_db_connection
    from backend.services.manufacturing_insights import generate_manufacturing_insights

router = APIRouter(tags=["AI Manufacturing Insights"])


def _fmt_dt(val):
    return val.strftime("%Y-%m-%d %H:%M:%S") if val else None


@router.get("/api/insights")
def list_manufacturing_insights():
    connection = get_db_connection()
    if connection is None:
        return {"success": False, "insights": []}

    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT * FROM manufacturing_insights
            ORDER BY id DESC
            LIMIT 25
            """
        )
        rows = cursor.fetchall()
        for r in rows:
            r["created_at"] = _fmt_dt(r["created_at"])
        return {"success": True, "insights": rows}
    finally:
        cursor.close()
        connection.close()


@router.post("/api/insights/correlate")
def trigger_correlation_analysis():
    connection = get_db_connection()
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")

    try:
        insights = generate_manufacturing_insights(connection)
        return {
            "success": True,
            "generated_count": len(insights),
            "insights": insights,
        }
    finally:
        connection.close()
