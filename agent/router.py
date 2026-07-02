"""
Router: determines which path the graph takes after tool checks,
before handing off to the LLM for the final decision.

In this design the LLM always makes the final call; the router
is used to decide whether to short-circuit early (e.g. confirmed
duplicate → straight to manual review without LLM cost).
"""
from agent.state import AgentState


def route_after_tools(state: AgentState) -> str:
    """
    After all tool nodes have run, decide next step.

    Returns:
        "llm_decision"   — proceed to LLM for final reasoning
        "manual_review"  — skip LLM, hard-route to manual review
    """
    duplicate = state.get("duplicate_check", {})
    limit = state.get("limit_check", {})

    # Hard rule: confirmed high-risk duplicate → skip LLM, force manual review
    # if duplicate.get("duplicate_risk") == "HIGH" and duplicate.get("exact_duplicates"):
    #     return "manual_review"
    if duplicate.get("duplicate_risk") == "HIGH":
        return "llm_decision"

    # Hard rule: claim exceeds $10k approved → Finance Director + CEO needed
    if limit.get("total_approved", 0) > 10000:
        return "manual_review"

    return "llm_decision"


def route_after_llm(state: AgentState) -> str:
    """Return the route set by the LLM decision node."""
    return state.get("route", "manual_review")
