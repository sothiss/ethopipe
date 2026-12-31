import json
from typing import Any

import pytest
from pydantic import ValidationError

from src.pipeline.models import BehaviorType, CanineObservation
from src.pipeline.parser import (
    DEFAULT_GEMINI_MODEL,
    DETERMINISTIC_TEMPERATURE,
    GEMINI_API_BASE_URL,
    build_gemini_generation_config,
    build_gemini_request_payload,
    extract_observation_with_gemini,
    parse_gemini_response,
)


def _valid_observation_dict() -> dict[str, Any]:
    return {
        "ObservationID": "obs-gemini-001",
        "SubjectID": "dog-gemini-42",
        "Timestamp_ISO8601": "2026-08-10T15:00:00Z",
        "Location": "Observation Room B",
        "Context/Session": "Dyadic play test; handler remained neutral.",
        "behaviors": [
            {
                "Behavior": "PlayBow",
                "Behav_Intensity": "High",
                "Additional_Notes": "Forelimbs lowered, tail relaxed.",
            }
        ],
        "physiology": {
            "HeartRate_BPM": 112,
            "RespRate_BPM": 24,
            "BodyTemp_C": 38.8,
            "Cortisol_nmolL": 165.0,
        },
        "DogSize": "Standard",
    }


def test_build_gemini_generation_config_defaults_and_clamp() -> None:
    cfg = build_gemini_generation_config()
    assert cfg["temperature"] == 0.0
    assert DETERMINISTIC_TEMPERATURE == 0.0
    assert cfg["responseMimeType"] == "application/json"
    assert cfg["responseJsonSchema"] == CanineObservation.model_json_schema()

    bad_temp = 0.2
    with pytest.raises(ValueError, match=r"0\.0"):
        build_gemini_generation_config(temperature=bad_temp)


def test_build_gemini_request_payload_validation() -> None:
    with pytest.raises(ValueError, match="empty"):
        build_gemini_request_payload("   \n\t ")

    payload = build_gemini_request_payload(
        "Canine performed play bow for 4 seconds; HR 112 BPM, RR 24, Temp 38.8 C."
    )
    assert "systemInstruction" in payload
    assert payload["contents"][0]["role"] == "user"
    assert (
        payload["generationConfig"]["responseJsonSchema"]
        == CanineObservation.model_json_schema()
    )
    assert payload["generationConfig"]["temperature"] == 0.0


def test_parse_gemini_response_envelope_and_fenced_json() -> None:
    obs_dict = _valid_observation_dict()
    obs_dict["behaviors"][0]["Additional_Notes"] = (
        "Dog appeared stubborn before lowering forelimbs."
    )

    envelope = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {"text": f"```json\n{json.dumps(obs_dict)}\n```"},
                    ]
                }
            }
        ]
    }
    obs = parse_gemini_response(envelope)
    assert isinstance(obs, CanineObservation)
    assert obs.observation_id == "obs-gemini-001"
    assert obs.behaviors[0].behavior == BehaviorType.PLAYBOW
    assert (
        obs.behaviors[0].additional_notes == "Dog appeared before lowering forelimbs."
    )

    direct_obs = parse_gemini_response(json.dumps(_valid_observation_dict()))
    assert direct_obs.physiology.heart_rate_bpm == 112


def test_parse_gemini_response_rejects_malformed_and_out_of_bounds() -> None:
    with pytest.raises(ValueError):
        parse_gemini_response("not valid json")

    with pytest.raises(ValueError):
        parse_gemini_response({"candidates": []})

    bad_hr = _valid_observation_dict()
    bad_hr["physiology"]["HeartRate_BPM"] = 280
    with pytest.raises(ValidationError):
        parse_gemini_response(json.dumps(bad_hr))

    bad_rr = _valid_observation_dict()
    bad_rr["physiology"]["RespRate_BPM"] = 0
    with pytest.raises(ValidationError):
        parse_gemini_response(json.dumps(bad_rr))


def test_extract_observation_with_gemini_mock_transport_and_key_check(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    with pytest.raises(ValueError, match="API key"):
        extract_observation_with_gemini("Dog sat quietly; HR 85 BPM.")

    captured: dict[str, Any] = {}

    def fake_transport(
        url: str, payload: dict[str, Any], timeout_s: float
    ) -> dict[str, Any]:
        captured["url"] = url
        captured["payload"] = payload
        captured["timeout_s"] = timeout_s
        return {
            "candidates": [
                {
                    "content": {
                        "parts": [{"text": json.dumps(_valid_observation_dict())}]
                    }
                }
            ]
        }

    obs = extract_observation_with_gemini(
        "Play bow observed; HR 112, RR 24, Temp 38.8 C, Cortisol 165 nmol/L.",
        transport=fake_transport,
    )
    assert captured["url"] == (
        f"{GEMINI_API_BASE_URL}/{DEFAULT_GEMINI_MODEL}:generateContent"
    )
    assert captured["payload"]["generationConfig"]["temperature"] == 0.0
    assert (
        captured["payload"]["generationConfig"]["responseJsonSchema"]
        == CanineObservation.model_json_schema()
    )
    assert captured["timeout_s"] == 30.0
    assert obs.subject_id == "dog-gemini-42"
