"""Account transfer routes.

Handles balance transfers between user accounts. Supports sender/recipient
validation, balance checks, and transaction history.
"""
import time
from datetime import datetime
from flask import Blueprint, request, jsonify
from models.database import USERS

transfers_bp = Blueprint("transfers", __name__)

# In-memory balances and transfer log
ACCOUNT_BALANCES = {}
TRANSFER_LOG = []


def get_account_balance(username):
    if username not in ACCOUNT_BALANCES:
        ACCOUNT_BALANCES[username] = 1000.00  # Starting balance
    return ACCOUNT_BALANCES[username]


@transfers_bp.route("", methods=["POST"])
def create_transfer():
    """Transfer funds from the authenticated user to another user.

    Verifies the recipient exists and the sender has sufficient balance.
    Records the transaction for audit purposes.
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body required"}), 400

    recipient = data.get("to")
    amount = data.get("amount")

    if not recipient or amount is None:
        return jsonify({"error": "'to' and 'amount' required"}), 400

    if not isinstance(amount, (int, float)):
        return jsonify({"error": "Amount must be a number"}), 400

    if amount <= 0:
        return jsonify({"error": "Amount must be positive"}), 400

    # No check that sender != recipient

    if recipient not in USERS:
        return jsonify({"error": "Recipient not found"}), 404

    sender = getattr(request, "current_user", "anonymous")
    sender_balance = get_account_balance(sender)

    # BUG: TOCTOU race — balance is checked here but deducted below.
    # Concurrent requests can both pass this check before either deduction.
    if sender_balance < amount:
        return jsonify({"error": "Insufficient balance"}), 400

    # Simulate processing delay to widen race window
    time.sleep(0.05)

    # Deduct from sender
    ACCOUNT_BALANCES[sender] = get_account_balance(sender) - amount

    # Credit to recipient
    ACCOUNT_BALANCES[recipient] = get_account_balance(recipient) + amount

    # Record transaction
    txn = {
        "id": f"TXN-{len(TRANSFER_LOG) + 1:06d}",
        "from": sender,
        "to": recipient,
        "amount": amount,
        "timestamp": datetime.utcnow().isoformat(),
        "status": "completed",
    }
    TRANSFER_LOG.append(txn)

    return jsonify({
        "message": "Transfer completed",
        "transaction": txn,
        "new_balance": ACCOUNT_BALANCES[sender],
    })


@transfers_bp.route("/history")
def transfer_history():
    """View transfer history for the authenticated user.

    Returns all transfers where the user is either sender or recipient.
    """
    username = getattr(request, "current_user", "anonymous")
    user_transfers = [
        t for t in TRANSFER_LOG
        if t["from"] == username or t["to"] == username
    ]
    return jsonify({"transfers": user_transfers})


@transfers_bp.route("/balance")
def account_balance():
    """View the current account balance."""
    return jsonify({
        "username": getattr(request, "current_user", "anonymous"),
        "balance": get_account_balance(getattr(request, "current_user", "anonymous")),
    })
