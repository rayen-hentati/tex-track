-- TexTrack Industry 4.0 Smart Textile Supervision Schema (MySQL 8+)
CREATE DATABASE IF NOT EXISTS textrack_systeme CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE textrack_systeme;

-- 1. Raw material / roll inventory stage
CREATE TABLE IF NOT EXISTS magasin (
    id INT AUTO_INCREMENT PRIMARY KEY,
    qr_code VARCHAR(128) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Cutting line stage
CREATE TABLE IF NOT EXISTS coupe (
    id INT AUTO_INCREMENT PRIMARY KEY,
    qr_code VARCHAR(128) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Finished product stage
CREATE TABLE IF NOT EXISTS produit_termine (
    id INT AUTO_INCREMENT PRIMARY KEY,
    qr_code VARCHAR(128) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. Full QR/Barcode traceability audit log
CREATE TABLE IF NOT EXISTS historique_actions_scan (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code_produit VARCHAR(128) NOT NULL,
    action VARCHAR(64) NOT NULL,
    date_action DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 5. Operator RFID shift & worktime sessions
CREATE TABLE IF NOT EXISTS temps_travail (
    id_session INT AUTO_INCREMENT PRIMARY KEY,
    utilisateur VARCHAR(120) NOT NULL,
    code_rfid VARCHAR(64) NOT NULL,
    debut_session DATETIME NOT NULL,
    fin_session DATETIME NOT NULL,
    duree_session TIME NOT NULL,
    jour DATE NOT NULL,
    annee INT NOT NULL,
    mois INT NOT NULL
);

-- 6. Dashboard authentication accounts (store password hashes in production)
CREATE TABLE IF NOT EXISTS utilisateurs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nom VARCHAR(120) NOT NULL,
    email VARCHAR(190) NOT NULL UNIQUE,
    mot_de_passe VARCHAR(255) NOT NULL,
    role ENUM('admin', 'operateur') NOT NULL DEFAULT 'operateur',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 7. ESP32 edge environmental & power telemetry
CREATE TABLE IF NOT EXISTS capteurs_energie (
    id INT AUTO_INCREMENT PRIMARY KEY,
    node_id VARCHAR(64) NOT NULL,
    temperature FLOAT NULL,
    humidity FLOAT NULL,
    ldr INT NULL,
    pir TINYINT(1) NULL,
    power_w FLOAT NULL,
    rfid_uid VARCHAR(64) NULL,
    recorded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
