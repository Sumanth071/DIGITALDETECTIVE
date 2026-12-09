# Digital Detective
**AI-Orchestrated Framework for Multimodal OSINT-Based Media Authenticity Verification**

> *"Uncover the Truth Behind Every Digital Story."*

Digital Detective is a full-stack OSINT and AI-assisted media verification platform built to help journalists, researchers, investigators, and everyday users evaluate potentially misleading, manipulated, out-of-context, or AI-generated images and text.

---

## Academic Project Attribution

- **Project Title:** Digital Detective: An AI-Orchestrated Framework for Multimodal OSINT-Based Media Authenticity Verification.
- **Students:**
  - Swarna Haritha (`23481A05N2`)
  - V. Krishna Alekya (`23481A05P8`)
  - T. Reethi (`23481A05O4`)
- **Project Guide:** Mr. P. S. Ganesh Kumar, Assistant Professor | M.Tech (Ph.D.)

---

## Architecture & Tech Stack

### Frontend
- **React 18 + TypeScript + Vite**
- **Tailwind CSS + shadcn/ui-style primitives**
- **Lucide React**, **Recharts**, **Framer Motion**, **React Router**

### Backend
- **Python + FastAPI + Pydantic v2**
- **SQLAlchemy ORM + Alembic Migrations** (PostgreSQL production-ready, with SQLite local zero-config fallback)
- **JWT Authentication + bcrypt Password Hashing + Sliding-Window Rate Limiting**
- **ReportLab PDF Dossier Generation**

### Modular Orchestration Services (`backend/app/services/`)
1. `ImageMetadataService` — Real EXIF, PNG chunk, GPS DMS-to-decimal, and Error Level Analysis (ELA) forensics.
2. `ReverseImageSearchService` — Bing Visual Search & SerpApi Google Lens integration + context mismatch detection.
3. `GeoLocationService` — EXIF GPS reverse geocoding (OpenCage / OpenStreetMap Nominatim) + OpenAI Vision clue analysis.
4. `ImageAuthenticityService` — Sightengine GenAI, Hive Moderation, OpenAI Vision forensic review, and local metadata signature checks.
5. `TextAuthenticityService` — GPTZero, Sapling AI Detector, and OpenAI linguistic assessment (never treated as definitive proof of authorship).
6. `ClaimExtractionService` — Safe SSRF-protected article URL fetching, claim segmentation, and Tavily / Serper web source discovery.
7. `EvidenceSynthesisService` — Multimodal LLM/rule-based evidence synthesis separating detector scores from evidence confidence.

---

## Epistemic Integrity & Responsible AI Rules
- **No Fabricated Results:** When an external API key is missing, services report `unavailable` unless `DEMO_MODE=true` / demo fallback is enabled, in which case simulated outputs are explicitly badged **`DEMO DATA`**.
- **Context Mismatch vs. AI Generation:** Authentic photographs paired with false or outdated captions are classified as **Contextually Misleading**, not **Likely AI-Generated**.
- **No Arbitrary Score Averaging:** Overall evidence confidence is based on corroborated evidence and explicitly lists supporting, conflicting, and missing evidence.

---

## Installation & Local Execution

### 0. Quick Demo Run (1 Command)
Launch both backend and frontend automatically with zero manual setup:
- **Windows (PowerShell):**
  ```powershell
  .\start_demo.ps1
  ```
- **macOS / Linux:**
  ```bash
  chmod +x start_demo.sh && ./start_demo.sh
  ```
Once **http://127.0.0.1:5173/** opens, click **Quick Demo** on the Landing Page (or **1-Click Quick Demo Sign-In** on `/login`) to sign in automatically as `demo@digitaldetective.org` and test the built-in realistic forensic sample presets.

### 1. Configure Environment Variables
Copy `.env.example` to `.env` in the repository root and add any available API keys:
```bash
cp .env.example .env
```
Without external API keys, local EXIF/ELA forensics, authentication, PDF export, and labeled `DEMO DATA` adapters run out of the box.

### 2. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# Run database migrations
.\.venv\Scripts\python.exe -m alembic upgrade head
# Start FastAPI server
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

> **Note for Windows + Python 3.15:** If SQLAlchemy C-extension `.pyd` binaries are blocked by Application Control, install SQLAlchemy without binary wheels: `uv pip install --python .\.venv\Scripts\python.exe --no-binary sqlalchemy "sqlalchemy==2.0.44"`.

### 3. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Open **http://localhost:5173** in your browser. Vite automatically proxies `/api/*` requests to `http://127.0.0.1:8000`.

### 4. Generate Sample Test Images (Optional)
```powershell
backend\.venv\Scripts\python.exe sample_data\generate_samples.py
```

### 5. Docker Compose (PostgreSQL + Backend + Frontend)
```bash
docker compose up --build
```

---

## Running Unit & Integration Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

---

## API Endpoints Overview
- `POST /api/auth/register` — Register investigator account
- `POST /api/auth/login` — Authenticate and receive JWT
- `GET /api/auth/me` & `PATCH /api/auth/me` — Current investigator profile & settings
- `POST /api/analyze/image` & `GET /api/analyze/image/{id}` — Submit and inspect image verification pipeline
- `POST /api/analyze/text` & `GET /api/analyze/text/{id}` — Submit and inspect text/URL verification pipeline
- `GET /api/investigations`, `GET /api/investigations/{id}`, `DELETE /api/investigations/{id}` — Manage investigation history
- `GET /api/reports/{id}` & `GET /api/reports/{id}/pdf` — Unified JSON dossier & downloadable PDF report
- `GET /api/dashboard/stats` — Dashboard KPIs, 7-day activity series, and integration statuses
- `GET /api/health` — System health and API key readiness
