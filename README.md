# GeoTraceAI: An Intelligent AI System Using OSINT Tools for Image Geolocation and Deepfake Detection

GeoTraceAI is a full-stack multimodal OSINT and AI-assisted media verification platform built to help journalists, researchers, investigators, and everyday users verify **images, videos, audio clips, and text claims** with clear, plain-English reports.

---

## Academic Project Attribution

- **Project Title:** GeoTraceAI: An Intelligent AI System Using OSINT Tools for Image Geolocation and Deepfake Detection
- **Students:**
  - Swarna Haritha (`23481A05N2`)
  - V. Krishna Alekhya (`23481A05P8`)
  - T. Reethi (`23481A05O4`)
- **Project Guide:** Mr. P. S. Ganesh Kumar, Assistant Professor | M.Tech (Ph.D.)

---

## Architecture & Tech Stack

### Frontend
- **React 18 + TypeScript + Vite**
- **Tailwind CSS** (Purple, Lavender, Teal & Pastel Light Theme)
- **Lucide React**, **Recharts**, **Framer Motion**, **React Router**

### Backend
- **Python + FastAPI + Pydantic v2**
- **SQLAlchemy ORM + Alembic Migrations** (PostgreSQL production-ready, with SQLite local zero-config fallback)
- **JWT Authentication + bcrypt Password Hashing + Sliding-Window Rate Limiting**
- **ReportLab PDF Report Generation**

### Modular Verification Services (`backend/app/services/`)
1. `ImageMetadataService` — EXIF, PNG/XMP/C2PA chunk extraction, GPS DMS-to-decimal, perceptual hashing (`dHash`/`aHash`), and 6×6 spatial Error Level Analysis (ELA).
2. `ImageAuthenticityService` — Real local pixel & Laplacian high-frequency noise forensics + Sightengine GenAI, Hive Moderation, and OpenAI Vision integration.
3. `VideoForensicsService` — MP4/MOV/WebM/AVI/MKV container parsing, timestamps, codecs, encoder/AI generator signatures, and QuickTime GPS extraction.
4. `AudioForensicsService` — WAV PCM waveform forensics (digital silence floor, spectral high-frequency roll-off, ZCR cadence, splice jumps), MP3/M4A/OGG/FLAC header inspection, and optional OpenAI Whisper transcription.
5. `ContextConsistencyService` — Image/Video/Audio-to-Text consistency & out-of-context detection comparing dates, locations, lighting/format, and linked source webpages.
6. `ReverseImageSearchService` — Live Source URL inspection, local perceptual hash matching, public Wikipedia OSINT lookups, plus Bing Visual Search & SerpApi Google Lens.
7. `GeoLocationService` — EXIF/QuickTime GPS reverse geocoding (OpenCage / OpenStreetMap Nominatim), timezone offset hints, and OpenAI Vision clue analysis.
8. `TextAuthenticityService` & `ClaimExtractionService` — Quantitative stylometry, safe SSRF-protected article fetching, claim extraction, and public Wikipedia / Tavily / Serper OSINT lookup.
9. `EvidenceSynthesisService` — Multimodal evidence synthesis combining all verification modules into a final conclusion, confidence score, supporting/conflicting/missing evidence, and plain-English explanations.

---

## Installation & Local Execution

### 0. Quick Demo Run (1 Command)
- **Windows (PowerShell):**
  ```powershell
  .\start_demo.ps1
  ```
- **macOS / Linux:**
  ```bash
  chmod +x start_demo.sh && ./start_demo.sh
  ```
Once **http://127.0.0.1:5173/** opens, click **Launch Interactive Workspace** on the Landing Page (or **1-Click Quick Demo Sign-In** on `/login`) to sign in automatically as `demo@geotraceai.org` and test all four verification pipelines.

### 1. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Open **http://localhost:5173** in your browser.

---

## Running Unit & Integration Tests
```powershell
backend\.venv\Scripts\python.exe -m pytest -v backend\tests
```

---

## API Endpoints Overview
- `POST /api/auth/register` & `POST /api/auth/login` — Investigator authentication
- `GET /api/auth/me` & `PATCH /api/auth/me` — Profile & preferences
- `POST /api/analyze/image` & `GET /api/analyze/image/{id}` — Image verification pipeline
- `POST /api/analyze/video` & `GET /api/analyze/video/{id}` — Video forensics pipeline
- `POST /api/analyze/audio` & `GET /api/analyze/audio/{id}` — Audio & voice deepfake pipeline
- `POST /api/analyze/text` & `GET /api/analyze/text/{id}` — Text & claim verification pipeline
- `GET /api/investigations`, `GET /api/investigations/{id}`, `DELETE /api/investigations/{id}` — Manage cases
- `GET /api/reports/{id}` & `GET /api/reports/{id}/pdf` — Unified dossier & plain-English PDF report
- `GET /api/dashboard/stats` — Multimodal KPIs, 7-day activity series, and module readiness
- `GET /api/health` — System health and integration status
