"""E-Commerce REST API (nini) — serves product catalog, orders, payments, and integrations.

Deployed behind an Azure Application Gateway. All /api/public/* endpoints are
unauthenticated and internet-facing. Internal endpoints require JWT bearer tokens.
"""
import os
from flask import Flask, jsonify, request
from models.database import seed_data
from routes.auth import auth_bp
from routes.users import users_bp
from routes.orders import orders_bp
from routes.admin import admin_bp
from routes.payments import payments_bp
from routes.products import products_bp
from routes.transfers import transfers_bp
from routes.coupons import coupons_bp
from routes.search import search_bp
from routes.files import files_bp
from routes.reports import reports_bp
from routes.imports import imports_bp
from routes.feedback import feedback_bp
from routes.public_api import public_api_bp


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("JWT_SECRET", os.urandom(32).hex())
    server_name = os.environ.get("SERVER_NAME")
    if server_name:
        app.config["SERVER_NAME"] = server_name

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(users_bp, url_prefix="/api/users")
    app.register_blueprint(orders_bp, url_prefix="/api/orders")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(payments_bp, url_prefix="/api/payments")
    app.register_blueprint(products_bp, url_prefix="/api/products")
    app.register_blueprint(transfers_bp, url_prefix="/api/transfers")
    app.register_blueprint(coupons_bp, url_prefix="/api/coupons")
    app.register_blueprint(search_bp, url_prefix="/api/search")
    app.register_blueprint(files_bp, url_prefix="/api/files")
    app.register_blueprint(reports_bp, url_prefix="/api/reports")
    app.register_blueprint(imports_bp, url_prefix="/api/imports")
    app.register_blueprint(feedback_bp, url_prefix="/api/feedback")
    app.register_blueprint(public_api_bp, url_prefix="/api/public")

    @app.after_request
    def add_cors_headers(response):
        """Allow cross-origin requests from any domain."""
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        return response

    @app.route("/health")
    def health():
        return {"status": "ok"}

    return app


app = create_app()

if __name__ == "__main__":
    seed_data()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
