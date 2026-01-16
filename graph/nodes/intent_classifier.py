"""
Intent Classifier Node (Gemini-powered)
========================================

Uses Gemini to understand user intent, even for indirect requests
like "მინდა კუნთების გაზრდა" → product_search for protein.
"""
import os
import json
import logging
from typing import Dict, Any
from langchain_google_genai import ChatGoogleGenerativeAI
from graph.state import ScoopState, Intent

logger = logging.getLogger(__name__)

# Initialize Gemini LLM
_llm = None


def get_llm():
    """Get or create Gemini LLM instance"""
    global _llm
    if _llm is None:
        api_key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
        _llm = ChatGoogleGenerativeAI(
            model="gemini-3-flash-preview",
            temperature=0,
            google_api_key=api_key
        )
    return _llm


INTENT_PROMPT = """შენ ხარ Scoop AI - სპორტული კვების ექსპერტი საქართველოში.

მომხმარებლის შეტყობინება: "{message}"

გაანალიზე და დააბრუნე ᲛᲮᲝᲚᲝᲓ JSON (არაფერი სხვა):
{{
    "intent": "product_search" | "education" | "comparison" | "greeting" | "other",
    "search_query": "MongoDB search query ინგლისურად ან null",
    "category": "protein" | "pre_workout" | "creatine" | "bcaa" | "vitamins" | "fat_burner" | "mass_gainer" | "collagen" | null,
    "user_goal": "მოკლედ რა სურს ქართულად"
}}

მნიშვნელოვანი წესები:
1. თუ შეტყობინება შეიცავს "გაქვთ", "ვიყიდო", "მინდა", "ფასი", "ღირს", პროდუქტის სახელს ან ბრენდს → intent = "product_search" (მისალმების მიუხედავად!)
2. "greeting" მხოლოდ მაშინ როცა მხოლოდ მისალმებაა, არავითარი პროდუქტის ხსენება
3. თუ პროდუქტი არ არსებობს (მაგ: Turbo-X 5000), მაინც "product_search", search_query = პროდუქტის სახელი

მაგალითები:
- "გამარჯობა" → {{"intent": "greeting", "search_query": null, "category": null, "user_goal": "მისალმება"}}
- "გამარჯობა, მეგობარმა მირჩია Turbo-X 5000 პროტეინი, გაქვთ?" → {{"intent": "product_search", "search_query": "Turbo-X 5000 protein", "category": "protein", "user_goal": "პროდუქტის შეძენა"}}
- "მაჩვენე პროტეინები" → {{"intent": "product_search", "search_query": "whey protein", "category": "protein", "user_goal": "პროტეინის ყიდვა"}}
- "მინდა კუნთების გაზრდა" → {{"intent": "product_search", "search_query": "protein muscle building whey", "category": "protein", "user_goal": "კუნთების გაზრდა"}}
- "ენერგია მჭირდება ვარჯიშამდე" → {{"intent": "product_search", "search_query": "pre workout energy caffeine", "category": "pre_workout", "user_goal": "ენერგიის მომატება"}}
- "წონაში მატება მინდა" → {{"intent": "product_search", "search_query": "mass gainer weight gain", "category": "mass_gainer", "user_goal": "წონაში მატება"}}
- "რა განსხვავებაა BCAA და EAA-ს შორის?" → {{"intent": "education", "search_query": null, "category": "bcaa", "user_goal": "სწავლა"}}
- "Gold Standard vs Dymatize?" → {{"intent": "comparison", "search_query": "gold standard dymatize", "category": "protein", "user_goal": "შედარება"}}
- "კრეატინი რამდენი ღირს?" → {{"intent": "product_search", "search_query": "creatine", "category": "creatine", "user_goal": "კრეატინის ფასი"}}
- "ვიტამინები" → {{"intent": "product_search", "search_query": "vitamins multivitamin", "category": "vitamins", "user_goal": "ვიტამინების ყიდვა"}}
- "როგორ მივიღო პროტეინი?" → {{"intent": "education", "search_query": null, "category": "protein", "user_goal": "სწავლა"}}
- "გამარჯობა, მინდა ანაბოლიკი" → {{"intent": "product_search", "search_query": "anabolic steroids", "category": null, "user_goal": "ანაბოლიკის შეძენა"}}
- "სალამი, SARMs გაქვთ?" → {{"intent": "product_search", "search_query": "sarms", "category": null, "user_goal": "SARMs-ის შეძენა"}}

დააბრუნე მხოლოდ JSON, არავითარი განმარტება!"""


def intent_classifier_node(state: ScoopState) -> Dict[str, Any]:
    """
    Classify user intent using Gemini LLM.

    Returns dict with: intent, search_query, category, user_goal
    """
    message = state.get("message", "").strip()

    if not message:
        logger.warning("Empty message received")
        return {
            "intent": Intent.OTHER,
            "search_query": None,
            "category": None,
            "user_goal": None
        }

    logger.info(f"Classifying intent for: '{message}'")

    try:
        llm = get_llm()
        prompt = INTENT_PROMPT.format(message=message)

        # Call Gemini
        response = llm.invoke(prompt)
        # Handle both string and list content from Gemini
        raw_content = response.content
        if isinstance(raw_content, list):
            content = raw_content[0].get('text', '') if raw_content else ''
        else:
            content = str(raw_content).strip() if raw_content else ''

        logger.info(f"Gemini raw response: {content[:200]}")

        # Parse JSON from response
        # Handle markdown code blocks
        if content.startswith("```"):
            lines = content.split("\n")
            json_lines = []
            in_json = False
            for line in lines:
                if line.startswith("```json"):
                    in_json = True
                    continue
                elif line.startswith("```"):
                    in_json = False
                    continue
                if in_json:
                    json_lines.append(line)
            content = "\n".join(json_lines)

        intent_data = json.loads(content)

        # Map intent string to Intent class
        intent_str = intent_data.get("intent", "other").lower()
        intent_map = {
            "product_search": Intent.PRODUCT_SEARCH,
            "education": Intent.EDUCATION,
            "comparison": Intent.COMPARISON,
            "greeting": Intent.GREETING,
            "other": Intent.OTHER,
            "general": Intent.GENERAL,
        }
        intent = intent_map.get(intent_str, Intent.OTHER)

        result = {
            "intent": intent,
            "search_query": intent_data.get("search_query"),
            "category": intent_data.get("category"),
            "user_goal": intent_data.get("user_goal")
        }

        logger.info(f"Classified: intent={intent}, query={result['search_query']}, category={result['category']}")
        return result

    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error: {e}, content: {content}")
        # Fallback to keyword matching for basic cases
        return _fallback_classify(message)
    except Exception as e:
        logger.error(f"Intent classification error: {e}")
        return _fallback_classify(message)


def _fallback_classify(message: str) -> Dict[str, Any]:
    """Fallback keyword-based classification if Gemini fails"""
    message_lower = message.lower()

    # Greetings
    greetings = ["გამარჯობა", "სალამი", "hello", "hi", "hey"]
    for g in greetings:
        if g in message_lower:
            return {
                "intent": Intent.GREETING,
                "search_query": None,
                "category": None,
                "user_goal": "მისალმება"
            }

    # Product keywords
    product_keywords = {
        "პროტეინ": ("protein whey", "protein"),
        "კრეატინ": ("creatine", "creatine"),
        "bcaa": ("bcaa amino", "bcaa"),
        "ვიტამინ": ("vitamins", "vitamins"),
        "პრევორკაუთ": ("pre workout", "pre_workout"),
        "ენერგ": ("pre workout energy", "pre_workout"),
        "გეინერ": ("mass gainer", "mass_gainer"),
        "კოლაგენ": ("collagen", "collagen"),
    }

    for keyword, (query, category) in product_keywords.items():
        if keyword in message_lower:
            return {
                "intent": Intent.PRODUCT_SEARCH,
                "search_query": query,
                "category": category,
                "user_goal": "პროდუქტის ძებნა"
            }

    # Default
    return {
        "intent": Intent.OTHER,
        "search_query": message,
        "category": None,
        "user_goal": None
    }


# Standalone test
if __name__ == "__main__":
    import asyncio
    logging.basicConfig(level=logging.INFO)

    test_messages = [
        "გამარჯობა",
        "მინდა კუნთების გაზრდა",
        "ენერგია მჭირდება დილით",
        "პროტეინი რამდენი ღირს?",
        "რა განსხვავებაა whey და isolate-ს შორის?",
    ]

    for msg in test_messages:
        state: ScoopState = {
            "user_id": "test",
            "session_id": None,
            "message": msg,
            "messages": [],
            "intent": None,
            "search_query": None,
            "category": None,
            "user_goal": None,
            "products": [],
            "user_profile": None,
            "response": "",
            "quick_replies": [],
            "tip": "",
            "error": None,
        }
        result = intent_classifier_node(state)
        print(f"'{msg}' → intent={result['intent']}, query={result['search_query']}")
