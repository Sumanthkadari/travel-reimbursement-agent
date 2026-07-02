"""
LangGraph workflow: wires all nodes and routing logic into a compiled graph.
"""
from langgraph.graph import StateGraph, END

from agent.state import AgentState
from agent.nodes import (
    node_policy_lookup,
    node_receipt_check,
    node_limit_check,
    node_duplicate_check,
    node_approval_check,
    node_llm_decision,
)
from agent.router import route_after_tools


def build_graph():
    """Construct and compile the LangGraph reimbursement agent."""
    graph = StateGraph(AgentState)

    # Register nodes
    graph.add_node("policy_lookup", node_policy_lookup)
    graph.add_node("receipt_check", node_receipt_check)
    graph.add_node("limit_check", node_limit_check)
    graph.add_node("duplicate_check", node_duplicate_check)
    graph.add_node("approval_check", node_approval_check)
    graph.add_node("llm_decision", node_llm_decision)

    # Entry point
    graph.set_entry_point("policy_lookup")

    # Linear tool pipeline
    graph.add_edge("policy_lookup", "receipt_check")
    graph.add_edge("receipt_check", "limit_check")
    graph.add_edge("limit_check", "duplicate_check")
    graph.add_edge("duplicate_check", "approval_check")

    # Conditional routing after tools
    graph.add_conditional_edges(
        "approval_check",
        route_after_tools,
        {
            "llm_decision": "llm_decision",
            "manual_review": END,   # hard-route exits without LLM call
        },
    )

    # LLM always ends the graph
    graph.add_edge("llm_decision", END)

    return graph.compile()


# Singleton compiled graph
_compiled_graph = None


def get_graph():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_graph()
    return _compiled_graph


def run_claim(claim: dict) -> dict:
    """
    Run a single claim through the full agent workflow.

    Args:
        claim: Claim dict (matches the schema in data/claims.json).

    Returns:
        Final AgentState with decision and audit trail.
    """
    graph = get_graph()

    initial_state: AgentState = {
        "claim": claim,
        "policy_context": "",
        "receipt_check": {},
        "limit_check": {},
        "duplicate_check": {},
        "approval_check": {},
        "final_decision": None,
        "route": None,
        "audit_trail": [],
    }

    result = graph.invoke(initial_state)
    return result
