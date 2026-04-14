"""
ShopReady AI — Unit Tests

Tests the core analysis engine to ensure:
- Good products score high, bad products score low
- Missing data is correctly identified
- Scoring formula produces expected ranges
- Edge cases don't crash the system
- Action plan is correctly prioritized
"""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

from analyzers.completeness import analyze_product_completeness, analyze_store_completeness
from analyzers.trust_signals import analyze_store_trust, analyze_policy_quality
from analyzers.perception_simulator import simulate_product_perception, simulate_store_perception
from scoring_engine import run_full_analysis, calculate_structured_data_score


# ── Test Fixtures ────────────────────────────────────────────────────

GOOD_PRODUCT = {
    "id": "good_001",
    "title": "Merino Wool Crew Neck Sweater",
    "description": "Crafted from 100% Australian merino wool, this crew neck sweater offers exceptional warmth without bulk. Features ribbed cuffs and hem, a relaxed fit through the body, and reinforced shoulder seams. Perfect for layering in transitional weather.",
    "product_type": "Sweaters",
    "vendor": "TestBrand",
    "tags": ["merino", "wool", "sweater", "sustainable", "winter", "layering"],
    "variants": [
        {"title": "Gray / S", "price": "89.00", "inventory_quantity": 15, "sku": "MWC-GR-S"},
        {"title": "Gray / M", "price": "89.00", "inventory_quantity": 23, "sku": "MWC-GR-M"},
    ],
    "images": [
        {"src": "front.jpg", "alt": "Merino wool sweater front view"},
        {"src": "detail.jpg", "alt": "Close-up of merino wool texture"},
    ],
    "seo": {"title": "Merino Wool Sweater | TestBrand", "description": "100% merino wool crew neck.", "url_handle": "merino-sweater"},
    "metafields": {"material": "100% Merino Wool", "care_instructions": "Hand wash cold."},
    "reviews_count": 34,
    "average_rating": 4.6,
}

BAD_PRODUCT = {
    "id": "bad_001",
    "title": "Jacket",
    "description": "",
    "product_type": "",
    "vendor": "TestBrand",
    "tags": [],
    "variants": [{"title": "Default", "price": "159.00", "inventory_quantity": 7, "sku": ""}],
    "images": [],
    "seo": {"title": "", "description": "", "url_handle": "jacket"},
    "metafields": {},
    "reviews_count": 0,
    "average_rating": None,
}

EMPTY_PRODUCT = {
    "id": "empty_001",
    "title": "",
    "description": "",
    "product_type": "",
    "vendor": "",
    "tags": [],
    "variants": [],
    "images": [],
    "seo": {},
    "metafields": {},
    "reviews_count": 0,
    "average_rating": None,
}

MOCK_STORE = {
    "store": {
        "name": "Test Store",
        "domain": "test.myshopify.com",
        "description": "A test store",
        "policies": {
            "refund_policy": "Returns within 30 days. Items must be unworn. Refunds in 5-7 business days.",
            "shipping_policy": "",
            "privacy_policy": "We collect email for orders. We don't sell data.",
            "terms_of_service": "",
        },
        "faq": [{"question": "What sizes?", "answer": "XS to XXL"}],
        "trust_signals": {
            "reviews_enabled": True,
            "total_reviews": 50,
            "average_rating": 4.3,
            "ssl_certificate": True,
            "social_proof": {"instagram": "https://instagram.com/test"},
        },
    },
    "products": [GOOD_PRODUCT, BAD_PRODUCT],
}


# ── Completeness Tests ───────────────────────────────────────────────

class TestCompletenessAnalyzer(unittest.TestCase):

    def test_good_product_scores_high(self):
        result = analyze_product_completeness(GOOD_PRODUCT)
        self.assertGreaterEqual(result["completeness_score"], 80)
        self.assertEqual(result["issue_count_by_impact"]["critical"], 0)

    def test_bad_product_scores_low(self):
        result = analyze_product_completeness(BAD_PRODUCT)
        self.assertLessEqual(result["completeness_score"], 20)
        self.assertGreater(result["issue_count_by_impact"]["critical"], 0)

    def test_empty_product_doesnt_crash(self):
        result = analyze_product_completeness(EMPTY_PRODUCT)
        self.assertLessEqual(result["completeness_score"], 15)  # Near zero but may pass trivial checks
        self.assertGreater(len(result["issues"]), 0)

    def test_missing_description_is_critical(self):
        result = analyze_product_completeness(BAD_PRODUCT)
        critical_fields = [i["field"] for i in result["issues"] if i["impact"] == "critical"]
        self.assertIn("description", critical_fields)

    def test_generic_title_is_critical(self):
        result = analyze_product_completeness(BAD_PRODUCT)
        critical_fields = [i["field"] for i in result["issues"] if i["impact"] == "critical"]
        self.assertIn("title", critical_fields)

    def test_no_images_is_critical(self):
        result = analyze_product_completeness(BAD_PRODUCT)
        critical_fields = [i["field"] for i in result["issues"] if i["impact"] == "critical"]
        self.assertIn("images", critical_fields)

    def test_store_completeness_catches_missing_shipping(self):
        result = analyze_store_completeness(MOCK_STORE)
        store_issue_fields = [i["field"] for i in result["store_issues"]]
        self.assertIn("policies.shipping_policy", store_issue_fields)

    def test_store_score_between_0_and_100(self):
        result = analyze_store_completeness(MOCK_STORE)
        self.assertGreaterEqual(result["overall_completeness_score"], 0)
        self.assertLessEqual(result["overall_completeness_score"], 100)


# ── Trust Signal Tests ───────────────────────────────────────────────

class TestTrustSignals(unittest.TestCase):

    def test_good_policy_scores_high(self):
        result = analyze_policy_quality(
            "Returns accepted within 30 days. Items must be unworn with original tags. "
            "Refunds processed within 5-7 business days to original payment method. "
            "Sale items are final sale. Free exchanges available.",
            "refund_policy"
        )
        self.assertGreaterEqual(result["score"], 60)

    def test_empty_policy_scores_zero(self):
        result = analyze_policy_quality("", "shipping_policy")
        self.assertEqual(result["score"], 0)
        self.assertEqual(result["quality"], "missing")

    def test_vague_policy_penalized(self):
        result = analyze_policy_quality(
            "Returns may vary. Subject to change at our discretion. Contact us for details.",
            "refund_policy"
        )
        self.assertLess(result["score"], 60)
        self.assertTrue(any("ambiguous" in i.lower() for i in result["issues"]))

    def test_trust_score_between_0_and_100(self):
        result = analyze_store_trust(MOCK_STORE)
        self.assertGreaterEqual(result["overall_trust_score"], 0)
        self.assertLessEqual(result["overall_trust_score"], 100)


# ── Perception Simulator Tests ───────────────────────────────────────

class TestPerceptionSimulator(unittest.TestCase):

    def test_good_product_high_confidence(self):
        result = simulate_product_perception(GOOD_PRODUCT)
        self.assertGreaterEqual(result["confidence"], 60)
        self.assertIn(result["confidence_level"], ["high", "moderate"])

    def test_bad_product_low_confidence(self):
        result = simulate_product_perception(BAD_PRODUCT)
        self.assertLessEqual(result["confidence"], 40)

    def test_perception_identifies_gaps(self):
        result = simulate_product_perception(BAD_PRODUCT)
        gaps = [g["aspect"] for g in result["perception"]["cannot_describe"]]
        self.assertIn("material", gaps)
        self.assertIn("visual", gaps)

    def test_perception_identifies_hallucination_risks(self):
        result = simulate_product_perception(BAD_PRODUCT)
        risks = [h["aspect"] for h in result["perception"]["might_hallucinate"]]
        self.assertIn("product_identity", risks)

    def test_simulated_response_generated(self):
        result = simulate_product_perception(GOOD_PRODUCT)
        sim = result["perception"]["simulated_response"]
        self.assertIn("current_representation", sim)
        self.assertTrue(len(sim["current_representation"]) > 10)

    def test_empty_product_doesnt_crash(self):
        result = simulate_product_perception(EMPTY_PRODUCT)
        self.assertIsNotNone(result["confidence"])


# ── Scoring Engine Tests ─────────────────────────────────────────────

class TestScoringEngine(unittest.TestCase):

    def test_full_analysis_runs(self):
        result = run_full_analysis(MOCK_STORE)
        self.assertIn("ai_readiness_score", result)
        self.assertIn("action_plan", result)
        self.assertIn("readiness_level", result)

    def test_score_between_0_and_100(self):
        result = run_full_analysis(MOCK_STORE)
        self.assertGreaterEqual(result["ai_readiness_score"], 0)
        self.assertLessEqual(result["ai_readiness_score"], 100)

    def test_action_plan_is_sorted(self):
        result = run_full_analysis(MOCK_STORE)
        actions = result["action_plan"]
        for i in range(len(actions) - 1):
            self.assertGreaterEqual(
                actions[i]["priority_score"],
                actions[i + 1]["priority_score"],
                f"Action #{actions[i]['rank']} should have higher priority than #{actions[i+1]['rank']}"
            )

    def test_action_plan_has_ranks(self):
        result = run_full_analysis(MOCK_STORE)
        ranks = [a["rank"] for a in result["action_plan"]]
        self.assertEqual(ranks, list(range(1, len(ranks) + 1)))

    def test_critical_actions_exist_for_bad_store(self):
        result = run_full_analysis(MOCK_STORE)
        critical = [a for a in result["action_plan"] if a["impact"] == "critical"]
        self.assertGreater(len(critical), 0)

    def test_readiness_levels(self):
        result = run_full_analysis(MOCK_STORE)
        valid_levels = ["AI Ready", "Partially Ready", "Needs Work", "Not Ready"]
        self.assertIn(result["readiness_level"], valid_levels)

    def test_structured_data_score(self):
        result = calculate_structured_data_score(MOCK_STORE)
        self.assertGreaterEqual(result["structured_data_score"], 0)
        self.assertLessEqual(result["structured_data_score"], 100)


# ── Edge Case Tests ──────────────────────────────────────────────────

class TestEdgeCases(unittest.TestCase):

    def test_store_with_no_products(self):
        empty_store = {
            "store": MOCK_STORE["store"],
            "products": [],
        }
        # Should handle gracefully, not crash
        try:
            result = analyze_store_completeness(empty_store)
            self.assertEqual(result["summary"]["total_products"], 0)
        except ZeroDivisionError:
            self.fail("ZeroDivisionError on empty products list")

    def test_product_with_all_variants_out_of_stock(self):
        oos_product = {**GOOD_PRODUCT, "variants": [
            {"title": "S", "price": "89.00", "inventory_quantity": 0, "sku": "A"},
            {"title": "M", "price": "89.00", "inventory_quantity": 0, "sku": "B"},
        ]}
        result = analyze_product_completeness(oos_product)
        oos_issues = [i for i in result["issues"] if i["field"] == "inventory"]
        self.assertGreater(len(oos_issues), 0)

    def test_product_with_null_rating(self):
        result = simulate_product_perception(BAD_PRODUCT)
        self.assertIsNotNone(result)  # Should not crash on None rating


# ── API Tests ────────────────────────────────────────────────────────

class TestAPI(unittest.TestCase):

    def setUp(self):
        from app import app
        self.client = app.test_client()

    def test_health_endpoint(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["status"], "healthy")

    def test_synthetic_analysis(self):
        r = self.client.get("/api/analyze/synthetic")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertIn("ai_readiness_score", data)
        self.assertGreater(data["ai_readiness_score"], 0)

    def test_product_list(self):
        r = self.client.get("/api/products")
        self.assertEqual(r.status_code, 200)
        self.assertGreater(r.get_json()["total"], 0)

    def test_product_not_found(self):
        r = self.client.get("/api/product/nonexistent")
        self.assertEqual(r.status_code, 404)

    def test_simulate_fix(self):
        r = self.client.post("/api/simulate-fix", json={
            "product_id": "prod_003",
            "fixes": {"title": "Wool Jacket", "description": "A warm wool jacket."}
        })
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertGreater(data["after"]["product_score"], data["before"]["product_score"])

    def test_simulate_fix_missing_body(self):
        r = self.client.post("/api/simulate-fix", json={})
        self.assertEqual(r.status_code, 400)


if __name__ == "__main__":
    unittest.main(verbosity=2)
