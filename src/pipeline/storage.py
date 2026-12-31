"""Localized Kimball Star Schema storage adapter backed by Python stdlib sqlite3."""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from src.pipeline.models import CanineObservation, MeasurementOrFact

_DDL_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS dim_subject (
        subject_key INTEGER PRIMARY KEY AUTOINCREMENT,
        subject_id TEXT NOT NULL UNIQUE,
        dog_size TEXT CHECK (
            dog_size IN ('Toy', 'Giant', 'Standard') OR dog_size IS NULL
        ),
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS dim_session (
        session_key INTEGER PRIMARY KEY AUTOINCREMENT,
        location TEXT NOT NULL DEFAULT '',
        context_session TEXT NOT NULL DEFAULT '',
        UNIQUE(location, context_session)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS dim_time (
        time_key INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp_iso TEXT NOT NULL UNIQUE,
        obs_date TEXT NOT NULL,
        obs_hour INTEGER NOT NULL CHECK (obs_hour BETWEEN 0 AND 23),
        day_of_week INTEGER NOT NULL CHECK (day_of_week BETWEEN 0 AND 6)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS fact_observation (
        observation_id TEXT PRIMARY KEY,
        subject_key INTEGER NOT NULL REFERENCES dim_subject(subject_key),
        session_key INTEGER NOT NULL REFERENCES dim_session(session_key),
        time_key INTEGER NOT NULL REFERENCES dim_time(time_key),
        heart_rate_bpm INTEGER NOT NULL CHECK (heart_rate_bpm BETWEEN 30 AND 250),
        resp_rate_bpm INTEGER NOT NULL CHECK (resp_rate_bpm BETWEEN 6 AND 200),
        body_temp_c REAL NOT NULL CHECK (body_temp_c BETWEEN 36.0 AND 41.5),
        cortisol_nmol_l REAL NOT NULL CHECK (cortisol_nmol_l BETWEEN 0.0 AND 1000.0),
        other_biomarkers_json TEXT,
        ingested_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS fact_dwc_measurement (
        measurement_key INTEGER PRIMARY KEY AUTOINCREMENT,
        observation_id TEXT NOT NULL REFERENCES fact_observation(observation_id)
            ON DELETE CASCADE,
        subject_key INTEGER NOT NULL REFERENCES dim_subject(subject_key),
        time_key INTEGER NOT NULL REFERENCES dim_time(time_key),
        dwc_individual_id TEXT NOT NULL,
        dwc_event_date TEXT NOT NULL,
        dwc_measurement_type TEXT NOT NULL,
        dwc_measurement_value TEXT NOT NULL,
        dwc_basis_of_record TEXT NOT NULL CHECK (
            dwc_basis_of_record IN ('HumanObservation', 'MachineObservation')
        ),
        behavior_start_iso TEXT,
        behavior_end_iso TEXT,
        additional_notes TEXT
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_fact_obs_subject ON fact_observation(subject_key)",
    "CREATE INDEX IF NOT EXISTS idx_fact_obs_time ON fact_observation(time_key)",
    "CREATE INDEX IF NOT EXISTS idx_fact_dwc_obs "
    "ON fact_dwc_measurement(observation_id)",
    "CREATE INDEX IF NOT EXISTS idx_fact_dwc_ind "
    "ON fact_dwc_measurement(dwc_individual_id)",
    "CREATE INDEX IF NOT EXISTS idx_fact_dwc_type "
    "ON fact_dwc_measurement(dwc_measurement_type)",
)

_STAR_TABLES: tuple[str, ...] = (
    "dim_subject",
    "dim_session",
    "dim_time",
    "fact_observation",
    "fact_dwc_measurement",
)


class DuplicateObservationError(ValueError):
    """Raised when attempting to insert an observation_id that already exists."""


class SQLiteStarSchemaAdapter:
    """Thread-safe pure-Python SQLite storage adapter using a Kimball Star Schema."""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self._db_path = str(db_path)
        if self._db_path != ":memory:" and not self._db_path.startswith("file:"):
            Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._lock = threading.Lock()
        self.initialize()

    def __enter__(self) -> SQLiteStarSchemaAdapter:
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        with self._lock:
            self._conn.close()

    def initialize(self) -> None:
        """Create Star Schema dimension, fact, and index structures if absent."""
        with self._lock, self._conn:
            for stmt in _DDL_STATEMENTS:
                self._conn.execute(stmt)

    def _upsert_subject(
        self, subject_id: str, dog_size: str | None, created_at: str
    ) -> int:
        self._conn.execute(
            """
            INSERT INTO dim_subject (subject_id, dog_size, created_at)
            VALUES (?, ?, ?)
            ON CONFLICT(subject_id) DO UPDATE SET
                dog_size = COALESCE(excluded.dog_size, dim_subject.dog_size)
            """,
            (subject_id, dog_size, created_at),
        )
        row = self._conn.execute(
            "SELECT subject_key FROM dim_subject WHERE subject_id = ?",
            (subject_id,),
        ).fetchone()
        assert row is not None
        return int(row["subject_key"])

    def _upsert_session(self, location: str | None, context_session: str | None) -> int:
        loc = location or ""
        ctx = context_session or ""
        self._conn.execute(
            """
            INSERT INTO dim_session (location, context_session)
            VALUES (?, ?)
            ON CONFLICT(location, context_session) DO NOTHING
            """,
            (loc, ctx),
        )
        row = self._conn.execute(
            """
            SELECT session_key FROM dim_session
            WHERE location = ? AND context_session = ?
            """,
            (loc, ctx),
        ).fetchone()
        assert row is not None
        return int(row["session_key"])

    def _upsert_time(self, timestamp: datetime) -> int:
        ts_utc = (
            timestamp.astimezone(UTC)
            if timestamp.tzinfo is not None
            else timestamp.replace(tzinfo=UTC)
        )
        ts_iso = ts_utc.isoformat()
        obs_date = ts_utc.date().isoformat()
        obs_hour = ts_utc.hour
        day_of_week = ts_utc.weekday()

        self._conn.execute(
            """
            INSERT INTO dim_time (timestamp_iso, obs_date, obs_hour, day_of_week)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(timestamp_iso) DO NOTHING
            """,
            (ts_iso, obs_date, obs_hour, day_of_week),
        )
        row = self._conn.execute(
            "SELECT time_key FROM dim_time WHERE timestamp_iso = ?",
            (ts_iso,),
        ).fetchone()
        assert row is not None
        return int(row["time_key"])

    def save_observation(
        self, observation: CanineObservation, *, upsert: bool = False
    ) -> int:
        """Persist a validated CanineObservation into the Kimball Star Schema.

        Returns the number of Darwin Core MeasurementOrFact rows written.
        """
        if not isinstance(observation, CanineObservation):
            raise TypeError(
                "observation must be a validated CanineObservation instance"
            )

        now_iso = datetime.now(UTC).isoformat()
        dwc_records = observation.to_dwc()
        behavior_count = len(observation.behaviors)
        biomarkers_json = (
            json.dumps(observation.physiology.other_biomarkers, sort_keys=True)
            if observation.physiology.other_biomarkers is not None
            else None
        )

        with self._lock, self._conn:
            existing = self._conn.execute(
                "SELECT 1 FROM fact_observation WHERE observation_id = ?",
                (observation.observation_id,),
            ).fetchone()
            if existing is not None:
                if not upsert:
                    raise DuplicateObservationError(
                        f"Observation '{observation.observation_id}' already exists."
                    )
                self._conn.execute(
                    "DELETE FROM fact_observation WHERE observation_id = ?",
                    (observation.observation_id,),
                )

            subject_key = self._upsert_subject(
                observation.subject_id, observation.dog_size, now_iso
            )
            session_key = self._upsert_session(
                observation.location, observation.context_session
            )
            time_key = self._upsert_time(observation.timestamp)

            phys = observation.physiology
            self._conn.execute(
                """
                INSERT INTO fact_observation (
                    observation_id, subject_key, session_key, time_key,
                    heart_rate_bpm, resp_rate_bpm, body_temp_c, cortisol_nmol_l,
                    other_biomarkers_json, ingested_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    observation.observation_id,
                    subject_key,
                    session_key,
                    time_key,
                    phys.heart_rate_bpm,
                    phys.resp_rate_bpm,
                    phys.body_temp_c,
                    phys.cortisol_nmolL,
                    biomarkers_json,
                    now_iso,
                ),
            )

            dwc_rows: list[tuple[Any, ...]] = []
            for idx, rec in enumerate(dwc_records):
                if idx < behavior_count:
                    beh = observation.behaviors[idx]
                    start_iso = beh.start_time.isoformat() if beh.start_time else None
                    end_iso = beh.end_time.isoformat() if beh.end_time else None
                    notes = beh.additional_notes
                else:
                    start_iso = None
                    end_iso = None
                    notes = None

                dwc_rows.append(
                    (
                        observation.observation_id,
                        subject_key,
                        time_key,
                        rec.individual_id,
                        rec.event_date,
                        rec.measurement_type,
                        rec.measurement_value,
                        rec.basis_of_record,
                        start_iso,
                        end_iso,
                        notes,
                    )
                )

            self._conn.executemany(
                """
                INSERT INTO fact_dwc_measurement (
                    observation_id, subject_key, time_key,
                    dwc_individual_id, dwc_event_date, dwc_measurement_type,
                    dwc_measurement_value, dwc_basis_of_record,
                    behavior_start_iso, behavior_end_iso, additional_notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                dwc_rows,
            )

        return len(dwc_rows)

    def get_observation(self, observation_id: str) -> dict[str, Any] | None:
        """Retrieve a joined Star Schema observation record and its DwC facts."""
        with self._lock:
            row = self._conn.execute(
                """
                SELECT
                    f.observation_id,
                    s.subject_id,
                    s.dog_size,
                    sess.location,
                    sess.context_session,
                    t.timestamp_iso,
                    f.heart_rate_bpm,
                    f.resp_rate_bpm,
                    f.body_temp_c,
                    f.cortisol_nmol_l,
                    f.other_biomarkers_json,
                    f.ingested_at
                FROM fact_observation f
                JOIN dim_subject s ON s.subject_key = f.subject_key
                JOIN dim_session sess ON sess.session_key = f.session_key
                JOIN dim_time t ON t.time_key = f.time_key
                WHERE f.observation_id = ?
                """,
                (observation_id,),
            ).fetchone()

            if row is None:
                return None

            dwc_rows = self._conn.execute(
                """
                SELECT
                    dwc_individual_id,
                    dwc_event_date,
                    dwc_measurement_type,
                    dwc_measurement_value,
                    dwc_basis_of_record,
                    behavior_start_iso,
                    behavior_end_iso,
                    additional_notes
                FROM fact_dwc_measurement
                WHERE observation_id = ?
                ORDER BY measurement_key ASC
                """,
                (observation_id,),
            ).fetchall()

        other_biomarkers = (
            json.loads(row["other_biomarkers_json"])
            if row["other_biomarkers_json"] is not None
            else None
        )

        return {
            "observation_id": row["observation_id"],
            "subject_id": row["subject_id"],
            "dog_size": row["dog_size"],
            "location": row["location"] or None,
            "context_session": row["context_session"] or None,
            "timestamp_iso": row["timestamp_iso"],
            "heart_rate_bpm": row["heart_rate_bpm"],
            "resp_rate_bpm": row["resp_rate_bpm"],
            "body_temp_c": row["body_temp_c"],
            "cortisol_nmolL": row["cortisol_nmol_l"],
            "other_biomarkers": other_biomarkers,
            "ingested_at": row["ingested_at"],
            "dwc_measurements": [dict(d) for d in dwc_rows],
        }

    def export_dwc_records(
        self, subject_id: str | None = None
    ) -> list[MeasurementOrFact]:
        """Export persisted observations as Darwin Core MeasurementOrFact models."""
        query = """
            SELECT
                dwc_individual_id,
                dwc_event_date,
                dwc_measurement_type,
                dwc_measurement_value,
                dwc_basis_of_record
            FROM fact_dwc_measurement
        """
        params: tuple[Any, ...] = ()
        if subject_id is not None:
            query += " WHERE dwc_individual_id = ?"
            params = (subject_id,)
        query += " ORDER BY measurement_key ASC"

        with self._lock:
            rows = self._conn.execute(query, params).fetchall()

        return [
            MeasurementOrFact(
                individual_id=row["dwc_individual_id"],
                event_date=row["dwc_event_date"],
                measurement_type=row["dwc_measurement_type"],
                measurement_value=row["dwc_measurement_value"],
                basis_of_record=row["dwc_basis_of_record"],
            )
            for row in rows
        ]

    def count_records(self) -> dict[str, int]:
        """Return row counts for every Star Schema table."""
        counts: dict[str, int] = {}
        with self._lock:
            for table in _STAR_TABLES:
                row = self._conn.execute(
                    f"SELECT COUNT(*) AS cnt FROM {table}"
                ).fetchone()
                counts[table] = int(row["cnt"]) if row is not None else 0
        return counts
