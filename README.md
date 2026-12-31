# EthoPipe: An Open-Science ETL Pipeline for Applied Canine Ethology and Physiological Telemetry

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CI/CD Pipeline](https://github.com/sothiss/ethopipe/actions/workflows/ci.yml/badge.svg)](.github/workflows/ci.yml)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.21211371-blue)](https://doi.org/10.5281/zenodo.21211371)
[![ORCID iD](https://img.shields.io/badge/ORCID-0009--0003--0048--8982-green)](https://orcid.org/0009-0003-0048-8982)
[![Docs: GitBook](https://img.shields.io/badge/docs-GitBook-3884FF.svg?logo=gitbook&logoColor=white)](https://thetransparencyproject.gitbook.io/ethopipe)

An open-access biological informatics pipeline developed under **The Transparency Project** (`thetransparencyproject.me`).

---

## 🔬 1. Statement of Need & Scientific Purpose

Within applied animal behavior and canine ethology, researchers face a critical data bottleneck: ground-level field observations, shelter logs, and handler incident reports are heavily trapped within fragmented, qualitative, and highly subjective text narrative silos. Human observers frequently introduce significant inter-rater variance by projecting anthropomorphic storytelling or cultural functional interpretations onto animals (e.g., qualifying a canine subject's internal state as "angry," "guilty," or "stubborn" instead of documenting objective, observable physical motor sequences).

Because these qualitative data lack uniform formatting and objective operational baselines, they are mathematically unviable for population-scale continuous multi-center epidemiological studies, multi-way statistical models, or rigorous quantitative peer review. This systemic deficit in data engineering directly fuels a replication crisis across the companion animal welfare space.

EthoPipe resolves this crisis by introducing a programmatic digital gatekeeper. It operates as a Python-based Extract, Transform, Load (ETL) pipeline and web API that normalizes unstructured handler prose into deterministic, machine-readable datasets. Shifting the paradigm away from subjective storytelling, EthoPipe builds the standardized, population-scale data infrastructure necessary for veterinary behaviorists and epidemiologists to reliably extract verifiable statistical correlations between environmental interventions and objective behavioral or physiological outcomes.

---

## 🛠️ 2. Core Architecture & Technical Specifications

To enforce absolute reproducibility and data integrity, the pipeline completely decouples its semantic parsing from downstream evaluation and serialization layers across three operational phases:

[Qualitative Narrative] ──> [Gemini 3.5 Flash Parser] ──> [Strict Pydantic Validation] ──> [Darwin Core (DwC) Mapping]
(Messy Handler Notes)       (Clamped Temp: 0.0)         (Type Enforced Bounds)     (Global Data Interop)


1. **Semantic Parsing (Extract):** Ingests raw text strings utilizing the advanced `gemini-3.5-flash` architecture via `src/pipeline/parser.py`. By locking the model's generation temperature parameter strictly to absolute zero (`0.0`) and binding `CanineObservation.model_json_schema()` directly into Gemini's `responseJsonSchema` configuration, the model is stripped of creative expression. It functions strictly as a deterministic text-cleaning clerk, mapping qualitative human prose down to typed key-value records while leaving the context window immune to stochastic variance or hallucinations.
2. **Type Enforcement Matrix (Transform):** Intercepted arrays pass directly into localized Pydantic validation models configured with `ConfigDict(strict=True)` in `src/pipeline/models.py`. This engine acts as an unyielding filter that hardcodes biological and morphological constraints reconciled against peer-reviewed veterinary literature (including the *Merck Veterinary Manual* and PubMed studies)—such as restricting canine heart rates to `30–250 BPM`, respiratory rates to `6–200 BPM`, body temperatures to `36.0–41.5 °C`, and cortisol to `0.0–1000.0 nmol/L`. Any entries containing non-scientific designations, anthropomorphic terms, string typos, or out-of-bounds values are rejected at the gate.
3. **Biological Informatics Integration (Load):** Natively aligns verified internal variables with international **Darwin Core (DwC)** metadata schemas to maintain seamless interoperability with global biodiversity informatics platforms (such as GBIF and OBIS):
   * Internal subject identifiers map straight to `dwc:individualID`.
   * Temporal vectors utilize strict ISO 8601 formatting under `dwc:eventDate`.
   * Explicit behavioral categories assign to `dwc:measurementType` (e.g., `'play_bow'`, `'licking_of_lips'`, `'panting'`).
   * Categorical frequencies or durations assign to `dwc:measurementValue`.
   * Methodological classifications leverage `dwc:basisOfRecord`, cleanly segregating human visual coding logs (`HumanObservation`) from telemetry ingested directly from physical sensors (`MachineObservation`).

Finalized structures persist through the zero-dependency Python stdlib `sqlite3` Kimball **Star Schema** adapter (`src/pipeline/storage.py`)—enforcing database-level physiological `CHECK` constraints, `dim_subject`/`dim_session`/`dim_time` deduplication, and `MeasurementOrFact` round-trip export—with optional persistence on `POST /ingest` via `ETHOPIPE_DB_PATH`, ensuring clean dimensionality for statistical testing in Pandas or R.

---

## 🚀 3. Installation & Quickstart

### Prerequisites
- Python `>= 3.11`
- `uv` (recommended) or `pip`

### Installation

Clone the repository and install dependencies using `uv`:

```bash
git clone https://github.com/sothiss/ethopipe.git
cd ethopipe
uv sync
```

Alternatively, with `pip`:

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Quickstart

Run the FastAPI ingestion service locally:

```bash
uv run uvicorn src.pipeline.api:app --reload --port 8000
```

Validate a canine ethological observation payload:

```python
from datetime import datetime
from src.pipeline.models import (
    BehaviorObservation,
    BehaviorType,
    CanineObservation,
    PhysioMeasurement,
)

obs = CanineObservation(
    observation_id="obs-001",
    subject_id="canine-42",
    timestamp=datetime.now(),
    behaviors=[BehaviorObservation(behavior=BehaviorType.PLAYBOW)],
    physiology=PhysioMeasurement(
        heart_rate_bpm=95,
        resp_rate_bpm=22,
        body_temp_c=38.6,
        cortisol_nmolL=120.0,
    ),
)
print(obs.model_dump_json(indent=2))
```

Run the quality assurance suite:

```powershell
.\scripts\run_qa.ps1
```

---

## 🤖 4. Continuous Integration & Code Guardrails

To preserve code health and protect against dependency drift ("bit rot") over long-term research cycles, this repository enforces an automated Continuous Integration (CI) pipeline via GitHub Actions (`.github/workflows/ci.yml`) on pushes and pull requests to `main`:

1. **`quality-and-guardrails` (Python 3.12 + `uv sync --locked`):**
   * **Solo Maintainer Guardrails (`scripts/audit_maintainer_guardrails.py --strict`):** Enforces 100% pure Python monoculture, the `<= 8` runtime dependency budget, deterministic `uv.lock` consistency, and single-file cognitive limits (`< 600` lines).
   * **Code Quality & Open Science Standards (`scripts/verify_open_source_standards.py`):** Runs `Ruff` formatting and linting, `Mypy` strict static type checking, `Pytest` (`40/40` tests passing with `>= 85%` coverage) including Hypothesis adversarial boundary tests, Darwin Core / governance verification, and `uv audit` zero-CVE dependency scanning.

---

## 🎯 5. Workspace Roadmap

Development progress is tracked in `docs/PROJECT_STATE.md` and `CHANGELOG.md`. Tasks are sequenced to prioritize structural data ontology before scaling production endpoints:

### 📦 Milestone 1: Core Engine & Legal Foundations [Completed]
* [x] **Task 1:** Codify strict Pydantic validation schemas with `ConfigDict(strict=True)` in `src/pipeline/models.py` to handle type enforcement and biological baselines.
* [x] **Task 2:** Deploy a formal `LICENSE` (MIT) and `CITATION.cff` into the repository root to establish open-science legal and citation metadata.

### 🤖 Milestone 2: Automation, Persistence & v0.3.0 Release [Completed]
* [x] **Task 3:** Streamline GitHub Actions CI (`quality-and-guardrails`), GitHub Pages (`pages.yml`), and semantic release workflows (`release.yml`).
* [x] **Task 4:** Implement direct Gemini `responseJsonSchema` binding (`src/pipeline/parser.py`) locked to `temperature=0.0` and `CanineObservation` JSON Schema.
* [x] **Task 5:** Build the stdlib `sqlite3` Kimball Star Schema storage adapter (`src/pipeline/storage.py`), reconcile PubMed veterinary bounds, and draft the JOSS manuscript (`paper.md`, `paper.bib`).

### 🚀 Milestone 3: Dissemination & Production Scaling [Next]
* [ ] **Task 6:** Complete JOSS peer-review submission and Zenodo DOI indexing in biodiversity databases.
* [ ] **Task 7:** Harden Supabase PostgreSQL real-time replication endpoints and automate global Darwin Core Archive (`DwC-A`) export.

---

## 💰 6. Open-Science Infrastructure Grants (Sponsorship Tiers)

Maintaining an unfiltered, independent scientific data infrastructure demands active computational resources. Your financial support directly subsidizes the high-volume token throughput fees of advanced model parsing runs, serverless cloud backends, and live database persistence blocks required to keep this library universally accessible.

If you match our criteria or wish to support computational animal welfare, back our development footprint via the repository sidebar sponsor button across these three optimized tiers:

* 🥉 **Tier 1: Empirical Observer (`$5.00` / month):** Tailored for companion animal guardians, student ethologists, and civilian scientists. Grants read-only viewing permissions for live data tracking matrices and monthly *Research-in-Brief* digests decoding complex canine literature.
* 🥈 **Tier 2: Computational Ethologist (`$15.00` / month):** Tailored for independent developers, data scientists, and veterinary behavior technicians. Grants direct access to pre-built Python code snippets, JSON Schema modules, Pydantic templates, and an invite to our private Discord channel for prompt tuning.
* 🥇 **Tier 3: Principal Investigator (`$50.00` / month):** Tailored for academic researchers, institutional clinics, and enterprise AI architects. Grants production-ready Gemini system instructions, quarter-scale pipeline code-review audits, and custom data rule mapping to Darwin Core standards.

---

## 🪪 7. Academic Identity & Permanent Records

* **Principal Systems Architect:** Alice Severi Gonçalves
* **ORCID Persistent Scientific iD:** [0009-0003-0048-8982](https://orcid.org/0009-0003-0048-8982)
* **Archive Software Deposit (DOI):** [10.5281/zenodo.21211371](https://doi.org/10.5281/zenodo.21211371)
* **Live Informatics Directory:** [thetransparencyproject.me](https://thetransparencyproject.me)

### 💖 Official Documentation Sponsor
* **[GitBook](https://www.gitbook.com/) (Community Sponsorship Plan):** Official documentation partner powering our public technical specifications, schema directories, and open-science manuals. GitBook graciously provides infrastructure sponsorship, Git Sync continuous integration, and team compilation engines to ensure transparent, reproducible informatics for the scientific community.

### 🤝 Infrastructure Acknowledgements & Grants-in-Kind
This open-science research tool is made possible through infrastructure provisions and developer platform subsidies graciously supplied by the following organizations:
* **GitHub Education / Student Developer Pack:** Providing automated continuous integration pipeline allocations, containerized sandbox hosting boundaries, and environment protection configurations.
* **Google Cloud & Google Developers Program:** Subsidizing compute resource token allocations for advanced large language model parsing within Google AI Studio.
* **NVIDIA Developer Program:** Granting entry-level developer network access and compute engineering frameworks for future computer-vision analytical testing passes.

### 📝 Grounding Bibliography
1. **Broseghini, A., Lõoke, M., Guérineau, C., Marinelli, L., & Paolo Mongillo. (2024).** Ethogram of the predatory sequence of dogs (Canis familiaris). *Applied Animal Behaviour Science*, 279, 106402. [https://doi.org/10.1016/j.applanim.2024.106402](https://doi.org/10.1016/j.applanim.2024.106402)
2. **de Winkel, T., van der Steen, S., Enders-Slegers, M. J., Griffioen, R., Haverbeke, A., Groenewoud, D., & Hediger, K. (2024).** Observational behaviors and emotions to assess welfare of dogs: A systematic review. *Journal of Veterinary Behavior*, 72, 1-17. [https://doi.org/10.1016/j.jveb.2023.12.007](https://doi.org/10.1016/j.jveb.2023.12.007)
3. **Merck Veterinary Manual.** *Normal Physiological Values for Dogs.*
