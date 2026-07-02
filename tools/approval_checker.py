"""
Tool 5: Approval Threshold Checker
Determines what level of management approval is needed
and whether the claim has the right approver on record.
"""
import json
from pathlib import Path


def load_limits(path: str = "data/limits.json") -> dict:
    return json.loads(Path(path).read_text())


def approval_checker_tool(claim: dict, approved_amount: float) -> dict:
    """
    Determine required approver tier based on the approved amount.

    Args:
        claim: The claim dict (may contain manager info).
        approved_amount: The dollar amount after limit deductions.

    Returns:
        dict with required_approver, has_required_approval, and notes.
    """
    limits = load_limits()
    thresholds = limits["approval_thresholds"]

    required_approver = "Unknown"
    for tier in thresholds:
        lower = tier["min"]
        upper = tier["max"] if tier["max"] else float("inf")
        if lower <= approved_amount <= upper:
            required_approver = tier["approver"]
            break

    # In a real system we'd look up approval records.
    # Here we simulate: a manager name present = manager approved.
    manager_on_record = claim.get("manager")
    has_manager = bool(manager_on_record)

    # Simulate: self-approval OK always; manager needed for $501+
    approval_ok = False
    notes = []

    if required_approver == "Self":
        approval_ok = True
        notes.append("Amount within self-certification threshold.")
    elif required_approver == "Direct Manager":
        if has_manager:
            approval_ok = True
            notes.append(f"Manager '{manager_on_record}' on record — approval assumed for demo.")
        else:
            notes.append("Direct manager approval required but no manager on record.")
    elif required_approver in ("Department Head", "VP or Director"):
        notes.append(
            f"{required_approver} approval required. Manual verification needed in production."
        )
        approval_ok = False  # Force manual review for high-value claims
    elif required_approver == "Finance Director + CEO":
        notes.append("High-value claim requires Finance Director + CEO sign-off. Must route to Manual Review.")
        approval_ok = False

    return {
        "approved_amount": approved_amount,
        "required_approver": required_approver,
        "approval_satisfied": approval_ok,
        "manager_on_record": manager_on_record,
        "notes": notes,
    }
