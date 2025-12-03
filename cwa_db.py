"""SQLite helper for storing CWA observations and forecasts.

Creates `data.db` by default in the project directory. Uses simple UNIQUE
constraints to avoid duplicate inserts of the same station/time or
location/day.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from typing import Any, Dict, List, Optional

DEFAULT_DB = "data.db"


def init_db(db_path: str = DEFAULT_DB) -> None:
    with closing(sqlite3.connect(db_path)) as conn:
        cur = conn.cursor()
        cur.execute(
            """
        CREATE TABLE IF NOT EXISTS stations_obs (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          stationName TEXT,
          obsTime TEXT,
          temperature REAL,
          lat REAL,
          lon REAL,
          raw TEXT,
          created_at TEXT DEFAULT (datetime('now')),
          UNIQUE(stationName, obsTime)
        )
        """
        )
        cur.execute("CREATE INDEX IF NOT EXISTS idx_station_time ON stations_obs(stationName, obsTime)")

        cur.execute(
            """
        CREATE TABLE IF NOT EXISTS forecasts (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          locationName TEXT,
          day_label TEXT,
          max REAL,
          min REAL,
          raw TEXT,
          created_at TEXT DEFAULT (datetime('now')),
          UNIQUE(locationName, day_label)
        )
        """
        )
        cur.execute("CREATE INDEX IF NOT EXISTS idx_forecast_locday ON forecasts(locationName, day_label)")

        conn.commit()


def insert_station_observation(db_path: str, rec: Dict[str, Any]) -> None:
    raw_text = json.dumps(rec.get("raw", {}), ensure_ascii=False)
    with closing(sqlite3.connect(db_path)) as conn:
        cur = conn.cursor()
        cur.execute(
            """
        INSERT OR IGNORE INTO stations_obs (stationName, obsTime, temperature, lat, lon, raw)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
            (
                rec.get("stationName"),
                rec.get("obsTime"),
                rec.get("temperature"),
                rec.get("lat"),
                rec.get("lon"),
                raw_text,
            ),
        )
        conn.commit()


def insert_forecast_record(db_path: str, location: str, day_label: str, maxv: Optional[float], minv: Optional[float], raw: Optional[Dict] = None) -> None:
    raw_text = json.dumps(raw or {}, ensure_ascii=False)
    with closing(sqlite3.connect(db_path)) as conn:
        cur = conn.cursor()
        cur.execute(
            """
        INSERT OR IGNORE INTO forecasts (locationName, day_label, max, min, raw)
        VALUES (?, ?, ?, ?, ?)
        """,
            (location, day_label, maxv, minv, raw_text),
        )
        conn.commit()


def get_recent_observations(db_path: str = DEFAULT_DB, limit: int = 200) -> List[Dict[str, Any]]:
    with closing(sqlite3.connect(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute("SELECT * FROM stations_obs ORDER BY created_at DESC LIMIT ?", (limit,))
        rows = cur.fetchall()
        return [dict(r) for r in rows]


def get_forecasts(db_path: str = DEFAULT_DB, limit: int = 200) -> List[Dict[str, Any]]:
    with closing(sqlite3.connect(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute("SELECT * FROM forecasts ORDER BY created_at DESC LIMIT ?", (limit,))
        rows = cur.fetchall()
        return [dict(r) for r in rows]
