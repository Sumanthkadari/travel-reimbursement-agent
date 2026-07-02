"""
Agent state: the shared TypedDict passed between all LangGraph nodes.
"""
from typing import Any, Optional
from typing_extensions import TypedDict


class AgentState(TypedDict):
    # Input
    claim: dict

    # Tool outputs
    policy_context: str
    receipt_check: dict
    limit_check: dict
    duplicate_check: dict
    approval_check: dict

    # Final LLM decision
    final_decision: Optional[dict]

    # Routing signal
    route: Optional[str]  # "approve" | "partial" | "reject" | "manual_review"

    # Audit trail
    audit_trail: list[dict]
