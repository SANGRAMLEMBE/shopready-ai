"""
Trust Signal Scorer — Evaluates how trustworthy a store appears to AI agents.

AI shopping agents need to decide whether to recommend a store to buyers.
Trust signals are the data points that inform this decision. This module
scores the strength of a store's trust signals across multiple dimensions.

Key insight: AI agents don't just check if trust signals EXIST — they evaluate
whether they're CREDIBLE. A store with 2 five-star reviews is less trustworthy
than one with 50 reviews averaging 4.3 stars.
"""

from typing import Any
import re


def analyze_policy_quality(policy_text: str, policy_type: str) -> dict:
    """Analyze a policy for clarity, completeness, and AI-parseability."""
    if not policy_text or not policy_text.strip():
        return {
            "score": 0,
            "quality": "missing",
            "issues": [f"{policy_type} is completely missing"],
            "recommendations": [f"Add a comprehensive {policy_type}"],
        }

    issues = []
    recommendations = []
    score = 100  # Start at 100, deduct for problems

    word_count = len(policy_text.split())

    # Length check
    if word_count < 20:
        score -= 40
        issues.append(f"Policy is very brief ({word_count} words). AI agents may not find answers to buyer questions")
        recommendations.append("Expand policy to cover common scenarios and edge cases")
    elif word_count < 50:
        score -= 15
        issues.append(f"Policy could be more detailed ({word_count} words)")
        recommendations.append("Add more specific details and examples")

    # Specificity checks based on policy type
    if policy_type == "refund_policy":
        specificity_keywords = {
            "timeframe": ["days", "weeks", "hours", "business days", "calendar days"],
            "condition": ["unworn", "unused", "original", "tags", "packaging", "condition"],
            "method": ["refund", "credit", "exchange", "original payment", "store credit"],
            "exceptions": ["sale", "final", "clearance", "custom", "personalized"],
        }
    elif policy_type == "shipping_policy":
        specificity_keywords = {
            "timeframe": ["days", "business days", "weeks", "hours", "delivery"],
            "cost": ["free", "flat rate", "calculated", "shipping cost", "$", "₹"],
            "methods": ["standard", "express", "overnight", "priority", "ground"],
            "regions": ["domestic", "international", "countries", "worldwide", "states"],
        }
    else:
        specificity_keywords = {}

    policy_lower = policy_text.lower()
    for dimension, keywords in specificity_keywords.items():
        if not any(kw in policy_lower for kw in keywords):
            score -= 10
            issues.append(f"Policy doesn't clearly address {dimension}")
            recommendations.append(f"Add specific {dimension} information")

    # Ambiguity detection
    ambiguous_phrases = [
        "may vary", "subject to change", "at our discretion",
        "contact us for details", "terms apply", "see store for details",
        "results may vary", "depending on",
    ]
    ambiguity_count = sum(1 for phrase in ambiguous_phrases if phrase in policy_lower)
    if ambiguity_count > 0:
        score -= ambiguity_count * 8
        issues.append(f"Policy contains {ambiguity_count} ambiguous phrase(s) that AI agents cannot resolve")
        recommendations.append("Replace vague language with specific commitments")

    score = max(0, min(100, score))

    quality = "strong" if score >= 75 else "adequate" if score >= 50 else "weak" if score > 0 else "missing"

    return {
        "score": score,
        "quality": quality,
        "word_count": word_count,
        "issues": issues,
        "recommendations": recommendations,
    }


def analyze_review_credibility(trust_signals: dict, products: list) -> dict:
    """Analyze whether reviews are credible enough for AI agent trust."""
    issues = []
    recommendations = []
    score = 0

    reviews_enabled = trust_signals.get("reviews_enabled", False)
    total_reviews = trust_signals.get("total_reviews", 0)
    average_rating = trust_signals.get("average_rating", 0)

    if not reviews_enabled:
        return {
            "score": 0,
            "credibility": "none",
            "issues": ["Reviews are disabled — AI agents have no social proof to reference"],
            "recommendations": ["Enable product reviews immediately"],
        }

    # Review volume
    if total_reviews >= 100:
        score += 35
    elif total_reviews >= 50:
        score += 25
    elif total_reviews >= 20:
        score += 15
        issues.append(f"Only {total_reviews} total reviews — below the threshold most AI agents consider reliable")
        recommendations.append("Implement post-purchase review request emails")
    else:
        score += 5
        issues.append(f"Very few reviews ({total_reviews}). AI agents may not trust recommendations from this store")
        recommendations.append("Prioritize getting more reviews — consider incentive programs")

    # Rating distribution realism
    if average_rating:
        if 4.0 <= average_rating <= 4.7:
            score += 30  # Realistic and positive
        elif average_rating > 4.7:
            score += 15
            issues.append(f"Average rating of {average_rating} may appear artificially high to AI agents")
            recommendations.append("Authentic ratings between 4.0-4.6 are more credible than perfect scores")
        elif average_rating >= 3.5:
            score += 20
            issues.append(f"Average rating of {average_rating} is acceptable but not compelling")
        else:
            score += 5
            issues.append(f"Low average rating ({average_rating}) will cause AI agents to deprioritize recommendations")
            recommendations.append("Address product quality issues reflected in reviews")

    # Per-product review coverage
    products_with_reviews = len([p for p in products if p.get("reviews_count", 0) > 0])
    products_without_reviews = len(products) - products_with_reviews
    if products_without_reviews > 0:
        coverage_pct = round(products_with_reviews / len(products) * 100)
        if coverage_pct < 50:
            score -= 10
            issues.append(f"Only {coverage_pct}% of products have reviews. AI agents cannot vouch for unreviewed products")
            recommendations.append("Focus review collection on products with zero reviews")
        score += min(25, int(coverage_pct * 0.25))
    else:
        score += 25

    # Review depth (products with enough reviews to be statistically meaningful)
    well_reviewed = len([p for p in products if p.get("reviews_count", 0) >= 10])
    score += min(10, well_reviewed * 2)

    score = max(0, min(100, score))
    credibility = "strong" if score >= 70 else "moderate" if score >= 40 else "weak"

    return {
        "score": score,
        "credibility": credibility,
        "total_reviews": total_reviews,
        "average_rating": average_rating,
        "products_with_reviews": products_with_reviews,
        "products_without_reviews": products_without_reviews,
        "issues": issues,
        "recommendations": recommendations,
    }


def analyze_social_proof(trust_signals: dict) -> dict:
    """Analyze social media and external trust signals."""
    issues = []
    recommendations = []
    score = 0

    social = trust_signals.get("social_proof", {})
    active_channels = {k: v for k, v in social.items() if v}

    if not active_channels:
        score = 10
        issues.append("No social media presence linked. AI agents use social proof as a legitimacy signal")
        recommendations.append("Link active social media profiles to your store")
    elif len(active_channels) == 1:
        score = 50
        issues.append(f"Only 1 social channel linked ({list(active_channels.keys())[0]})")
        recommendations.append("Link additional social channels for stronger trust signal")
    else:
        score = 80

    # SSL check
    if trust_signals.get("ssl_certificate"):
        score = min(100, score + 10)
    else:
        score = max(0, score - 20)
        issues.append("No SSL certificate detected — critical trust failure")
        recommendations.append("Enable SSL immediately")

    return {
        "score": score,
        "active_channels": list(active_channels.keys()),
        "issues": issues,
        "recommendations": recommendations,
    }


def analyze_store_trust(store_data: dict) -> dict:
    """Run full trust signal analysis on a store."""
    store = store_data.get("store", {})
    products = store_data.get("products", [])
    policies = store.get("policies", {})
    trust_signals = store.get("trust_signals", {})

    # Analyze each policy
    policy_results = {}
    for policy_type in ["refund_policy", "shipping_policy", "privacy_policy", "terms_of_service"]:
        policy_text = policies.get(policy_type, "")
        policy_results[policy_type] = analyze_policy_quality(policy_text, policy_type)

    # Analyze reviews
    review_result = analyze_review_credibility(trust_signals, products)

    # Analyze social proof
    social_result = analyze_social_proof(trust_signals)

    # Calculate weighted trust score
    # Weights reflect importance for AI agent trust decisions
    weights = {
        "refund_policy": 0.25,       # Most asked question
        "shipping_policy": 0.20,     # Second most asked
        "reviews": 0.25,             # Social proof is huge
        "social_proof": 0.10,        # External validation
        "privacy_policy": 0.10,      # Required but less critical for purchase
        "terms_of_service": 0.05,    # Least impactful
        "faq_coverage": 0.05,        # Helps but not critical
    }

    # FAQ quick check
    faq = store.get("faq", [])
    faq_score = min(100, len(faq) * 12.5)  # 8 FAQs = 100

    component_scores = {
        "refund_policy": policy_results["refund_policy"]["score"],
        "shipping_policy": policy_results["shipping_policy"]["score"],
        "reviews": review_result["score"],
        "social_proof": social_result["score"],
        "privacy_policy": policy_results["privacy_policy"]["score"],
        "terms_of_service": policy_results["terms_of_service"]["score"],
        "faq_coverage": faq_score,
    }

    overall_score = sum(
        component_scores[k] * weights[k]
        for k in weights
    )

    # Collect all issues and recommendations
    all_issues = []
    all_recommendations = []
    for policy_type, result in policy_results.items():
        all_issues.extend(result["issues"])
        all_recommendations.extend(result["recommendations"])
    all_issues.extend(review_result["issues"])
    all_issues.extend(social_result["issues"])
    all_recommendations.extend(review_result["recommendations"])
    all_recommendations.extend(social_result["recommendations"])

    return {
        "overall_trust_score": round(overall_score, 1),
        "component_scores": component_scores,
        "policy_analysis": policy_results,
        "review_analysis": review_result,
        "social_analysis": social_result,
        "all_issues": all_issues,
        "all_recommendations": all_recommendations,
        "trust_level": (
            "strong" if overall_score >= 70
            else "moderate" if overall_score >= 45
            else "weak"
        ),
    }


if __name__ == "__main__":
    import json

    with open("data/synthetic_store.json") as f:
        store_data = json.load(f)

    results = analyze_store_trust(store_data)
    print(json.dumps(results, indent=2))
