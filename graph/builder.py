"""
Scoop AI LangGraph Builder
==========================

Constructs the StateGraph workflow connecting all nodes.
"""
import logging
from typing import Literal
from langgraph.graph import StateGraph, END

from graph.state import ScoopState, Intent
from graph.nodes.intent_classifier import intent_classifier_node
from graph.nodes.product_search import product_search_node
from graph.nodes.responder import responder_node

logger = logging.getLogger(__name__)


def route_by_intent(state: ScoopState) -> Literal["product_search", "responder"]:
    """
    Route to next node based on classified intent.

    Routes:
        - PRODUCT_SEARCH, COMPARISON -> product_search node
        - GREETING/GENERAL/EDUCATION/OTHER -> directly to responder
    """
    intent = state.get("intent")

    # Product search for product queries and comparisons
    if intent in [Intent.PRODUCT_SEARCH, Intent.COMPARISON]:
        logger.info(f"Routing to product_search (intent={intent})")
        return "product_search"
    else:
        logger.info(f"Routing to responder (intent={intent})")
        return "responder"


def build_graph() -> StateGraph:
    """
    Build the Scoop AI LangGraph workflow.

    Graph structure:
        START -> intent_classifier -> [conditional]
                                      |-> product_search -> responder -> END
                                      |-> responder -> END

    Returns:
        Compiled StateGraph
    """
    logger.info("Building Scoop AI graph...")

    # Create graph with state schema
    graph = StateGraph(ScoopState)

    # Add nodes
    graph.add_node("intent_classifier", intent_classifier_node)
    graph.add_node("product_search", product_search_node)
    graph.add_node("responder", responder_node)

    # Set entry point
    graph.set_entry_point("intent_classifier")

    # Add conditional edges from intent_classifier
    graph.add_conditional_edges(
        "intent_classifier",
        route_by_intent,
        {
            "product_search": "product_search",
            "responder": "responder",
        }
    )

    # Add edge from product_search to responder
    graph.add_edge("product_search", "responder")

    # Add edge from responder to END
    graph.add_edge("responder", END)

    # Compile the graph
    compiled = graph.compile()
    logger.info("Graph compiled successfully")

    return compiled


def run_graph(user_id: str, message: str, session_id: str = None, conversation_history: list = None) -> ScoopState:
    """
    Helper function to run the graph with initial state.

    Args:
        user_id: User identifier
        message: User's message
        session_id: Optional session identifier
        conversation_history: Conversation history from MongoDB for memory/context

    Returns:
        Final state after graph execution
    """
    # Build graph
    graph = build_graph()

    # Create initial state
    initial_state: ScoopState = {
        "user_id": user_id,
        "session_id": session_id,
        "message": message,
        "messages": conversation_history or [],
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

    # Run graph
    logger.info(f"Running graph for user={user_id}, message='{message[:50]}...', history={len(conversation_history or [])} entries")
    final_state = graph.invoke(initial_state)

    return final_state


# Standalone test
if __name__ == "__main__":
    import sys
    sys.path.insert(0, ".")

    logging.basicConfig(level=logging.INFO)

    # Test 1: Build graph
    print("Test 1: Building graph...")
    graph = build_graph()
    print(f"✅ Graph built: {type(graph)}")

    # Test 2: Run with greeting
    print("\nTest 2: Running with greeting...")
    result = run_graph("test_user", "გამარჯობა")
    print(f"✅ Intent: {result['intent']}")
    print(f"✅ Response: {result['response'][:50]}...")

    # Test 3: Run with product query
    print("\nTest 3: Running with product query...")
    result = run_graph("test_user", "რომელი პროტეინი ჯობია?")
    print(f"✅ Intent: {result['intent']}")
    print(f"✅ Products: {len(result['products'])}")
    print(f"✅ Response: {result['response'][:50]}...")

    print("\n" + "="*60)
    print("Graph Builder: PASSED")
