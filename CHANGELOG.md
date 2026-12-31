# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed
- Upgraded all 4 portal pages (`index.html`, `ethopipe/index.html`, `the-project/index.html`, `dispatches/index.html`) to `v0.3.0`, replacing runtime `cdn.tailwindcss.com` with a shared native CSS-variable stylesheet (`assets/styles.css`) and vanilla JS controller (`assets/site.js`).
- Added mobile navigation drawers, `aria-label` + `:focus-visible` accessibility support, an interactive browser-based EthoPipe Validator & Darwin Core `MeasurementOrFact` sandbox, a Selected Instruments & Projects showcase (EthoPipe + CanidFold), and live DEV.to API + CoderLegion integration.

## [0.3.0] - 2026-12-31

### Added
- Localized Kimball Star Schema SQLite storage adapter (`src/pipeline/storage.py`) using Python stdlib `sqlite3` with zero external dependencies, enforcing DB-level veterinary physiological `CHECK` bounds (`[30, 250]` BPM), `dim_subject`/`dim_session`/`dim_time` deduplication, `fact_observation` & `fact_dwc_measurement` persistence, and `MeasurementOrFact` round-trip export (`feat(pipeline)`).
- Optional `ETHOPIPE_DB_PATH` persistence in `POST /ingest` (`src/pipeline/api.py`) returning `persisted_dwc_records` and `409 Conflict` on duplicate `ObservationID`.
- Storage and API persistence test suite (`tests/test_storage.py`) covering DDL constraints, dimension deduplication, Darwin Core round-trips, upsert semantics, and file-backed durability.
- JOSS manuscript draft (`paper.md`) and verified bibliography (`paper.bib`) with 12 OpenAlex/PubMed-verified references (`Wieczorek2012`, `DePooter2017`, `Wilkinson2016`, `Barker2022`, `Friard2016`, `Mathis2018`, `Horowitz2009`, `Hsu2003`, `Hezzell2013`, `Rishniw2012`, `Dorn2024`, `Cobb2016`).
- Direct Google AI Studio / Gemini response schema validation binding in `src/pipeline/parser.py` (`build_gemini_generation_config`, `build_gemini_request_payload`, `parse_gemini_response`, `extract_observation_with_gemini`) locked to `temperature=0.0` and `CanineObservation.model_json_schema()`, with unit tests in `tests/test_parser.py`.

### Changed
- Reconciled canine physiological clamp bounds across `src/pipeline/models.py`, `src/pipeline/storage.py`, `docs/VALIDATION.md`, and `docs/SCHEMA.md` against peer-reviewed PubMed literature (`resp_rate_bpm` `6–200`, `body_temp_c` `36.0–41.5 °C`, `cortisol_nmolL` `0.0–1000.0 nmol/L`).

### Security
- Upgraded transitive lockfile dependencies (`filelock` `4.2.1` → `4.7.0` and `opentelemetry-api` `1.45.1` → `1.46.2`) in `uv.lock` to resolve 31 known CVEs reported by `uv audit`.

## [0.2.0] - 2026-10-04

### Added
- Automated package release workflow (`.github/workflows/release.yml`) triggered on semantic tags (`v*.*.*`), building sdist/wheel distributions, generating SHA256 checksums, and creating GitHub Releases.
- Standardized GitHub Issue Forms (`.github/ISSUE_TEMPLATE/bug_report.yml`, `feature_request.yml`, `maintenance.yml`) with structured dropdowns and validation.
- Standardized Pull Request template (`.github/pull_request_template.md`) enforcing Solo Maintainer quality gates and track classifications (`bolt`, `sentinel`, `feature`, `refactor`, `maintainer`).
- Solo Maintainer Guardrails audit engine (`scripts/audit_maintainer_guardrails.py`) and JOSS / FAIR Open Science compliance verification engine (`scripts/verify_open_source_standards.py`).
- Automated multi-model context switching and agent handoff automation (`scripts/generate_agent_handoff.py`).
- Architectural Journey and AI reasoning history logging (`JOURNEY.md` and `scripts/manage_journey.py`).
- Grouped Dependabot updates (`.github/dependabot.yml`) for `pip` (`core-dependencies`, `dev-dependencies`) and `github-actions` to eliminate multi-PR alert fatigue.

### Changed
- Streamlined CI workflow (`.github/workflows/ci.yml`) by eliminating redundant test jobs, upgrading actions to `@v7`, and embedding automated Mypy type-checking and Solo Maintainer guardrail gates.
- Updated `actions/labeler` workflow to `@v5`.
- Updated GitHub Pages deployment workflow to use `actions/upload-pages-artifact@v3` and `actions/deploy-pages@v4`.
- Upgraded project dependencies and locked in deterministic `uv.lock`.

### Security
- Verified zero CVE vulnerabilities with `uv audit` across Python dependencies.
- Added strict Pydantic v2 input validation with canine physiological bounds clamping ([30, 250] BPM).

### Added
- Split GitHub CI workflow into separate status checks: `lint`, `tests`, and `schema-validation`.
- Updated `.gitignore` to block accidental commits of credentials and keys (`*.key`, `*.pem`, `secrets.*`, `credentials.*`).
- Configured `.github/CODEOWNERS` with rules mapping scientific-validity modules, schema specifications, and test fixtures to the lead developer.
- Created `CODE_OF_CONDUCT.md` in the repository root.
- Created `docs/ai-usage.md` documenting guidelines and disclosures for AI coding assistance.
- Created `docs/schema.md` detailing the ethological incident data models and constraints.
- Created `docs/validation.md` detailing strict validation parameters, veterinary physiological boundaries, and Darwin Core mapping.

## [0.1.0] - 2026-06-30

### Added
- Initial project structure for the early EthoPipe rebuild.
- Basic Pydantic models for `EthologicalIncident` validation.
- FastAPI ingestion endpoints with basic authentication.
- Initial test suite for models and ingestion endpoints.
