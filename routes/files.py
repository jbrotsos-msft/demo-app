"""File management routes — internet-facing upload, download, and processing.

Endpoints accept unauthenticated HTTP requests. File uploads and downloads
are served to any remote client without access control.
"""
import os
import base64
import pickle
import zipfile
import tempfile
from flask import Blueprint, request, jsonify, send_file

files_bp = Blueprint("files", __name__)

UPLOAD_DIR = os.path.join(tempfile.gettempdir(), "mdash_uploads")
EXPORT_DIR = os.path.join(tempfile.gettempdir(), "mdash_exports")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)


@files_bp.route("/download")
def download_file():
    """Download a file from the exports directory by name.

    Accepts a 'name' query parameter specifying the file to retrieve.
    Files are served from the configured export directory.
    """
    filename = request.args.get("name")
    if not filename:
        return jsonify({"error": "File 'name' parameter required"}), 400

    file_path = os.path.join(EXPORT_DIR, filename)

    if not os.path.exists(file_path):
        return jsonify({"error": "File not found"}), 404

    try:
        with open(file_path, "r") as f:
            content = f.read()
        return jsonify({"filename": filename, "content": content})
    except Exception as e:
        return jsonify({"error": f"Failed to read file: {str(e)}"}), 500


@files_bp.route("/upload", methods=["POST"])
def upload_file():
    """Upload a file to the uploads directory.

    Accepts a multipart file upload. The file is saved with its original
    filename to the upload directory.
    """
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    filename = file.filename
    save_path = os.path.join(UPLOAD_DIR, filename)

    file.save(save_path)

    return jsonify({
        "message": "File uploaded successfully",
        "filename": filename,
        "path": save_path,
        "size": os.path.getsize(save_path),
    }), 201


@files_bp.route("/import", methods=["POST"])
def import_data():
    """Import structured data from partner integrations.

    Accepts a JSON body with a 'data' field containing base64-encoded
    records from external systems. The records are decoded and
    processed for ingestion into the platform.
    """
    data = request.get_json()
    if not data or "data" not in data:
        return jsonify({"error": "'data' field required (base64-encoded)"}), 400

    encoded_data = data["data"]
    label = data.get("label", "unnamed_import")

    try:
        raw_data = base64.b64decode(encoded_data)
    except Exception:
        return jsonify({"error": "Invalid base64 encoding"}), 400

    # Process the uploaded data
    try:
        imported_objects = pickle.loads(raw_data)
    except Exception as e:
        return jsonify({"error": f"Deserialization failed: {str(e)}"}), 400

    result_summary = str(imported_objects)[:500]

    return jsonify({
        "message": "Data imported successfully",
        "label": label,
        "object_type": type(imported_objects).__name__,
        "summary": result_summary,
    })


@files_bp.route("/extract", methods=["POST"])
def extract_archive():
    """Process a batch upload of product images or documents.

    Accepts a ZIP archive containing files to be added to the
    content library. Files are extracted and cataloged.
    """
    if "archive" not in request.files:
        return jsonify({"error": "No archive file provided"}), 400

    archive = request.files["archive"]
    if archive.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    # Save uploaded archive to temp location
    tmp_path = os.path.join(tempfile.gettempdir(), archive.filename)
    archive.save(tmp_path)

    extract_dir = os.path.join(EXPORT_DIR, "extracted_" + os.path.splitext(archive.filename)[0])
    os.makedirs(extract_dir, exist_ok=True)

    try:
        with zipfile.ZipFile(tmp_path, "r") as zf:
            zf.extractall(extract_dir)
            extracted_files = zf.namelist()
    except zipfile.BadZipFile:
        return jsonify({"error": "Invalid ZIP file"}), 400
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    return jsonify({
        "message": "Archive extracted",
        "extract_dir": extract_dir,
        "files": extracted_files,
        "count": len(extracted_files),
    })
