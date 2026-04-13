"""
ShopReady AI — Main Scoring Engine

Combines completeness analysis, trust signal scoring, and AI perception
simulation into a single AI Readiness Score with prioritized action plan.

The scoring formula:
- Completeness: 30% (do you have the data?)
- Trust Signals: 25% (can buyers trust you?)
- AI Perception: 30% (can AI agents represent you well?)
- Structured Data: 15% (is your data machine-readable?)

These weights reflect what matters for AI agent representation:
perception is weighted highest because it directly measures the outcome
we care about. Completeness is the foundation — you can't have good
perception without data. Trust is what converts a recommendation into
a purchase.
"""

import json
from typing import Any

from analyzers.completeness import analyze_store_completeness
from analyzers.trust_signals import analyze_store_trust
from analyzers.perception_simulator import simulate_store_perception


def calculate_structured_data_score(store_data: dict) -> dict:
    """
    Evaluate structured data quality — how machine-readable is the store data?
    
    AI agents parse structured data (metafields, tags, product types) more
    reliably than free-form descriptions. This score measures how well
    the store's data is organized for machine consumption.
    """
    products = store_data.get("products", [])
    issues = []
    recommendations = []

    scores = {
        "metafield_coverage": 0,
        "tag_quality": 0,
        "variant_structure": 0,
        "seo_structure": 0,
    }

    # Metafield coverage
    products_with_metafields = len([p for p in products if p.get("metafields")])
    if products:
        coverage = products_with_metafields / len(products)
        scores["metafield_coverage"] = round(coverage * 100)
        if coverage < 0.5:
            issues.append({
                "field": "metafields",
                "issue": f"Only {products_with_metafields}/{len(products)} products have structured metafields",
                "impact": "high",
                "fix": "Add metafields (material, care_instructions, country_of_origin) to all products",
            })

    # Tag quality
    all_tags = []
    for p in products:
        all_tags.extend(p.get("tags", []))

    products_with_tags = len([p for p in products if p.get("tags")])
    if products:
        tag_coverage = products_with_tags / len(products)
        avg_tags = len(all_tags) / len(products) if products else 0
        scores["tag_quality"] = min(100, round(tag_coverage * 60 + min(avg_tags, 8) * 5))

        if tag_coverage < 0.8:
            issues.append({
                "field": "tags",
                "issue": f"{len(products) - products_with_tags} products have no tags",
                "impact": "medium",
                "fix": "Add descriptive tags to all products for better AI discovery",
            })

    # Variant structure
    well_structured_variants = 0
    for p in products:
        variants = p.get("variants", [])
        if variants:
            has_sku = all(v.get("sku") for v in variants)
            has_structured_title = all("/" in v.get("title", "") for v in variants)
            if has_sku and (has_structured_title or len(variants) == 1):
                well_structured_variants += 1

    if products:
        scores["variant_structure"] = round(well_structured_variants / len(products) * 100)
        poorly_structured = len(products) - well_structured_variants
        if poorly_structured > 0:
            issues.append({
                "field": "variants",
                "issue": f"{poorly_structured} products have poorly structured variants (missing SKUs or unclear naming)",
                "impact": "medium",
                "fix": "Use consistent variant naming: 'Color / Size' format, and add SKUs to all variants",
            })

    # SEO structure
    products_with_full_seo = 0
    for p in products:
        seo = p.get("seo", {})
        if seo.get("title") and seo.get("description") and seo.get("url_handle"):
            products_with_full_seo += 1

    if products:
        scores["seo_structure"] = round(products_with_full_seo / len(products) * 100)
        if products_with_full_seo < len(products):
            issues.append({
                "field": "seo",
                "issue": f"Only {products_with_full_seo}/{len(products)} products have complete SEO data",
                "impact": "medium",
                "fix": "Fill in SEO title, description, and URL handle for all products",
            })

    overall = round(sum(scores.values()) / len(scores))

    return {
        "structured_data_score": overall,
        "component_scores": scores,
        "issues": issues,
        "recommendations": recommendations,
    }


def generate_prioritized_action_plan(
    completeness: dict,
    trust: dict,
    perception: dict,
    structured: dict,
) -> list:
    """
    Generate a ranked list of actions sorted by impact on AI readiness.
    
    This is NOT just a list of issues — it's a prioritized plan where
    the merchant knows exactly what to fix first for maximum impact.
    
    Priority formula:
    - Impact weight (critical=4, high=3, medium=2, low=1)
    - Number of products affected
    - Score improvement potential
    """
    actions = []

    # Collect all issues from all analyzers
    impact_values = {"critical": 4, "high": 3, "medium": 2, "low": 1}

    # Store-level issues from completeness
    for issue in completeness.get("store_issues", []):
        actions.append({
            "source": "completeness",
            "field": issue["field"],
            "issue": issue["issue"],
            "fix": issue["fix"],
            "impact": issue["impact"],
            "priority_score": impact_values.get(issue["impact"], 1) * 10,
            "scope": "store",
            "affected_products": "all",
        })

    # Product-level issues from completeness
    product_issue_groups = {}
    for product_result in completeness.get("product_results", []):
        for issue in product_result["issues"]:
            key = (issue["field"], issue["impact"])
            if key not in product_issue_groups:
                product_issue_groups[key] = {
                    "source": "completeness",
                    "field": issue["field"],
                    "issue": issue["issue"],
                    "fix": issue["fix"],
                    "impact": issue["impact"],
                    "affected_product_ids": [],
                    "affected_product_titles": [],
                }
            product_issue_groups[key]["affected_product_ids"].append(
                product_result["product_id"]
            )
            product_issue_groups[key]["affected_product_titles"].append(
                product_result["product_title"]
            )

    for key, group in product_issue_groups.items():
        num_affected = len(group["affected_product_ids"])
        actions.append({
            "source": "completeness",
            "field": group["field"],
            "issue": f"{group['issue']} (affects {num_affected} product{'s' if num_affected > 1 else ''})",
            "fix": group["fix"],
            "impact": group["impact"],
            "priority_score": impact_values.get(group["impact"], 1) * num_affected * 3,
            "scope": "product",
            "affected_products": group["affected_product_titles"],
        })

    # Trust signal issues
    for issue_text in trust.get("all_issues", []):
        actions.append({
            "source": "trust_signals",
            "field": "trust",
            "issue": issue_text,
            "fix": "",  # recommendations are separate
            "impact": "high",
            "priority_score": 20,
            "scope": "store",
            "affected_products": "all",
        })

    # Structured data issues
    for issue in structured.get("issues", []):
        actions.append({
            "source": "structured_data",
            "field": issue["field"],
            "issue": issue["issue"],
            "fix": issue["fix"],
            "impact": issue["impact"],
            "priority_score": impact_values.get(issue["impact"], 1) * 5,
            "scope": "store",
            "affected_products": "all",
        })

    # Perception-specific issues (low confidence products)
    for pp in perception.get("product_perceptions", []):
        if pp["confidence"] < 45:
            gaps = [g["aspect"] for g in pp["perception"]["cannot_describe"]]
            actions.append({
                "source": "perception",
                "field": "ai_perception",
                "issue": f"AI agents have LOW confidence representing '{pp['product_title']}'. Missing: {', '.join(gaps)}",
                "fix": f"Add data for: {', '.join(gaps)} to enable accurate AI representation",
                "impact": "critical",
                "priority_score": 35,
                "scope": "product",
                "affected_products": [pp["product_title"]],
            })

    # Sort by priority score (highest first)
    actions.sort(key=lambda x: x["priority_score"], reverse=True)

    # Add rank
    for i, action in enumerate(actions, 1):
        action["rank"] = i

    return actions


def run_full_analysis(store_data: dict) -> dict:
    """Run complete ShopReady AI analysis and return the full report."""

    # Run all analyzers
    completeness = analyze_store_completeness(store_data)
    trust = analyze_store_trust(store_data)
    perception = simulate_store_perception(store_data)
    structured = calculate_structured_data_score(store_data)

    # Calculate overall AI Readiness Score
    weights = {
        "completeness": 0.30,
        "trust": 0.25,
        "perception": 0.30,
        "structured": 0.15,
    }

    component_scores = {
        "completeness": completeness["overall_completeness_score"],
        "trust": trust["overall_trust_score"],
        "perception": perception["average_confidence"],
        "structured": structured["structured_data_score"],
    }

    overall_score = round(sum(
        component_scores[k] * weights[k]
        for k in weights
    ), 1)

    # Generate action plan
    action_plan = generate_prioritized_action_plan(
        completeness, trust, perception, structured
    )

    # Determine readiness level
    if overall_score >= 75:
        readiness_level = "AI Ready"
        readiness_description = "Your store is well-prepared for AI shopping agents. Focus on optimization."
    elif overall_score >= 50:
        readiness_level = "Partially Ready"
        readiness_description = "AI agents can represent your store, but with gaps. Address high-priority issues."
    elif overall_score >= 25:
        readiness_level = "Needs Work"
        readiness_description = "Significant gaps prevent AI agents from representing your store effectively."
    else:
        readiness_level = "Not Ready"
        readiness_description = "AI agents cannot reliably represent your store. Address critical issues immediately."

    return {
        "ai_readiness_score": overall_score,
        "readiness_level": readiness_level,
        "readiness_description": readiness_description,
        "component_scores": component_scores,
        "weights": weights,
        "completeness_report": completeness,
        "trust_report": trust,
        "perception_report": perception,
        "structured_data_report": structured,
        "action_plan": action_plan,
        "summary": {
            "total_products": len(store_data.get("products", [])),
            "total_issues": len(action_plan),
            "critical_actions": len([a for a in action_plan if a["impact"] == "critical"]),
            "top_3_actions": action_plan[:3],
        },
    }


if __name__ == "__main__":
    with open("data/synthetic_store.json") as f:
        store_data = json.load(f)

    report = run_full_analysis(store_data)

    # Print summary
    print(f"\n{'='*60}")
    print(f"  ShopReady AI — AI Readiness Report")
    print(f"  Store: {store_data['store']['name']}")
    print(f"{'='*60}\n")

    print(f"  Overall AI Readiness Score: {report['ai_readiness_score']}/100")
    print(f"  Status: {report['readiness_level']}")
    print(f"  {report['readiness_description']}\n")

    print(f"  Component Scores:")
    for component, score in report["component_scores"].items():
        weight = report["weights"][component]
        print(f"    {component:20s}: {score:5.1f}/100 (weight: {weight:.0%})")

    print(f"\n  Top Priority Actions:")
    for action in report["summary"]["top_3_actions"]:
        print(f"    #{action['rank']} [{action['impact'].upper()}] {action['issue']}")
        if action['fix']:
            print(f"        Fix: {action['fix']}")

    print(f"\n  Total Issues Found: {report['summary']['total_issues']}")
    print(f"  Critical Actions: {report['summary']['critical_actions']}")

    # Save full report
    with open("data/analysis_report.json", "w") as f:
        json.dump(report, f, indent=2)
    print(f"\n  Full report saved to data/analysis_report.json")
