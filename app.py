"""SKYTRACE AI – The Disaster Evidence Intelligence Network (Flask Server)."""
from __future__ import annotations

import json
import uuid
from pathlib import Path

from flask import Flask, Response, jsonify, render_template, request, send_from_directory
from werkzeug.utils import secure_filename

from agents.orchestrator import run_skytrace_orchestration
from config import Config
from services.demo_data import get_demo_scenario
from services.exporters import (
    build_csv,
    build_geojson,
    build_html_report,
    build_markdown_report,
)
from services.storage import (
    build_live_workspace_summary,
    clear_real_analyses,
    get_analysis_by_id,
    load_real_analyses,
    save_real_analysis,
)

ALLOWED_IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}

app = Flask(__name__)
app.config.from_object(Config)
Config.ensure_dirs()


@app.after_request
def add_security_headers(resp: Response) -> Response:
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "SAMEORIGIN"
    resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return resp


def _parse_user_coords(lat_raw: str | None, lon_raw: str | None) -> dict[str, float] | None:
    if not lat_raw or not lon_raw:
        return None
    try:
        lat = float(lat_raw.strip())
        lon = float(lon_raw.strip())
        if -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
            return {"lat": lat, "lon": lon}
    except ValueError:
        return None
    return None


def _resolve_active_dataset(source_mode: str, analysis_id: str | None = None) -> dict:
    if analysis_id:
        found = get_analysis_by_id(analysis_id)
        if found:
            return {
                **found,
                "kpis": {
                    "total_detections": len(found.get("detections", [])),
                    "active_evidence_gaps": len(found.get("evidence_gaps", [])),
                },
                "rescue_operations": found.get("rescue_priorities", []),
            }
    if source_mode == "live":
        return build_live_workspace_summary()
    return get_demo_scenario()


# ---------------------------------------------------------------------------
# 8 Multi-Page Website Routes
# ---------------------------------------------------------------------------

@app.route("/")
def page_home():
    return render_template("home.html", active_page="home", gemini_ready=Config.gemini_configured())


@app.route("/how-it-works")
def page_how_it_works():
    return render_template("how_it_works.html", active_page="how_it_works", gemini_ready=Config.gemini_configured())


@app.route("/dashboard")
def page_dashboard():
    return render_template("dashboard.html", active_page="dashboard", gemini_ready=Config.gemini_configured())


@app.route("/analysis-lab")
def page_analysis_lab():
    return render_template(
        "analysis_lab.html",
        active_page="analysis_lab",
        gemini_ready=Config.gemini_configured(),
        gemini_model=Config.GEMINI_MODEL,
    )


@app.route("/map")
def page_live_map():
    return render_template("live_map.html", active_page="map", gemini_ready=Config.gemini_configured())


@app.route("/evidence-gaps")
def page_evidence_gaps():
    return render_template("evidence_gaps.html", active_page="evidence_gaps", gemini_ready=Config.gemini_configured())


@app.route("/rescue-ops")
def page_rescue_ops():
    return render_template("rescue_ops.html", active_page="rescue_ops", gemini_ready=Config.gemini_configured())


@app.route("/reports")
def page_reports():
    return render_template("reports.html", active_page="reports", gemini_ready=Config.gemini_configured())


@app.route("/uploads/<path:filename>")
def serve_upload(filename: str):
    return send_from_directory(Config.UPLOAD_DIR, filename)


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------

@app.route("/api/health")
def api_health():
    live_records = load_real_analyses()
    return jsonify(
        {
            "status": "operational",
            "platform": "SKYTRACE AI – The Disaster Evidence Intelligence Network",
            "gemini_configured": Config.gemini_configured(),
            "gemini_model": Config.GEMINI_MODEL if Config.gemini_configured() else None,
            "real_analyses_count": len(live_records),
        }
    )


@app.route("/api/datasets")
def api_datasets():
    """Return either demo scenario or live uploaded workspace summary (strictly separated)."""
    mode = request.args.get("source", "demo").lower()
    if mode not in ("demo", "live"):
        mode = "demo"
    return jsonify(_resolve_active_dataset(mode))


@app.route("/api/analyses", methods=["GET", "DELETE"])
def api_analyses():
    if request.method == "DELETE":
        clear_real_analyses()
        return jsonify({"ok": True, "message": "Real uploaded analysis history cleared."})
    return jsonify({"analyses": load_real_analyses(), "gemini_configured": Config.gemini_configured()})


@app.route("/api/analyses/<analysis_id>", methods=["GET"])
def api_analysis_detail(analysis_id: str):
    rec = get_analysis_by_id(analysis_id)
    if not rec:
        return jsonify({"error": "Analysis record not found."}), 404
    return jsonify(rec)


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    """Run real CV + optional Gemini multimodal analysis on uploaded image or video keyframes."""
    primary_file = request.files.get("primary_image")
    frame_files = request.files.getlist("video_frames")

    if not primary_file and not frame_files:
        return jsonify({"error": "Please upload a satellite/drone image or video file."}), 400

    media_kind = request.form.get("media_kind", "image")
    video_meta = None
    raw_vmeta = request.form.get("video_meta")
    if raw_vmeta:
        try:
            video_meta = json.loads(raw_vmeta)
        except Exception:
            video_meta = None

    if primary_file and primary_file.filename:
        ext = Path(primary_file.filename).suffix.lower()
        if ext and ext not in ALLOWED_IMAGE_EXT:
            return jsonify({"error": f"Unsupported image extension '{ext}'. Allowed: {sorted(ALLOWED_IMAGE_EXT)}"}), 400
        primary_bytes = primary_file.read()
        primary_filename = secure_filename(primary_file.filename) or "upload.png"
        primary_mime = primary_file.mimetype or "image/jpeg"
        extra_frames = []
    else:
        # Video frames extracted cleanly on client from real uploaded video
        first = frame_files[0]
        primary_bytes = first.read()
        primary_filename = secure_filename(request.form.get("video_filename") or first.filename or "video_frame_1.jpg")
        primary_mime = first.mimetype or "image/jpeg"
        media_kind = "video"
        extra_frames = [
            (f.read(), f.mimetype or "image/jpeg", f"frame_{i}")
            for i, f in enumerate(frame_files[1:4], start=2)
        ]

    if not primary_bytes:
        return jsonify({"error": "Uploaded file is empty."}), 400

    # Save primary frame to uploads/ for bounding-box inspection across pages
    safe_uid = uuid.uuid4().hex[:10]
    save_ext = Path(primary_filename).suffix or ".jpg"
    saved_name = f"{safe_uid}_{Path(primary_filename).stem}{save_ext}"
    saved_path = Config.UPLOAD_DIR / saved_name
    saved_path.write_bytes(primary_bytes)

    # Optional Before/After baseline image
    before_bytes = None
    before_mime = None
    before_file = request.files.get("before_image")
    if before_file and before_file.filename:
        before_bytes = before_file.read()
        before_mime = before_file.mimetype or "image/jpeg"

    user_coords = _parse_user_coords(request.form.get("lat"), request.form.get("lon"))

    try:
        record = run_skytrace_orchestration(
            primary_bytes=primary_bytes,
            primary_filename=primary_filename,
            primary_mime=primary_mime,
            before_bytes=before_bytes,
            before_mime=before_mime,
            extra_frames=extra_frames,
            user_coords=user_coords,
            media_kind=media_kind,
            video_meta=video_meta,
            saved_image_url=f"/uploads/{saved_name}",
        )
        save_real_analysis(record)
        return jsonify(record), 200
    except Exception as exc:
        return jsonify({"error": f"Analysis failed: {exc}"}), 500


@app.route("/api/export/<fmt>")
def api_export(fmt: str):
    """Download GeoJSON, CSV, Markdown, JSON, or HTML report for demo or live data."""
    source = request.args.get("source", "demo").lower()
    analysis_id = request.args.get("analysis_id") or None
    dataset = _resolve_active_dataset(source, analysis_id=analysis_id)
    fmt_low = fmt.lower()
    prefix = f"skytrace-{source}"

    if fmt_low == "geojson":
        payload = json.dumps(build_geojson(dataset), indent=2)
        return Response(
            payload,
            mimetype="application/geo+json",
            headers={"Content-Disposition": f'attachment; filename="{prefix}-evidence.geojson"'},
        )
    if fmt_low == "csv":
        return Response(
            build_csv(dataset),
            mimetype="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{prefix}-evidence.csv"'},
        )
    if fmt_low in ("md", "markdown"):
        return Response(
            build_markdown_report(dataset),
            mimetype="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{prefix}-briefing.md"'},
        )
    if fmt_low == "html":
        return Response(
            build_html_report(dataset),
            mimetype="text/html; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{prefix}-report.html"'},
        )
    if fmt_low == "json":
        return Response(
            json.dumps(dataset, indent=2),
            mimetype="application/json",
            headers={"Content-Disposition": f'attachment; filename="{prefix}-full.json"'},
        )
    return jsonify({"error": "Unsupported export format. Use geojson, csv, md, html, or json."}), 400


if __name__ == "__main__":
    app.run(host=Config.HOST, port=Config.PORT, debug=False)
