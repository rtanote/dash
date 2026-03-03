"""REST API endpoints for the web previewer."""

from __future__ import annotations

import json
from pathlib import Path

from flask import Blueprint, jsonify, request

from src.hash_parser import parse_hsh_file
from src.hash_generator.camera_path import load_camera_path
from .serializers import scene_to_dict

api = Blueprint("api", __name__)

# Project root (two levels up from this file)
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
SAMPLES_DIR = PROJECT_ROOT / "samples"


@api.route("/scenes")
def list_scenes():
    """List available .Hsh scene files."""
    scenes = []
    for f in sorted(SAMPLES_DIR.glob("*.Hsh")):
        scenes.append({"name": f.stem, "path": f.name})
    return jsonify(scenes)


@api.route("/scene/<path:filename>")
def get_scene(filename: str):
    """Parse and return a .Hsh scene as JSON."""
    filepath = SAMPLES_DIR / filename
    if not filepath.exists():
        return jsonify({"error": f"Not found: {filename}"}), 404
    scene = parse_hsh_file(filepath)
    return jsonify(scene_to_dict(scene))


@api.route("/camera-paths")
def list_camera_paths():
    """List available camera path JSON files."""
    paths = []
    for f in sorted(SAMPLES_DIR.glob("*.json")):
        paths.append({"name": f.stem, "path": f.name})
    return jsonify(paths)


@api.route("/camera-path/<path:filename>")
def get_camera_path(filename: str):
    """Load and return a camera path JSON."""
    filepath = SAMPLES_DIR / filename
    if not filepath.exists():
        return jsonify({"error": f"Not found: {filename}"}), 404
    data = json.loads(filepath.read_text(encoding="utf-8"))
    return jsonify(data)


@api.route("/camera-path", methods=["POST"])
def save_camera_path():
    """Save a camera path JSON to disk."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "No JSON body"}), 400

    filename = data.pop("_filename", None)
    if not filename:
        return jsonify({"error": "Missing _filename field"}), 400

    # Sanitize filename
    filename = Path(filename).name
    if not filename.endswith(".json"):
        filename += ".json"

    filepath = SAMPLES_DIR / filename
    filepath.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return jsonify({"status": "ok", "path": str(filepath)})
