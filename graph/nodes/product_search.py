"""
Product Search Node
===================

Searches MongoDB for products matching user query.
Reuses existing search_products logic from user_tools.py.
"""
import re
import logging
from typing import Dict, Any, List, Optional
from graph.state import ScoopState, Intent
from shared.query_translation import QUERY_MAP, translate_query

logger = logging.getLogger(__name__)

# MongoDB connection (set externally)
_sync_db = None


def set_db(db):
    """Set MongoDB database reference"""
    global _sync_db
    _sync_db = db


def search_products_mongo(
    query: str,
    max_price: Optional[float] = None,
    in_stock_only: bool = True,
    limit: int = 10
) -> List[Dict[str, Any]]:
    """
    Search products in MongoDB.

    Returns list of product dicts.
    """
    if _sync_db is None:
        logger.warning("MongoDB not connected, returning mock data")
        return [
            {
                "id": "mock_001",
                "name": "Gold Standard Whey (Mock)",
                "brand": "Optimum Nutrition",
                "price": 159.99,
                "servings": 74,
                "in_stock": True,
                "url": "https://scoop.ge/product/gold-standard-whey"
            }
        ]

    # Translate query
    search_terms = translate_query(query)

    # Build MongoDB $or conditions
    or_conditions = []
    for term in search_terms:
        safe_term = re.escape(term)
        or_conditions.append({"name": {"$regex": safe_term, "$options": "i"}})
        or_conditions.append({"brand": {"$regex": safe_term, "$options": "i"}})

    # Also search Georgian fields
    safe_query = re.escape(query)
    or_conditions.append({"name_ka": {"$regex": safe_query}})
    or_conditions.append({"category": {"$regex": safe_query}})

    mongo_query: Dict[str, Any] = {"$or": or_conditions}

    if max_price:
        mongo_query["price"] = {"$lte": max_price}

    if in_stock_only:
        mongo_query["in_stock"] = True

    # Execute query
    logger.info(f"MongoDB search: {len(search_terms)} terms, {len(or_conditions)} conditions")
    products = list(_sync_db.products.find(mongo_query).limit(limit))
    logger.info(f"Found {len(products)} products for '{query}'")

    # Format results
    results = []
    for p in products:
        results.append({
            "id": p.get("id"),
            "name": p.get("name_ka", p.get("name")),
            "brand": p.get("brand"),
            "price": p.get("price"),
            "servings": p.get("servings"),
            "in_stock": p.get("in_stock"),
            "url": p.get("product_url")
        })

    return results


def product_search_node(state: ScoopState) -> Dict[str, Any]:
    """
    LangGraph node for product search.

    Only executes if intent is PRODUCT_SEARCH.
    Uses Gemini-generated search_query if available.
    """
    intent = state.get("intent")

    # Skip if not product search or comparison intent
    if intent not in [Intent.PRODUCT_SEARCH, Intent.COMPARISON]:
        logger.info(f"Skipping product search (intent={intent})")
        return {"products": []}

    # Use Gemini-generated search_query if available, otherwise fall back to message
    query = state.get("search_query") or state["message"]
    category = state.get("category")

    logger.info(f"Product search node: query='{query}', category='{category}'")

    try:
        products = search_products_mongo(query)
        return {"products": products}
    except Exception as e:
        logger.error(f"Product search error: {e}")
        return {"products": [], "error": str(e)}


# Standalone test
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Test with mock data (no MongoDB)
    test_queries = [
        "პროტეინი",
        "creatine",
        "Optimum Nutrition",
    ]

    for query in test_queries:
        state: ScoopState = {
            "user_id": "test",
            "session_id": None,
            "message": query,
            "messages": [],
            "intent": Intent.PRODUCT_SEARCH,
            "products": [],
            "user_profile": None,
            "response": "",
            "quick_replies": [],
            "tip": "",
            "error": None,
        }
        result = product_search_node(state)
        print(f"'{query}' -> {len(result['products'])} products")

