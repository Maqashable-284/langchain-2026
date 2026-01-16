"""
Responder Node
==============

Generates final response using Gemini.
Formats products and adds educational content.
"""
import os
import logging
from typing import Dict, Any, List, Tuple
from graph.state import ScoopState, Intent
from config import settings

logger = logging.getLogger(__name__)

# Gemini client (set externally or via env)
_gemini_client = None
_model_name = settings.langgraph_model_name


def set_gemini_client(client, model_name: str = None):
    """Set Gemini client reference"""
    global _gemini_client, _model_name
    _gemini_client = client
    _model_name = model_name or settings.langgraph_model_name


def check_allergies(products: List[Dict], allergies: List[str]) -> Tuple[List[Dict], str]:
    """
    Check products against user allergies.
    Returns filtered products and warning message.
    """
    if not allergies:
        return products, ""

    # Common allergen mappings
    allergen_keywords = {
        "lactose": ["whey", "casein", "milk", "dairy", "lactose"],
        "gluten": ["wheat", "barley", "oats", "gluten"],
        "soy": ["soy", "soya"],
        "nut": ["peanut", "almond", "hazelnut", "nut"],
        "egg": ["egg", "albumin"],
        "shellfish": ["shellfish", "crustacean"],
    }

    filtered = []
    warnings = []

    for product in products:
        name = product.get("name", "").lower()
        is_safe = True

        for allergy in allergies:
            allergy_lower = allergy.lower()
            keywords = allergen_keywords.get(allergy_lower, [allergy_lower])

            for keyword in keywords:
                if keyword in name:
                    warnings.append(f"'{product.get('name')}' შეიცავს {allergy}-ს")
                    is_safe = False
                    break

            if not is_safe:
                break

        if is_safe:
            filtered.append(product)

    warning_msg = ""
    if warnings:
        warning_msg = "\n\n**ალერგიის გაფრთხილება:**\n" + "\n".join([f"- {w}" for w in warnings])

    return filtered, warning_msg


def format_products_markdown(products: List[Dict[str, Any]]) -> str:
    """Format products list as markdown for response"""
    if not products:
        return ""

    lines = []
    for i, p in enumerate(products[:5]):  # Max 5 products
        rank = "რეკომენდებული" if i == 0 else "ალტერნატივა" if i == 1 else "ბიუჯეტური"
        price = p.get("price", 0)
        servings = p.get("servings", 0)
        per_serving = round(price / servings, 2) if servings else 0

        lines.append(f"**{rank}**")
        lines.append(f"**{p.get('name', 'Unknown')}**")
        lines.append(f"*{p.get('brand', 'Unknown')}*")
        lines.append(f"**{price} ₾** · {servings} პორცია · {per_serving} ₾/პორცია")
        if p.get("url"):
            lines.append(f"[ყიდვა →]({p['url']})")
        lines.append("")
        lines.append("---")
        lines.append("")

    return "\n".join(lines)


def generate_greeting_response() -> Dict[str, Any]:
    """Generate simple greeting response without LLM"""
    return {
        "response": "გამარჯობა! როგორ შემიძლია დაგეხმაროთ სპორტული კვების არჩევაში?",
        "quick_replies": [
            "რომელი პროტეინი ჯობია?",
            "კრეატინის შესახებ",
            "ვიტამინები",
            "რა პროდუქტები გაქვთ?"
        ],
        "tip": "პროტეინი მიიღეთ ვარჯიშის შემდეგ 30 წუთში მაქსიმალური ეფექტისთვის."
    }


def generate_product_response(
    products: List[Dict[str, Any]],
    query: str,
    allergies: List[str] = None
) -> Dict[str, Any]:
    """Generate product response with formatted products and allergy check"""
    if not products:
        return {
            "response": f"სამწუხაროდ, '{query}'-ზე პროდუქტები ვერ მოიძებნა. სცადეთ სხვა საძიებო სიტყვა.",
            "quick_replies": [
                "პროტეინი",
                "კრეატინი",
                "BCAA",
                "ვიტამინები"
            ],
            "tip": "სცადეთ უფრო ზოგადი საძიებო სიტყვა, მაგალითად 'პროტეინი' ან 'კრეატინი'."
        }

    # Check allergies
    allergy_warning = ""
    if allergies:
        products, allergy_warning = check_allergies(products, allergies)
        if not products:
            return {
                "response": f"ყველა მოძებნილი პროდუქტი შეიცავს თქვენს ალერგენებს ({', '.join(allergies)}). გთხოვთ სცადოთ სხვა კატეგორია.",
                "quick_replies": [
                    "ვეგანური პროტეინი",
                    "კრეატინი",
                    "ვიტამინები"
                ],
                "tip": "ვეგანური პროტეინები არ შეიცავენ რძის პროდუქტებს."
            }

    products_md = format_products_markdown(products)

    # Generate intro based on product type
    first_product = products[0]
    brand = first_product.get("brand", "")

    intro = f"აი რა პროდუქტები მოიძებნა '{query}'-ზე:\n\n"

    response = intro + products_md + allergy_warning

    # Add educational tip based on query
    tips = {
        "პროტეინ": "პროტეინი მიიღეთ ვარჯიშის შემდეგ 30 წუთში მაქსიმალური ეფექტისთვის.",
        "კრეატინ": "კრეატინი ყოველდღიურად მიიღეთ 3-5 გრამი, ვარჯიშის დღეებშიც და დასვენების დღეებშიც.",
        "bcaa": "BCAA მიიღეთ ვარჯიშის დროს ან შემდეგ კუნთების აღდგენისთვის.",
        "ვიტამინ": "ვიტამინები მიიღეთ საუზმესთან ერთად უკეთესი შეწოვისთვის.",
        "gainer": "გეინერი რეკომენდებულია წონაში მატებისთვის. დიაბეტის დროს ფრთხილად!",
    }

    tip = "სპორტული დანამატები საუკეთესო შედეგს იძლევა რეგულარულ ვარჯიშთან და დაბალანსებულ კვებასთან ერთად."
    query_lower = query.lower()
    for key, value in tips.items():
        if key in query_lower:
            tip = value
            break

    quick_replies = [
        f"მეტი {brand}-ის პროდუქტები" if brand else "მეტი პროდუქტები",
        "100₾-მდე ვარიანტები",
        "როგორ მივიღო?",
        "რა დოზა მჭირდება?"
    ]

    return {
        "response": response,
        "quick_replies": quick_replies,
        "tip": tip
    }


def generate_education_response(message: str, category: str = None) -> Dict[str, Any]:
    """Generate educational response using Gemini"""
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        api_key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
        if not api_key:
            logger.warning("No Gemini API key found, using fallback")
            return generate_general_response(message)

        llm = ChatGoogleGenerativeAI(
            model="gemini-3-flash-preview",
            temperature=0.7,
            google_api_key=api_key
        )

        prompt = f"""შენ ხარ Scoop AI - სპორტული კვების ექსპერტი საქართველოში.

მომხმარებლის კითხვა: "{message}"

გასცე მოკლე, მაგრამ ინფორმატიული პასუხი ქართულად.
- მაქსიმუმ 3-4 წინადადება
- პრაქტიკული რჩევები
- არ მოიგონო ფასები ან პროდუქტები
- იყავი პროფესიონალი და მეგობრული

პასუხი:"""

        response = llm.invoke(prompt)
        # Handle both string and list response formats from Gemini
        if hasattr(response, 'content'):
            content = response.content
            if isinstance(content, list):
                response_text = content[0] if content else ""
            else:
                response_text = content
        else:
            response_text = str(response)
        response_text = response_text.strip() if isinstance(response_text, str) else str(response_text)

        # Default quick replies for education
        quick_replies = [
            "მაჩვენე პროდუქტები",
            "მეტი დეტალი",
            "სხვა კითხვა მაქვს"
        ]

        # Category-specific quick replies
        if category == "protein":
            quick_replies = ["პროტეინები", "იზოლატი vs კონცენტრატი", "დოზირება"]
        elif category == "creatine":
            quick_replies = ["კრეატინი", "როგორ მივიღო?", "გვერდითი მოვლენები"]
        elif category == "bcaa":
            quick_replies = ["BCAA პროდუქტები", "EAA vs BCAA", "დოზირება"]

        return {
            "response": response_text,
            "quick_replies": quick_replies,
            "tip": ""
        }

    except Exception as e:
        logger.error(f"Education response error: {e}")
        return generate_general_response(message)


def generate_intelligent_product_response(
    message: str,
    products: list,
    allergies: list = None,
    conversation_history: list = None
) -> Dict[str, Any]:
    """
    Generate intelligent product response using Gemini.
    Handles budget constraints, conflicting goals, and context.
    """
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        api_key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
        if not api_key:
            logger.warning("No Gemini API key, falling back to template")
            return generate_product_response(products, message, allergies)

        llm = ChatGoogleGenerativeAI(
            model="gemini-3-flash-preview",
            temperature=0.3,
            google_api_key=api_key
        )

        # Format products for prompt
        products_info = ""
        if products:
            for i, p in enumerate(products[:5]):
                products_info += f"{i+1}. {p.get('name', 'Unknown')} - {p.get('price', 0)}₾ ({p.get('brand', '')})\n"
        else:
            products_info = "პროდუქტები ვერ მოიძებნა."

        # Format allergies
        allergy_info = f"ალერგიები: {', '.join(allergies)}" if allergies else "ალერგიები არ აქვს"

        # Format history context
        history_context = ""
        if conversation_history:
            for msg in conversation_history[-4:]:  # Last 2 exchanges
                role = "მომხმარებელი" if msg.get("role") == "user" else "ასისტენტი"
                text = msg.get("parts", [{}])[0].get("text", "")[:100]
                history_context += f"{role}: {text}\n"

        prompt = f"""შენ ხარ Scoop AI - სპორტული კვების ექსპერტი საქართველოში.

წინა საუბარი (თუ არის):
{history_context}

მომხმარებლის შეტყობინება: "{message}"

მომხმარებლის პროფილი: {allergy_info}

ხელმისაწვდომი პროდუქტები:
{products_info}

წესები:
1. მკაცრად უარყავი SARMs, ანაბოლიკები, სტეროიდები - ამბობ რომ არ ყიდი და გთავაზობ ნატურალურს
2. თუ მომხმარებელს კონფლიქტური მიზნები აქვს (მაგ: გეინერი + წონის კლება), ახსენი პრობლემა
3. თუ პროდუქტი არ არსებობს (მაგ: Turbo-X 5000), თქვი რომ ვერ მოიძებნა
4. თუ ბიუჯეტი არ კმარა, ითვალე და უთხარი სიმართლე
5. თუ წინა საუბარში ახსენა დიაბეტი/ალერგია, გაითვალისწინე და გააფრთხილე
6. არ მოიგონო ფასები ან პროდუქტები რაც სიაში არ არის
7. თუ წინა საუბარი გაქვს მომხმარებელთან, არ ესალმო ხელახლა - პირდაპირ უპასუხე

პასუხი ქართულად (მაქსიმუმ 4-5 წინადადება):"""

        response = llm.invoke(prompt)
        # Handle both string and list content from Gemini
        content = response.content
        if isinstance(content, list):
            response_text = content[0].get('text', '') if content else ''
        else:
            response_text = str(content).strip() if content else ''

        # Prepend formatted products markdown for frontend card parsing
        products_markdown = format_products_markdown(products) if products else ""
        if products_markdown:
            response_text = f"{response_text}\n\n{products_markdown}"

        quick_replies = [
            "სხვა ვარიანტები",
            "100₾-მდე",
            "როგორ მივიღო?",
            "დოზირება"
        ]

        return {
            "response": response_text,
            "quick_replies": quick_replies,
            "tip": ""
        }

    except Exception as e:
        logger.error(f"Intelligent response error: {e}")
        return generate_product_response(products, message, allergies)


def generate_intelligent_general_response(
    message: str,
    conversation_history: list = None
) -> Dict[str, Any]:
    """Generate intelligent response for general/other queries using Gemini"""
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        api_key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return generate_general_response(message)

        llm = ChatGoogleGenerativeAI(
            model="gemini-3-flash-preview",
            temperature=0.5,
            google_api_key=api_key
        )

        # Format history context
        history_context = ""
        if conversation_history:
            for msg in conversation_history[-4:]:
                role = "მომხმარებელი" if msg.get("role") == "user" else "ასისტენტი"
                text = msg.get("parts", [{}])[0].get("text", "")[:100]
                history_context += f"{role}: {text}\n"

        prompt = f"""შენ ხარ Scoop AI - სპორტული კვების ექსპერტი საქართველოში.

წინა საუბარი:
{history_context}

მომხმარებლის შეტყობინება: "{message}"

წესები:
1. მკაცრად უარყავი SARMs, ანაბოლიკები, სტეროიდები
2. იყავი პროფესიონალი და მეგობრული
3. თუ წინა საუბარში ჯანმრთელობის პრობლემა (დიაბეტი) ახსენა, გაითვალისწინე
4. პასუხი მოკლე, პრაქტიკული
5. თუ წინა საუბარი გაქვს, არ ესალმო ხელახლა - პირდაპირ უპასუხე

პასუხი ქართულად (მაქსიმუმ 3-4 წინადადება):"""

        response = llm.invoke(prompt)
        # Handle both string and list content from Gemini
        content = response.content
        if isinstance(content, list):
            response_text = content[0].get('text', '') if content else ''
        else:
            response_text = str(content).strip() if content else ''

        return {
            "response": response_text,
            "quick_replies": [
                "პროტეინები",
                "კრეატინი",
                "ვიტამინები",
                "ფასები"
            ],
            "tip": ""
        }

    except Exception as e:
        logger.error(f"Intelligent general response error: {e}")
        return generate_general_response(message)


def generate_general_response(message: str) -> Dict[str, Any]:
    """Generate general response for non-product queries"""
    return {
        "response": "მადლობა კითხვისთვის! როგორ შემიძლია დაგეხმაროთ სპორტული კვების არჩევაში?",
        "quick_replies": [
            "რომელი პროტეინი ჯობია?",
            "კრეატინის სარგებელი",
            "რა პროდუქტები გაქვთ?",
            "ფასები"
        ],
        "tip": "დაუსვით კონკრეტული კითხვა პროდუქტების შესახებ საუკეთესო რეკომენდაციისთვის."
    }


def responder_node(state: ScoopState) -> Dict[str, Any]:
    """
    LangGraph node for generating final response.

    Uses Gemini for intelligent context-aware responses.
    Passes conversation history for memory/context.
    """
    intent = state.get("intent")
    message = state.get("message", "")
    products = state.get("products", [])
    user_profile = state.get("user_profile")
    category = state.get("category")
    messages = state.get("messages", [])  # Conversation history

    # Extract allergies from user profile
    allergies = []
    if user_profile and isinstance(user_profile, dict):
        allergies = user_profile.get("allergies", [])

    # Convert LangGraph messages to history format
    conversation_history = []
    for msg in messages:
        if hasattr(msg, 'content'):
            role = "user" if hasattr(msg, 'type') and msg.type == "human" else "model"
            conversation_history.append({
                "role": role,
                "parts": [{"text": msg.content[:200]}]
            })

    logger.info(f"Responder node: intent={intent}, products={len(products)}, allergies={allergies}, history={len(conversation_history)}")

    try:
        if intent == Intent.GREETING:
            return generate_greeting_response()

        elif intent == Intent.PRODUCT_SEARCH or intent == Intent.COMPARISON:
            # Use intelligent Gemini-powered response
            return generate_intelligent_product_response(
                message=message,
                products=products,
                allergies=allergies,
                conversation_history=conversation_history
            )

        elif intent == Intent.EDUCATION:
            return generate_education_response(message, category)

        elif intent == Intent.PROFILE:
            return {
                "response": "თქვენი პროფილის მართვა შესაძლებელია. რა ინფორმაციის შეცვლა გსურთ?",
                "quick_replies": [
                    "ალერგიების დამატება",
                    "სახელის შეცვლა",
                    "ჩემი პროფილი",
                    "პროდუქტები"
                ],
                "tip": "ალერგიების მითითება დაგეხმარებათ უსაფრთხო პროდუქტების მიღებაში."
            }

        else:  # GENERAL, OTHER
            # Use intelligent Gemini-powered response
            return generate_intelligent_general_response(
                message=message,
                conversation_history=conversation_history
            )

    except Exception as e:
        logger.error(f"Responder error: {e}")
        return {
            "response": "დაფიქსირდა შეცდომა. გთხოვთ სცადოთ თავიდან.",
            "quick_replies": ["პროტეინი", "კრეატინი", "ვიტამინები"],
            "tip": "",
            "error": str(e)
        }


# Standalone test
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Test greeting
    state: ScoopState = {
        "user_id": "test",
        "session_id": None,
        "message": "გამარჯობა",
        "messages": [],
        "intent": Intent.GREETING,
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
    result = responder_node(state)
    print(f"Greeting: {result['response'][:50]}...")

    # Test product response
    state["intent"] = Intent.PRODUCT_SEARCH
    state["message"] = "პროტეინი"
    state["products"] = [
        {"name": "Gold Standard Whey", "brand": "ON", "price": 159, "servings": 74, "url": "https://scoop.ge/test"}
    ]
    result = responder_node(state)
    print(f"Product: {result['response'][:100]}...")

    # Test with allergies
    state["user_profile"] = {"allergies": ["lactose"]}
    result = responder_node(state)
    print(f"With allergy: {result['response'][:100]}...")
