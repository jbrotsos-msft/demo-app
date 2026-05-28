"""In-memory data store for the application.

Provides a simple in-memory data store with seed data for the e-commerce
platform. All data access uses standard patterns.
"""

# In-memory stores
USERS = {}
ORDERS = {}
ORDER_COUNTER = {"value": 1000}


def seed_data():
    """Populate the database with initial data."""
    import hashlib

    initial_users = [
        {
            "username": "alice.chen",
            "email": "alice.chen@contoso.com",
            "password_hash": hashlib.sha256(b"SecureP@ss1!").hexdigest(),
            "role": "customer",
            "full_name": "Alice Chen",
            "shipping_address": "742 Evergreen Terrace, Springfield, IL 62704",
            "payment_last4": "4821",
        },
        {
            "username": "bob.martinez",
            "email": "bob.martinez@contoso.com",
            "password_hash": hashlib.sha256(b"B0bSecure#2").hexdigest(),
            "role": "customer",
            "full_name": "Bob Martinez",
            "shipping_address": "1600 Pennsylvania Ave, Washington, DC 20500",
            "payment_last4": "7733",
        },
        {
            "username": "carol.admin",
            "email": "carol.admin@contoso.com",
            "password_hash": hashlib.sha256(b"Adm1nStr0ng!").hexdigest(),
            "role": "admin",
            "full_name": "Carol Administrator",
            "shipping_address": "1 Microsoft Way, Redmond, WA 98052",
            "payment_last4": "9102",
        },
    ]

    for user in initial_users:
        USERS[user["username"]] = user

    from models.order import create_order

    create_order("alice.chen", [{"item": "Azure Security Book", "qty": 1, "price": 49.99}])
    create_order("alice.chen", [{"item": "YubiKey 5 NFC", "qty": 2, "price": 45.00}])
    create_order("bob.martinez", [{"item": "Mechanical Keyboard", "qty": 1, "price": 159.99}])
