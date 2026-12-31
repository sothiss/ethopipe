# EthoPipe Project Goals & Active State

**Last Updated:** `2026-12-31 22:55:00Z`
**Current Phase:** Phase 4 (JOSS Publication, Zenodo Minting & Architectural Hardening)
**Active Focus:** Post-v0.3.0 Repository Audit, CI/Workflow Sanitization & Dependency Hygiene
**Active Branch:** `main` (`a65b58e` | Release: `v0.3.0`)

---

## 📍 Current Stopping Point & Where to Resume

### 📍 Where We Stopped
Completed `v0.3.0` release (`028c681`), direct Gemini `responseJsonSchema` validation binding (`src/pipeline/parser.py`), web portal `v0.3.0` upgrade (`index.html`, `ethopipe/`, `canidfold/`, `dispatches/`, `the-project/`), and post-push CI/dependency sanitization (fixed `pages.yml` missing chambers, `release.yml` pre-release ref bug, `dependabot.yml` `uv` ecosystem, `7/8` runtime deps, and `requirements.txt` sync; 40 tests passing).

### 🚀 Quick-Resume Action
Review sanitized local changes (`git diff`), update `JOURNEY.md` with the `v0.3.0` + web portal milestone, commit and push to `main`, then close superseded Dependabot PRs `#183`/`#184` and unmark `v0.3.0` pre-release flag if desired.

---

## 🎯 Project Goals Roadmap

### 1. Immediate Session Goals (Current Sprint)
- [x] Strict Solo Maintainer Audit verification (100% clean, 7/8 runtime deps)
- [x] Historical audit snapshot archiving in docs/audits/
- [x] State & Goals checkpointing workflow implementation
- [x] Localized storage adapter for Star Schema persistence (src/pipeline/storage.py)
- [x] PubMed literature audit & physiological bounds reconciliation
- [x] JOSS manuscript preparation (paper.md, paper.bib)
- [x] Direct Google AI Studio response schema validation binding (`src/pipeline/parser.py`)
- [x] Web portal `v0.3.0` upgrade & CI/dependency sanitization

### 2. Near-Term Goals (Next Milestones)
- [ ] Sync `JOURNEY.md` with `v0.3.0` release and web portal milestone
- [ ] Supabase PostgreSQL real-time replication endpoint hardening
- [ ] Automated end-to-end stress test for multi-dog ingestion

### 3. Long-Term Architectural Milestones
- [ ] Zenodo DOI citation indexing in biodiversity databases
- [ ] Global Darwin Core (DwC) Archive export automation
- [x] Deployment of The Transparency Project public telemetry portal (`thetransparencyproject.me`)

---

## 🛡️ Repository Invariants & Guardrails
- **Language Monoculture**: 100% Python (no Node, Rust, Go).
- **Dependency Budget**: Max 8 runtime packages (Currently 7/8).
- **Prohibited Daemons**: Zero external brokers (Redis, Celery).
- **Biological Bounds**: Canine HR clamped [30, 250] BPM.
- **Biodiversity Interop**: Darwin Core (`MeasurementOrFact`).
- **Test Baseline**: 40 tests passing with >= 85% coverage.

---
*Auto-generated and managed via `scripts/manage_project_state.py` and `scripts/state.ps1`.*
