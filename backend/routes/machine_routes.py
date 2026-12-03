from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel, Field

try:
    from database import get_db_connection, get_hardware_api_key
    from services.machine_health import evaluate_machine_health, generate_simulated_reading
    from services.predictive_maintenance import analyze_historical_patterns
    from services.manufacturing_insights import generate_manufacturing_insights
except ImportError:
    from backend.database import get_db_connection, get_hardware_api_key
    from backend.services.machine_health import evaluate_machine_health, generate_simulated_reading
    from backend.services.predictive_maintenance import analyze_historical_patterns
    from backend.services.manufacturing_insights import generate_manufacturing_insights

router = APIRouter(tags=["Machines & IoT"])


def _fmt_dt(val):
    return val.strftime("%Y-%m-%d %H:%M:%S") if val else None


class SensorDataInput(BaseModel):
    machine_id: str = Field(..., min_length=2, max_length=32)
    temperature: float = Field(..., ge=-20.0, le=200.0)
    vibration: float = Field(..., ge=0.0, le=50.0)
    current_amp: float = Field(default=12.0, ge=0.0, le=200.0)


class OperatingModeInput(BaseModel):
    operating_mode: str = Field(..., pattern="^(simulation|hardware)$")


@router.get("/api/settings/mode")
def get_operating_mode():
    connection = get_db_connection()
    if connection is None:
        return {"operating_mode": "simulation", "db_connected": False}
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT setting_value FROM system_settings WHERE setting_key = 'operating_mode'")
        row = cursor.fetchone()
        return {"operating_mode": row["setting_value"] if row else "simulation", "db_connected": True}
    finally:
        cursor.close()
        connection.close()


@router.post("/api/settings/mode")
def set_operating_mode(payload: OperatingModeInput):
    connection = get_db_connection()
    if connection is None:
        raise HTTPException(status_code=503, detail="Database connection failed.")
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO system_settings (setting_key, setting_value)
            VALUES ('operating_mode', %s)
            ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value)
            """,
            (payload.operating_mode,)
        )
        connection.commit()
        return {"success": True, "operating_mode": payload.operating_mode}
    finally:
        cursor.close()
        connection.close()


@router.get("/api/machines/alerts")
def list_machine_alerts(
    mode: Optional[str] = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100)
):
    connection = get_db_connection()
    if connection is None:
        return {"success": False, "alerts": []}

    cursor = connection.cursor(dictionary=True)
    try:
        if mode in ("simulated", "hardware"):
            cursor.execute(
                """
                SELECT * FROM machine_alerts
                WHERE data_source = %s
                ORDER BY id DESC LIMIT %s
                """,
                (mode, limit)
            )
        else:
            cursor.execute("SELECT * FROM machine_alerts ORDER BY id DESC LIMIT %s", (limit,))
        alerts = cursor.fetchall()
        for a in alerts:
            a["acknowledged"] = bool(a["acknowledged"])
            a["created_at"] = _fmt_dt(a["created_at"])
        return {"success": True, "alerts": alerts}
    finally:
        cursor.close()
        connection.close()


@router.get("/api/machines")
def list_machines(mode: Optional[str] = Query(default=None)):
    """
    List all machines along with their latest sensor reading for the active mode
    ('simulation' -> 'simulated', 'hardware' -> 'hardware').
    Never silently mixes simulated and real hardware readings.
    """
    connection = get_db_connection()
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")

    cursor = connection.cursor(dictionary=True)
    try:
        if mode is None:
            cursor.execute("SELECT setting_value FROM system_settings WHERE setting_key = 'operating_mode'")
            row = cursor.fetchone()
            mode = row["setting_value"] if row else "simulation"

        data_source = "hardware" if mode == "hardware" else "simulated"

        cursor.execute("SELECT * FROM machines ORDER BY machine_id")
        machines = cursor.fetchall()

        now = datetime.now()
        enriched = []
        running_count = 0
        healthy_count = 0
        warning_count = 0
        critical_count = 0

        for m in machines:
            m_id = m["machine_id"]
            cursor.execute(
                """
                SELECT temperature, vibration, current_amp, health_score, status, is_anomaly, data_source, recorded_at
                FROM machine_sensor_data
                WHERE machine_id = %s AND data_source = %s
                ORDER BY id DESC LIMIT 1
                """,
                (m_id, data_source)
            )
            latest = cursor.fetchone()

            if latest:
                rec_time = latest["recorded_at"]
                is_offline = (data_source == "hardware") and (rec_time is None or (now - rec_time) > timedelta(minutes=2))
                status = "Offline" if is_offline else latest["status"]
                if not is_offline:
                    running_count += 1
                    if status == "Healthy":
                        healthy_count += 1
                    elif status == "Warning":
                        warning_count += 1
                    elif status == "Critical":
                        critical_count += 1

                enriched.append({
                    "machine_id": m_id,
                    "name": m["name"],
                    "machine_type": m["machine_type"],
                    "location": m["location"],
                    "temperature": float(latest["temperature"]),
                    "vibration": float(latest["vibration"]),
                    "current_amp": float(latest["current_amp"]),
                    "health_score": float(latest["health_score"]),
                    "status": status,
                    "is_anomaly": bool(latest["is_anomaly"]),
                    "data_source": data_source,
                    "online": not is_offline,
                    "last_updated": _fmt_dt(rec_time),
                })
            else:
                # No data yet in this mode -> clearly marked Offline / Awaiting sensor data
                enriched.append({
                    "machine_id": m_id,
                    "name": m["name"],
                    "machine_type": m["machine_type"],
                    "location": m["location"],
                    "temperature": None,
                    "vibration": None,
                    "current_amp": None,
                    "health_score": None,
                    "status": "Offline",
                    "is_anomaly": False,
                    "data_source": data_source,
                    "online": False,
                    "last_updated": None,
                })

        return {
            "success": True,
            "operating_mode": mode,
            "data_source": data_source,
            "summary": {
                "total_machines": len(enriched),
                "running_machines": running_count,
                "healthy_machines": healthy_count,
                "warning_machines": warning_count,
                "critical_machines": critical_count,
            },
            "machines": enriched,
        }
    finally:
        cursor.close()
        connection.close()


@router.get("/api/machines/{machine_id}")
def get_machine(machine_id: str, mode: Optional[str] = Query(default=None)):
    data = list_machines(mode=mode)
    for m in data["machines"]:
        if m["machine_id"] == machine_id:
            return {"success": True, "machine": m}
    raise HTTPException(status_code=404, detail=f"Machine '{machine_id}' not found.")


@router.get("/api/machines/{machine_id}/sensor-history")
def get_sensor_history(
    machine_id: str,
    mode: Optional[str] = Query(default=None),
    limit: int = Query(default=30, ge=1, le=200)
):
    connection = get_db_connection()
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")

    cursor = connection.cursor(dictionary=True)
    try:
        if mode is None:
            cursor.execute("SELECT setting_value FROM system_settings WHERE setting_key = 'operating_mode'")
            row = cursor.fetchone()
            mode = row["setting_value"] if row else "simulation"

        data_source = "hardware" if mode == "hardware" else "simulated"
        cursor.execute(
            """
            SELECT id, machine_id, temperature, vibration, current_amp, health_score,
                   status, is_anomaly, data_source, recorded_at
            FROM machine_sensor_data
            WHERE machine_id = %s AND data_source = %s
            ORDER BY id DESC
            LIMIT %s
            """,
            (machine_id, data_source, limit)
        )
        rows = cursor.fetchall()
        rows.reverse()
        for r in rows:
            r["temperature"] = float(r["temperature"])
            r["vibration"] = float(r["vibration"])
            r["current_amp"] = float(r["current_amp"])
            r["health_score"] = float(r["health_score"])
            r["is_anomaly"] = bool(r["is_anomaly"])
            r["recorded_at"] = _fmt_dt(r["recorded_at"])
            r["time_label"] = r["recorded_at"][11:19] if r["recorded_at"] else ""

        return {
            "success": True,
            "machine_id": machine_id,
            "data_source": data_source,
            "history": rows,
        }
    finally:
        cursor.close()
        connection.close()


def _ingest_sensor_reading(connection, payload: SensorDataInput, data_source: str):
    """Shared persistence & AI evaluation pipeline for both ESP32 hardware and simulation."""
    cursor = connection.cursor()
    try:
        # Auto-register unknown physical ESP32 machine IDs safely if needed
        cursor.execute("SELECT machine_id FROM machines WHERE machine_id = %s", (payload.machine_id,))
        if cursor.fetchone() is None:
            cursor.execute(
                """
                INSERT INTO machines (machine_id, name, machine_type, location, status, health_score, data_source)
                VALUES (%s, %s, %s, %s, 'Healthy', 95.0, %s)
                """,
                (payload.machine_id, f"Loom Node {payload.machine_id}", "Textile Loom", "Floor Node", data_source)
            )
            connection.commit()

        eval_res = evaluate_machine_health(
            payload.machine_id,
            payload.temperature,
            payload.vibration,
            payload.current_amp,
        )

        cursor.execute(
            """
            INSERT INTO machine_sensor_data
            (machine_id, temperature, vibration, current_amp, health_score, status, is_anomaly, data_source)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                payload.machine_id,
                eval_res["temperature"],
                eval_res["vibration"],
                eval_res["current_amp"],
                eval_res["health_score"],
                eval_res["status"],
                eval_res["is_anomaly"],
                data_source,
            )
        )
        reading_id = cursor.lastrowid

        cursor.execute(
            """
            UPDATE machines
            SET status = %s, health_score = %s, data_source = %s, last_updated = CURRENT_TIMESTAMP
            WHERE machine_id = %s
            """,
            (eval_res["status"], eval_res["health_score"], data_source, payload.machine_id)
        )
        connection.commit()
    finally:
        cursor.close()

    maint_report = analyze_historical_patterns(connection, payload.machine_id, eval_res, data_source)
    if eval_res["is_anomaly"]:
        generate_manufacturing_insights(connection)

    return {
        "success": True,
        "reading_id": reading_id,
        "data_source": data_source,
        "evaluation": eval_res,
        "maintenance": maint_report,
    }


@router.post("/api/machines/sensor-data")
def receive_esp32_sensor_data(
    payload: SensorDataInput,
    x_api_key: Optional[str] = Header(default=None)
):
    """
    ESP32 hardware telemetry endpoint.
    Validates X-API-Key header, validates JSON payload, evaluates health with
    Isolation Forest + thresholds, stores in MySQL under data_source='hardware'.
    """
    expected_key = get_hardware_api_key()
    if expected_key and x_api_key != expected_key:
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key for hardware telemetry.")

    connection = get_db_connection()
    if connection is None:
        raise HTTPException(status_code=503, detail="Database connection failed.")

    try:
        return _ingest_sensor_reading(connection, payload, data_source="hardware")
    except HTTPException:
        raise
    except Exception as e:
        connection.rollback()
        raise HTTPException(status_code=500, detail=f"Sensor ingestion error: {e}")
    finally:
        connection.close()


@router.post("/api/machines/simulate-tick")
def run_simulation_tick(machine_id: Optional[str] = Query(default=None)):
    """Generate realistic simulated sensor readings across all machines (or one machine)."""
    connection = get_db_connection()
    if connection is None:
        raise HTTPException(status_code=503, detail="Database connection failed.")

    cursor = connection.cursor(dictionary=True)
    try:
        if machine_id:
            target_ids = [machine_id]
        else:
            cursor.execute("SELECT machine_id FROM machines ORDER BY machine_id")
            target_ids = [r["machine_id"] for r in cursor.fetchall()]
    finally:
        cursor.close()

    results = []
    try:
        for m_id in target_ids:
            temp, vib, curr = generate_simulated_reading(m_id)
            payload = SensorDataInput(
                machine_id=m_id,
                temperature=temp,
                vibration=vib,
                current_amp=curr,
            )
            results.append(_ingest_sensor_reading(connection, payload, data_source="simulated"))

        return {
            "success": True,
            "data_source": "simulated",
            "machines_updated": len(results),
            "results": results,
        }
    finally:
        connection.close()
