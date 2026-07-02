"""
Tool 1: Policy Lookup
Retrieves relevant sections from the travel policy vector store
based on the claim's expense categories and context.
"""
from rag.retriever import retrieve_policy_context


def policy_lookup_tool(claim: dict) -> dict:
    """
    Retrieve policy sections relevant to this claim's categories and destination.

    Args:
        claim: The full claim dictionary.

    Returns:
        dict with 'policy_context' key containing retrieved text.
    """
    categories = list({item["category"] for item in claim.get("line_items", [])})
    destination = claim.get("destination", "")
    purpose = claim.get("business_purpose", "")

    query = (
        f"Travel reimbursement rules for: {', '.join(categories)}. "
        f"Destination: {destination}. Purpose: {purpose}. "
        f"Approval thresholds, receipt requirements, non-reimbursable items."
    )

    context = retrieve_policy_context(query)

    return {
        "policy_context": context,
        "categories_checked": categories,
        "query_used": query,
    }
