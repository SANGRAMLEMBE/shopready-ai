# Shopify Dev Store Setup Guide

## Why You Need This

Track 5 requires interacting with Shopify's developer platform. This guide gets you 
from zero to a working dev store in under 45 minutes. Everything is free.

---

## Step 1: Create Shopify Partner Account (5 min)

1. Go to https://partners.shopify.com
2. Click "Join now" → sign up with your email
3. Fill in basic info (you can use your college details)
4. No credit card required

## Step 2: Create a Development Store (3 min)

1. In your Partner Dashboard → click "Stores" in the sidebar
2. Click "Add store" → select "Development store"
3. Pick "Create a store to test and build"
4. Store name: `shopready-test` (or whatever you like)
5. Set password, click "Save"
6. Your store URL will be something like: `shopready-test.myshopify.com`

## Step 3: Add Products to Your Store (20 min)

You need products with DELIBERATELY VARIED quality to demo ShopReady AI.
Go to your store admin → Products → Add product.

### Product 1: EXCELLENT quality (copy this exactly)
- **Title:** Merino Wool Crew Neck Sweater
- **Description:** Crafted from 100% Australian merino wool, this crew neck sweater 
  offers exceptional warmth without bulk. Features ribbed cuffs and hem, a relaxed fit 
  through the body, and reinforced shoulder seams. The 18.5 micron wool is naturally 
  moisture-wicking, odor-resistant, and temperature-regulating. Perfect for layering 
  in transitional weather or wearing alone on cool evenings.
- **Product type:** Sweaters
- **Tags:** merino, wool, sweater, sustainable, winter, layering
- **Price:** ₹7,499
- **Variants:** Add sizes S, M, L — set stock to 15, 23, 18
- **Images:** Upload 2-3 photos of any sweater (with alt text!)
- **SEO:** Fill in title and description

### Product 2: TERRIBLE quality (copy this exactly)
- **Title:** Jacket
- **Description:** (leave EMPTY)
- **Product type:** (leave EMPTY)
- **Tags:** (none)
- **Price:** ₹12,999
- **Images:** (none)
- **SEO:** (leave empty)

### Product 3-6: Mix of good and mediocre
Add 3-4 more products with varying levels of completeness. 
Use the synthetic_store.json file as reference for product data.

## Step 4: Add Store Policies (5 min)

Go to Settings → Policies:

- **Refund policy:** Add a clear return policy (30 days, conditions, etc.)
- **Shipping policy:** LEAVE EMPTY (this is a deliberate gap for demo)
- **Privacy policy:** Add a basic one
- **Terms of service:** Leave empty

## Step 5: Create a Custom App for API Access (10 min)

1. In your store admin → Settings → Apps and sales channels
2. Click "Develop apps" → "Allow custom app development"
3. Click "Create an app" → Name it "ShopReady AI"
4. Go to "Configuration" tab → Under Admin API, select these scopes:
   - `read_products`
   - `read_content` 
   - `read_themes`
   - `read_inventory`
5. Click "Save" → then "Install app"
6. Go to "API credentials" tab
7. Copy the **Admin API access token** (starts with `shpat_`)

## Step 6: Connect to ShopReady AI (2 min)

```bash
cd shopready-ai

# Create .env from template
cp .env.example .env

# Edit .env with your credentials:
# SHOPIFY_SHOP_URL=shopready-test.myshopify.com
# SHOPIFY_ACCESS_TOKEN=shpat_your_token_here

# Run the server
cd backend
python app.py

# Test the connection
# Visit: http://localhost:5000/api/health
# You should see: "shopify_connection": {"connected": true, "mode": "live"}
```

## Step 7: Run Analysis on Your Real Store

```bash
# Via API:
curl http://localhost:5000/api/analyze/synthetic  # synthetic data
curl -X POST http://localhost:5000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"shop_url":"shopready-test.myshopify.com","access_token":"shpat_xxx"}'

# Or use the dashboard — enter your store URL and token on the landing page
```

---

## Troubleshooting

**"Connection failed" error:**
- Check that your store URL doesn't include `https://` — just `store.myshopify.com`
- Verify the access token starts with `shpat_`
- Make sure you installed the app (Step 5.6)

**"Unauthorized" error:**
- Your API scopes might be wrong — go back to app configuration and check

**No products showing:**
- Make sure products are in "Active" status (not Draft)
- Check that the Admin API scope includes `read_products`

---

## Time Estimate

| Step | Time |
|------|------|
| Partner account | 5 min |
| Dev store | 3 min |
| Add products | 20 min |
| Add policies | 5 min |
| Create app + get token | 10 min |
| Connect + test | 2 min |
| **Total** | **~45 min** |
