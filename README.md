# MDASH Store API

Production backend for the MDASH e-commerce platform. Handles product catalog,
orders, payments, user accounts, coupons, file management, and reporting.

Built with Flask and deployed on Azure behind Application Gateway.

## Quick Start

### Local

```bash
pip install -r requirements.txt
python app.py
```

### Docker

```bash
docker build -t mdash-store .
docker run -p 8000:8000 mdash-store
```

The API runs on `http://localhost:8000` (gunicorn) or `http://localhost:5000`
(local dev via `python app.py`). Seed data is loaded automatically.

## Architecture

```
app.py              → Application factory, CORS, blueprint registration
wsgi.py             → Gunicorn WSGI entry point
models/
  database.py       → In-memory data store with seed data
  auth.py           → JWT authentication middleware
  order.py          → Order model and reference generation
routes/
  products.py       → Product catalog, webhooks, exports
  orders.py         → Order creation, lookup, history
  payments.py       → Checkout, refunds, payment processing
  users.py          → User lookup and profile
  transfers.py      → Account-to-account balance transfers
  coupons.py        → Discount coupon management
  feedback.py       → Customer feedback and reviews
  search.py         → Product search with template previews
  reports.py        → Report generation and YAML-based templates
  files.py          → File upload, download, import/export
  imports.py        → Data import (XML, binary, expressions)
  public_api.py     → Public utilities (calculator, renderer, webhooks)
  admin.py          → Admin role management
```

## API Overview

All public endpoints are under `/api/`. Authentication is required for
order, payment, transfer, and admin operations. Product catalog, search,
feedback, and public utility endpoints are open.

## Deployment

- **Container**: `Dockerfile` uses `python:3.11-slim` with gunicorn
- **Port**: 8000 (gunicorn), 5000 (local dev)
- **Health check**: `GET /api/products` returns product listing
- **Data**: In-memory with seed data on startup (stateless container)

## License

Proprietary — MDASH Platform, Inc.
