# ShopReady AI — Technical Document

## System Architecture

The system has 4 layers, each with a clear responsibility boundary:

```
DATA INGESTION → ANALYSIS ENGINE → SCORING & PRIORITIZATION → OUTPUT
```

**Data Ingestion Layer** — `shopify_connector.py`
Handles Shopify Admin API (GraphQL) communication. Supports two modes: live (real Shopify store) and synthetic (local JSON). Both produce identical normalized data structures, so the rest of the system doesn't know or care which mode is active.

**Analysis Engine** — `analyzers/`
Three independent analyzers that each evaluate a different dimension:
- `completeness.py` — 11 product checks + 6 store checks for missing/incomplete data
- `trust_signals.py` — Policy quality, review credibility, social proof strength
- `perception_simulator.py` — Simulates how AI agents would interpret and describe each product

**Scoring & Prioritization** — `scoring_engine.py`
Combines analyzer outputs into a weighted composite score (0-100) and generates a prioritized action plan ranked by impact.

**Output Layer** — `app.py` + React dashboard
Flask REST API serving analysis results. React dashboard with 4 views: overview, products, perception comparison, action plan.

## Components & Data Flow

### Shopify Connector

GraphQL queries fetch products (first 50), shop info, and policies. Data is normalized into our internal format:
```
{store: {name, policies, faq, trust_signals}, products: [...]}
```

Retry logic: 3 attempts with exponential backoff (1s, 2s, 4s). Rate limit handling (HTTP 429). Falls back to synthetic data with warning on any connection failure.

### Completeness Analyzer

Each check has an assigned impact level (critical/high/medium/low) based on how much its absence degrades AI agent representation.

Critical checks: product title quality, description existence, image existence
High checks: image alt text, product type, inventory availability
Medium checks: SEO title/description, structured metafields, tags
Store-level: refund policy (critical), shipping policy (critical), FAQ coverage (high)

Score: `checks_passed / total_checks × 100` per product. Store overall: 40% store-level + 60% average product-level.

### Trust Signal Scorer

Evaluates policies beyond existence — checks specificity (does the return policy mention a timeframe?), ambiguity (flags phrases like "may vary" that AI agents can't resolve), and completeness.

Review credibility uses volume and distribution realism: 4.0-4.7 average ratings score higher than 4.9+ (suspiciously perfect scores reduce credibility). Per-product review coverage is checked — unreviewed products can't be vouched for.

Weighted formula: refund policy 25%, reviews 25%, shipping policy 20%, social proof 10%, privacy 10%, ToS 5%, FAQ 5%.

### AI Perception Simulator

For each product, evaluates 8 aspects: identity, material, pricing, availability, fit, care, social proof, visual context.

Each aspect is classified as:
- **can_describe** — AI has data and can make a confident statement (with source)
- **cannot_describe** — no data available (gap)
- **might_hallucinate** — data is ambiguous, AI might guess (worse than a gap)

Confidence score: `(confident_aspects / 8) × 100`, with hallucination risks penalized more heavily than gaps (hallucination is worse than silence).

### Scoring Engine

```
overall = completeness × 0.30 + trust × 0.25 + perception × 0.30 + structured × 0.15
```

Action plan ranking: `priority = impact_value × affected_count × scope_multiplier`
- Impact values: critical=4, high=3, medium=2, low=1
- Store-wide issues get 10× scope multiplier, product-specific get 3×

## AI vs. Deterministic Code Boundary

This is a deliberate architectural decision.

**Deterministic code handles:**
- Field existence checks, length thresholds, keyword matching
- Score calculation (weighted formulas), action plan ranking
- Data normalization and validation

**AI/LLM handles (currently rule-based, upgradeable):**
- Perception simulation: "What would an AI agent say about this?"
- Quality assessment beyond existence
- Ambiguity detection in descriptions and policies

**Why this boundary exists:**
- Deterministic code is testable, reproducible, and fast
- LLM output varies between calls — unacceptable for scoring
- If LLM API fails, 70% of the system still works perfectly
- Merchants can understand and trust deterministic rules

**Upgrade path:** Send product data to an actual LLM with the prompt "You are a shopping agent. Based on this data, describe this product to a buyer." Compare output against merchant's intended representation.

## Failure Handling

**Shopify API down:** 3 retries with exponential backoff → fallback to synthetic data with warning banner. Never show stale data without warning.

**Malformed product data:** Each analyzer wraps individual product analysis in try/except. A single broken product doesn't crash the scan — it gets score 0 with a data format error, and the report continues.

**Store has 0 products:** Returns early with score 0, readiness level "Not Ready", single action: "Add products before scanning."

**API endpoint errors:** All endpoints wrapped in error handler decorator that returns structured JSON errors with appropriate HTTP status codes (400, 401, 404, 500, 502).

**Score edge cases:** All scores clamped to 0-100 with `max(0, min(100, score))`. Division by zero checks on all ratio calculations. None/null handling for optional fields like `average_rating`.

## Known Limitations

1. **No image quality analysis** — checks existence and alt text, not whether images are good
2. **Rule-based perception** — simulates patterns, not actual AI agent behavior
3. **English-only** — keyword checks assume English descriptions
4. **No historical tracking** — each scan is independent, no trend data
5. **50-product limit** — GraphQL query fetches first 50 products; pagination not implemented

## What We Would Improve With More Time

1. Live LLM perception testing against GPT/Claude/Gemini
2. Shopify app with OAuth for one-click install
3. "Apply fix" button that writes changes via Shopify Admin API
4. Multi-language support with language detection
5. Image quality scoring via vision models
6. Historical score tracking with trend charts
7. Pagination for large stores (1000+ products)
