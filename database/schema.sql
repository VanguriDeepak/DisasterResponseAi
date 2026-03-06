-- ============================================================
-- DisasterResponse AI - MySQL Database Schema
-- Run this script to set up the database from scratch
-- ============================================================

CREATE DATABASE IF NOT EXISTS disaster_response
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE disaster_response;

-- -------------------------------------------------------
-- INCIDENTS table
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS incidents (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    title         VARCHAR(255)   NOT NULL,
    description   TEXT,
    incident_type ENUM('flood','earthquake','fire','hurricane','landslide','tsunami','other') NOT NULL DEFAULT 'other',
    severity      TINYINT        NOT NULL CHECK (severity BETWEEN 1 AND 10),
    latitude      DECIMAL(10,7)  NOT NULL,
    longitude     DECIMAL(10,7)  NOT NULL,
    location_name VARCHAR(255),
    status        ENUM('active','monitoring','resolved') NOT NULL DEFAULT 'active',
    reported_by   VARCHAR(100),
    created_at    DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at    DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- -------------------------------------------------------
-- RESOURCES table
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS resources (
    id               INT AUTO_INCREMENT PRIMARY KEY,
    name             VARCHAR(255)   NOT NULL,
    resource_type    ENUM('medical','food','shelter','rescue','vehicle','personnel','water','other') NOT NULL DEFAULT 'other',
    total_quantity   INT            NOT NULL DEFAULT 0,
    avail_quantity   INT            NOT NULL DEFAULT 0,
    latitude         DECIMAL(10,7)  NOT NULL,
    longitude        DECIMAL(10,7)  NOT NULL,
    location_name    VARCHAR(255),
    contact_name     VARCHAR(100),
    contact_phone    VARCHAR(30),
    status           ENUM('available','deployed','exhausted') NOT NULL DEFAULT 'available',
    created_at       DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at       DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- -------------------------------------------------------
-- EVACUATION ROUTES table
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS evacuation_routes (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    name            VARCHAR(255)  NOT NULL,
    origin_name     VARCHAR(255),
    dest_name       VARCHAR(255),
    origin_lat      DECIMAL(10,7) NOT NULL,
    origin_lng      DECIMAL(10,7) NOT NULL,
    dest_lat        DECIMAL(10,7) NOT NULL,
    dest_lng        DECIMAL(10,7) NOT NULL,
    distance_km     DECIMAL(8,2),
    est_time_min    INT,
    status          ENUM('open','congested','closed') NOT NULL DEFAULT 'open',
    route_geojson   LONGTEXT,
    incident_id     INT,
    created_at      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (incident_id) REFERENCES incidents(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- -------------------------------------------------------
-- ALERTS table
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS alerts (
    id               INT AUTO_INCREMENT PRIMARY KEY,
    title            VARCHAR(255)  NOT NULL,
    message          TEXT          NOT NULL,
    severity         ENUM('info','warning','critical') NOT NULL DEFAULT 'info',
    area_description VARCHAR(255),
    sms_sent         TINYINT(1)    NOT NULL DEFAULT 0,
    sms_recipients   INT           NOT NULL DEFAULT 0,
    incident_id      INT,
    created_at       DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (incident_id) REFERENCES incidents(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- -------------------------------------------------------
-- DISASTER EVENTS table  (from GDACS / external feed)
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS disaster_events (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    title         VARCHAR(255)  NOT NULL,
    event_type    VARCHAR(100),
    severity_lvl  VARCHAR(50),
    latitude      DECIMAL(10,7),
    longitude     DECIMAL(10,7),
    country       VARCHAR(100),
    source        VARCHAR(100)  DEFAULT 'GDACS',
    external_id   VARCHAR(100),
    event_url     TEXT,
    occurred_at   DATETIME,
    fetched_at    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_external (source, external_id)
) ENGINE=InnoDB;

-- -------------------------------------------------------
-- RESOURCE ALLOCATIONS table  (track which resource assigned to which incident)
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS resource_allocations (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    incident_id  INT NOT NULL,
    resource_id  INT NOT NULL,
    quantity     INT NOT NULL DEFAULT 1,
    allocated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    notes        TEXT,
    FOREIGN KEY (incident_id) REFERENCES incidents(id) ON DELETE CASCADE,
    FOREIGN KEY (resource_id) REFERENCES resources(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -------------------------------------------------------
-- SEED DATA - sample incidents
-- -------------------------------------------------------
INSERT INTO incidents (title, description, incident_type, severity, latitude, longitude, location_name, status, reported_by) VALUES
('Flash Flood - Riverside Area',       'Severe flooding blocking main roads and residential zones', 'flood',      8, 17.3850,  78.4867, 'Hyderabad, Riverside',    'active',     'Field Agent 1'),
('Earthquake - Northern District',     'Magnitude 5.8 quake, multiple buildings damaged',           'earthquake', 7, 17.4399,  78.4983, 'Hyderabad, North',        'monitoring', 'USGS Feed'),
('Forest Fire - Eastern Hills',        'Wildfire spreading rapidly due to high winds',              'fire',       9, 17.3500,  78.5500, 'Hyderabad, East Hills',   'active',     'Field Agent 2'),
('Cyclone Warning - Coastal Zone',     'Category 3 cyclone expected to make landfall in 12 hours', 'hurricane',  10,17.2000,  78.3000, 'Coastal Region',          'active',     'IMD Feed'),
('Landslide - Mountain Road',          'Road blocked by debris, 3 vehicles trapped',               'landslide',  6, 17.4800,  78.6000, 'Mountain Pass Road',      'active',     'Local Authority');

-- -------------------------------------------------------
-- SEED DATA - sample resources
-- -------------------------------------------------------
INSERT INTO resources (name, resource_type, total_quantity, avail_quantity, latitude, longitude, location_name, contact_name, contact_phone, status) VALUES
('Central Medical Camp',        'medical',    500, 420, 17.3950, 78.4700, 'Central Hospital Campus',  'Dr. Ramesh K',   '+91-9000000001', 'available'),
('Food Relief Depot - Zone A',  'food',      2000,1800, 17.4100, 78.4600, 'Govt Warehouse, Zone A',   'Relief Officer', '+91-9000000002', 'available'),
('Emergency Shelter - Stadium', 'shelter',    800, 750, 17.3700, 78.4900, 'Rajiv Gandhi Stadium',     'Admin Srinivas', '+91-9000000003', 'available'),
('Rescue Team Alpha',           'rescue',      50,  45, 17.4000, 78.4800, 'Fire Station No. 3',       'Captain Arjun',  '+91-9000000004', 'available'),
('Water Tankers Fleet',         'water',       30,  28, 17.3800, 78.5000, 'Municipal Water Yard',     'Manager Suresh', '+91-9000000005', 'available'),
('NDRF Vehicles',               'vehicle',     20,  18, 17.3600, 78.5200, 'NDRF Base Camp',           'Col. Verma',     '+91-9000000006', 'available'),
('Medical Team Beta',           'personnel',   80,  70, 17.4200, 78.5100, 'District Hospital',        'Dr. Kavitha',    '+91-9000000007', 'deployed'),
('Red Cross Food Kit',          'food',      1000, 900, 17.3900, 78.4950, 'Red Cross Center',         'Coordinator',    '+91-9000000008', 'available');
