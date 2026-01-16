"""
Centralized Georgian to English query translation map.
Used by both V1 (user_tools.py) and V2 (product_search.py)
"""
import logging
from typing import List

logger = logging.getLogger(__name__)

QUERY_MAP = {
    # Proteins
    "პროტეინ": ["protein", "whey", "isolate", "casein"],
    "ვეი": ["whey"],
    "იზოლატ": ["isolate"],
    "კაზეინ": ["casein"],
    # Creatine
    "კრეატინ": ["creatine"],
    # Vitamins & Minerals
    "ვიტამინ": ["vitamin"],
    "მინერალ": ["mineral", "magnesium", "zinc", "calcium"],
    "ომეგა": ["omega"],
    "მაგნიუმ": ["magnesium"],
    "თუთია": ["zinc"],
    # Amino Acids
    "ამინო": ["amino", "bcaa", "eaa"],
    "bcaa": ["bcaa"],
    "eaa": ["eaa"],
    # Pre-workout & Energy
    "პრევორკაუთ": ["pre-workout", "pre workout", "preworkout"],
    "ენერგ": ["energy", "caffeine"],
    "კოფეინ": ["caffeine"],
    # Mass & Weight
    "გეინერ": ["gainer", "mass"],
    "მასა": ["mass", "gainer", "weight"],
    "წონა": ["weight", "mass"],
    # Recovery
    "აღდგენ": ["recovery", "glutamine"],
    "გლუტამინ": ["glutamine"],
    # Fat Burners
    "ცხიმ": ["fat", "burn", "l-carnitine", "carnitine"],
    "კარნიტინ": ["carnitine", "l-carnitine"],
    # Collagen
    "კოლაგენ": ["collagen"],
}


def translate_query(query: str) -> List[str]:
    """Translate Georgian query to English search terms.

    If query is already English (from Gemini), split into individual terms.
    If Georgian, map to English equivalents.

    Args:
        query: User query in Georgian or English

    Returns:
        List of English search terms
    """
    query_lower = query.lower().strip()

    # First check if it's a Georgian query that needs translation
    for geo, eng_list in QUERY_MAP.items():
        if geo in query_lower:
            logger.info(f"Translated Georgian '{query}' -> {eng_list}")
            return eng_list

    # If English query (from Gemini), split into individual search terms
    # This allows MongoDB $or to match any of them
    terms = query_lower.split()

    # Filter out common words that don't help search
    stopwords = {'and', 'or', 'the', 'a', 'an', 'for', 'to', 'with', 'in'}
    filtered_terms = [t for t in terms if t not in stopwords and len(t) > 2]

    if filtered_terms:
        logger.info(f"Split English query '{query}' -> {filtered_terms}")
        return filtered_terms

    return [query_lower]
