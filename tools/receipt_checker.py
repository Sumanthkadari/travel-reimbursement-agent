"""
Tool 2: Receipt Completeness Checker
Verifies that all line items above $25 have receipts attached
and flags missing or suspicious receipts.
"""
import json
from pathlib import Path

RECEIPT_REQUIRED_ABOVE = 25.0


def load_receipt_db(path: str = "data/receipts.json") -> dict:
    """Load mock receipt database keyed by receipt_id."""
    data = json.loads(Path(path).read_text())
    return {r["receipt_id"]: r for r in data["receipts"]}


def receipt_checker_tool(claim: dict) -> dict:
    """
    Check receipt completeness for all line items.

    Returns:
        dict with missing_receipts list, flags, and overall status.
    """
    receipt_db = load_receipt_db()
    missing_receipts = []
    flagged_items = []
    checked_items = []

    for item in claim.get("line_items", []):
        amount = item.get("amount", 0)
        receipt_attached = item.get("receipt_attached", False)
        receipt_id = item.get("receipt_id")
        category = item.get("category", "unknown")
        item_id = item.get("item_id", "?")

        status = "ok"
        notes = []

        # Rule 1: Receipt required above threshold
        if amount > RECEIPT_REQUIRED_ABOVE and not receipt_attached:
            status = "missing_receipt"
            missing_receipts.append({
                "item_id": item_id,
                "category": category,
                "amount": amount,
                "reason": f"Receipt required for amounts above ${RECEIPT_REQUIRED_ABOVE}",
            })
            notes.append("Missing receipt")

        # Rule 2: Validate receipt metadata if present
        if receipt_id and receipt_id in receipt_db:
            receipt = receipt_db[receipt_id]

            # Check amount matches
            if abs(receipt["amount"] - amount) > 0.01:
                flagged_items.append({
                    "item_id": item_id,
                    "issue": f"Receipt amount ${receipt['amount']} does not match claimed ${amount}",
                })
                notes.append("Amount mismatch")
                status = "amount_mismatch"

            # Check for alcohol notes
            receipt_notes = receipt.get("notes", "").lower()
            if "alcohol" in receipt_notes:
                flagged_items.append({
                    "item_id": item_id,
                    "issue": "Receipt indicates alcohol charges which are non-reimbursable",
                })
                notes.append("Contains non-reimbursable alcohol")

        checked_items.append({
            "item_id": item_id,
            "category": category,
            "amount": amount,
            "receipt_attached": receipt_attached,
            "status": status,
            "notes": notes,
        })

    overall_status = "pass"
    if missing_receipts:
        overall_status = "fail"
    elif flagged_items:
        overall_status = "warning"

    return {
        "receipt_check_status": overall_status,
        "missing_receipts": missing_receipts,
        "flagged_items": flagged_items,
        "checked_items": checked_items,
        "total_items_checked": len(checked_items),
    }
