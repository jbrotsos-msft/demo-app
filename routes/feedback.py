"""Public feedback and guestbook routes — internet-facing, no authentication.

Provides a public feedback system where any visitor on the internet can
submit comments stored in SQLite and displayed on a public HTML page.
All endpoints are unauthenticated and accept arbitrary user input.
"""
import sqlite3
import os
import subprocess
from flask import Blueprint, request, jsonify, make_response

feedback_bp = Blueprint("feedback", __name__)

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "feedback.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_feedback_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT,
            subject TEXT,
            message TEXT NOT NULL,
            rating INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM feedback")
    if cursor.fetchone()[0] == 0:
        cursor.executemany(
            "INSERT INTO feedback (name, email, subject, message, rating) VALUES (?, ?, ?, ?, ?)",
            [
                ("Alice", "alice@example.com", "Great product", "I love this store!", 5),
                ("Bob", "bob@example.com", "Shipping issue", "My package was delayed", 3),
                ("Charlie", "charlie@example.com", "Support request", "Need help with my order", 2),
            ],
        )
    conn.commit()
    conn.close()


init_feedback_db()


@feedback_bp.route("/submit", methods=["POST"])
def submit_feedback():
    """Submit public feedback. Stores the submission in the database
    and returns the entry rendered as an HTML confirmation page.
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body required"}), 400

    name = data.get("name", "Anonymous")
    email = data.get("email", "")
    subject = data.get("subject", "No subject")
    message = data.get("message")
    rating = data.get("rating", 0)

    if not message:
        return jsonify({"error": "'message' field is required"}), 400

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO feedback (name, email, subject, message, rating) VALUES (?, ?, ?, ?, ?)",
        (name, email, subject, message, rating),
    )
    conn.commit()
    feedback_id = cursor.lastrowid
    conn.close()

    # Return confirmation page with the user-submitted data rendered into HTML
    html = f"""<!DOCTYPE html>
<html>
<head><title>Feedback Received</title></head>
<body>
    <h1>Thank you for your feedback!</h1>
    <div class="feedback-card">
        <p><strong>Name:</strong> {name}</p>
        <p><strong>Email:</strong> {email}</p>
        <p><strong>Subject:</strong> {subject}</p>
        <p><strong>Message:</strong> {message}</p>
        <p><strong>Rating:</strong> {rating}/5</p>
        <p><em>Feedback ID: {feedback_id}</em></p>
    </div>
    <a href="/api/feedback/wall">View all feedback</a>
</body>
</html>"""

    response = make_response(html)
    response.headers["Content-Type"] = "text/html"
    return response


@feedback_bp.route("/wall")
def feedback_wall():
    """Display all feedback entries as an HTML page.
    Accepts optional 'search' parameter to filter feedback.
    """
    search = request.args.get("search", "")

    conn = get_db()
    cursor = conn.cursor()

    if search:
        cursor.execute(
            "SELECT id, name, email, subject, message, rating, created_at FROM feedback "
            "WHERE message LIKE ? OR name LIKE ? OR subject LIKE ? ORDER BY created_at DESC",
            (f"%{search}%", f"%{search}%", f"%{search}%"),
        )
    else:
        cursor.execute(
            "SELECT id, name, email, subject, message, rating, created_at FROM feedback ORDER BY created_at DESC"
        )

    rows = cursor.fetchall()
    conn.close()

    # Build HTML page with feedback entries rendered directly from database rows
    entries_html = ""
    for row in rows:
        entries_html += f"""
        <div class="entry">
            <h3>{row['subject']}</h3>
            <p class="meta">By {row['name']} ({row['email']}) — Rating: {row['rating']}/5</p>
            <p>{row['message']}</p>
            <small>{row['created_at']}</small>
        </div>
        <hr>"""

    html = f"""<!DOCTYPE html>
<html>
<head><title>Feedback Wall</title></head>
<body>
    <h1>Customer Feedback</h1>
    <form action="/api/feedback/wall" method="GET">
        <input name="search" value="{search}" placeholder="Search feedback..." />
        <button type="submit">Search</button>
    </form>
    <p>{len(rows)} entries found</p>
    {entries_html}
</body>
</html>"""

    response = make_response(html)
    response.headers["Content-Type"] = "text/html"
    return response


@feedback_bp.route("/export")
def export_feedback():
    """Export customer feedback data for analytics.

    Generates a report file from the feedback database for the
    customer experience team's weekly review.
    """
    fmt = request.args.get("format", "csv")
    output_name = request.args.get("output", "feedback_export")

    export_path = f"/tmp/{output_name}.{fmt}"
    cmd = f"sqlite3 {DB_PATH} \".mode {fmt}\" \".output {export_path}\" \"SELECT * FROM feedback;\""

    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)

    return jsonify({
        "message": "Export complete",
        "path": export_path,
        "stdout": result.stdout,
        "stderr": result.stderr,
    })
