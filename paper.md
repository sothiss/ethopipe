---
title: 'EthoPipe: An Open-Science Deterministic ETL Pipeline for Applied Canine Ethology and Physiological Telemetry'
tags:
  - Python
  - canine ethology
  - Darwin Core
  - veterinary informatics
  - ETL pipeline
  - FAIR data
authors:
  - name: Alice Severi Gonçalves
    orcid: 0009-0003-0048-8982
    corresponding: true
    affiliation: 1
affiliations:
  - name: Independent Researcher, Brazil
    index: 1
date: 31 December 2026
bibliography: paper.bib
---

# Summary

`EthoPipe` is a lightweight, pure-Python extract-transform-load (ETL) and validation pipeline designed for applied canine ethology and veterinary physiological telemetry. Rather than relying on unconstrained free-text logs or conversational assistants, `EthoPipe` provides a deterministic ingestion boundary backed by Pydantic v2 strict type enforcement (`ConfigDict(strict=True)`), veterinary physiological range clamping, anthropomorphic term filtering, and native mapping to international biodiversity informatics standards. Validated observational events—pairing physical motor syllables with concurrent vital signs and cortisol biomarkers—are exported as Darwin Core (`MeasurementOrFact`) payloads and persisted in a zero-dependency SQLite Kimball Star Schema (`dim_subject`, `dim_session`, `dim_time`, `fact_observation`, and `fact_dwc_measurement`) or exposed through a FastAPI service.

# Statement of Need

Applied canine behavior research frequently suffers from fragmented, unstandardized records collected across shelters, veterinary clinics, and behavioral laboratories. Unstructured handler notes often introduce subjective or anthropomorphic interpretations—such as attributing "guilt," "spite," or "stubbornness" to observable motor postures—which empirical work demonstrates reflect human expectations rather than verified canine internal states [@Horowitz2009]. Although standardized psychometric instruments such as C-BARQ improve owner-reported temperament scoring [@Hsu2003], real-time observational pipelines still lack automated schema enforcement that links behavioral ethograms to physiological sensor telemetry at the point of ingestion.

Simultaneously, the FAIR Guiding Principles for scientific data [@Wilkinson2016] and research software [@Barker2022] emphasize machine-actionable metadata, provenance, and open community standards. In biodiversity informatics, Darwin Core [@Wieczorek2012] and its Extended `MeasurementOrFact` pattern [@DePooter2017] provide a rigorous vocabulary for exchanging organism-level measurements. However, companion-animal behavioral studies rarely serialize observations into Darwin Core records or enforce biological plausibility bounds before persistence, allowing sensor dropouts, unit mismatches, and implausible vital signs to contaminate downstream analyses. `EthoPipe` bridges this gap by combining deterministic schema validation, veterinary bounds checking, and standards-compliant persistence in a compact single-maintainer codebase.

# State of the Field

Open-source behavioral research tools predominantly focus on event annotation or computer-vision kinematics. For example, BORIS [@Friard2016] excels at manual video/audio coding and ethogram logging, while DeepLabCut [@Mathis2018] provides markerless pose estimation from video frames using deep neural networks. `EthoPipe` is complementary rather than redundant to these upstream annotation and tracking tools: it occupies the downstream validation, physiological clamping, linguistic de-biasing, and Darwin Core serialization layer. Unlike general-purpose LLM wrappers or unconstrained database connectors, `EthoPipe` operates strictly as a deterministic ETL engine (clamping semantic parsing at temperature `0.0` with forced JSON Schema output) and enforces domain-specific veterinary constraints at both the Python application boundary and the relational database schema layer.

# Software Architecture and Implementation

`EthoPipe` is implemented in pure Python (`>= 3.11`) with a hard cap of eight direct runtime dependencies to preserve long-term solo-maintainer sustainability:

1. **Deterministic Semantic & Schema Layer (`src/pipeline/models.py`, `src/pipeline/parser.py`):** All observational models inherit Pydantic v2 `ConfigDict(strict=True)` to reject implicit type coercion (such as strings supplied for numeric vitals). Subjective anthropomorphic descriptors (e.g., `stubborn`, `angry`, `spiteful`, `guilty`) are actively stripped by the parser and rejected by field validators in favor of citable motor syllables (`BehaviorType` enum with $O(1)$ lookup). When semantic extraction is invoked, generation is locked to `temperature=0.0` and constrained to `model_json_schema()`.
2. **Evidence-Based Veterinary Physiological Clamps:** Vital inputs in `PhysioMeasurement` and `CanineObservation` are bounded against peer-reviewed veterinary reference intervals:
   - *Heart rate (`heart_rate_bpm`):* Strictly clamped to `30–250` BPM globally, with size-class bounds for resting `Toy` (`80–200` BPM) and `Giant` (`40–110` BPM) dogs reflecting documented bodyweight-heart rate scaling [@Hezzell2013].
   - *Respiration rate (`resp_rate_bpm`):* Clamped to `6–200` breaths/min, rejecting zero/apnea sensor dropouts while accommodating healthy sleeping/resting rates (`< 30` breaths/min) [@Rishniw2012] through active panting.
   - *Core body temperature (`body_temp_c`):* Clamped to `36.0–41.5` °C, enclosing clinical rectal reference intervals (`37.7–39.5` °C) [@Dorn2024] as well as exercise-induced hyperthermia.
   - *Cortisol (`cortisol_nmolL`):* Clamped to `0.0–1000.0` nmol/L, encompassing canine salivary cortisol meta-analytic ranges (`0–33.79` µg/dL, approximately `0–932` nmol/L) [@Cobb2016] and stimulated serum immunoassays.
3. **Darwin Core Mapping (`MeasurementOrFact`):** Calling `CanineObservation.to_dwc()` emits normalized `MeasurementOrFact` records containing `dwc:individualID`, ISO 8601 `dwc:eventDate`, `dwc:measurementType`, `dwc:measurementValue`, and `dwc:basisOfRecord`—explicitly distinguishing `HumanObservation` (behavioral syllables) from `MachineObservation` (physiological telemetry).
4. **Kimball Star Schema Persistence & API (`src/pipeline/storage.py`, `src/pipeline/api.py`):** `SQLiteStarSchemaAdapter` uses Python's standard-library `sqlite3` with `PRAGMA foreign_keys = ON` and database-level `CHECK` constraints mirroring all veterinary bounds. It deduplicates `dim_subject`, `dim_session`, and `dim_time` keys while persisting `fact_observation` and cascading `fact_dwc_measurement` rows. A FastAPI service exposes authenticated `/ingest` and `/agent/run` endpoints with optional local SQLite persistence (`ETHOPIPE_DB_PATH`).

# Quality Assurance and Open Science Compliance

`EthoPipe` is released under the MIT License and archived on Zenodo (`DOI: 10.5281/zenodo.21211371`). Automated quality gates include `ruff` formatting and linting, strict `mypy` static type checking across all source modules, a 35-test `pytest` and Hypothesis property-based fuzzing suite achieving 94% total code coverage (100% on `api.py` and `storage.py`), and an automated Solo Maintainer Guardrails audit enforcing pure-Python monoculture, dependency caps, and file cognitive limits (`< 600` lines per file).

# Acknowledgements

The author acknowledges the open-source Python, Pydantic, FastAPI, and Darwin Core communities whose standards and tooling make reproducible companion-animal research infrastructure possible.

# References
