-- ============================================================================
-- FabricMind AI — MySQL Database Initialization Schema
-- Recovered from backend/database.py and backend route/service queries.
-- Non-destructive: uses IF NOT EXISTS and INSERT IGNORE so existing
-- databases, tables, and rows are never dropped or overwritten.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS `fabricmind`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `fabricmind`;

-- ----------------------------------------------------------------------------
-- 1. Legacy & Core Prediction Tables
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS `quality_predictions` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `fabric_type` VARCHAR(100),
    `gsm` DECIMAL(8,2),
    `temperature` DECIMAL(8,2),
    `humidity` DECIMAL(8,2),
    `machine_speed` DECIMAL(8,2),
    `predicted_quality` VARCHAR(100),
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `defect_predictions` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `image_name` VARCHAR(255),
    `machine_number` VARCHAR(100) DEFAULT 'LOOM-001',
    `predicted_defect` VARCHAR(100),
    `confidence` DECIMAL(5,2),
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `machine_predictions` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `machine_name` VARCHAR(100),
    `temperature` DECIMAL(8,2),
    `vibration` DECIMAL(8,2),
    `operating_hours` DECIMAL(10,2),
    `maintenance_risk` VARCHAR(50),
    `recommendation` TEXT,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 2. Machines Registry & Production Batches
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS `machines` (
    `machine_id` VARCHAR(32) PRIMARY KEY,
    `name` VARCHAR(100) NOT NULL,
    `machine_type` VARCHAR(64) NOT NULL,
    `location` VARCHAR(64) DEFAULT 'Weaving Floor A',
    `status` VARCHAR(32) DEFAULT 'Healthy',
    `health_score` DECIMAL(5,2) DEFAULT 95.00,
    `data_source` VARCHAR(20) DEFAULT 'simulated',
    `last_updated` TIMESTAMP NULL DEFAULT NULL,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `production_batches` (
    `batch_id` VARCHAR(32) PRIMARY KEY,
    `machine_id` VARCHAR(32) NOT NULL,
    `fabric_type` VARCHAR(64) NOT NULL,
    `target_meters` DECIMAL(10,2) DEFAULT 1000.00,
    `produced_meters` DECIMAL(10,2) DEFAULT 0.00,
    `quality_status` VARCHAR(32) DEFAULT 'In Progress',
    `started_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `ended_at` TIMESTAMP NULL DEFAULT NULL,
    INDEX `idx_batch_machine` (`machine_id`),
    CONSTRAINT `fk_batch_machine` FOREIGN KEY (`machine_id`)
        REFERENCES `machines`(`machine_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 3. IoT Telemetry, Alerts & Predictive Maintenance
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS `machine_sensor_data` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `machine_id` VARCHAR(32) NOT NULL,
    `temperature` DECIMAL(6,2) NOT NULL,
    `vibration` DECIMAL(6,2) NOT NULL,
    `current_amp` DECIMAL(6,2) DEFAULT 0.00,
    `health_score` DECIMAL(5,2) NOT NULL,
    `status` VARCHAR(32) NOT NULL,
    `is_anomaly` BOOLEAN DEFAULT FALSE,
    `data_source` VARCHAR(20) NOT NULL DEFAULT 'simulated',
    `recorded_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_sensor_machine_time` (`machine_id`, `recorded_at`),
    INDEX `idx_sensor_source` (`data_source`),
    CONSTRAINT `fk_sensor_machine` FOREIGN KEY (`machine_id`)
        REFERENCES `machines`(`machine_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `machine_alerts` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `machine_id` VARCHAR(32) NOT NULL,
    `severity` VARCHAR(20) NOT NULL,
    `alert_type` VARCHAR(64) NOT NULL,
    `message` TEXT NOT NULL,
    `recommendation` TEXT NOT NULL,
    `data_source` VARCHAR(20) NOT NULL DEFAULT 'simulated',
    `acknowledged` BOOLEAN DEFAULT FALSE,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_alert_machine` (`machine_id`, `created_at`),
    CONSTRAINT `fk_alert_machine` FOREIGN KEY (`machine_id`)
        REFERENCES `machines`(`machine_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `maintenance_history` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `machine_id` VARCHAR(32) NOT NULL,
    `issue_summary` VARCHAR(255) NOT NULL,
    `recommendation` TEXT NOT NULL,
    `action_taken` VARCHAR(255) DEFAULT 'Pending Inspection',
    `risk_level` VARCHAR(32) NOT NULL,
    `data_source` VARCHAR(20) NOT NULL DEFAULT 'simulated',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_maint_machine` (`machine_id`, `created_at`),
    CONSTRAINT `fk_maint_machine` FOREIGN KEY (`machine_id`)
        REFERENCES `machines`(`machine_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 4. Fabric Defect Inspections & AI Manufacturing Insights
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS `fabric_inspections` (
    `inspection_id` INT AUTO_INCREMENT PRIMARY KEY,
    `machine_id` VARCHAR(32) NULL,
    `batch_id` VARCHAR(32) NULL,
    `image_filename` VARCHAR(255) NOT NULL,
    `processed_image_filename` VARCHAR(255) NULL,
    `fabric_type` VARCHAR(64) DEFAULT 'Unspecified',
    `defect_count` INT DEFAULT 0,
    `quality_score` DECIMAL(5,2) DEFAULT 100.00,
    `inspection_status` VARCHAR(32) DEFAULT 'Pass',
    `detection_mode` VARCHAR(64) DEFAULT 'demonstration_cv_pipeline',
    `model_version` VARCHAR(100) DEFAULT 'OpenCV Textile Analyzer (Demo Mode)',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_insp_machine` (`machine_id`, `created_at`),
    INDEX `idx_insp_batch` (`batch_id`),
    CONSTRAINT `fk_insp_machine` FOREIGN KEY (`machine_id`)
        REFERENCES `machines`(`machine_id`) ON DELETE SET NULL,
    CONSTRAINT `fk_insp_batch` FOREIGN KEY (`batch_id`)
        REFERENCES `production_batches`(`batch_id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `fabric_defects` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `inspection_id` INT NOT NULL,
    `category` VARCHAR(64) NOT NULL,
    `confidence` DECIMAL(5,2) NOT NULL,
    `bbox_x` INT NOT NULL,
    `bbox_y` INT NOT NULL,
    `bbox_w` INT NOT NULL,
    `bbox_h` INT NOT NULL,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_defect_insp` (`inspection_id`),
    CONSTRAINT `fk_defect_insp` FOREIGN KEY (`inspection_id`)
        REFERENCES `fabric_inspections`(`inspection_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `manufacturing_insights` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `machine_id` VARCHAR(32) NOT NULL,
    `batch_id` VARCHAR(32) NULL,
    `defect_category` VARCHAR(64) NOT NULL,
    `machine_condition` VARCHAR(128) NOT NULL,
    `relationship_summary` TEXT NOT NULL,
    `ai_recommendation` TEXT NOT NULL,
    `correlation_strength` VARCHAR(32) DEFAULT 'Moderate Association',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_insight_machine` (`machine_id`, `created_at`),
    CONSTRAINT `fk_insight_machine` FOREIGN KEY (`machine_id`)
        REFERENCES `machines`(`machine_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 5. System Settings & Non-Destructive Seed Data
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS `system_settings` (
    `setting_key` VARCHAR(64) PRIMARY KEY,
    `setting_value` VARCHAR(255) NOT NULL,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO `system_settings` (`setting_key`, `setting_value`)
VALUES ('operating_mode', 'simulation');

INSERT IGNORE INTO `machines` (`machine_id`, `name`, `machine_type`, `location`, `status`, `health_score`) VALUES
    ('LOOM-001', 'Air-Jet Loom Unit 01', 'Air-Jet Loom', 'Bay A-1', 'Healthy', 96.00),
    ('LOOM-002', 'Rapier High-Speed Unit 02', 'Rapier Loom', 'Bay A-2', 'Healthy', 92.00),
    ('LOOM-003', 'Electronic Jacquard Unit 03', 'Jacquard Loom', 'Bay B-1', 'Healthy', 95.00),
    ('LOOM-004', 'Heavy Projectile Unit 04', 'Projectile Loom', 'Bay B-2', 'Healthy', 94.00);

INSERT IGNORE INTO `production_batches` (`batch_id`, `machine_id`, `fabric_type`, `target_meters`, `produced_meters`, `quality_status`) VALUES
    ('BATCH-2026-A1', 'LOOM-001', 'Cotton', 1500.00, 1280.00, 'Active'),
    ('BATCH-2026-B2', 'LOOM-002', 'Polyester', 2000.00, 1640.00, 'Active'),
    ('BATCH-2026-C3', 'LOOM-003', 'Silk', 1000.00, 920.00, 'Active'),
    ('BATCH-2026-D4', 'LOOM-004', 'Wool', 1800.00, 1410.00, 'Active');
