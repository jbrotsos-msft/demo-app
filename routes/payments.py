"""Payment and refund routes.

Handles checkout, payment processing, and refund workflows for orders.
Supports multi-item checkout with coupon discounts.
"""
import time
from flask import Blueprint, request, jsonify
from models.database import ORDERS, USERS

payments_bp = Blueprint("payments", __name__)

# In-memory balance ledger
BALANCES = {}


def get_balance(username):
    if username not in BALANCES:
        BALANCES[username] = 0.0
    return BALANCES[username]


@payments_bp.route("/checkout", methods=["POST"])
def checkout():
    """Process a payment for an order.

    Accepts a list of items with qty and price. Computes the total and
    charges the user. Supports both positive (purchase) and quantity
    adjustments for flexibility.
    """
    data = request.get_json()
    if not data or "items" not in data:
        return jsonify({"error": "Items required"}), 400

    items = data["items"]
    total = 0.0
    line_items = []

    for item in items:
        name = item.get("item")
        qty = item.get("qty")
        price = item.get("price")

        if not name or qty is None or price is None:
            return jsonify({"error": "Each item needs 'item', 'qty', and 'price'"}), 400

        if not isinstance(qty, (int, float)):
            return jsonify({"error": "Quantity must be a number"}), 400

        # BUG: No check that qty > 0. Negative quantities produce negative totals.
        # BUG: price is taken from client input, not from a server-side catalog.
        line_total = round(price * qty, 2)
        total += line_total
        line_items.append({"item": name, "qty": qty, "price": price, "line_total": line_total})

    # Deduct from balance (negative total = credit to account)
    username = getattr(request, "current_user", "anonymous")
    BALANCES[username] = get_balance(username) - total

    return jsonify({
        "message": "Payment processed",
        "items": line_items,
        "total": round(total, 2),
        "new_balance": BALANCES[username],
    })


@payments_bp.route("/refund", methods=["POST"])
def refund_order():
    """Process a refund for an order.

    Looks up the order by reference, verifies it's in 'confirmed' status,
    and credits the refund amount back. The order is then marked as refunded.
    """
    data = request.get_json()
    ref = data.get("order_ref") if data else None
    if not ref:
        return jsonify({"error": "order_ref required"}), 400

    order = ORDERS.get(ref)
    if not order:
        return jsonify({"error": "Order not found"}), 404

    # BUG: No check that request.current_user == order["username"].
    # Any authenticated user can refund any order.

    if order["status"] != "confirmed":
        return jsonify({"error": "Order is not eligible for refund"}), 400

    # Simulate processing delay — widens the race window
    refund_amount = order["total"]
    owner = order["username"]
    BALANCES[owner] = get_balance(owner) + refund_amount

    # BUG: Non-atomic check-then-act. By the time we set status here,
    # a concurrent request may have already passed the status check above.
    time.sleep(0.1)
    order["status"] = "refunded"

    return jsonify({
        "message": "Refund processed",
        "order_ref": ref,
        "refund_amount": refund_amount,
        "credited_to": owner,
    })


@payments_bp.route("/balance")
def view_balance():
    """View the current account balance."""
    return jsonify({
        "username": getattr(request, "current_user", "anonymous"),
        "balance": get_balance(getattr(request, "current_user", "anonymous")),
    })
