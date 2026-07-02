"""
Tool 4: Duplicate Claim Detector
Checks if an incoming claim shares the same employee, vendor, date,
and amount with a previously submitted claim within 60 days.
"""
import json
from datetime import datetime
from pathlib import Path


# def load_claims_db(path: str = "data/claims.json") -> list[dict]:
#     return json.loads(Path(path).read_text())
def load_claims_db(path: str = "data/historical_claims.json") -> list[dict]:
    """
    Load previously approved/submitted claims.
    Used only for duplicate detection.
    """
    return json.loads(Path(path).read_text(encoding="utf-8"))


def duplicate_checker_tool(claim: dict) -> dict:
    """
    Detect potential duplicate claims by comparing against historical claims.

    Flags if same employee has a claim with matching vendor + date + amount
    within the duplicate detection window (60 days).

    Returns:
        dict with is_duplicate flag, duplicate_candidates list, and risk level.
    """
    WINDOW_DAYS = 60

    all_claims = load_claims_db()
    incoming_id = claim.get("claim_id")
    employee_id = claim.get("employee_id")
    incoming_items = claim.get("line_items", [])

    duplicate_candidates = []
    exact_duplicates = []

    for existing in all_claims:
        # Skip self-comparison
        if existing.get("claim_id") == incoming_id:
            continue

        # Only compare same employee
        if existing.get("employee_id") != employee_id:
            continue

        existing_items = existing.get("line_items", [])

        # Check submission date proximity
        try:
            existing_sub = datetime.strptime(existing.get("submission_date", ""), "%Y-%m-%d")
            incoming_sub = datetime.strptime(claim.get("submission_date", ""), "%Y-%m-%d")
            #days_apart = abs((incoming_sub - existing_sub).days)
            if existing_sub >= incoming_sub:
                continue
            days_apart=(incoming_sub - existing_sub).days
        except Exception:
            days_apart = 999

        if days_apart > WINDOW_DAYS:
            continue

        # Compare line items: vendor + date + amount
        for new_item in incoming_items:
            for old_item in existing_items:
                vendor_match = (
                    (new_item.get("vendor") or "").lower().strip()
                      == (old_item.get("vendor") or "").lower().strip()
                      )
                date_match = new_item.get("date") == old_item.get("date")
                amount_match = abs(
                    float(new_item.get("amount", 0)) - float(old_item.get("amount", 0))
                ) < 0.01

                if vendor_match and date_match and amount_match:
                    match = {
                        "incoming_item_id": new_item.get("item_id"),
                        "existing_claim_id": existing.get("claim_id"),
                        "existing_item_id": old_item.get("item_id"),
                        "vendor": new_item.get("vendor"),
                        "date": new_item.get("date"),
                        "amount": new_item.get("amount"),
                        "days_apart": days_apart,
                    }
                    if date_match and amount_match and vendor_match:
                        exact_duplicates.append(match)
                    else:
                        duplicate_candidates.append(match)

        # Also check if entire claim totals match (same trip resubmitted)
        if (
            existing.get("total_claimed") == claim.get("total_claimed")
            and existing.get("travel_start_date") == claim.get("travel_start_date")
        ):
            duplicate_candidates.append({
                "type": "full_claim_match",
                "existing_claim_id": existing.get("claim_id"),
                "matching_fields": ["total_claimed", "travel_start_date", "employee_id"],
                "days_apart": days_apart,
            })

    # Determine risk level
    if exact_duplicates:
        risk = "HIGH"
    elif duplicate_candidates:
        risk = "MEDIUM"
    else:
        risk = "NONE"

    return {
        "is_potential_duplicate": bool(exact_duplicates or duplicate_candidates),
        "exact_duplicates": exact_duplicates,
        "duplicate_candidates": duplicate_candidates,
        "duplicate_risk": risk,
        "recommendation": (
            "Route to Manual Review — duplicate claim indicators found."
            if exact_duplicates or duplicate_candidates
            else "No duplicates detected."
        ),
    }
