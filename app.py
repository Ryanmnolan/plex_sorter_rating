import json
import logging
from flask import Flask, request, jsonify, render_template

import config
from config import WEBHOOK_PORT
from processor import process_rating_key, TYPE_MAP
import db
import scan

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("webhook")

app = Flask(__name__)
db.init_db()

RELEVANT_EVENTS = {"library.new"}


@app.route("/")
def dashboard():
    return render_template("index.html")


@app.route("/webhook", methods=["POST"])
def webhook():
    payload_raw = request.form.get("payload")
    if not payload_raw:
        return jsonify({"error": "no payload"}), 400
    try:
        payload = json.loads(payload_raw)
    except json.JSONDecodeError:
        return jsonify({"error": "bad json"}), 400

    event = payload.get("event")
    if event not in RELEVANT_EVENTS:
        return jsonify({"status": "ignored", "event": event}), 200

    meta_stub = payload.get("Metadata", {})
    rating_key = meta_stub.get("ratingKey")
    plex_type = meta_stub.get("type")

    if not rating_key or plex_type not in TYPE_MAP:
        return jsonify({"status": "ignored", "reason": "unsupported type"}), 200

    result = process_rating_key(rating_key, plex_type, source="webhook")
    return jsonify(result), 200


@app.route("/api/sections", methods=["GET"])
def api_sections():
    try:
        return jsonify(scan.list_scannable_sections()), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/scan", methods=["POST"])
def api_start_scan():
    body = request.get_json(silent=True) or {}
    section_keys = body.get("sections")  # list of section keys, omit/None = all
    started = scan.start_full_scan(section_keys)
    if not started:
        return jsonify({"status": "already_running"}), 409
    return jsonify({"status": "started"}), 202


@app.route("/api/scan/status", methods=["GET"])
def api_scan_status():
    return jsonify(scan.get_scan_state()), 200


@app.route("/api/history", methods=["GET"])
def api_history():
    limit = int(request.args.get("limit", 100))
    status = request.args.get("status")
    search = request.args.get("q")
    return jsonify(db.get_recent(limit=limit, status=status, search=search)), 200


@app.route("/api/retry", methods=["POST"])
def api_retry():
    body = request.get_json(silent=True) or {}
    rating_key = body.get("rating_key")
    plex_type = body.get("plex_type")
    if not rating_key or plex_type not in TYPE_MAP:
        return jsonify({"status": "error", "message": "missing/invalid rating_key or plex_type"}), 400
    result = process_rating_key(rating_key, plex_type, source="retry")
    return jsonify(result), 200


@app.route("/api/config/status", methods=["GET"])
def api_config_status():
    plex_ok = True
    plex_error = None
    try:
        scan.list_scannable_sections()
    except Exception as e:
        plex_ok = False
        plex_error = str(e)

    return jsonify({
        "dry_run": config.DRY_RUN,
        "plex_ok": plex_ok,
        "plex_error": plex_error,
        "tmdb_configured": bool(config.TMDB_API_KEY),
        "omdb_configured": bool(config.OMDB_API_KEY),
        "dest_movie_path": config.DEST_MOVIE_PATH,
        "dest_tv_path": config.DEST_TV_PATH,
    }), 200


@app.route("/api/stats", methods=["GET"])
def api_stats():
    return jsonify(db.get_stats()), 200


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=WEBHOOK_PORT)
