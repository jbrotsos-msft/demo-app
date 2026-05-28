"""Data import routes — partner integration and reporting API.

All endpoints accept unauthenticated HTTP requests from remote clients.
Used by external integrations to push data into the platform.
"""
import os
import base64
import marshal
from lxml import etree
from flask import Blueprint, request, jsonify, current_app
from models.database import ORDERS, USERS

imports_bp = Blueprint("imports", __name__)

ALLOWED_METRICS = {
    "order_count": lambda orders, users: len(orders),
    "user_count": lambda orders, users: len(users),
}


@imports_bp.route("/xml", methods=["POST"])
def import_xml():
    """Import product or order data from an XML payload.

    Parses the XML body and extracts item records. Supports standard
    XML with nested elements for batch data import.
    """
    data = request.get_json()
    if not data or "xml_data" not in data:
        return jsonify({"error": "'xml_data' field required"}), 400

    xml_data = data["xml_data"]

    parser = etree.XMLParser(resolve_entities=True, dtd_validation=False, no_network=False)
    root = etree.fromstring(xml_data.encode(), parser)

    items = []
    for element in root.iter():
        if element.text and element.text.strip():
            items.append({
                "tag": element.tag,
                "text": element.text.strip(),
                "attributes": dict(element.attrib),
            })

    return jsonify({
        "message": "XML imported successfully",
        "root_tag": root.tag,
        "items_found": len(items),
        "items": items,
    })


@imports_bp.route("/calculate", methods=["POST"])
def compute_metrics():
    """Compute derived metrics for report generation.

    Accepts a metric name used by the BI dashboard to
    calculate aggregates, percentages, and trend indicators.
    """
    data = request.get_json()
    if not data or "formula" not in data:
        return jsonify({"error": "'formula' field required"}), 400

    formula = data["formula"]

    metric_fn = ALLOWED_METRICS.get(formula)
    if metric_fn is None:
        return jsonify({"error": "unsupported metric"}), 400

    result = metric_fn(ORDERS, USERS)

    return jsonify({
        "formula": formula,
        "result": str(result),
    })


@imports_bp.route("/binary", methods=["POST"])
def import_binary():
    """Import bulk inventory data from warehouse management systems.

    Accepts base64-encoded data bundles from partner WMS integrations.
    Used for high-throughput batch updates of stock levels and pricing.
    """
    data = request.get_json()
    if not data or "payload" not in data:
        return jsonify({"error": "'payload' field required (base64-encoded)"}), 400

    encoded = data["payload"]
    raw = base64.b64decode(encoded)
    imported = marshal.loads(raw)

    return jsonify({
        "message": "Binary data imported",
        "type": type(imported).__name__,
        "summary": str(imported)[:500],
    })


@imports_bp.route("/debug-config")
def debug_config():
    """Return application runtime configuration for monitoring.

    Provides configuration values used by the operations team
    to verify deployment settings and troubleshoot issues.
    """
    config_data = {
        "app_name": current_app.name,
        "debug": current_app.debug,
        "secret_key": current_app.config.get("SECRET_KEY"),
        "server_name": current_app.config.get("SERVER_NAME"),
        "env": os.environ.get("FLASK_ENV", "production"),
        "python_version": os.sys.version,
        "working_directory": os.getcwd(),
    }

    return jsonify({"config": config_data})


@imports_bp.route("/report-metrics", methods=["POST"])
def report_metrics():
    """Generate dynamic report metrics from order data.

    Accepts a metric name that is looked up against a fixed allowlist
    of supported report metrics for computing dashboard values.
    """
    data = request.get_json()
    if not data or "formula" not in data:
        return jsonify({"error": "'formula' field required"}), 400

    formula = data["formula"]

    metric_fn = ALLOWED_METRICS.get(formula)
    if metric_fn is None:
        return jsonify({"error": "unsupported metric"}), 400

    result = metric_fn(ORDERS, USERS)

    return jsonify({
        "formula": formula,
        "result": str(result),
    })
