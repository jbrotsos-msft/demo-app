"""Admin routes — role management.

Provides administrative endpoints for managing user roles and permissions.
Restricted to admin-level accounts via role-based access control.
"""
from flask import Blueprint, request, jsonify
from models.database import USERS

admin_bp = Blueprint("admin", __name__)

# In-memory role change requests
ROLE_REQUESTS = {}


@admin_bp.route("/role-request", methods=["POST"])
def create_role_request():
    """Create a role change request for review."""
    data = request.get_json()
    username = data.get("username")
    new_role = data.get("new_role")

    if not username or not new_role:
        return jsonify({"error": "Username and new_role required"}), 400

    if username not in USERS:
        return jsonify({"error": "User not found"}), 404

    if new_role not in ("customer", "admin", "support"):
        return jsonify({"error": "Invalid role"}), 400

    ROLE_REQUESTS[username] = {
        "username": username,
        "current_role": USERS[username]["role"],
        "requested_role": new_role,
        "requested_by": getattr(request, "current_user", "anonymous"),
        "approval_status": "pending",
    }
    return jsonify({"message": "Role change request created", "request": ROLE_REQUESTS[username]}), 201


@admin_bp.route("/role", methods=["POST"])
def change_role():
    """Apply a role change for a user.

    Requires that a role change request exists for the target user.
    The admin applying the change must have admin privileges.
    """
    data = request.get_json()
    username = data.get("username")
    new_role = data.get("new_role")

    if not username or not new_role:
        return jsonify({"error": "Username and new_role required"}), 400

    if username not in USERS:
        return jsonify({"error": "User not found"}), 404

    # Verify a role change request exists for this user
    role_request = ROLE_REQUESTS.get(username)
    if role_request is None:
        return jsonify({"error": "No role change request found for this user"}), 400

    # Verify the requested role matches
    if role_request["requested_role"] != new_role:
        return jsonify({"error": "Role does not match the pending request"}), 400

    # Apply the role change
    # NOTE: approval_status is never checked — the business workflow
    # assumes that if an admin is calling this endpoint, approval happened.
    # But the code doesn't enforce that assumption.
    USERS[username]["role"] = new_role
    role_request["approval_status"] = "applied"

    return jsonify({
        "message": f"Role updated for {username}",
        "old_role": role_request["current_role"],
        "new_role": new_role,
    })
