# BioTwin AI — Implementation Tasks

## Phase 1: Planning & Environment
- [x] Inspect workspace and verify Python version (`Python 3.13.2`)
- [x] Create `PROJECT_PLAN.md`
- [x] Create `ARCHITECTURE.md`
- [x] Create `TASKS.md`
- [x] Check installed packages and install missing dependencies (`pymupdf`, `psycopg2-binary`)
- [x] Create `requirements.txt`, `.gitignore`, `.env.example`, `.streamlit/config.toml`

## Phase 2: Database, Auth & Demo Data
- [x] Implement `src/config.py` (secrets, env vars, app constants)
- [x] Implement `src/database/engine.py` and `src/database/models.py` (10 tables)
- [x] Implement `src/auth/security.py` (PBKDF2 hashing, auth, consent verification)
- [x] Implement `src/database/repository.py` (user-isolated CRUD, export, deletion)
- [x] Implement `src/database/seed_demo.py` (synthetic `DEMO DATA` seeder)
- [x] Test database models, auth, and user isolation

## Phase 3: Health Records Ingestion
- [x] Implement `src/ingestion/validator.py` (file type/size, date/value validation)
- [x] Implement `src/ingestion/normalizer.py` (unit normalization, reference range preservation)
- [x] Implement `src/ingestion/parser.py` (PyMuPDF PDF & CSV extraction for 9 biomarkers)
- [x] Test PDF/CSV extraction, normalization, and uncertain-item confirmation flow

## Phase 4: 3D Digital Twin & Organ Registry
- [x] Implement `src/twin3d/organ_registry.py` (7 organ systems & biomarker mappings)
- [x] Implement `src/twin3d/plotly_twin.py` (interactive 3D human & selectable organ meshes)
- [x] Implement `src/twin3d/threejs_viewer.py` (optional GLB viewer with Plotly fallback)
- [x] Test organ registry and 3D figure generation

## Phase 5: Multi-Agent Gemini AI System
- [x] Implement `src/agents/schemas.py` (Pydantic v2 structured schemas)
- [x] Implement `src/agents/gemini_client.py` (Gemini API + safe missing-key fallback)
- [x] Implement `src/agents/specialized.py` (7 specialized agents)
- [x] Implement `src/agents/orchestrator.py` (routing, evidence/uncertainty check, safety guard)
- [x] Test AI orchestrator with deterministic fallback and safety checks

## Phase 6: Analytics, Time Machine & 7-Page UI
- [x] Implement `src/analytics/time_machine.py` (two-date comparison & organ delta mapping)
- [x] Implement `src/analytics/simulator.py` (illustrative What-If wellness simulator)
- [x] Implement `src/ui/theme.py` and `src/ui/components.py`
- [x] Implement `app.py` with native multipage navigation and auth/consent gate
- [x] Implement all 7 pages:
  - [x] `pages/1_BioTwin_Dashboard.py`
  - [x] `pages/2_3D_Digital_Twin.py`
  - [x] `pages/3_Health_Records.py`
  - [x] `pages/4_AI_Health_Agents.py`
  - [x] `pages/5_Healthspan_Analytics.py`
  - [x] `pages/6_BioTwin_Time_Machine.py`
  - [x] `pages/7_Privacy_Center.py`

## Phase 7: Verification & Deployment Prep
- [x] Run full `pytest` suite (14 passed)
- [x] Verify `app.py` via Streamlit `AppTest`
- [x] Write `README.md` with Streamlit Community Cloud deployment & secrets instructions
