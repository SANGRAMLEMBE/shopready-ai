# ShopReady AI — Decision Log

## Decision 001: Track Selection
**Date:** 2026-04-13  
**Decision:** Chose Track 5 (AI Representation Optimizer) over Tracks 1-4  
**Reasoning:** Track 5 is explicitly called out as closest to the problems Kasparro works on daily and gives the most direct signal into internship evaluation. While Tracks 1-3 are consumer-facing, Track 5 solves the supply-side problem that enables all other tracks. If AI agents can't understand a store's products properly, no shopping agent polish matters.  
**Tradeoff:** More product-intensive, fewer flashy demos. Betting on depth of thinking over surface polish.

## Decision 002: Architecture — Deterministic Analysis + LLM Perception Sim
**Date:** 2026-04-13  
**Decision:** Split analysis into deterministic checks (completeness, schema validation) and LLM-based perception simulation.  
**Reasoning:** Deterministic code handles objective measurement (missing fields, empty policies, no images). LLM handles subjective quality — "would an AI agent understand this product well enough to recommend it?" This boundary matters because deterministic checks are reliable and fast; LLM adds insight but can fail. If LLM is down, merchants still get the completeness report.  
**Alternative considered:** Pure LLM analysis for everything. Rejected — slow, expensive, non-reproducible.

## Decision 003: Synthetic Data Strategy
**Date:** 2026-04-13  
**Decision:** Build synthetic store data with deliberately varied product quality.  
**Reasoning:** Hackathon allows synthetic data. Uniform quality wouldn't showcase the analyzer's differentiation ability. We need good, mediocre, and terrible products to demonstrate scoring range.

## Decision 004: Tech Stack
**Date:** 2026-04-13  
**Decision:** Python (FastAPI) backend, React frontend dashboard.  
**Reasoning:** Python is strongest skill. FastAPI gives async endpoints with auto-docs. React for interactive dashboard — the dashboard IS the product experience (20% of judging weight).  
**Tradeoff:** Heavier frontend than simple HTML, but justified by UX requirements.

## Decision 005: Scoring System Design
**Date:** 2026-04-13  
**Decision:** Weighted composite score (0-100) across 5 dimensions, issues tagged by impact level.  
**Reasoning:** Single number is memorable ("your store is 43/100 AI-ready"). But without breakdown it's useless. Each dimension gets sub-score. Issues ranked by estimated impact on AI agent perception — missing return policy matters more than missing meta description.  
**Alternative considered:** Pass/fail checklist. Rejected — doesn't prioritize what to fix first.

## Decision 007: Flask over FastAPI
**Date:** 2026-04-14  
**Decision:** Switched from FastAPI to Flask for the API server.  
**Reasoning:** FastAPI unavailable in deployment environment. Flask pre-installed. Rather than fighting the environment, we adapted. Flask provides everything needed: routing, JSON responses, test client. Pragmatic decision — in production FastAPI would be stronger for async, but for hackathon demo Flask is equally capable.  
**Tradeoff:** Lost auto-generated API docs and async. Gained zero dependency friction.

## Decision 008: Manual CORS over flask-cors
**Date:** 2026-04-14  
**Decision:** Implemented CORS headers manually via @after_request decorator.  
**Reasoning:** flask-cors unavailable. CORS is just 3 HTTP headers — 8 lines of code vs importing an entire package. Understanding the underlying mechanism is better than depending on a library.

## Decision 009: Simulate-Fix as Core Feature
**Date:** 2026-04-14  
**Decision:** Built "what-if" simulator showing score impact of fixing specific products.  
**Reasoning:** Diagnostic tool showing problems without solutions feels incomplete. Simulate-fix bridges the gap: "If you fix 'Jacket', your score jumps from 64.3 to 68.3." NOT automated fixing — merchant still decides. But proves the value: fixing problems has measurable impact.  
**Implementation:** Deep-copy store data, apply fixes, re-run full analysis, diff scores.

## Decision 010: Shopify Integration — Code-First, Account Later
**Date:** 2026-04-14  
**Decision:** Built the complete Shopify connector (GraphQL queries, data normalization, retry logic, graceful fallback) before creating the Shopify Partner account.  
**Reasoning:** The connector code is the hardest part — getting the GraphQL queries right, normalizing the edge-heavy response format, handling rate limits and auth errors. The Shopify account setup is mechanical (create account → create store → add products → create app → get token). By building code-first, we ensured the architecture was sound. Setting up the dev store and plugging in credentials is a 45-minute task documented in SHOPIFY_SETUP_GUIDE.md.  
**Key design choice:** The connector supports dual-mode (live + synthetic) with identical output format. The rest of the system never knows which mode it's in. This means we can develop and demo entirely with synthetic data, and switching to live is just adding 2 environment variables.
