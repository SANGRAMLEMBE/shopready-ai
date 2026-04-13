"""
Completeness Analyzer — Deterministic checks for missing/incomplete store data.

This module checks what data exists and what's missing. It does NOT judge quality
(that's the perception simulator's job). It answers: "Does this store have the
minimum data an AI agent needs to represent it?"

Scoring: Each check has a weight based on how much its absence degrades AI
agent representation. Missing product descriptions are weighted higher than
missing alt text because an AI literally cannot describe a product without one.
"""

from typing import Any


# Impact weights: how much does this gap hurt AI representation?
# Critical = AI agent cannot function without it
# High = AI agent will give poor/incomplete answers
# Medium = AI agent will miss nuances
# Low = Minor quality reduction
IMPACT_LEVELS = {
    "critical": {"weight": 1.0, "label": "Critical"},
    "high": {"weight": 0.75, "label": "High"},
    "medium": {"weight": 0.5, "label": "Medium"},
    "low": {"weight": 0.25, "label": "Low"},
}


def analyze_product_completeness(product: dict) -> dict:
    """Analyze a single product for data completeness gaps."""
    issues = []
    checks_passed = 0
    total_checks = 0

    # --- Critical checks ---

    # Product title quality
    total_checks += 1
    title = product.get("title", "")
    if not title:
        issues.append({
            "field": "title",
            "issue": "Product has no title",
            "impact": "critical",
            "fix": "Add a descriptive product title including key attributes (material, style, use case)",
        })
    elif len(title.split()) <= 1:
        issues.append({
            "field": "title",
            "issue": f"Product title is too generic: '{title}'",
            "impact": "critical",
            "fix": "Expand title to include material, style, or distinguishing features. Example: 'Recycled Denim Slim Fit Jacket' instead of 'Jacket'",
        })
    else:
        checks_passed += 1

    # Product description
    total_checks += 1
    desc = product.get("description", "")
    if not desc:
        issues.append({
            "field": "description",
            "issue": "Product has no description — AI agents cannot represent this product",
            "impact": "critical",
            "fix": "Write a description covering: what it is, key materials/features, who it's for, and how it fits/feels",
        })
    elif len(desc.split()) < 20:
        issues.append({
            "field": "description",
            "issue": f"Description is too brief ({len(desc.split())} words). AI agents need detail to differentiate products",
            "impact": "high",
            "fix": "Expand to 50+ words covering materials, fit, use cases, and care instructions",
        })
    else:
        checks_passed += 1

    # Images
    total_checks += 1
    images = product.get("images", [])
    if not images:
        issues.append({
            "field": "images",
            "issue": "No product images. AI agents with vision capabilities cannot evaluate the product",
            "impact": "critical",
            "fix": "Add at least 2 images: one clear product shot and one lifestyle/context image",
        })
    elif len(images) < 2:
        issues.append({
            "field": "images",
            "issue": "Only 1 image. Multiple angles help AI agents describe products accurately",
            "impact": "medium",
            "fix": "Add additional images showing different angles, details, or the product in use",
        })
    else:
        checks_passed += 1

    # --- High impact checks ---

    # Image alt text
    total_checks += 1
    images_without_alt = [img for img in images if not img.get("alt")]
    if images and images_without_alt:
        issues.append({
            "field": "image_alt_text",
            "issue": f"{len(images_without_alt)} of {len(images)} images missing alt text. AI agents use alt text as image context",
            "impact": "high",
            "fix": "Add descriptive alt text to each image: describe what's shown, the color, angle, and context",
        })
    elif images:
        checks_passed += 1

    # Product type
    total_checks += 1
    if not product.get("product_type"):
        issues.append({
            "field": "product_type",
            "issue": "No product type/category set. AI agents use this for filtering and grouping",
            "impact": "high",
            "fix": "Set a clear product type (e.g., 'Sweaters', 'Jeans', 'Accessories')",
        })
    else:
        checks_passed += 1

    # Variants with SKU
    total_checks += 1
    variants = product.get("variants", [])
    variants_without_sku = [v for v in variants if not v.get("sku")]
    if variants_without_sku:
        issues.append({
            "field": "variant_sku",
            "issue": f"{len(variants_without_sku)} variants missing SKU",
            "impact": "medium",
            "fix": "Add SKU codes to all variants for proper inventory tracking",
        })
    else:
        checks_passed += 1

    # Tags
    total_checks += 1
    tags = product.get("tags", [])
    if not tags:
        issues.append({
            "field": "tags",
            "issue": "No product tags. Tags help AI agents understand product attributes and find relevant products",
            "impact": "medium",
            "fix": "Add 5-10 relevant tags covering material, style, occasion, season, and key features",
        })
    elif len(tags) < 3:
        issues.append({
            "field": "tags",
            "issue": f"Only {len(tags)} tags. More tags improve AI agent discovery",
            "impact": "low",
            "fix": "Add more tags for material, occasion, season, fit, and style",
        })
    else:
        checks_passed += 1

    # --- Medium impact checks ---

    # SEO title
    total_checks += 1
    seo = product.get("seo", {})
    if not seo.get("title"):
        issues.append({
            "field": "seo_title",
            "issue": "No SEO title. AI agents in search contexts use this as primary representation",
            "impact": "medium",
            "fix": "Add SEO title: [Product Name] | [Key Feature] | [Brand]",
        })
    else:
        checks_passed += 1

    # SEO description
    total_checks += 1
    if not seo.get("description"):
        issues.append({
            "field": "seo_description",
            "issue": "No SEO/meta description. This is often what AI search agents show to users",
            "impact": "medium",
            "fix": "Write a 120-160 character meta description highlighting the key selling point",
        })
    else:
        checks_passed += 1

    # Metafields (material, care)
    total_checks += 1
    metafields = product.get("metafields", {})
    if not metafields:
        issues.append({
            "field": "metafields",
            "issue": "No structured metafields (material, care, origin). AI agents need structured data for comparison",
            "impact": "medium",
            "fix": "Add metafields for material, care_instructions, and country_of_origin at minimum",
        })
    elif "material" not in metafields:
        issues.append({
            "field": "metafields.material",
            "issue": "Material information not in structured metafields",
            "impact": "medium",
            "fix": "Add material composition as a structured metafield",
        })
    else:
        checks_passed += 1

    # Inventory availability
    total_checks += 1
    total_inventory = sum(v.get("inventory_quantity", 0) for v in variants)
    out_of_stock_variants = [v for v in variants if v.get("inventory_quantity", 0) == 0]
    if total_inventory == 0:
        issues.append({
            "field": "inventory",
            "issue": "Product is completely out of stock across all variants",
            "impact": "high",
            "fix": "Restock or consider hiding from AI agent channels until available",
        })
    elif len(out_of_stock_variants) > len(variants) * 0.5:
        issues.append({
            "field": "inventory",
            "issue": f"{len(out_of_stock_variants)} of {len(variants)} variants out of stock. AI agents may recommend unavailable options",
            "impact": "medium",
            "fix": "Restock popular variants or clearly mark availability in product data",
        })
    else:
        checks_passed += 1

    # Calculate completeness score
    score = (checks_passed / total_checks * 100) if total_checks > 0 else 0

    return {
        "product_id": product.get("id", "unknown"),
        "product_title": product.get("title", "Untitled"),
        "completeness_score": round(score, 1),
        "checks_passed": checks_passed,
        "total_checks": total_checks,
        "issues": issues,
        "issue_count_by_impact": {
            level: len([i for i in issues if i["impact"] == level])
            for level in IMPACT_LEVELS
        },
    }


def analyze_store_completeness(store_data: dict) -> dict:
    """Analyze entire store for completeness gaps."""
    store = store_data.get("store", {})
    products = store_data.get("products", [])

    store_issues = []

    # Check store-level policies
    policies = store.get("policies", {})
    policy_checks = {
        "refund_policy": {
            "impact": "critical",
            "issue": "No return/refund policy. AI agents cannot answer 'can I return this?' — the #1 trust question",
            "fix": "Add a clear return policy covering timeframe, conditions, and refund method",
        },
        "shipping_policy": {
            "impact": "critical",
            "issue": "No shipping policy. AI agents cannot answer delivery questions — a primary purchase blocker",
            "fix": "Add shipping policy with delivery timeframes, costs, and available regions",
        },
        "privacy_policy": {
            "impact": "medium",
            "issue": "No privacy policy. Reduces trust signal strength",
            "fix": "Add a privacy policy covering data collection, usage, and third-party sharing",
        },
        "terms_of_service": {
            "impact": "low",
            "issue": "No terms of service",
            "fix": "Add terms of service for legal completeness",
        },
    }

    for policy_key, check in policy_checks.items():
        policy_value = policies.get(policy_key, "")
        if not policy_value or not policy_value.strip():
            store_issues.append({
                "field": f"policies.{policy_key}",
                "issue": check["issue"],
                "impact": check["impact"],
                "fix": check["fix"],
            })

    # Check FAQ coverage
    faq = store.get("faq", [])
    if not faq:
        store_issues.append({
            "field": "faq",
            "issue": "No FAQ section. AI agents use FAQs to answer common buyer questions without hallucinating",
            "impact": "high",
            "fix": "Add FAQ covering: sizing, shipping times, returns process, care instructions, and sustainability claims",
        })
    elif len(faq) < 5:
        store_issues.append({
            "field": "faq",
            "issue": f"Only {len(faq)} FAQ entries. More FAQs reduce AI agent hallucination risk",
            "impact": "medium",
            "fix": "Expand to 8-12 FAQs covering common buyer concerns",
        })

    # Check trust signals
    trust = store.get("trust_signals", {})
    if not trust.get("reviews_enabled"):
        store_issues.append({
            "field": "trust_signals.reviews",
            "issue": "Reviews are disabled. AI agents use reviews as social proof when recommending",
            "impact": "high",
            "fix": "Enable product reviews and encourage customers to leave feedback",
        })

    # Analyze each product
    product_results = [analyze_product_completeness(p) for p in products]

    # Calculate overall store score
    product_scores = [r["completeness_score"] for r in product_results]
    avg_product_score = sum(product_scores) / len(product_scores) if product_scores else 0

    # Store-level score: what percentage of store-level checks pass
    total_store_checks = len(policy_checks) + 2  # policies + faq + trust
    store_checks_passed = total_store_checks - len(store_issues)
    store_score = (store_checks_passed / total_store_checks * 100) if total_store_checks > 0 else 0

    # Weighted overall: 40% store-level, 60% product-level
    overall_score = round(store_score * 0.4 + avg_product_score * 0.6, 1)

    return {
        "overall_completeness_score": overall_score,
        "store_score": round(store_score, 1),
        "average_product_score": round(avg_product_score, 1),
        "store_issues": store_issues,
        "product_results": product_results,
        "summary": {
            "total_products": len(products),
            "products_with_critical_issues": len([
                r for r in product_results
                if r["issue_count_by_impact"]["critical"] > 0
            ]),
            "total_issues": sum(len(r["issues"]) for r in product_results) + len(store_issues),
            "critical_issues": sum(r["issue_count_by_impact"]["critical"] for r in product_results)
                + len([i for i in store_issues if i["impact"] == "critical"]),
        },
    }


if __name__ == "__main__":
    import json

    with open("data/synthetic_store.json") as f:
        store_data = json.load(f)

    results = analyze_store_completeness(store_data)
    print(json.dumps(results, indent=2))
