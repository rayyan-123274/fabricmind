import hashlib
import os
import tempfile
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv
from mysql.connector import Error

load_dotenv(Path(__file__).resolve().parent / ".env")


def _resolve_ssl_ca_path() -> str | None:
    """Resolve an optional MySQL CA certificate path from DB_SSL_CA or DB_SSL_CA_PEM."""
    ca_file = (os.getenv("DB_SSL_CA") or "").strip()
    if ca_file:
        return str(Path(ca_file).expanduser())

    ca_pem = (os.getenv("DB_SSL_CA_PEM") or "").strip()
    if not ca_pem:
        return None

    normalized_pem = ca_pem.replace("\\n", "\n").strip() + "\n"
    pem_bytes = normalized_pem.encode("utf-8")
    digest = hashlib.sha256(pem_bytes).hexdigest()[:12]
    temp_ca_path = Path(tempfile.gettempdir()) / f"fabricmind_mysql_ca_{digest}.pem"

    if not temp_ca_path.exists() or temp_ca_path.read_bytes() != pem_bytes:
        fd = os.open(str(temp_ca_path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(pem_bytes)
        try:
            os.chmod(temp_ca_path, 0o600)
        except OSError:
            pass

    return str(temp_ca_path)


def get_db_connection():
    """Return an active MySQL connection using .env, Railway MYSQL*, and optional SSL/TLS CA config, or None on failure."""
    try:
        host = (os.getenv("MYSQLHOST") or os.getenv("DB_HOST") or "localhost").strip()
        raw_port = (os.getenv("MYSQLPORT") or os.getenv("DB_PORT") or "3306").strip()
        try:
            port = int(raw_port) if raw_port else 3306
        except ValueError:
            port = 3306

        user = (os.getenv("MYSQLUSER") or os.getenv("DB_USER") or "root").strip()
        password = os.getenv("MYSQLPASSWORD") if os.getenv("MYSQLPASSWORD") is not None else os.getenv("DB_PASSWORD", "")
        database = (os.getenv("MYSQLDATABASE") or os.getenv("DB_NAME") or "fabricmind").strip()

        connect_kwargs = {
            "host": host,
            "port": port,
            "user": user,
            "password": password,
            "database": database,
            "connection_timeout": 10,
        }

        ssl_ca_path = _resolve_ssl_ca_path()
        if ssl_ca_path:
            connect_kwargs["ssl_ca"] = ssl_ca_path
            connect_kwargs["ssl_verify_cert"] = True
            connect_kwargs["ssl_verify_identity"] = True

        connection = mysql.connector.connect(**connect_kwargs)

        if connection.is_connected():
            return connection

        connection.close()

    except (Error, OSError) as error:
        print("Database connection failed:", error)

    return None


def get_hardware_api_key() -> str:
    return os.getenv("HARDWARE_API_KEY", "fabricmind-esp32-dev-key")


def init_database() -> bool:
    """
    Safely create all FabricMind AI tables using CREATE TABLE IF NOT EXISTS.
    Preserves all existing tables (defect_predictions, machine_predictions, quality_predictions)
    and never deletes existing records.
    """
    connection = get_db_connection()
    if connection is None:
        return False

    cursor = connection.cursor()
    try:
        # 0. Ensure legacy prediction tables exist on fresh cloud MySQL deployments
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS quality_predictions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                fabric_type VARCHAR(100),
                gsm DECIMAL(8,2),
                temperature DECIMAL(8,2),
                humidity DECIMAL(8,2),
                machine_speed DECIMAL(8,2),
                predicted_quality VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS defect_predictions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                image_name VARCHAR(255),
                machine_number VARCHAR(100) DEFAULT 'LOOM-001',
                predicted_defect VARCHAR(100),
                confidence DECIMAL(5,2),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS machine_predictions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                machine_name VARCHAR(100),
                temperature DECIMAL(8,2),
                vibration DECIMAL(8,2),
                operating_hours DECIMAL(10,2),
                maintenance_risk VARCHAR(50),
                recommendation TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 1. Machines registry
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS machines (
                machine_id VARCHAR(32) PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                machine_type VARCHAR(64) NOT NULL,
                location VARCHAR(64) DEFAULT 'Weaving Floor A',
                status VARCHAR(32) DEFAULT 'Healthy',
                health_score DECIMAL(5,2) DEFAULT 95.00,
                data_source VARCHAR(20) DEFAULT 'simulated',
                last_updated TIMESTAMP NULL DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 2. Production batches
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS production_batches (
                batch_id VARCHAR(32) PRIMARY KEY,
                machine_id VARCHAR(32) NOT NULL,
                fabric_type VARCHAR(64) NOT NULL,
                target_meters DECIMAL(10,2) DEFAULT 1000.00,
                produced_meters DECIMAL(10,2) DEFAULT 0.00,
                quality_status VARCHAR(32) DEFAULT 'In Progress',
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                ended_at TIMESTAMP NULL DEFAULT NULL,
                INDEX idx_batch_machine (machine_id),
                CONSTRAINT fk_batch_machine FOREIGN KEY (machine_id)
                    REFERENCES machines(machine_id) ON DELETE CASCADE
            )
        """)

        # 3. Machine sensor telemetry (IoT + Simulation clearly separated via data_source)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS machine_sensor_data (
                id INT AUTO_INCREMENT PRIMARY KEY,
                machine_id VARCHAR(32) NOT NULL,
                temperature DECIMAL(6,2) NOT NULL,
                vibration DECIMAL(6,2) NOT NULL,
                current_amp DECIMAL(6,2) DEFAULT 0.00,
                health_score DECIMAL(5,2) NOT NULL,
                status VARCHAR(32) NOT NULL,
                is_anomaly BOOLEAN DEFAULT FALSE,
                data_source VARCHAR(20) NOT NULL DEFAULT 'simulated',
                recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_sensor_machine_time (machine_id, recorded_at),
                INDEX idx_sensor_source (data_source),
                CONSTRAINT fk_sensor_machine FOREIGN KEY (machine_id)
                    REFERENCES machines(machine_id) ON DELETE CASCADE
            )
        """)

        # 4. Machine alerts
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS machine_alerts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                machine_id VARCHAR(32) NOT NULL,
                severity VARCHAR(20) NOT NULL,
                alert_type VARCHAR(64) NOT NULL,
                message TEXT NOT NULL,
                recommendation TEXT NOT NULL,
                data_source VARCHAR(20) NOT NULL DEFAULT 'simulated',
                acknowledged BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_alert_machine (machine_id, created_at),
                CONSTRAINT fk_alert_machine FOREIGN KEY (machine_id)
                    REFERENCES machines(machine_id) ON DELETE CASCADE
            )
        """)

        # 5. Maintenance history
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS maintenance_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                machine_id VARCHAR(32) NOT NULL,
                issue_summary VARCHAR(255) NOT NULL,
                recommendation TEXT NOT NULL,
                action_taken VARCHAR(255) DEFAULT 'Pending Inspection',
                risk_level VARCHAR(32) NOT NULL,
                data_source VARCHAR(20) NOT NULL DEFAULT 'simulated',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_maint_machine (machine_id, created_at),
                CONSTRAINT fk_maint_machine FOREIGN KEY (machine_id)
                    REFERENCES machines(machine_id) ON DELETE CASCADE
            )
        """)

        # 6. Fabric inspections
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fabric_inspections (
                inspection_id INT AUTO_INCREMENT PRIMARY KEY,
                machine_id VARCHAR(32) NULL,
                batch_id VARCHAR(32) NULL,
                image_filename VARCHAR(255) NOT NULL,
                processed_image_filename VARCHAR(255) NULL,
                fabric_type VARCHAR(64) DEFAULT 'Unspecified',
                defect_count INT DEFAULT 0,
                quality_score DECIMAL(5,2) DEFAULT 100.00,
                inspection_status VARCHAR(32) DEFAULT 'Pass',
                detection_mode VARCHAR(64) DEFAULT 'demonstration_cv_pipeline',
                model_version VARCHAR(100) DEFAULT 'OpenCV Textile Analyzer (Demo Mode)',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_insp_machine (machine_id, created_at),
                INDEX idx_insp_batch (batch_id),
                CONSTRAINT fk_insp_machine FOREIGN KEY (machine_id)
                    REFERENCES machines(machine_id) ON DELETE SET NULL,
                CONSTRAINT fk_insp_batch FOREIGN KEY (batch_id)
                    REFERENCES production_batches(batch_id) ON DELETE SET NULL
            )
        """)

        # 7. Individual fabric defects per inspection
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fabric_defects (
                id INT AUTO_INCREMENT PRIMARY KEY,
                inspection_id INT NOT NULL,
                category VARCHAR(64) NOT NULL,
                confidence DECIMAL(5,2) NOT NULL,
                bbox_x INT NOT NULL,
                bbox_y INT NOT NULL,
                bbox_w INT NOT NULL,
                bbox_h INT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_defect_insp (inspection_id),
                CONSTRAINT fk_defect_insp FOREIGN KEY (inspection_id)
                    REFERENCES fabric_inspections(inspection_id) ON DELETE CASCADE
            )
        """)

        # 8. AI Manufacturing Insights (correlating machine telemetry + fabric defects)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS manufacturing_insights (
                id INT AUTO_INCREMENT PRIMARY KEY,
                machine_id VARCHAR(32) NOT NULL,
                batch_id VARCHAR(32) NULL,
                defect_category VARCHAR(64) NOT NULL,
                machine_condition VARCHAR(128) NOT NULL,
                relationship_summary TEXT NOT NULL,
                ai_recommendation TEXT NOT NULL,
                correlation_strength VARCHAR(32) DEFAULT 'Moderate Association',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_insight_machine (machine_id, created_at),
                CONSTRAINT fk_insight_machine FOREIGN KEY (machine_id)
                    REFERENCES machines(machine_id) ON DELETE CASCADE
            )
        """)

        # 9. System settings (operating mode persistence)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS system_settings (
                setting_key VARCHAR(64) PRIMARY KEY,
                setting_value VARCHAR(255) NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        """)

        default_mode = os.getenv("OPERATING_MODE", "simulation")
        cursor.execute(
            "INSERT IGNORE INTO system_settings (setting_key, setting_value) VALUES ('operating_mode', %s)",
            (default_mode,)
        )

        # Ensure defect_predictions legacy table supports machine_number cleanly
        cursor.execute("SHOW TABLES LIKE 'defect_predictions'")
        if cursor.fetchone() is not None:
            cursor.execute("SHOW COLUMNS FROM defect_predictions LIKE 'machine_number'")
            if cursor.fetchone() is None:
                cursor.execute(
                    "ALTER TABLE defect_predictions ADD COLUMN machine_number VARCHAR(100) DEFAULT 'LOOM-001'"
                )

        # Seed initial machines only if empty
        cursor.execute("SELECT COUNT(*) FROM machines")
        if cursor.fetchone()[0] == 0:
            machines_seed = [
                ("LOOM-001", "Air-Jet Loom Unit 01", "Air-Jet Loom", "Bay A-1", "Healthy", 96.0),
                ("LOOM-002", "Rapier High-Speed Unit 02", "Rapier Loom", "Bay A-2", "Healthy", 92.0),
                ("LOOM-003", "Electronic Jacquard Unit 03", "Jacquard Loom", "Bay B-1", "Healthy", 95.0),
                ("LOOM-004", "Heavy Projectile Unit 04", "Projectile Loom", "Bay B-2", "Healthy", 94.0),
            ]
            cursor.executemany(
                """
                INSERT IGNORE INTO machines (machine_id, name, machine_type, location, status, health_score)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                machines_seed
            )

        # Seed initial production batches only if empty
        cursor.execute("SELECT COUNT(*) FROM production_batches")
        if cursor.fetchone()[0] == 0:
            batches_seed = [
                ("BATCH-2026-A1", "LOOM-001", "Cotton", 1500.00, 1280.00, "Active"),
                ("BATCH-2026-B2", "LOOM-002", "Polyester", 2000.00, 1640.00, "Active"),
                ("BATCH-2026-C3", "LOOM-003", "Silk", 1000.00, 920.00, "Active"),
                ("BATCH-2026-D4", "LOOM-004", "Wool", 1800.00, 1410.00, "Active"),
            ]
            cursor.executemany(
                """
                INSERT IGNORE INTO production_batches
                (batch_id, machine_id, fabric_type, target_meters, produced_meters, quality_status)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                batches_seed
            )

        connection.commit()
        return True
    except Error as err:
        print("Database initialization error:", err)
        connection.rollback()
        return False
    finally:
        cursor.close()
        connection.close()
