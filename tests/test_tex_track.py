"""Verification suite for TexTrack sanitized flows, OpenCV scanner, and Flask API."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

from backend.app import create_app
from vision.capture import NO_CODE_MESSAGE, capture_from_file

ROOT = Path(__file__).resolve().parents[1]


def test_flows_json_sanitized_and_portable() -> None:
    raw = (ROOT / "flows.json").read_text(encoding="utf-8")
    nodes = json.loads(raw)
    assert isinstance(nodes, list) and len(nodes) > 50

    import re

    assert not re.search(r"sk-or-v1-[0-9a-fA-F]+", raw)
    assert not re.search(r"C:/Users/|C:\\\\camera", raw)
    for forbidden in ("Authorization\": \"Bearer sk-", "temps_travail.csv\".replace"):
        assert forbidden not in raw

    py_nodes = [n for n in nodes if n.get("type") == "pythonshell in"]
    assert len(py_nodes) == 4
    assert all(n.get("pyfile") == "./vision/capture.py" for n in py_nodes)
    assert not (ROOT / "flows_cred.json").exists()


def test_vision_capture_handles_blank_and_missing_files(tmp_path: Path) -> None:
    blank = np.full((120, 120, 3), 255, dtype=np.uint8)
    blank_path = tmp_path / "blank.png"
    cv2.imwrite(str(blank_path), blank)

    assert capture_from_file(blank_path) == NO_CODE_MESSAGE
    assert capture_from_file(tmp_path / "does_not_exist.png") == NO_CODE_MESSAGE

    proc = subprocess.run(
        [sys.executable, str(ROOT / "vision" / "capture.py"), "--image", str(blank_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert NO_CODE_MESSAGE in proc.stdout


def test_backend_scan_lifecycle_and_telemetry(tmp_path: Path) -> None:
    app = create_app(sqlite_path=tmp_path / "test_textrack.db")
    client = app.test_client()

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.get_json()["backend"] == "sqlite"

    for stage in ("magasin", "coupe", "produit_termine"):
        res = client.post("/api/scan", json={"qr_code": "ROLL-TX-042", "stage": stage})
        assert res.status_code == 200 and res.get_json()["ok"] is True

    stock = client.get("/api/stock").get_json()
    assert stock["counts"] == {"magasin": 0, "coupe": 0, "produit_termine": 1}

    events = client.get("/api/traceability").get_json()["events"]
    assert [e["action"] for e in events] == ["Produit terminé", "Passage en coupe", "Ajout magasin"]

    tel = client.post(
        "/api/telemetry",
        json={"node_id": "esp32-line-01", "temp": 24.5, "hum": 55.2, "ldr": 483, "pir": 1, "power_w": 1840.5, "rfid": "a3e7d2d"},
    )
    assert tel.status_code == 201
    readings = client.get("/api/telemetry").get_json()["readings"]
    assert len(readings) == 1
    assert readings[0]["rfid_uid"] == "a3e7d2d"
