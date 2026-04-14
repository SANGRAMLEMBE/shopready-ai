"""
Shopify API Connector — Fetches and normalizes store data from Shopify Admin API.

This module handles:
1. GraphQL queries to Shopify Admin API
2. Data normalization into our internal format
3. Fallback to synthetic data when API is unavailable
4. Rate limiting and error handling

Architecture note: We support two modes:
  - LIVE MODE: Connects to a real Shopify dev store via Admin API
  - SYNTHETIC MODE: Uses local JSON data for development/demo
  
The rest of the system doesn't know or care which mode is active —
both produce the same normalized data structure.
"""

import json
import os
import urllib.request
import urllib.error
from typing import Optional


# GraphQL query to fetch all product data we need for analysis
PRODUCTS_QUERY = """
{
  products(first: 50) {
    edges {
      node {
        id
        title
        description
        productType
        vendor
        tags
        status
        seo {
          title
          description
        }
        variants(first: 100) {
          edges {
            node {
              title
              price
              sku
              inventoryQuantity
            }
          }
        }
        images(first: 10) {
          edges {
            node {
              url
              altText
            }
          }
        }
        metafields(first: 20) {
          edges {
            node {
              namespace
              key
              value
            }
          }
        }
      }
    }
  }
}
"""

SHOP_QUERY = """
{
  shop {
    name
    description
    url
    myshopifyDomain
    primaryDomain {
      url
    }
  }
}
"""

POLICIES_QUERY = """
{
  shop {
    shopPolicies {
      type
      body
    }
  }
}
"""


class ShopifyConnector:
    """Connects to Shopify Admin API and fetches store data."""

    def __init__(self, shop_url: str = None, access_token: str = None):
        """
        Initialize connector.
        
        Args:
            shop_url: Shopify store URL (e.g., "urbanthreads.myshopify.com")
            access_token: Shopify Admin API access token
        """
        self.shop_url = shop_url or os.getenv("SHOPIFY_SHOP_URL", "")
        self.access_token = access_token or os.getenv("SHOPIFY_ACCESS_TOKEN", "")
        self.api_version = "2025-01"
        self.mode = "live" if (self.shop_url and self.access_token) else "synthetic"

    def _graphql_request(self, query: str) -> dict:
        """Execute a GraphQL request against Shopify Admin API."""
        if not self.shop_url or not self.access_token:
            raise ConnectionError("Shopify credentials not configured")

        url = f"https://{self.shop_url}/admin/api/{self.api_version}/graphql.json"
        headers = {
            "Content-Type": "application/json",
            "X-Shopify-Access-Token": self.access_token,
        }
        data = json.dumps({"query": query}).encode("utf-8")

        req = urllib.request.Request(url, data=data, headers=headers, method="POST")

        # Retry logic: 3 attempts with increasing delay
        max_retries = 3
        for attempt in range(max_retries):
            try:
                with urllib.request.urlopen(req, timeout=30) as response:
                    result = json.loads(response.read().decode("utf-8"))
                    if "errors" in result:
                        raise ValueError(f"GraphQL errors: {result['errors']}")
                    return result.get("data", {})
            except urllib.error.HTTPError as e:
                if e.code == 429:  # Rate limited
                    import time
                    wait = (2 ** attempt) * 1  # 1s, 2s, 4s
                    time.sleep(wait)
                    continue
                elif e.code == 401:
                    raise PermissionError("Invalid Shopify access token")
                elif e.code == 404:
                    raise ConnectionError(f"Store not found: {self.shop_url}")
                else:
                    raise ConnectionError(f"Shopify API error: {e.code} {e.reason}")
            except urllib.error.URLError as e:
                if attempt < max_retries - 1:
                    import time
                    time.sleep(2 ** attempt)
                    continue
                raise ConnectionError(f"Cannot reach Shopify API: {e.reason}")

        raise ConnectionError("Max retries exceeded for Shopify API")

    def fetch_live_data(self) -> dict:
        """Fetch store data from live Shopify API."""
        # Fetch shop info
        shop_data = self._graphql_request(SHOP_QUERY)

        # Fetch policies
        policy_data = self._graphql_request(POLICIES_QUERY)

        # Fetch products
        product_data = self._graphql_request(PRODUCTS_QUERY)

        # Normalize into our internal format
        return self._normalize_live_data(shop_data, policy_data, product_data)

    def _normalize_live_data(self, shop_data: dict, policy_data: dict, product_data: dict) -> dict:
        """Convert Shopify GraphQL response into our normalized format."""
        shop = shop_data.get("shop", {})
        policies_raw = policy_data.get("shop", {}).get("shopPolicies", [])
        products_raw = product_data.get("products", {}).get("edges", [])

        # Normalize policies
        policy_map = {
            "REFUND_POLICY": "refund_policy",
            "SHIPPING_POLICY": "shipping_policy",
            "PRIVACY_POLICY": "privacy_policy",
            "TERMS_OF_SERVICE": "terms_of_service",
        }
        policies = {}
        for p in policies_raw:
            key = policy_map.get(p.get("type"), "")
            if key:
                policies[key] = p.get("body", "")

        # Normalize products
        products = []
        for edge in products_raw:
            node = edge.get("node", {})

            # Normalize variants
            variants = []
            for v_edge in node.get("variants", {}).get("edges", []):
                v = v_edge.get("node", {})
                variants.append({
                    "title": v.get("title", "Default"),
                    "price": str(v.get("price", "0")),
                    "inventory_quantity": v.get("inventoryQuantity", 0),
                    "sku": v.get("sku", ""),
                })

            # Normalize images
            images = []
            for i_edge in node.get("images", {}).get("edges", []):
                i = i_edge.get("node", {})
                images.append({
                    "src": i.get("url", ""),
                    "alt": i.get("altText", ""),
                })

            # Normalize metafields
            metafields = {}
            for m_edge in node.get("metafields", {}).get("edges", []):
                m = m_edge.get("node", {})
                metafields[m.get("key", "")] = m.get("value", "")

            # Normalize SEO
            seo_data = node.get("seo", {})

            products.append({
                "id": node.get("id", ""),
                "title": node.get("title", ""),
                "description": node.get("description", ""),
                "product_type": node.get("productType", ""),
                "vendor": node.get("vendor", ""),
                "tags": node.get("tags", []),
                "variants": variants,
                "images": images,
                "seo": {
                    "title": seo_data.get("title", ""),
                    "description": seo_data.get("description", ""),
                    "url_handle": "",
                },
                "metafields": metafields,
                "reviews_count": 0,  # Reviews need separate app/API
                "average_rating": None,
            })

        return {
            "store": {
                "name": shop.get("name", "Unknown Store"),
                "domain": shop.get("myshopifyDomain", ""),
                "description": shop.get("description", ""),
                "policies": policies,
                "faq": [],  # FAQ typically from metaobjects or pages
                "trust_signals": {
                    "reviews_enabled": False,
                    "total_reviews": 0,
                    "average_rating": 0,
                    "ssl_certificate": True,
                    "social_proof": {},
                },
            },
            "products": products,
        }

    def fetch_synthetic_data(self) -> dict:
        """Load synthetic store data for development/demo."""
        data_path = os.path.join(
            os.path.dirname(__file__), "data", "synthetic_store.json"
        )
        try:
            with open(data_path) as f:
                return json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(
                f"Synthetic data not found at {data_path}. "
                "Run with Shopify credentials or create synthetic_store.json"
            )

    def fetch_store_data(self) -> dict:
        """
        Fetch store data — automatically chooses live or synthetic mode.
        
        Returns normalized store data dict regardless of source.
        This is the main entry point — the rest of the system calls this.
        """
        if self.mode == "live":
            try:
                data = self.fetch_live_data()
                data["_meta"] = {
                    "source": "shopify_live",
                    "store_url": self.shop_url,
                    "status": "success",
                }
                return data
            except (ConnectionError, PermissionError, ValueError) as e:
                # Fallback to synthetic with warning
                data = self.fetch_synthetic_data()
                data["_meta"] = {
                    "source": "synthetic_fallback",
                    "store_url": self.shop_url,
                    "status": "fallback",
                    "error": str(e),
                    "warning": "Could not connect to Shopify API. Showing synthetic data.",
                }
                return data
        else:
            data = self.fetch_synthetic_data()
            data["_meta"] = {
                "source": "synthetic",
                "status": "success",
                "note": "Using synthetic data. Set SHOPIFY_SHOP_URL and SHOPIFY_ACCESS_TOKEN for live mode.",
            }
            return data

    def test_connection(self) -> dict:
        """Test if Shopify API credentials are valid."""
        if not self.shop_url or not self.access_token:
            return {
                "connected": False,
                "mode": "synthetic",
                "message": "No Shopify credentials configured. Using synthetic data.",
            }

        try:
            shop_data = self._graphql_request(SHOP_QUERY)
            return {
                "connected": True,
                "mode": "live",
                "store_name": shop_data.get("shop", {}).get("name", "Unknown"),
                "message": "Successfully connected to Shopify store.",
            }
        except Exception as e:
            return {
                "connected": False,
                "mode": "synthetic",
                "message": f"Connection failed: {str(e)}. Falling back to synthetic data.",
            }


if __name__ == "__main__":
    connector = ShopifyConnector()
    print(f"Mode: {connector.mode}")

    status = connector.test_connection()
    print(f"Connection: {json.dumps(status, indent=2)}")

    data = connector.fetch_store_data()
    print(f"Store: {data['store']['name']}")
    print(f"Products: {len(data['products'])}")
    print(f"Source: {data.get('_meta', {}).get('source', 'unknown')}")
