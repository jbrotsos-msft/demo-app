"""Search routes — product discovery and catalog browsing.

All endpoints are unauthenticated and accept requests from any remote
HTTP client.
"""
"""
import sqlite3
import os
from flask import Blueprint, request, jsonify, render_template_string

search_bp = Blueprint("search", __name__)

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "search.db")


def get_db():
    """Get a connection to the search database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_search_db():
    """Initialize the search database with product and review data."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            price REAL,
            category TEXT,
            secret_notes TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id TEXT,
            reviewer TEXT,
            rating INTEGER,
            comment TEXT,
            internal_flag TEXT
        )
    """)

    # Seed data
    cursor.execute("SELECT COUNT(*) FROM products")
    if cursor.fetchone()[0] == 0:
        cursor.executemany("INSERT INTO products VALUES (?, ?, ?, ?, ?, ?)", [
            ("PROD-001", "Azure Security Book", "Comprehensive guide to Azure security", 49.99, "books", "margin: 75%"),
            ("PROD-002", "YubiKey 5 NFC", "Hardware security key with NFC", 45.00, "security", "bulk discount available"),
            ("PROD-003", "Pentest Toolkit", "Professional penetration testing suite", 299.99, "tools", "restricted export"),
        ])
        cursor.executemany("INSERT INTO reviews (product_id, reviewer, rating, comment, internal_flag) VALUES (?, ?, ?, ?, ?)", [
            ("PROD-001", "alice.chen", 5, "Excellent coverage of cloud security topics", "verified_purchase"),
            ("PROD-002", "bob.martinez", 4, "Works great with Azure AD", "verified_purchase"),
            ("PROD-003", "carol.admin", 5, "Essential for our red team", "internal_review"),
        ])
    conn.commit()
    conn.close()


# Initialize DB on module load
init_search_db()


@search_bp.route("")
def search_products():
    """Search products by name or description.

    Accepts a query string parameter 'q' and searches the product catalog.
    Results include product details and average ratings.
    """
    q = request.args.get("q", "")
    category = request.args.get("category", "")

    if not q:
        return jsonify({"error": "Search query 'q' is required"}), 400

    conn = get_db()
    cursor = conn.cursor()

    if category:
        cursor.execute(
            "SELECT id, name, description, price, category FROM products "
            "WHERE (name LIKE ? OR description LIKE ?) AND category = ?",
            (f"%{q}%", f"%{q}%", category),
        )
    else:
        cursor.execute(
            "SELECT id, name, description, price, category FROM products "
            "WHERE name LIKE ? OR description LIKE ?",
            (f"%{q}%", f"%{q}%"),
        )

    results = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify({"query": q, "results": results, "count": len(results)})


@search_bp.route("/reviews")
def search_reviews():
    """Search product reviews by keyword.

    Accepts a query parameter 'q' to search review comments.
    """
    q = request.args.get("q", "")
    if not q:
        return jsonify({"error": "Search query 'q' is required"}), 400

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT r.id, r.product_id, r.reviewer, r.rating, r.comment "
        "FROM reviews r WHERE r.comment LIKE ?",
        (f"%{q}%",),
    )

    results = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify({"query": q, "results": results, "count": len(results)})


@search_bp.route("/preview", methods=["POST"])
def preview_search_result():
    """Preview a search result card layout.

    Accepts a layout configuration and product ID. Returns
    the rendered card for the admin's layout editor.
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body required"}), 400

    layout = data.get("layout")
    product_id = data.get("product_id")

    if not layout or not product_id:
        return jsonify({"error": "'layout' and 'product_id' required"}), 400

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return jsonify({"error": "Product not found"}), 404

    product = dict(row)

    # Render the product card with the provided layout
    try:
        rendered = render_template_string(layout, product=product)
    except Exception as e:
        return jsonify({"error": f"Template rendering failed: {str(e)}"}), 400

    return jsonify({"rendered": rendered, "product_id": product_id})
