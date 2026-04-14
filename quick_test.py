"""
ShopReady AI — Quick Test Script

Run this to verify your setup works end-to-end.

Usage:
  python quick_test.py                    # Test with synthetic data
  python quick_test.py --live             # Test with real Shopify store (needs .env)
"""

import json
import os
import sys
import argparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from shopify_connector import ShopifyConnector
from scoring_engine import run_full_analysis


def print_header(text):
    print(f"\n{'─'*60}")
    print(f"  {text}")
    print(f"{'─'*60}")


def print_ok(text):
    print(f"  ✅ {text}")


def print_fail(text):
    print(f"  ❌ {text}")


def print_info(text):
    print(f"  ℹ️  {text}")


def test_connection(live=False):
    print_header("1. TESTING CONNECTION")

    if live:
        shop_url = os.getenv("SHOPIFY_SHOP_URL", "")
        token = os.getenv("SHOPIFY_ACCESS_TOKEN", "")

        if not shop_url or not token:
            print_fail("Missing SHOPIFY_SHOP_URL or SHOPIFY_ACCESS_TOKEN in .env")
            print_info("Create .env file: cp .env.example .env")
            print_info("Then fill in your Shopify credentials")
            return None

        connector = ShopifyConnector(shop_url=shop_url, access_token=token)
        status = connector.test_connection()

        if status["connected"]:
            print_ok(f"Connected to Shopify: {status.get('store_name', 'Unknown')}")
            print_ok(f"Mode: {status['mode']}")
        else:
            print_fail(f"Connection failed: {status['message']}")
            print_info("Falling back to synthetic data")
            connector = ShopifyConnector()
    else:
        connector = ShopifyConnector()
        print_ok("Using synthetic data (no Shopify credentials needed)")

    return connector


def test_data_fetch(connector):
    print_header("2. FETCHING STORE DATA")

    try:
        data = connector.fetch_store_data()
        source = data.get("_meta", {}).get("source", "unknown")
        store_name = data["store"]["name"]
        product_count = len(data["products"])

        print_ok(f"Store: {store_name}")
        print_ok(f"Products found: {product_count}")
        print_ok(f"Data source: {source}")

        if product_count == 0:
            print_fail("No products found! Add products to your store.")
            return None

        # Show product list
        for p in data["products"]:
            desc_len = len(p.get("description", "").split())
            img_count = len(p.get("images", []))
            print(f"     • {p['title'][:40]:40s} | {desc_len:3d} words | {img_count} images")

        return data
    except Exception as e:
        print_fail(f"Data fetch failed: {e}")
        return None


def test_analysis(data):
    print_header("3. RUNNING FULL ANALYSIS")

    try:
        report = run_full_analysis(data)

        score = report["ai_readiness_score"]
        level = report["readiness_level"]

        print_ok(f"AI Readiness Score: {score}/100")
        print_ok(f"Level: {level}")
        print()

        # Component scores
        print("  Component Breakdown:")
        for comp, val in report["component_scores"].items():
            bar = "█" * int(val / 5) + "░" * (20 - int(val / 5))
            print(f"    {comp:20s} {bar} {val:.1f}")

        # Top actions
        print()
        print("  Top 3 Priority Actions:")
        for a in report["action_plan"][:3]:
            print(f"    #{a['rank']} [{a['impact'].upper():8s}] {a['issue'][:65]}")

        print()
        print_ok(f"Total issues found: {len(report['action_plan'])}")
        print_ok(f"Critical actions: {len([a for a in report['action_plan'] if a['impact'] == 'critical'])}")

        return report
    except Exception as e:
        print_fail(f"Analysis failed: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_api():
    print_header("4. TESTING API ENDPOINTS")

    try:
        from backend.app import app
        client = app.test_client()

        endpoints = [
            ("GET", "/api/health", 200),
            ("GET", "/api/analyze/synthetic", 200),
            ("GET", "/api/products", 200),
            ("GET", "/api/product/prod_001", 200),
            ("GET", "/api/product/nonexistent", 404),
        ]

        all_pass = True
        for method, path, expected in endpoints:
            r = client.get(path)
            status = "✅" if r.status_code == expected else "❌"
            if r.status_code != expected:
                all_pass = False
            print(f"  {status} {method:4s} {path:35s} → {r.status_code} (expected {expected})")

        # POST test
        r = client.post("/api/simulate-fix", json={
            "product_id": "prod_003",
            "fixes": {"title": "Wool Field Jacket"}
        })
        status = "✅" if r.status_code == 200 else "❌"
        print(f"  {status} POST /api/simulate-fix               → {r.status_code} (expected 200)")
        if r.status_code == 200:
            sim = r.get_json()
            print(f"       Score impact: {sim['before']['overall_score']} → {sim['after']['overall_score']} (+{sim['improvement']['score_change']})")

        if all_pass:
            print_ok("All API endpoints working!")
        return all_pass
    except Exception as e:
        print_fail(f"API test failed: {e}")
        return False


def test_unit_tests():
    print_header("5. RUNNING UNIT TESTS")

    import unittest
    loader = unittest.TestLoader()
    suite = loader.discover("backend", pattern="tests.py")
    runner = unittest.TextTestRunner(verbosity=0)
    result = runner.run(suite)

    if result.wasSuccessful():
        print_ok(f"All {result.testsRun} tests passed!")
    else:
        print_fail(f"{len(result.failures)} failures, {len(result.errors)} errors out of {result.testsRun} tests")

    return result.wasSuccessful()


def main():
    parser = argparse.ArgumentParser(description="ShopReady AI — Quick Test")
    parser.add_argument("--live", action="store_true", help="Test with real Shopify store")
    args = parser.parse_args()

    print("\n" + "=" * 60)
    print("  ShopReady AI — System Verification")
    print("  " + ("LIVE MODE" if args.live else "SYNTHETIC MODE"))
    print("=" * 60)

    if args.live:
        # Load .env
        try:
            from dotenv import load_dotenv
            load_dotenv()
        except ImportError:
            # Manual .env loading
            env_path = os.path.join(os.path.dirname(__file__), ".env")
            if os.path.exists(env_path):
                with open(env_path) as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            key, val = line.split("=", 1)
                            os.environ[key.strip()] = val.strip()

    # Run tests
    connector = test_connection(live=args.live)
    if not connector:
        print("\n❌ Setup incomplete. See docs/SHOPIFY_SETUP_GUIDE.md")
        return

    data = test_data_fetch(connector)
    if not data:
        return

    report = test_analysis(data)
    if not report:
        return

    api_ok = test_api()
    tests_ok = test_unit_tests()

    # Summary
    print_header("SUMMARY")
    results = {
        "Connection": connector is not None,
        "Data Fetch": data is not None,
        "Analysis Engine": report is not None,
        "API Endpoints": api_ok,
        "Unit Tests": tests_ok,
    }

    all_pass = True
    for name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        if not passed:
            all_pass = False
        print(f"  {status:10s}  {name}")

    if all_pass:
        print(f"\n  🎯 ALL SYSTEMS GO — Ready for submission!")
    else:
        print(f"\n  ⚠️  Some checks failed — review issues above.")

    print()


if __name__ == "__main__":
    main()
