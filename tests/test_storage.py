import sqlite3
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.pipeline.api import app
from src.pipeline.models import (
    BehaviorObservation,
    BehaviorType,
    CanineObservation,
    MeasurementOrFact,
    PhysioMeasurement,
)
from src.pipeline.storage import DuplicateObservationError, SQLiteStarSchemaAdapter


def _make_observation(
    *,
    observation_id: str = "obs-101",
    subject_id: str = "dog-alpha",
    timestamp: datetime | None = None,
    location: str | None = "Arena 1",
    context_session: str | None = "Social play dyad",
    dog_size: str | None = None,
    heart_rate_bpm: int = 110,
    behavior: BehaviorType = BehaviorType.PLAY_BOW,
    intensity: str | None = "High",
    additional_notes: str | None = "Tail relaxed, ears forward.",
) -> CanineObservation:
    ts = timestamp or datetime(2026, 7, 15, 14, 30, 0, tzinfo=UTC)
    return CanineObservation(
        observation_id=observation_id,
        subject_id=subject_id,
        timestamp=ts,
        location=location,
        context_session=context_session,
        dog_size=dog_size,  # type: ignore[arg-type]
        behaviors=[
            BehaviorObservation(
                behavior=behavior,
                intensity=intensity,
                start_time=ts,
                end_time=ts,
                additional_notes=additional_notes,
            )
        ],
        physiology=PhysioMeasurement(
            heart_rate_bpm=heart_rate_bpm,
            resp_rate_bpm=24,
            body_temp_c=38.6,
            cortisol_nmolL=142.5,
            other_biomarkers={"hrv_rmssd": 48.2},
        ),
    )


def test_schema_initialization_and_foreign_keys():
    with SQLiteStarSchemaAdapter(":memory:") as adapter:
        tables = {
            row["name"]
            for row in adapter._conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        assert {
            "dim_subject",
            "dim_session",
            "dim_time",
            "fact_observation",
            "fact_dwc_measurement",
        }.issubset(tables)

        fk_enabled = adapter._conn.execute("PRAGMA foreign_keys").fetchone()[0]
        assert fk_enabled == 1


def test_dimension_deduplication_and_dog_size_enrichment():
    ts = datetime(2026, 7, 15, 14, 30, 0, tzinfo=UTC)
    obs1 = _make_observation(
        observation_id="obs-1",
        subject_id="dog-001",
        timestamp=ts,
        location="Lab A",
        context_session="Baseline",
        dog_size=None,
    )
    obs2 = _make_observation(
        observation_id="obs-2",
        subject_id="dog-001",
        timestamp=ts,
        location="Lab A",
        context_session="Baseline",
        dog_size="Toy",
        heart_rate_bpm=125,
    )

    with SQLiteStarSchemaAdapter(":memory:") as adapter:
        adapter.save_observation(obs1)
        adapter.save_observation(obs2)

        counts = adapter.count_records()
        assert counts["dim_subject"] == 1
        assert counts["dim_session"] == 1
        assert counts["dim_time"] == 1
        assert counts["fact_observation"] == 2
        assert (
            counts["fact_dwc_measurement"] == 10
        )  # 5 per observation (1 behav + 4 phys)

        fetched = adapter.get_observation("obs-1")
        assert fetched is not None
        assert fetched["dog_size"] == "Toy"


def test_dwc_export_round_trip():
    obs = _make_observation(observation_id="obs-dwc", subject_id="dog-dwc")
    expected_dwc = obs.to_dwc()

    with SQLiteStarSchemaAdapter(":memory:") as adapter:
        adapter.save_observation(obs)
        exported = adapter.export_dwc_records(subject_id="dog-dwc")

        assert len(exported) == len(expected_dwc)
        assert all(isinstance(rec, MeasurementOrFact) for rec in exported)
        assert [
            (r.measurement_type, r.measurement_value, r.event_date, r.basis_of_record)
            for r in exported
        ] == [
            (r.measurement_type, r.measurement_value, r.event_date, r.basis_of_record)
            for r in expected_dwc
        ]

        human_rows = [r for r in exported if r.basis_of_record == "HumanObservation"]
        machine_rows = [
            r for r in exported if r.basis_of_record == "MachineObservation"
        ]
        assert len(human_rows) == 1
        assert len(machine_rows) == 4


def test_get_observation_returns_joined_payload_or_none():
    obs = _make_observation(
        observation_id="obs-fetch",
        subject_id="dog-fetch",
        dog_size="Giant",
        heart_rate_bpm=88,
    )

    with SQLiteStarSchemaAdapter(":memory:") as adapter:
        assert adapter.get_observation("missing-id") is None

        adapter.save_observation(obs)
        record = adapter.get_observation("obs-fetch")
        assert record is not None
        assert record["observation_id"] == "obs-fetch"
        assert record["subject_id"] == "dog-fetch"
        assert record["dog_size"] == "Giant"
        assert record["location"] == "Arena 1"
        assert record["context_session"] == "Social play dyad"
        assert record["heart_rate_bpm"] == 88
        assert record["other_biomarkers"] == {"hrv_rmssd": 48.2}
        assert len(record["dwc_measurements"]) == 5


def test_duplicate_observation_handling_and_upsert():
    obs = _make_observation(observation_id="obs-dup", heart_rate_bpm=95)
    obs_updated = _make_observation(
        observation_id="obs-dup",
        heart_rate_bpm=102,
        behavior=BehaviorType.SITTING,
        intensity="Low",
    )

    with SQLiteStarSchemaAdapter(":memory:") as adapter:
        adapter.save_observation(obs)

        with pytest.raises(DuplicateObservationError):
            adapter.save_observation(obs_updated)

        written = adapter.save_observation(obs_updated, upsert=True)
        assert written == 5
        counts = adapter.count_records()
        assert counts["fact_observation"] == 1
        assert counts["fact_dwc_measurement"] == 5

        fetched = adapter.get_observation("obs-dup")
        assert fetched is not None
        assert fetched["heart_rate_bpm"] == 102
        dwc = adapter.export_dwc_records()
        assert any(
            r.measurement_type == "Sitting" and r.measurement_value == "Low"
            for r in dwc
        )


def test_type_and_db_level_physiological_clamp_defense():
    obs = _make_observation(observation_id="obs-valid")

    with SQLiteStarSchemaAdapter(":memory:") as adapter:
        with pytest.raises(TypeError):
            adapter.save_observation({"ObservationID": "raw-dict"})  # type: ignore[arg-type]

        adapter.save_observation(obs)

        # Direct SQL bypassing Pydantic must still fail DB CHECK bounds [30, 250]
        with pytest.raises(sqlite3.IntegrityError):
            adapter._conn.execute(
                """
                INSERT INTO fact_observation (
                    observation_id, subject_key, session_key, time_key,
                    heart_rate_bpm, resp_rate_bpm, body_temp_c, cortisol_nmol_l,
                    other_biomarkers_json, ingested_at
                ) VALUES (
                    'bad-hr-high', 1, 1, 1, 280, 20, 38.5, 100.0,
                    NULL, '2026-07-15T14:30:00+00:00'
                )
                """
            )

        with pytest.raises(sqlite3.IntegrityError):
            adapter._conn.execute(
                """
                INSERT INTO fact_observation (
                    observation_id, subject_key, session_key, time_key,
                    heart_rate_bpm, resp_rate_bpm, body_temp_c, cortisol_nmol_l,
                    other_biomarkers_json, ingested_at
                ) VALUES (
                    'bad-hr-low', 1, 1, 1, 20, 20, 38.5, 100.0,
                    NULL, '2026-07-15T14:30:00+00:00'
                )
                """
            )

        with pytest.raises(sqlite3.IntegrityError):
            adapter._conn.execute(
                """
                INSERT INTO fact_observation (
                    observation_id, subject_key, session_key, time_key,
                    heart_rate_bpm, resp_rate_bpm, body_temp_c, cortisol_nmol_l,
                    other_biomarkers_json, ingested_at
                ) VALUES (
                    'bad-rr-zero', 1, 1, 1, 90, 0, 38.5, 100.0,
                    NULL, '2026-07-15T14:30:00+00:00'
                )
                """
            )

        with pytest.raises(sqlite3.IntegrityError):
            adapter._conn.execute(
                """
                INSERT INTO fact_observation (
                    observation_id, subject_key, session_key, time_key,
                    heart_rate_bpm, resp_rate_bpm, body_temp_c, cortisol_nmol_l,
                    other_biomarkers_json, ingested_at
                ) VALUES (
                    'bad-cortisol-high', 1, 1, 1, 90, 20, 38.5, 1050.0,
                    NULL, '2026-07-15T14:30:00+00:00'
                )
                """
            )

        with pytest.raises(sqlite3.IntegrityError):
            adapter._conn.execute(
                """
                INSERT INTO fact_dwc_measurement (
                    observation_id, subject_key, time_key,
                    dwc_individual_id, dwc_event_date, dwc_measurement_type,
                    dwc_measurement_value, dwc_basis_of_record
                ) VALUES (
                    'obs-valid', 1, 1, 'dog-alpha', '2026-07-15T14:30:00+00:00',
                    'bark', 'High', 'RobotGuess'
                )
                """
            )


def test_file_backed_persistence_across_connections():
    obs = _make_observation(observation_id="obs-disk", subject_id="dog-disk")

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_file = Path(tmpdir) / "ethopipe.db"

        with SQLiteStarSchemaAdapter(db_file) as adapter1:
            inserted = adapter1.save_observation(obs)
            assert inserted == 5

        with SQLiteStarSchemaAdapter(db_file) as adapter2:
            counts = adapter2.count_records()
            assert counts["fact_observation"] == 1
            assert counts["fact_dwc_measurement"] == 5
            fetched = adapter2.get_observation("obs-disk")
            assert fetched is not None
            assert fetched["subject_id"] == "dog-disk"


def test_api_ingest_optional_persistence(monkeypatch):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_file = Path(tmpdir) / "api_ingest.db"
        monkeypatch.setenv("API_USERNAME", "admin")
        monkeypatch.setenv("API_PASSWORD", "secret")
        monkeypatch.setenv("ETHOPIPE_DB_PATH", str(db_file))

        payload = {
            "ObservationID": "obs-api-001",
            "SubjectID": "dog-api-1",
            "Timestamp_ISO8601": "2026-07-05T12:00:00Z",
            "Location": "Lab A",
            "Context/Session": "Play session with familiar dog.",
            "behaviors": [
                {
                    "Behavior": "PlayBow",
                    "Behav_Intensity": "High",
                    "Additional_Notes": "Relaxed posture.",
                }
            ],
            "physiology": {
                "HeartRate_BPM": 95,
                "RespRate_BPM": 22,
                "BodyTemp_C": 38.7,
                "Cortisol_nmolL": 180.0,
            },
        }

        client = TestClient(app)
        resp1 = client.post("/ingest", json=payload, auth=("admin", "secret"))
        assert resp1.status_code == 200
        body1 = resp1.json()
        assert body1["status"] == "valid"
        assert body1["persisted_dwc_records"] == 5

        with SQLiteStarSchemaAdapter(db_file) as adapter:
            assert adapter.get_observation("obs-api-001") is not None

        resp2 = client.post("/ingest", json=payload, auth=("admin", "secret"))
        assert resp2.status_code == 409
