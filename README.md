# SKYTRACE AI – The Disaster Evidence Intelligence Network

> **"Don't Just Detect Disaster. Discover What Others Miss."**

SKYTRACE AI is an intelligent disaster assessment and emergency response platform that transforms satellite imagery, drone photos/videos, and geographic telemetry into actionable rescue intelligence—while uniquely exposing **Evidence Gaps** (uncertain, obscured, shadowed, and unverified areas) with explicit reasoning and UAV reinspection recommendations.

---

## Core Innovation: Evidence Gap Intelligence

Ordinary disaster AI stops at confident bounding boxes. In real emergencies, **hidden blind spots**—smoke plumes, cloud cover, dense tree canopy, deep shadow, motion blur, or outdated baselines—create fatal illusions of safety.

SKYTRACE AI audits both:
1. **Verified Detections**: People, damaged buildings, flood zones, blocked corridors, and thermal hazards with bounding boxes, confidence scores, timestamps, and verified GPS telemetry.
2. **Evidence Gaps**: Every occluded or ambiguous region is segmented, assigned an uncertainty score, paired with the **exact visual/mathematical reason**, and mapped to a recommended reinspection altitude, viewing angle, and sensor payload (e.g., Thermal LWIR, Oblique RGB, LiDAR).

---

## 8-Page Platform Architecture

1. **Home (`/`)** – Cinematic hero, project vision, Evidence Gap showcase, and Launch Platform CTA.
2. **How It Works (`/how-it-works`)** – Satellite/drone ingestion pipeline & 6-agent architecture.
3. **Intelligence Dashboard (`/dashboard`)** – KPI overview, damage severity charts, class filters, and Live vs. Sample Scenario toggle.
4. **AI Analysis Lab (`/analysis-lab`)** – Real image & video upload, optional Before/After baseline comparison, interactive HTML5 Canvas bounding boxes, EXIF GPS verification, and 6-agent diagnostic readout.
5. **Live Intelligence Map (`/map`)** – Interactive Leaflet map with dark/satellite layers, geotagged markers, accessible/blocked/uncertain corridors, and Evidence Gap perimeters.
6. **Evidence Gap Centre (`/evidence-gaps`)** – Priority & occlusion-cause filters, uncertainty bars, explicit reason per recommendation, and UAV mission status tracking.
7. **Rescue Operations (`/rescue-ops`)** – Risk-ranked rescue dispatch queue with Evidence Gap safety gates.
8. **Reports (`/reports`)** – Live preview and downloadable GeoJSON (RFC 7946), CSV, Markdown, HTML, and JSON evidence packages.

---

## 6 Specialized AI Agents

- **Detection Agent** – Object & survivor localization with pixel and normalized bounding boxes.
- **Damage Assessment Agent** – Structural severity classification and Before/After structural diffing.
- **Geospatial Reasoning Agent** – Extracts authentic EXIF GPS or operator-verified coordinates (never invents GPS).
- **Accessibility Agent** – Evaluates road & bridge corridor passability.
- **Uncertainty & Evidence Gap Agent** – Quantifies occlusion, shadow, blur, and cross-sensor gaps with actionable UAV reinspection specs.
- **Rescue Planning Agent** – Prioritizes response actions and resource allocation.

---

## Local Setup & Google Gemini API Integration

### 1. Prerequisites
- Python 3.10+ (tested on Python 3.12 / 3.14)
- Optional: A Google Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)

### 2. Installation
```bash
git clone https://github.com/<your-username>/skytrace-ai.git
cd skytrace-ai
pip install -r requirements.txt
```

### 3. Configure Environment Variables (Secure Server-Side Keys)
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Edit `.env`:
```env
GEMINI_API_KEY=your_real_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
SECRET_KEY=your_random_secret_key
PORT=8080
```
- **Security Note:** Never commit `.env` to GitHub (`.gitignore` excludes it automatically). Your `GEMINI_API_KEY` is read strictly on the Python backend and never sent to browsers.
- **Fallback Behavior:** If `GEMINI_API_KEY` is left blank, SKYTRACE automatically executes its deterministic local NumPy/SciPy/Pillow Computer-Vision & Evidence Gap segmentation pipeline on uploaded imagery—never fake or canned detections.

### 4. Run Locally
```bash
python app.py
```
Open `http://127.0.0.1:8080`.

---

## Deployment Options (GitHub → Public URL)

This repository includes ready-to-deploy configs for major cloud platforms:

### Option A: Render (Recommended Free/Fast Web Service)
1. Push this repository to GitHub.
2. In Render Dashboard, choose **New + → Blueprint** (uses `render.yaml`) or **Web Service** connected to your repo.
3. Add environment variable `GEMINI_API_KEY` in Render's **Environment** tab.
4. Render builds with `pip install -r requirements.txt` and starts `gunicorn --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 90 app:app`.

### Option B: Railway / Heroku
- Uses the included `Procfile` (`web: gunicorn ...`). Set `GEMINI_API_KEY` in Railway/Heroku project variables.

### Option C: Google Cloud Run / Docker
```bash
docker build -t skytrace-ai .
docker run -p 8080:8080 -e GEMINI_API_KEY=your_key skytrace-ai
```

---

## Data Integrity Guarantees
- **No Invented GPS:** Coordinates are populated only from authentic EXIF `GPSInfo` tags or explicit operator telemetry input.
- **Real vs. Sample Separation:** Every page clearly distinguishes `SAMPLE SCENARIO DATA` from `REAL UPLOADED EVIDENCE`.
