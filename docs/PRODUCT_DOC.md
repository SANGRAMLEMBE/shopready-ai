# ShopReady AI — Product Document

## The Problem & Why It Matters

Shopping is shifting from "search and browse" to "ask and decide." AI shopping agents — ChatGPT, Google AI Mode, Shopify's Agentic Plan — now recommend products directly to buyers. But merchants have **zero visibility** into how these agents perceive and represent their store.

When product data is incomplete or ambiguous, AI agents either skip the merchant entirely, misrepresent products, or hallucinate details. There is no diagnostic tool — no "Google Search Console" for AI commerce. Merchants don't know what AI agents are saying about them, and they can't fix what they can't see.

This is not a future problem. Shopify launched a free Agentic Plan in 2025 connecting any merchant's catalog to AI channels. The merchants who optimize for AI representation first will dominate this channel.

## Target User

**Primary:** Shopify merchants (small to mid-size, 10-500 products) who sell online but have NOT optimized for AI commerce.

**Persona — "Priya":**
- Runs a sustainable fashion brand on Shopify, 45 products, 2-person team
- Good at Instagram marketing, not technical
- Has inconsistent product data: some products fully described, others rushed ("A nice jacket")
- Missing shipping policy, vague return policy, no structured metafields
- Result: AI agents skip her products or describe them poorly

## What We Built

ShopReady AI is a merchant-facing diagnostic tool that scans a Shopify store and shows merchants exactly how AI agents perceive their products — and what to fix.

### Core User Journey

1. **Connect** → Merchant enters store URL or tries the demo
2. **Scan** → System pulls products, policies, FAQs, reviews, metadata
3. **Score** → AI Readiness Score (0-100) with component breakdown
4. **Compare** → "AI sees you as X" vs. "You want to be seen as Y" for each product
5. **Fix** → Prioritized action plan ranked by impact, not just listed
6. **Simulate** → "If you fix this, your score becomes Y" — before/after preview

### The Key Differentiator: AI Perception Simulation

Most diagnostic tools check if data exists. We go further — we simulate what an AI shopping agent would actually say about each product. For each product, we show:
- **What AI can say** (with data source cited)
- **What AI can't say** (information gaps)
- **What AI might hallucinate** (ambiguous data — worse than gaps)

Example for a poorly-described "Jacket" product:
> **AI would say:** "A jacket priced at ₹159. No further details available."
> **AI can't say:** Material, fit, care, color — essentially everything.
> **AI might hallucinate:** May guess the jacket type, material, or season with no basis.

## Key Product Decisions

**Deterministic analysis first, AI perception second.** Deterministic checks (missing fields, empty policies) are reliable, fast, and reproducible. The AI perception layer adds subjective insight but can fail. If it fails, merchants still get 70% of the value from completeness and trust reports.

**Weighted scoring, not pass/fail.** A missing shipping policy (affects every purchase decision) matters more than a missing meta description. Our weighted formula reflects real-world impact on AI agent representation.

**Prioritized actions, not issue dumps.** "Here are 25 issues" is overwhelming. "Fix these 3 things first for maximum impact" is actionable. We rank by impact level × number of products affected × scope.

**Synthetic data with deliberate quality variance.** We created 6 products ranging from excellent (91% score) to terrible (9% score) to demonstrate the full analytical range without needing a real merchant's data.

## Scope Decisions — What We Chose NOT to Build

- **Auto-fix suggestions that modify store data** — Merchants need to understand problems before auto-fixing. Trust requires transparency.
- **Real-time monitoring** — Requires webhook infrastructure beyond hackathon scope. Current version is on-demand scan.
- **Image quality analysis** — Would need a vision API. We check image existence and alt text — the 80/20 solution.
- **Multi-store benchmarking** — Requires a database of scanned stores. Meaningful v2 feature.

## Tradeoffs

1. **Depth vs. breadth**: Deep analysis on 5 dimensions rather than shallow checks across 50 criteria.
2. **Accuracy vs. explainability**: Rule-based perception is less nuanced than live LLM but fully explainable — we can point to exactly which data caused which score.
3. **Polish vs. substance**: We invested in the analysis engine and documentation over UI animations. The dashboard is clean and functional, not flashy. This aligns with the hackathon's stated preference for "clearest, sharpest, and most thoughtfully built."
