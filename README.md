# ShopReady AI

**AI Representation Optimizer for Shopify Merchants**

> How do AI shopping agents see your store? ShopReady AI shows merchants exactly how ChatGPT, Google AI, and other AI agents perceive their products — and gives them a prioritized action plan to improve representation.

Built for the [Kasparro Agentic Commerce Hackathon](https://www.kasparro.com/) — Track 5 (Advanced): AI Representation Optimizer.

---

## The Problem

Shopping is shifting from "search and browse" to "ask and decide." AI agents now recommend products directly to buyers inside conversations. But merchants have **zero visibility** into how these agents perceive and represent their store.

When product data is incomplete, ambiguous, or contradictory, AI agents will skip the merchant, misrepresent products, or hallucinate details. There is no "Google Search Console" for AI commerce — merchants are flying blind.

## What ShopReady AI Does

1. **Connects** to a Shopify store (or uses synthetic demo data)
2. **Scans** all store data: products, policies, FAQs, reviews, metadata
3. **Analyzes** across three dimensions:
   - **Completeness Check** — what data is missing?
   - **Trust Signal Scoring** — can buyers trust this store?
   - **AI Perception Simulation** — what would an AI agent actually say about each product?
4. **Scores** the store's AI Readiness (0-100)
5. **Prioritizes** an action plan ranked by impact — not just a list of issues
6. **Simulates** the impact of fixes — "if you fix X, your score becomes Y"

## Architecture

```
┌─────────────────────────────────────────────────────┐
│           DATA INGESTION (Shopify GraphQL API)       │
└──────────────────────┬──────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────┐
│              ANALYSIS ENGINE (Python)                 │
│  ┌─────────────┐ ┌────────────┐ ┌────────────────┐  │
│  │Completeness │ │   Trust    │ │ AI Perception  │  │
│  │  Analyzer   │ │  Scorer   │ │  Simulator     │  │
│  └──────┬──────┘ └─────┬──────┘ └───────┬────────┘  │
└─────────┼──────────────┼────────────────┼────────────┘
          │              │                │
┌─────────▼──────────────▼────────────────▼────────────┐
│     SCORING ENGINE + PRIORITIZED ACTION PLAN          │
└──────────────────────┬───────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────┐
│              REACT DASHBOARD (Frontend)               │
│  Score Overview │ Products │ Perception │ Actions     │
└─────────────────────────────────────────────────────┘
```

## Key Design Decisions

| Decision | Choice | Why |
|----------|--------|-----|
| Analysis approach | Deterministic checks + AI perception simulation | Deterministic = reliable, fast, explainable. LLM simulation adds insight. System works if LLM fails. |
| Scoring | Weighted composite (0-100) not pass/fail | Weighted scoring reflects real impact. Missing shipping policy matters more than missing alt text. |
| Action plan | Prioritized by impact × scope | "Fix these 3 things first" is actionable. "Here are 25 issues" is overwhelming. |
| Data source | Synthetic with deliberate quality variance | Shows full scoring range (9% to 91%) without needing real merchant data. |

See `docs/DECISION_LOG.md` for the full decision log.

## Quick Start

```bash
# Clone the repo
git clone https://github.com/[your-username]/shopready-ai.git
cd shopready-ai

# Install dependencies
pip install -r requirements.txt

# Run with synthetic demo data (no Shopify account needed)
cd backend
python app.py

# Server starts at http://localhost:5000
# API docs at http://localhost:5000/
# Run analysis: GET http://localhost:5000/api/analyze/synthetic
```

### Connect to a real Shopify store

```bash
# Copy env template
cp .env.example .env

# Edit .env with your Shopify credentials:
# SHOPIFY_SHOP_URL=your-store.myshopify.com
# SHOPIFY_ACCESS_TOKEN=shpat_xxxxx

# Run
cd backend
python app.py
```

### Getting Shopify API credentials

1. Create a free Shopify Partner account at [partners.shopify.com](https://partners.shopify.com)
2. Create a development store (free, no credit card)
3. Create a custom app in your dev store → get Admin API access token
4. Populate with synthetic product data for testing

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check + connection status |
| `GET` | `/api/analyze/synthetic` | Analyze synthetic demo store |
| `POST` | `/api/analyze` | Analyze store (pass `shop_url` + `access_token`) |
| `GET` | `/api/products` | List all products |
| `GET` | `/api/product/<id>` | Detailed product analysis |
| `POST` | `/api/simulate-fix` | Simulate score impact of fixing issues |

## Project Structure

```
shopready-ai/
├── backend/
│   ├── app.py                    # Flask API server
│   ├── scoring_engine.py         # Main scoring + action plan
│   ├── shopify_connector.py      # Shopify API integration
│   ├── analyzers/
│   │   ├── completeness.py       # Data completeness checks
│   │   ├── trust_signals.py      # Trust signal scoring
│   │   └── perception_simulator.py  # AI perception simulation
│   └── data/
│       └── synthetic_store.json  # Demo store data
├── frontend/
│   └── shopready-dashboard.jsx   # React dashboard
├── docs/
│   ├── PRODUCT_DOC.md            # Product document
│   ├── TECHNICAL_DOC.md          # Technical document
│   ├── DECISION_LOG.md           # All decisions with reasoning
│   └── MASTER_DOCUMENTATION.txt  # Combined reference
├── requirements.txt
├── .env.example
└── README.md
```

## Judging Criteria Alignment

| Criteria (Weight) | How We Address It |
|--------------------|-------------------|
| Product Thinking (25%) | Detailed product doc, 6+ documented decisions, clear scope decisions |
| Technical Execution (25%) | Clean architecture, deterministic/AI boundary, failure handling, meaningful commits |
| Product Experience (20%) | Interactive dashboard, score visualization, what-if simulator |
| Business Relevance (15%) | Solves real merchant problem — AI readiness is the new SEO |
| Originality (15%) | AI perception simulation showing "what agents would say" is novel, not just a checklist |

## Known Limitations

- Image quality analysis not implemented (checks existence + alt text only)
- Perception simulator uses rule-based heuristics, not live LLM calls
- English-only analysis — keyword checks assume English descriptions
- No competitor benchmarking — scores are absolute, not relative

## What We'd Build Next

1. Live LLM perception testing (send data to GPT/Claude, compare output)
2. Shopify app with OAuth for one-click install
3. "Apply fix" button that updates store data via Shopify API
4. Multi-language analysis
5. Historical score tracking with trends

---

Built with Python, Flask, and React. Track 5 submission for Kasparro Agentic Commerce Hackathon, April 2026.
