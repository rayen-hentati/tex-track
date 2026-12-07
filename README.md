<div align="center">

<img src="./assets/textrack-logo.png" alt="TexTrack — Smart Textile Supervision" width="320" />

# TexTrack — Industry 4.0 Smart Textile Supervision Platform

**Capstone PFE Project · FRACAMA SARL × ISET Radès**  
End-to-end shop-floor traceability, environmental & power monitoring, computer-vision QR/barcode scanning, RFID operator timekeeping, and conversational AI assistance for automotive textile production lines.

[![License: MIT](https://img.shields.io/badge/License-MIT-22D3EE?style=for-the-badge)](./LICENSE)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-10B981?style=for-the-badge&logo=python&logoColor=white)](./backend/app.py)
[![Node-RED](https://img.shields.io/badge/Node--RED-Flows-8F0000?style=for-the-badge&logo=nodered&logoColor=white)](./flows.json)
[![ESP32 IoT](https://img.shields.io/badge/ESP32-MQTT_%2B_HTTP-EA580C?style=for-the-badge&logo=espressif&logoColor=white)](./firmware/esp32_textrack_node/esp32_textrack_node.ino)

</div>

---

## System Architecture

```mermaid
flowchart LR
    subgraph EDGE["Shop-Floor Edge Node (ESP32)"]
        S1["MFRC522 RFID\nOperator Badge"]
        S2["PZEM-004T\nAC Power & Energy"]
        S3["DHT22 + PIR + LDR\nClimate & Presence"]
        S1 & S2 & S3 --> ESP["ESP32 Firmware\nJSON Telemetry"]
    end

    subgraph VISION["Vision Station"]
        CAM["USB Camera"] --> PY["vision/capture.py\nOpenCV QR / Barcode"]
    end

    subgraph ORCH["Supervision & Orchestration"]
        NR["Node-RED Dashboard\nflows.json (MQTT / HTTP / UI)"]
        API["Flask REST API\nbackend/app.py"]
        AI["AI Operator Assistant\nOpenRouter API (env key)"]
    end

    subgraph DATA["Persistence"]
        DB["MySQL / SQLite\nmagasin · coupe · produit_termine\nhistorique_actions_scan · temps_travail"]
    end

    ESP -- "MQTT textrack/telemetry\nHTTP POST /capteurs" --> NR
    ESP --> API
    PY -- "pythonshell in" --> NR
    NR <--> DB
    API <--> DB
    NR <--> AI
```

---

## Repository Layout

```text
tex-track/
├── assets/
│   └── textrack-logo.png                # Project branding graphic
├── backend/
│   ├── app.py                           # Flask REST API (stock transitions, traceability, telemetry, worktime)
│   └── requirements.txt                 # Python backend & OpenCV dependencies
├── database/
│   └── schema.sql                       # MySQL 8 schema for all production stages & telemetry
├── firmware/
│   └── esp32_textrack_node/
│       ├── config.example.h             # Wi-Fi / MQTT / pin configuration template
│       └── esp32_textrack_node.ino      # ESP32 MFRC522 + PZEM-004T + DHT22 + PIR + LDR firmware
├── tests/
│   └── test_tex_track.py                # Automated verification for flows.json, OpenCV scanner, & Flask API
├── vision/
│   └── capture.py                       # OpenCV QR & barcode decoder called by Node-RED
├── flows.json                           # Sanitized Node-RED 4-stage supervision & dashboard flow export
├── flows_cred.example.json              # Credential template (copy locally to gitignored flows_cred.json)
├── .env.example                         # Environment variable template (OPENROUTER_API_KEY, MySQL, MQTT)
└── package.json                         # Node-RED project manifest
```

---

## Core Modules & Workflow

1. **Multi-Stage Production Traceability (`magasin` → `coupe` → `produit_termine`)**
   - Operators scan fabric roll QR/barcodes via [`vision/capture.py`](./vision/capture.py) or `POST /api/scan`.
   - Every transition atomically updates stage inventory tables and logs an audit entry in `historique_actions_scan`.
2. **Real-Time Edge Telemetry (`ESP32` → `MQTT` / `HTTP /capteurs`)**
   - [`esp32_textrack_node.ino`](./firmware/esp32_textrack_node/esp32_textrack_node.ino) samples **MFRC522 RFID** badges, **PZEM-004T** energy meters, **DHT22** climate, **PIR** motion, and **LDR** light intensity.
3. **RFID Operator Timekeeping & CSV Reporting**
   - Tracks operator badge sessions in `temps_travail` with daily/monthly totals and exports reports to `./exports/temps_travail.csv`.
4. **Role-Gated Node-RED Dashboard & AI Assistant**
   - Separates Operator (`Accueil`, `Gestion de stock`, `Assistant IA`) and Admin (`Temps de travail`, `Consommation d'énergie`) tabs, with `OPENROUTER_API_KEY` read cleanly from Node-RED environment variables.

---

## Hardware Bill of Materials

| Component | Interface | Role |
|---|---|---|
| **ESP32 DevKit v1** | Wi-Fi + SPI + UART + GPIO | Shop-floor sensor acquisition & MQTT/HTTP uplink |
| **MFRC522** | SPI | Operator & batch RFID identification |
| **PZEM-004T v3.0** | UART | Real-time AC voltage, current & power (W) metering |
| **DHT22** | Single-wire GPIO | Workshop ambient temperature & humidity |
| **HC-SR501 PIR & LDR** | Digital GPIO / ADC | Zone occupancy & lighting telemetry |
| **USB Camera** | UVC / OpenCV | Roll & finished-lot QR / barcode capture |

---

## Quick Start & Testing

### 1. Run Python API & Automated Tests (Local SQLite mode)

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt pytest
pytest -v
```

Start the Flask companion API locally:

```powershell
$env:TEXTRACK_SQLITE_PATH = ".\textrack_local.db"
python -m backend.app
```

### 2. Run Node-RED Flows with MySQL

1. Provision MySQL using [`database/schema.sql`](./database/schema.sql).
2. Copy `.env.example` → `.env` and `flows_cred.example.json` → `flows_cred.json` and set your `OPENROUTER_API_KEY` and MySQL credentials.
3. Launch Node-RED in the repository root (`node-red -u .`).

---

## Author

**Rayen El Hentati** — Industrial Computer Engineering (GII) · ENET'Com Sfax · [3D Portfolio](https://rayenhentati-portfolio.vercel.app)
