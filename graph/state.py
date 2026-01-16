"""
Scoop AI LangGraph State Definition
====================================

State schema for the LangGraph workflow.
All nodes read from and write to this shared state.
"""
from typing import TypedDict, List, Optional, Annotated
from langgraph.graph.message import add_messages


class ScoopState(TypedDict):
    """
    Shared state for Scoop AI LangGraph workflow.

    Attributes:
        user_id: Current user's ID
        session_id: Conversation session ID
        message: User's input message
        messages: Conversation history (for LangGraph message passing)
        intent: Classified intent (product_search, greeting, general)
        products: List of products from search
        user_profile: User's profile with allergies
        response: Final response text
        quick_replies: Quick reply suggestions
        tip: Practical tip for the user
        error: Error message if any
    """
    # Core identifiers
    user_id: str
    session_id: Optional[str]
    message: str

    # LangGraph message history
    messages: Annotated[list, add_messages]

    # Intent classification
    intent: Optional[str]
    search_query: Optional[str]  # Gemini-generated search query
    category: Optional[str]       # Product category
    user_goal: Optional[str]      # What user wants to achieve

    # Data from tools
    products: List[dict]
    user_profile: Optional[dict]

    # Output
    response: str
    quick_replies: List[str]
    tip: str

    # Error handling
    error: Optional[str]


# Intent types
class Intent:
    PRODUCT_SEARCH = "product_search"
    EDUCATION = "education"
    COMPARISON = "comparison"
    GREETING = "greeting"
    GENERAL = "general"
    PROFILE = "profile"
    OTHER = "other"
