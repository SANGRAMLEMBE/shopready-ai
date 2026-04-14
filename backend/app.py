"""
ShopReady AI — Flask API Server

REST API that exposes the analysis engine to the frontend dashboard.

Endpoints:
  GET  /api/health              — Health check + connection status
  POST /api/analyze             — Run full analysis (accepts store URL or uses synthetic)
  GET  /api/analyze/synthetic   — Run analysis on synthetic demo data
  GET  /api/product/<id>        — Get detailed analysis for single product
  POST /api/simulate-fix        — Simulate score impact of fixing an issue

CORS is handled manually since flask-cors isn't available.
"""

import json
import os
import sys
import traceback
from functools import wraps

from flask import Flask, request, jsonify, send_from_directory

# Add parent dir to path for imports
sys.path.insert(0, os.path.dirname(__file__))

from scoring_engine import run_full_analysis
from shopify_connector import ShopifyConnector
from analyzers.completeness import analyze_product_completeness
from analyzers.perception_simulator import simulate_product_perception

app = Flask(__name__, static_folder="../frontend", static_url_path="/static")


# ── CORS Middleware (manual since flask-cors unavailable) ────────────
@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


@app.before_request
def handle_preflight():
    if request.method == "OPTIONS":
        response = app.make_default_options_response()
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        return response


# ── Error Handler ────────────────────────────────────────────────────
def handle_errors(f):
    """Decorator: catches exceptions and returns structured error responses."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except FileNotFoundError as e:
            return jsonify({
                "error": "data_not_found",
                "message": str(e),
                "suggestion": "Ensure synthetic_store.json exists or provide Shopify credentials",
            }), 404
        except PermissionError as e:
            return jsonify({
                "error": "auth_failed",
                "message": str(e),
                "suggestion": "Check your Shopify API access token",
            }), 401
        except ConnectionError as e:
            return jsonify({
                "error": "connection_failed",
                "message": str(e),
                "suggestion": "Verify store URL and network connectivity",
            }), 502
        except ValueError as e:
            return jsonify({
                "error": "invalid_data",
                "message": str(e),
            }), 400
        except Exception as e:
            traceback.print_exc()
            return jsonify({
                "error": "internal_error",
                "message": f"Analysis failed: {str(e)}",
                "type": type(e).__name__,
            }), 500
    return wrapper


# ── API Endpoints ────────────────────────────────────────────────────

@app.route("/api/health", methods=["GET"])
@handle_errors
def health_check():
    """Health check — returns server status and Shopify connection info."""
    connector = ShopifyConnector()
    connection = connector.test_connection()

    return jsonify({
        "status": "healthy",
        "version": "1.0.0",
        "service": "ShopReady AI",
        "shopify_connection": connection,
    })


@app.route("/api/analyze", methods=["POST"])
@handle_errors
def analyze_store():
    """
    Run full analysis on a store.
    
    Request body (optional):
    {
        "shop_url": "store.myshopify.com",
        "access_token": "shpat_xxxxx",
        "use_synthetic": false
    }
    
    If no credentials provided, falls back to synthetic data.
    """
    body = request.get_json(silent=True) or {}

    shop_url = body.get("shop_url", "")
    access_token = body.get("access_token", "")
    use_synthetic = body.get("use_synthetic", False)

    if use_synthetic or (not shop_url and not access_token):
        connector = ShopifyConnector()  # Will use synthetic mode
    else:
        connector = ShopifyConnector(shop_url=shop_url, access_token=access_token)

    # Fetch store data
    store_data = connector.fetch_store_data()

    # Validate we got products
    products = store_data.get("products", [])
    if not products:
        return jsonify({
            "error": "no_products",
            "message": "Store has no products to analyze",
            "suggestion": "Add products to your Shopify store before running analysis",
            "meta": store_data.get("_meta", {}),
        }), 400

    # Run full analysis
    report = run_full_analysis(store_data)

    # Add metadata
    report["meta"] = store_data.get("_meta", {})
    report["store_name"] = store_data.get("store", {}).get("name", "Unknown Store")
    report["store_domain"] = store_data.get("store", {}).get("domain", "")
    report["products_analyzed"] = len(products)

    return jsonify(report)


@app.route("/api/analyze/synthetic", methods=["GET"])
@handle_errors
def analyze_synthetic():
    """Run analysis on synthetic demo data. No auth required."""
    connector = ShopifyConnector()
    store_data = connector.fetch_synthetic_data()
    store_data["_meta"] = {"source": "synthetic", "status": "success"}

    report = run_full_analysis(store_data)
    report["meta"] = store_data["_meta"]
    report["store_name"] = store_data["store"]["name"]
    report["store_domain"] = store_data["store"].get("domain", "demo")
    report["products_analyzed"] = len(store_data["products"])

    return jsonify(report)


@app.route("/api/product/<product_id>", methods=["GET"])
@handle_errors
def get_product_analysis(product_id):
    """Get detailed analysis for a single product."""
    connector = ShopifyConnector()
    store_data = connector.fetch_store_data()

    # Find product
    product = None
    for p in store_data.get("products", []):
        if p.get("id") == product_id:
            product = p
            break

    if not product:
        return jsonify({
            "error": "product_not_found",
            "message": f"Product '{product_id}' not found",
            "available_ids": [p["id"] for p in store_data.get("products", [])],
        }), 404

    # Run individual analyses
    completeness = analyze_product_completeness(product)
    perception = simulate_product_perception(product)

    return jsonify({
        "product": product,
        "completeness": completeness,
        "perception": perception,
    })


@app.route("/api/simulate-fix", methods=["POST"])
@handle_errors
def simulate_fix():
    """
    Simulate the impact of fixing an issue on the overall score.
    
    This is the "before vs after" feature — merchant picks a fix,
    we show what their score WOULD become if they applied it.
    
    Request body:
    {
        "product_id": "prod_003",
        "fixes": {
            "description": "A warm, recycled wool field jacket with...",
            "title": "Recycled Wool Field Jacket",
            "images": [{"src": "jacket-front.jpg", "alt": "Field jacket front view"}],
            "tags": ["jacket", "wool", "recycled", "outerwear"],
            "product_type": "Jackets"
        }
    }
    """
    body = request.get_json()
    if not body:
        return jsonify({"error": "Missing request body"}), 400

    product_id = body.get("product_id")
    fixes = body.get("fixes", {})

    if not product_id:
        return jsonify({"error": "product_id is required"}), 400

    # Load current data
    connector = ShopifyConnector()
    store_data = connector.fetch_store_data()

    # Find and clone the product
    product_index = None
    for i, p in enumerate(store_data["products"]):
        if p["id"] == product_id:
            product_index = i
            break

    if product_index is None:
        return jsonify({"error": f"Product '{product_id}' not found"}), 404

    # Run "before" analysis
    before_report = run_full_analysis(store_data)
    before_score = before_report["ai_readiness_score"]
    before_product = None
    for pr in before_report["completeness_report"]["product_results"]:
        if pr["product_id"] == product_id:
            before_product = pr
            break

    # Apply fixes to a copy
    import copy
    modified_data = copy.deepcopy(store_data)
    product = modified_data["products"][product_index]

    for field, value in fixes.items():
        if field in product:
            product[field] = value
        elif field in product.get("seo", {}):
            product["seo"][field] = value
        elif field in product.get("metafields", {}):
            product["metafields"][field] = value

    # Run "after" analysis
    after_report = run_full_analysis(modified_data)
    after_score = after_report["ai_readiness_score"]
    after_product = None
    for pr in after_report["completeness_report"]["product_results"]:
        if pr["product_id"] == product_id:
            after_product = pr
            break

    return jsonify({
        "product_id": product_id,
        "before": {
            "overall_score": before_score,
            "product_score": before_product["completeness_score"] if before_product else 0,
            "product_issues": len(before_product["issues"]) if before_product else 0,
            "readiness_level": before_report["readiness_level"],
        },
        "after": {
            "overall_score": after_score,
            "product_score": after_product["completeness_score"] if after_product else 0,
            "product_issues": len(after_product["issues"]) if after_product else 0,
            "readiness_level": after_report["readiness_level"],
        },
        "improvement": {
            "score_change": round(after_score - before_score, 1),
            "issues_resolved": (
                (len(before_product["issues"]) if before_product else 0)
                - (len(after_product["issues"]) if after_product else 0)
            ),
        },
        "fixes_applied": list(fixes.keys()),
    })


@app.route("/api/products", methods=["GET"])
@handle_errors
def list_products():
    """List all products with basic info for selection."""
    connector = ShopifyConnector()
    store_data = connector.fetch_store_data()

    products = []
    for p in store_data.get("products", []):
        products.append({
            "id": p["id"],
            "title": p.get("title", "Untitled"),
            "product_type": p.get("product_type", ""),
            "price": p["variants"][0]["price"] if p.get("variants") else "0",
            "image_count": len(p.get("images", [])),
            "variant_count": len(p.get("variants", [])),
        })

    return jsonify({
        "store_name": store_data["store"]["name"],
        "products": products,
        "total": len(products),
        "meta": store_data.get("_meta", {}),
    })


# ── Static file serving (React build) ───────────────────────────────

@app.route("/")
def serve_frontend():
    """Serve the React dashboard."""
    frontend_dir = os.path.join(os.path.dirname(__file__), "..", "frontend")
    index_path = os.path.join(frontend_dir, "index.html")
    if os.path.exists(index_path):
        return send_from_directory(os.path.abspath(frontend_dir), "index.html")
    return jsonify({
        "service": "ShopReady AI",
        "version": "1.0.0",
        "status": "running",
        "dashboard": "Frontend not found. Place index.html in ../frontend/",
        "api_docs": {
            "GET /api/health": "Health check",
            "POST /api/analyze": "Run full analysis",
            "GET /api/analyze/synthetic": "Analyze synthetic demo data",
            "GET /api/products": "List products",
            "GET /api/product/<id>": "Product detail analysis",
            "POST /api/simulate-fix": "Simulate fix impact",
        },
    })


# ── Init files for package imports ───────────────────────────────────

def create_init_files():
    """Ensure __init__.py files exist for imports."""
    dirs = [
        os.path.dirname(__file__),
        os.path.join(os.path.dirname(__file__), "analyzers"),
        os.path.join(os.path.dirname(__file__), "api"),
    ]
    for d in dirs:
        init = os.path.join(d, "__init__.py")
        if not os.path.exists(init):
            with open(init, "w") as f:
                f.write("")


if __name__ == "__main__":
    create_init_files()

    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"

    print(f"\n{'='*50}")
    print(f"  ShopReady AI API Server")
    print(f"  Running on http://localhost:{port}")
    print(f"  Mode: {'Debug' if debug else 'Production'}")
    print(f"{'='*50}\n")

    app.run(host="0.0.0.0", port=port, debug=debug)
