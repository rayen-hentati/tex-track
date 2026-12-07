"""Flask REST API companion for the TexTrack Industry 4.0 supervision system."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, request

SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS magasin (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    qr_code TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS coupe (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    qr_code TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS produit_termine (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    qr_code TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS historique_actions_scan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code_produit TEXT NOT NULL,
    action TEXT NOT NULL,
    date_action TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS temps_travail (
    id_session INTEGER PRIMARY KEY AUTOINCREMENT,
    utilisateur TEXT NOT NULL,
    code_rfid TEXT NOT NULL,
    debut_session TEXT NOT NULL,
    fin_session TEXT NOT NULL,
    duree_session TEXT NOT NULL,
    jour TEXT NOT NULL,
    annee INTEGER NOT NULL,
    mois INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS capteurs_energie (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    node_id TEXT NOT NULL,
    temperature REAL,
    humidity REAL,
    ldr INTEGER,
    pir INTEGER,
    power_w REAL,
    rfid_uid TEXT,
    recorded_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


class TexTrackStore:
    """Database abstraction backed by SQLite (dev/tests) or MySQL (shop-floor production)."""

    def __init__(self, sqlite_path: str | Path | None = None) -> None:
        self.sqlite_path = str(sqlite_path or os.getenv("TEXTRACK_SQLITE_PATH") or "./textrack_local.db")
        self.use_mysql = bool(os.getenv("MYSQL_HOST") and not sqlite_path and not os.getenv("TEXTRACK_SQLITE_PATH"))
        self.backend_name = "mysql" if self.use_mysql else "sqlite"
        self._init_schema()

    def _connect(self) -> Any:
        if self.use_mysql:
            import mysql.connector  # type: ignore

            return mysql.connector.connect(
                host=os.environ["MYSQL_HOST"],
                port=int(os.getenv("MYSQL_PORT", "3306")),
                user=os.getenv("MYSQL_USER", "textrack"),
                password=os.getenv("MYSQL_PASSWORD", ""),
                database=os.getenv("MYSQL_DB", "textrack_systeme"),
            )
        conn = sqlite3.connect(self.sqlite_path)
        conn.row_factory = sqlite3.Row
        return conn

    @property
    def _ph(self) -> str:
        return "%s" if self.use_mysql else "?"

    def _init_schema(self) -> None:
        if self.use_mysql:
            return
        Path(self.sqlite_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(SQLITE_SCHEMA)

    def _fetch_all(self, conn: Any, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        cur = conn.cursor(dictionary=True) if self.use_mysql else conn.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
        return [dict(r) for r in rows]

    def get_stock(self) -> dict[str, Any]:
        with self._connect() as conn:
            magasin = self._fetch_all(conn, "SELECT qr_code, created_at FROM magasin ORDER BY id DESC")
            coupe = self._fetch_all(conn, "SELECT qr_code, created_at FROM coupe ORDER BY id DESC")
            finished = self._fetch_all(conn, "SELECT qr_code, created_at FROM produit_termine ORDER BY id DESC")
        return {
            "counts": {
                "magasin": len(magasin),
                "coupe": len(coupe),
                "produit_termine": len(finished),
            },
            "items": {"magasin": magasin, "coupe": coupe, "produit_termine": finished},
        }

    def scan_transition(self, qr_code: str, stage: str) -> tuple[bool, str]:
        p = self._ph
        code = qr_code.strip()
        if not code:
            return False, "qr_code is required"

        with self._connect() as conn:
            cur = conn.cursor()
            if stage == "magasin":
                existing = self._fetch_all(conn, f"SELECT id FROM magasin WHERE qr_code = {p}", (code,))
                if existing:
                    return False, "Item already registered in magasin"
                cur.execute(f"INSERT INTO magasin (qr_code) VALUES ({p})", (code,))
                cur.execute(
                    f"INSERT INTO historique_actions_scan (code_produit, action) VALUES ({p}, {p})",
                    (code, "Ajout magasin"),
                )
            elif stage == "coupe":
                existing = self._fetch_all(conn, f"SELECT id FROM magasin WHERE qr_code = {p}", (code,))
                if not existing:
                    return False, "Item not found in magasin"
                cur.execute(f"INSERT INTO coupe (qr_code) VALUES ({p})", (code,))
                cur.execute(f"DELETE FROM magasin WHERE qr_code = {p}", (code,))
                cur.execute(
                    f"INSERT INTO historique_actions_scan (code_produit, action) VALUES ({p}, {p})",
                    (code, "Passage en coupe"),
                )
            elif stage == "produit_termine":
                existing = self._fetch_all(conn, f"SELECT id FROM coupe WHERE qr_code = {p}", (code,))
                if not existing:
                    return False, "Item not found in coupe"
                cur.execute(f"INSERT INTO produit_termine (qr_code) VALUES ({p})", (code,))
                cur.execute(f"DELETE FROM coupe WHERE qr_code = {p}", (code,))
                cur.execute(
                    f"INSERT INTO historique_actions_scan (code_produit, action) VALUES ({p}, {p})",
                    (code, "Produit terminé"),
                )
            elif stage == "delete":
                for tbl in ("produit_termine", "coupe", "magasin"):
                    cur.execute(f"DELETE FROM {tbl} WHERE qr_code = {p}", (code,))
                cur.execute(
                    f"INSERT INTO historique_actions_scan (code_produit, action) VALUES ({p}, {p})",
                    (code, "Suppression produit"),
                )
            else:
                return False, f"Unsupported stage: {stage}"
            conn.commit()
        return True, f"{stage} processed for {code}"

    def list_traceability(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return self._fetch_all(
                conn,
                f"SELECT id, code_produit, action, date_action FROM historique_actions_scan ORDER BY id DESC LIMIT {self._ph}",
                (limit,),
            )

    def list_worktime(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return self._fetch_all(
                conn,
                f"SELECT id_session, utilisateur, code_rfid, debut_session, fin_session, duree_session, jour FROM temps_travail ORDER BY id_session DESC LIMIT {self._ph}",
                (limit,),
            )

    def record_telemetry(self, payload: dict[str, Any]) -> None:
        p = self._ph
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                f"INSERT INTO capteurs_energie (node_id, temperature, humidity, ldr, pir, power_w, rfid_uid) VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p})",
                (
                    str(payload.get("node_id", "esp32-line-01")),
                    payload.get("temp"),
                    payload.get("hum"),
                    payload.get("ldr"),
                    payload.get("pir"),
                    payload.get("power_w"),
                    payload.get("rfid"),
                ),
            )
            conn.commit()

    def list_telemetry(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return self._fetch_all(
                conn,
                f"SELECT id, node_id, temperature, humidity, ldr, pir, power_w, rfid_uid, recorded_at FROM capteurs_energie ORDER BY id DESC LIMIT {self._ph}",
                (limit,),
            )


def create_app(sqlite_path: str | Path | None = None) -> Flask:
    app = Flask(__name__)
    store = TexTrackStore(sqlite_path=sqlite_path)

    @app.get("/api/health")
    def health() -> Any:
        return jsonify({"status": "ok", "backend": store.backend_name})

    @app.get("/api/stock")
    def stock() -> Any:
        return jsonify(store.get_stock())

    @app.post("/api/scan")
    def scan() -> Any:
        body = request.get_json(silent=True) or {}
        ok, message = store.scan_transition(str(body.get("qr_code", "")), str(body.get("stage", "")))
        status = 200 if ok else 400
        return jsonify({"ok": ok, "message": message}), status

    @app.get("/api/traceability")
    def traceability() -> Any:
        limit = request.args.get("limit", default=50, type=int)
        return jsonify({"events": store.list_traceability(limit=limit)})

    @app.get("/api/worktime")
    def worktime() -> Any:
        limit = request.args.get("limit", default=50, type=int)
        return jsonify({"sessions": store.list_worktime(limit=limit)})

    @app.post("/api/telemetry")
    def post_telemetry() -> Any:
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return jsonify({"ok": False, "error": "JSON body required"}), 400
        store.record_telemetry(body)
        return jsonify({"ok": True}), 201

    @app.get("/api/telemetry")
    def get_telemetry() -> Any:
        limit = request.args.get("limit", default=50, type=int)
        return jsonify({"readings": store.list_telemetry(limit=limit)})

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
