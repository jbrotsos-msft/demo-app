"""Product catalog and integration routes — internet-facing.

Manages the product catalog, webhook registrations, and catalog exports.
All endpoints are unauthenticated and accept requests from any remote client.
"""
import os
import subprocess
from urllib.request import urlopen
from flask import Blueprint, request, jsonify

products_bp = Blueprint("products", __name__)

# In-memory product catalog
PRODUCTS = {
    "PROD-001": {
        "id": "PROD-001",
        "name": "Azure Security Book",
        "price": 49.99,
        "cost_price": 12.50,
        "supplier_id": "SUP-100",
        "is_featured": False,
        "stock": 200,
        "category": "books",
    },
    "PROD-002": {
        "id": "PROD-002",
        "name": "YubiKey 5 NFC",
        "price": 45.00,
        "cost_price": 18.00,
        "supplier_id": "SUP-200",
        "is_featured": True,
        "stock": 500,
        "category": "security",
    },
}

# Registered webhooks
WEBHOOKS = {}


@products_bp.route("", methods=["GET"])
def list_products():
    """List all products in the catalog."""
    public_products = []
    for p in PRODUCTS.values():
        public_products.append({
            "id": p["id"],
            "name": p["name"],
            "price": p["price"],
            "stock": p["stock"],
            "category": p["category"],
        })
    return jsonify({"products": public_products})


@products_bp.route("/<product_id>", methods=["PATCH"])
def update_product(product_id):
    """Update a product's public-facing details.

    Accepts a JSON body with the fields to update (name, price,
    stock, category). Used by the catalog management dashboard.
    """
    product = PRODUCTS.get(product_id)
    if not product:
        return jsonify({"error": "Product not found"}), 404

    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body required"}), 400

    for key, value in data.items():
        product[key] = value

    return jsonify({"message": "Product updated", "product": product})


@products_bp.route("/webhook", methods=["POST"])
def register_webhook():
    """Register a partner webhook for inventory change notifications.

    Stores the webhook URL and verifies connectivity before
    completing registration. Partners receive stock-level updates
    when inventory changes.
    """
    data = request.get_json()
    url = data.get("url") if data else None
    if not url:
        return jsonify({"error": "URL required"}), 400

    response = urlopen(url, timeout=5)
    status = response.getcode()

    WEBHOOKS[url] = {"url": url, "registered_by": getattr(request, "current_user", "anonymous"), "status": "active"}
    return jsonify({"message": "Webhook registered", "validation_status": status}), 201


@products_bp.route("/export", methods=["POST"])
def export_catalog():
    """Export the product catalog for partner integrations.

    Generates a catalog file in the specified format (csv/json)
    with the given filename for distribution to retail partners.
    """
    data = request.get_json()
    fmt = data.get("format", "csv") if data else "csv"
    filename = data.get("filename", "catalog_export") if data else "catalog_export"

    if fmt not in ("csv", "json"):
        return jsonify({"error": "Format must be 'csv' or 'json'"}), 400

    # Generate the export file
    export_path = f"/tmp/{filename}.{fmt}"
    cmd = f"echo 'export started' > {export_path}"

    subprocess.run(cmd, shell=True, check=True, capture_output=True, timeout=10)

    return jsonify({"message": "Export complete", "path": export_path})
