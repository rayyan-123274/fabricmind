import json
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse

try:
    from database import get_db_connection
    from services.defect_detection import (
        DEFECT_COLORS_HEX,
        UPLOADS_DIR,
        REPORTS_DIR,
        analyze_fabric_bytes,
        analyze_fabric_image,
        get_detector_status,
        validate_and_save_image,
    )
    from services.manufacturing_insights import generate_manufacturing_insights
except ImportError:
    from backend.database import get_db_connection
    from backend.services.defect_detection import (
        DEFECT_COLORS_HEX,
        UPLOADS_DIR,
        REPORTS_DIR,
        analyze_fabric_bytes,
        analyze_fabric_image,
        get_detector_status,
        validate_and_save_image,
    )
    from backend.services.manufacturing_insights import generate_manufacturing_insights

router = APIRouter(tags=["Fabric Inspection"])


def _fmt_dt(val):
    return val.strftime("%Y-%m-%d %H:%M:%S") if val else None


@router.get("/api/fabric/model-status")
def fabric_model_status():
    return {"success": True, **get_detector_status()}


@router.post("/api/fabric/upload")
async def upload_fabric_image(file: UploadFile = File(...)):
    """Validate and store a fabric image (.jpg, .jpeg, .png, <= 10MB)."""
    try:
        file_bytes = await file.read()
        saved_path, safe_name = validate_and_save_image(file_bytes, file.filename or "upload.png")
        return {
            "success": True,
            "image_filename": safe_name,
            "image_url": f"/api/fabric/images/{safe_name}",
            "size_bytes": len(file_bytes),
        }
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Image upload failed: {e}")


@router.post("/api/fabric/inspect-live")
async def inspect_fabric_live(
    file: UploadFile = File(...),
    fabric_type: Optional[str] = Form(default="Unspecified"),
):
    """
    Stateless real-time camera inspection endpoint: segments exact defect contours
    in memory without writing disk images or MySQL rows per frame.
    """
    try:
        file_bytes = await file.read()
        analysis = analyze_fabric_bytes(file_bytes, fabric_type=fabric_type or "Unspecified")
        return {"success": True, **analysis}
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Live camera inspection failed: {e}")


@router.post("/api/fabric/inspect")
async def inspect_fabric(
    file: Optional[UploadFile] = File(default=None),
    image_filename: Optional[str] = Form(default=None),
    machine_id: Optional[str] = Form(default="LOOM-002"),
    batch_id: Optional[str] = Form(default="BATCH-2026-B2"),
    fabric_type: Optional[str] = Form(default="Cotton"),
):
    """
    Run YOLO / OpenCV textile defect detection on either an uploaded image file
    or an already-uploaded filename, save processed image + MySQL inspection report,
    and trigger AI Manufacturing Insights correlation.
    """
    try:
        if file is not None:
            file_bytes = await file.read()
            image_path, safe_name = validate_and_save_image(file_bytes, file.filename or "capture.png")
        elif image_filename:
            candidate = (UPLOADS_DIR / Path(image_filename).name).resolve()
            if not str(candidate).startswith(str(UPLOADS_DIR.resolve())) or not candidate.exists():
                raise HTTPException(status_code=404, detail="Referenced uploaded image not found.")
            image_path = candidate
            safe_name = candidate.name
        else:
            raise HTTPException(status_code=400, detail="Provide either an image file or an uploaded image_filename.")

        analysis = analyze_fabric_image(image_path, fabric_type=fabric_type or "Unspecified")
    except HTTPException:
        raise
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Computer vision analysis failed: {e}")

    connection = get_db_connection()
    if connection is None:
        raise HTTPException(status_code=503, detail="Database connection failed.")

    cursor = connection.cursor(dictionary=True)
    try:
        # Validate foreign keys gracefully (set None if custom ID not registered)
        valid_machine = None
        if machine_id:
            cursor.execute("SELECT machine_id FROM machines WHERE machine_id = %s", (machine_id,))
            if cursor.fetchone():
                valid_machine = machine_id

        valid_batch = None
        if batch_id:
            cursor.execute("SELECT batch_id FROM production_batches WHERE batch_id = %s", (batch_id,))
            if cursor.fetchone():
                valid_batch = batch_id

        cursor.execute(
            """
            INSERT INTO fabric_inspections
            (machine_id, batch_id, image_filename, processed_image_filename, fabric_type,
             defect_count, quality_score, inspection_status, detection_mode, model_version)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                valid_machine,
                valid_batch,
                analysis["image_filename"],
                analysis["processed_image_filename"],
                analysis["fabric_type"],
                analysis["defect_count"],
                analysis["quality_score"],
                analysis["inspection_status"],
                analysis["detection_mode"],
                analysis["model_version"],
            )
        )
        inspection_id = cursor.lastrowid

        for det in analysis["defects"]:
            b = det["bbox"]
            cursor.execute(
                """
                INSERT INTO fabric_defects
                (inspection_id, category, confidence, bbox_x, bbox_y, bbox_w, bbox_h)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (inspection_id, det["category"], det["confidence"], b["x"], b["y"], b["w"], b["h"])
            )

        # Also log summary into legacy defect_predictions table for backwards compatibility
        top_defect = analysis["defects"][0]["category"] if analysis["defects"] else "Clean / Nominal Weave"
        top_conf = analysis["defects"][0]["confidence"] if analysis["defects"] else 98.5
        cursor.execute(
            """
            INSERT INTO defect_predictions (image_name, machine_number, predicted_defect, confidence)
            VALUES (%s, %s, %s, %s)
            """,
            (safe_name, valid_machine or "LOOM-001", top_defect, top_conf)
        )

        connection.commit()

        cursor.execute("SELECT created_at FROM fabric_inspections WHERE inspection_id = %s", (inspection_id,))
        row = cursor.fetchone()
        created_at = _fmt_dt(row["created_at"]) if row else None

        # Correlate machine conditions with new defects
        if analysis["defect_count"] > 0 and valid_machine:
            generate_manufacturing_insights(connection)

        report_payload = {
            "inspection_id": inspection_id,
            "machine_id": valid_machine,
            "batch_id": valid_batch,
            "original_image_url": f"/api/fabric/images/{analysis['image_filename']}",
            "enhanced_image_url": (
                f"/api/fabric/images/{analysis['enhanced_image_filename']}"
                if analysis.get("enhanced_image_filename") else None
            ),
            "processed_image_url": f"/api/fabric/images/{analysis['processed_image_filename']}",
            "created_at": created_at,
            **analysis,
        }

        # Persist JSON report artifact safely
        report_file = REPORTS_DIR / f"inspection_report_{inspection_id}.json"
        report_file.write_text(json.dumps(report_payload, indent=2), encoding="utf-8")

        return {"success": True, "report": report_payload}
    except Exception as e:
        connection.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to save inspection: {e}")
    finally:
        cursor.close()
        connection.close()


@router.get("/api/fabric/inspections")
def list_fabric_inspections(limit: int = 30):
    connection = get_db_connection()
    if connection is None:
        return {"success": False, "inspections": []}

    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT * FROM fabric_inspections
            ORDER BY inspection_id DESC
            LIMIT %s
            """,
            (limit,)
        )
        rows = cursor.fetchall()
        for r in rows:
            r["quality_score"] = float(r["quality_score"])
            r["created_at"] = _fmt_dt(r["created_at"])
            r["original_image_url"] = f"/api/fabric/images/{r['image_filename']}"
            r["processed_image_url"] = (
                f"/api/fabric/images/{r['processed_image_filename']}"
                if r.get("processed_image_filename") else None
            )
            cursor.execute(
                "SELECT id, category, confidence, bbox_x, bbox_y, bbox_w, bbox_h FROM fabric_defects WHERE inspection_id = %s",
                (r["inspection_id"],)
            )
            defs = cursor.fetchall()
            for d in defs:
                d["confidence"] = float(d["confidence"])
                d["color_hex"] = DEFECT_COLORS_HEX.get(d["category"], "#E8913C")
            r["defects"] = defs
        return {"success": True, "inspections": rows}
    finally:
        cursor.close()
        connection.close()


@router.get("/api/fabric/inspections/{inspection_id}")
def get_fabric_inspection(inspection_id: int):
    connection = get_db_connection()
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable.")

    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM fabric_inspections WHERE inspection_id = %s", (inspection_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Inspection not found.")

        row["quality_score"] = float(row["quality_score"])
        row["created_at"] = _fmt_dt(row["created_at"])
        row["original_image_url"] = f"/api/fabric/images/{row['image_filename']}"
        row["processed_image_url"] = (
            f"/api/fabric/images/{row['processed_image_filename']}"
            if row.get("processed_image_filename") else None
        )
        cursor.execute(
            "SELECT id, category, confidence, bbox_x, bbox_y, bbox_w, bbox_h FROM fabric_defects WHERE inspection_id = %s",
            (inspection_id,)
        )
        defs = cursor.fetchall()
        for d in defs:
            d["confidence"] = float(d["confidence"])
            d["color_hex"] = DEFECT_COLORS_HEX.get(d["category"], "#E8913C")
        row["defects"] = defs
        return {"success": True, "inspection": row}
    finally:
        cursor.close()
        connection.close()


@router.get("/api/fabric/inspections/{inspection_id}/report")
def download_inspection_report(inspection_id: int):
    report_file = REPORTS_DIR / f"inspection_report_{inspection_id}.json"
    if report_file.exists():
        try:
            payload = json.loads(report_file.read_text(encoding="utf-8"))
            return JSONResponse(
                content=payload,
                headers={
                    "Content-Disposition": f'attachment; filename="fabricmind_inspection_{inspection_id}.json"'
                },
            )
        except Exception:
            pass
    data = get_fabric_inspection(inspection_id)
    insp = data["inspection"]
    return JSONResponse(
        content=insp,
        headers={
            "Content-Disposition": f'attachment; filename="fabricmind_inspection_{inspection_id}.json"'
        },
    )


@router.get("/api/fabric/images/{filename}")
def serve_fabric_image(filename: str):
    """Serve uploaded and processed fabric images safely without exposing arbitrary paths."""
    safe_name = Path(filename).name
    if Path(safe_name).suffix.lower() not in {".jpg", ".jpeg", ".png"}:
        raise HTTPException(status_code=400, detail="Invalid image file type.")
    target = (UPLOADS_DIR / safe_name).resolve()
    if not str(target).startswith(str(UPLOADS_DIR.resolve())) or not target.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    return FileResponse(path=str(target))
