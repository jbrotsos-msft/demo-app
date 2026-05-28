"""WSGI entry point for production deployment.

Usage:
    gunicorn wsgi:app --bind 0.0.0.0:8000 --workers 4
"""
from models.database import seed_data
from app import app

seed_data()
