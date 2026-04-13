"""
AI Perception Simulator — Shows merchants how AI agents actually see their store.

This is the core differentiator. Instead of just checking if data exists,
we simulate what an AI shopping agent would actually say about each product.
Then we compare that against what the merchant WANTS the agent to say.

Architecture decision: We simulate perception using rule-based heuristics
rather than calling a live LLM. This makes the system:
1. Reproducible (same input = same output)
2. Fast (no API latency)
3. Reliable (no LLM downtime)
4. Explainable (we can show WHY the AI would say something)

If an LLM integration is available, it can enhance this — but the system
works without one. This is the deterministic/LLM boundary from Decision 002.
"""

from typing import Any


def simulate_product_perception(product: dict) -> dict:
    """
    Simulate how an AI shopping agent would perceive and describe a product.
    
    Returns:
    - what the AI would say (generated summary)
    - what it COULDN'T say (information gaps)
    - confidence level in its representation
    - specific perception issues
    """
    title = product.get("title", "")
    description = product.get("description", "")
    images = product.get("images", [])
    metafields = product.get("metafields", {})
    tags = product.get("tags", [])
    variants = product.get("variants", [])
    reviews_count = product.get("reviews_count", 0)
    average_rating = product.get("average_rating")
    seo = product.get("seo", {})
    product_type = product.get("product_type", "")

    perception = {
        "can_describe": [],      # Things an AI agent CAN confidently say
        "cannot_describe": [],   # Things it CANNOT say (data missing)
        "might_hallucinate": [], # Things it might make up (data ambiguous)
        "confidence": 0,
        "issues": [],
    }

    # --- What can the AI say? ---

    # Product identity
    if title and len(title.split()) > 1:
        perception["can_describe"].append({
            "aspect": "product_identity",
            "statement": f"This is a {title}",
            "source": "title",
        })
    elif title:
        perception["might_hallucinate"].append({
            "aspect": "product_identity",
            "risk": f"Title is just '{title}' — AI may guess what kind of {title.lower()} this is",
            "example": f"AI might say 'This is a casual {title.lower()}' or 'This is a winter {title.lower()}' with no basis",
        })

    # Material information
    material = metafields.get("material", "")
    if material:
        perception["can_describe"].append({
            "aspect": "material",
            "statement": f"Made from {material}",
            "source": "metafields.material",
        })
    elif description:
        # Check if material is mentioned in description
        material_keywords = ["cotton", "wool", "linen", "polyester", "silk", "leather",
                           "denim", "recycled", "organic", "synthetic", "nylon", "merino"]
        found_materials = [kw for kw in material_keywords if kw in description.lower()]
        if found_materials:
            perception["can_describe"].append({
                "aspect": "material",
                "statement": f"Contains {', '.join(found_materials)} (extracted from description)",
                "source": "description (inferred)",
            })
        else:
            perception["cannot_describe"].append({
                "aspect": "material",
                "gap": "No material information available — AI cannot answer 'what is this made of?'",
            })
    else:
        perception["cannot_describe"].append({
            "aspect": "material",
            "gap": "No material information — AI will either skip this or guess",
        })

    # Price and availability
    if variants:
        prices = [float(v.get("price", 0)) for v in variants if v.get("price")]
        in_stock = [v for v in variants if v.get("inventory_quantity", 0) > 0]
        if prices:
            min_price, max_price = min(prices), max(prices)
            price_str = f"₹{min_price:.0f}" if min_price == max_price else f"₹{min_price:.0f}-₹{max_price:.0f}"
            perception["can_describe"].append({
                "aspect": "pricing",
                "statement": f"Priced at {price_str}",
                "source": "variants",
            })
        if in_stock:
            sizes = [v.get("title", "").split(" / ")[-1] for v in in_stock if " / " in v.get("title", "")]
            if sizes:
                perception["can_describe"].append({
                    "aspect": "availability",
                    "statement": f"Available in sizes: {', '.join(sizes)}",
                    "source": "variants.inventory",
                })
        else:
            perception["issues"].append({
                "aspect": "availability",
                "problem": "All variants out of stock — AI agent would recommend a product buyers can't purchase",
                "impact": "critical",
            })

    # Fit and sizing
    fit_keywords = ["slim", "relaxed", "regular", "oversized", "tailored", "loose",
                   "fitted", "straight", "skinny", "wide"]
    found_fit = [kw for kw in fit_keywords if kw in (description + " " + title).lower()]
    if found_fit:
        perception["can_describe"].append({
            "aspect": "fit",
            "statement": f"Fit type: {found_fit[0]}",
            "source": "title/description",
        })
    else:
        perception["might_hallucinate"].append({
            "aspect": "fit",
            "risk": "No fit information — AI may default to 'regular fit' or omit entirely",
            "example": "Buyer asks 'will this fit me?' and AI has no data to answer",
        })

    # Care instructions
    care = metafields.get("care_instructions", "")
    if care:
        perception["can_describe"].append({
            "aspect": "care",
            "statement": f"Care: {care}",
            "source": "metafields.care_instructions",
        })
    else:
        perception["cannot_describe"].append({
            "aspect": "care",
            "gap": "No care instructions — buyer might ruin the product",
        })

    # Reviews and social proof
    if reviews_count and reviews_count > 0 and average_rating:
        perception["can_describe"].append({
            "aspect": "social_proof",
            "statement": f"Rated {average_rating}/5 based on {reviews_count} reviews",
            "source": "reviews",
        })
    else:
        perception["cannot_describe"].append({
            "aspect": "social_proof",
            "gap": "No reviews — AI agent cannot vouch for product quality",
        })

    # Visual representation
    images_with_alt = [img for img in images if img.get("alt")]
    if images_with_alt:
        perception["can_describe"].append({
            "aspect": "visual",
            "statement": f"Visual context from {len(images_with_alt)} described image(s)",
            "source": "images.alt",
        })
    elif images:
        perception["might_hallucinate"].append({
            "aspect": "visual",
            "risk": f"{len(images)} image(s) exist but without alt text — AI text agents can't use them",
            "example": "An AI without vision sees the product as text-only, missing color and style cues",
        })
    else:
        perception["cannot_describe"].append({
            "aspect": "visual",
            "gap": "No images at all — AI has zero visual context for this product",
        })

    # --- Calculate perception confidence ---
    total_aspects = 8  # identity, material, price, availability, fit, care, reviews, visual
    confident_aspects = len(perception["can_describe"])
    hallucination_risks = len(perception["might_hallucinate"])
    gaps = len(perception["cannot_describe"])

    confidence = round((confident_aspects / total_aspects) * 100)

    # Penalize hallucination risks more than gaps (hallucination is worse than silence)
    confidence = max(0, confidence - (hallucination_risks * 8))

    perception["confidence"] = confidence

    # Generate simulated AI representation
    perception["simulated_response"] = _generate_simulated_response(
        product, perception
    )

    return {
        "product_id": product.get("id", "unknown"),
        "product_title": title or "Untitled Product",
        "perception": perception,
        "confidence": confidence,
        "confidence_level": (
            "high" if confidence >= 70
            else "moderate" if confidence >= 45
            else "low"
        ),
        "summary": {
            "aspects_covered": confident_aspects,
            "aspects_missing": gaps,
            "hallucination_risks": hallucination_risks,
            "total_aspects": total_aspects,
        },
    }


def _generate_simulated_response(product: dict, perception: dict) -> dict:
    """
    Generate what an AI shopping agent would actually say to a buyer.
    
    This creates two versions:
    1. What the AI would say WITH CURRENT DATA
    2. What the AI COULD say if all gaps were filled
    """
    title = product.get("title", "Unknown Product")
    description = product.get("description", "")
    metafields = product.get("metafields", {})

    # Current AI response (based on available data)
    current_parts = []
    for item in perception["can_describe"]:
        current_parts.append(item["statement"])

    # Note what's missing
    gaps_text = []
    for item in perception["cannot_describe"]:
        gaps_text.append(item["gap"])

    # Hallucination warnings
    hallucination_text = []
    for item in perception["might_hallucinate"]:
        hallucination_text.append(item["example"])

    # Build ideal response
    ideal_parts = current_parts.copy()
    ideal_additions = []
    for gap in perception["cannot_describe"]:
        ideal_additions.append(f"[Could say: {gap['aspect']} info]")

    return {
        "current_representation": " | ".join(current_parts) if current_parts else "AI agent has insufficient data to represent this product.",
        "information_gaps": gaps_text,
        "hallucination_risks": hallucination_text,
        "ideal_representation": " | ".join(ideal_parts + ideal_additions),
        "improvement_potential": len(perception["cannot_describe"]) + len(perception["might_hallucinate"]),
    }


def simulate_store_perception(store_data: dict) -> dict:
    """Run perception simulation across all products."""
    products = store_data.get("products", [])

    product_perceptions = [simulate_product_perception(p) for p in products]

    # Overall metrics
    confidences = [p["confidence"] for p in product_perceptions]
    avg_confidence = round(sum(confidences) / len(confidences)) if confidences else 0

    high_confidence = len([c for c in confidences if c >= 70])
    moderate_confidence = len([c for c in confidences if 45 <= c < 70])
    low_confidence = len([c for c in confidences if c < 45])

    # Most common gaps across all products
    all_gaps = []
    for pp in product_perceptions:
        for gap in pp["perception"]["cannot_describe"]:
            all_gaps.append(gap["aspect"])

    gap_frequency = {}
    for gap in all_gaps:
        gap_frequency[gap] = gap_frequency.get(gap, 0) + 1

    common_gaps = sorted(gap_frequency.items(), key=lambda x: x[1], reverse=True)

    return {
        "average_confidence": avg_confidence,
        "confidence_level": (
            "high" if avg_confidence >= 70
            else "moderate" if avg_confidence >= 45
            else "low"
        ),
        "product_perceptions": product_perceptions,
        "distribution": {
            "high_confidence": high_confidence,
            "moderate_confidence": moderate_confidence,
            "low_confidence": low_confidence,
        },
        "common_gaps": [
            {"aspect": gap, "affected_products": count}
            for gap, count in common_gaps
        ],
    }


if __name__ == "__main__":
    import json

    with open("data/synthetic_store.json") as f:
        store_data = json.load(f)

    results = simulate_store_perception(store_data)
    print(json.dumps(results, indent=2))
