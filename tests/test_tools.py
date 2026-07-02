"""
Unit tests for individual tools — no LLM or API key needed.
Run with: python -m pytest tests/test_tools.py -v
"""
import json
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from tools.receipt_checker import receipt_checker_tool
from tools.limit_checker import limit_checker_tool
from tools.duplicate_checker import duplicate_checker_tool
from tools.approval_checker import approval_checker_tool


# ── Fixtures ──────────────────────────────────────────────────────────────────

CLEAN_CLAIM = {
    "claim_id": "CLM-001",
    "employee_id": "EMP-101",
    "employee_name": "Alice Johnson",
    "department": "Sales",
    "manager": "Bob Smith",
    "travel_start_date": "2024-03-10",
    "travel_end_date": "2024-03-13",
    "submission_date": "2024-03-20",
    "destination": "Chicago",
    "business_purpose": "Client Meeting",
    "total_claimed": 1125.00,
    "line_items": [
        {
            "item_id": "I-001-1",
            "category": "airfare",
            "description": "Round-trip economy",
            "amount": 480.00,
            "date": "2024-03-10",
            "vendor": "United Airlines",
            "receipt_attached": True,
            "receipt_id": "RCP-001-1",
        },
        {
            "item_id": "I-001-2",
            "category": "hotel",
            "description": "3 nights",
            "amount": 510.00,
            "date": "2024-03-10",
            "vendor": "Marriott Chicago",
            "receipt_attached": True,
            "receipt_id": "RCP-001-2",
            "nights": 3,
            "per_night_rate": 170.00,
            "city": "Chicago",
        },
        {
            "item_id": "I-001-3",
            "category": "meals",
            "description": "Meals 3 days",
            "amount": 135.00,
            "date": "2024-03-10",
            "vendor": "Various",
            "receipt_attached": True,
            "receipt_id": "RCP-001-3",
            "days": 3,
        },
    ],
}

BAD_HOTEL_CLAIM = {
    **CLEAN_CLAIM,
    "claim_id": "CLM-TEST-HOTEL",
    "line_items": [
        {
            "item_id": "I-H-1",
            "category": "hotel",
            "description": "5 nights at luxury hotel",
            "amount": 2500.00,
            "date": "2024-03-15",
            "vendor": "The Savoy",
            "receipt_attached": True,
            "nights": 5,
            "per_night_rate": 500.00,
            "city": "London",
        }
    ],
}

NON_REIMB_CLAIM = {
    **CLEAN_CLAIM,
    "claim_id": "CLM-TEST-NR",
    "line_items": [
        {
            "item_id": "I-NR-1",
            "category": "personal_entertainment",
            "description": "Movie tickets",
            "amount": 45.00,
            "date": "2024-02-21",
            "vendor": "AMC Theaters",
            "receipt_attached": True,
        }
    ],
}


# ── Tests ─────────────────────────────────────────────────────────────────────

class TestReceiptChecker:
    def test_all_receipts_present(self):
        result = receipt_checker_tool(CLEAN_CLAIM)
        assert result["receipt_check_status"] == "pass"
        assert result["missing_receipts"] == []

    def test_missing_receipt_flagged(self):
        claim = json.loads(json.dumps(CLEAN_CLAIM))
        claim["line_items"][0]["receipt_attached"] = False
        claim["line_items"][0].pop("receipt_id", None)
        result = receipt_checker_tool(claim)
        assert result["receipt_check_status"] == "fail"
        assert len(result["missing_receipts"]) == 1

    def test_alcohol_flagged(self):
        claim = {
            "claim_id": "CLM-TEST",
            "line_items": [{
                "item_id": "I-M-1",
                "category": "meals",
                "amount": 145.00,
                "date": "2024-02-21",
                "vendor": "The Capital Grille",
                "receipt_attached": True,
                "receipt_id": "RCP-003-3",
            }],
        }
        result = receipt_checker_tool(claim)
        flagged_issues = [f["issue"] for f in result["flagged_items"]]
        assert any("alcohol" in i.lower() for i in flagged_issues)


class TestLimitChecker:
    def test_clean_claim_approved_in_full(self):
        result = limit_checker_tool(CLEAN_CLAIM)
        assert result["violations_count"] == 0
        assert result["total_approved"] == result["total_claimed"]

    def test_hotel_over_limit_deducted(self):
        result = limit_checker_tool(BAD_HOTEL_CLAIM)
        # London high-cost limit is $350/night → 5 nights = $1750 approved, $750 deducted
        assert result["total_approved"] < result["total_claimed"]
        assert result["total_deducted"] > 0
        assert result["violations_count"] > 0

    def test_non_reimbursable_fully_rejected(self):
        result = limit_checker_tool(NON_REIMB_CLAIM)
        assert result["total_approved"] == 0.0
        assert result["total_deducted"] == 45.00

    def test_business_class_below_threshold(self):
        claim = {
            **CLEAN_CLAIM,
            "claim_id": "CLM-TEST-BC",
            "line_items": [{
                "item_id": "I-BC-1",
                "category": "airfare",
                "description": "Business class 5.5h flight",
                "amount": 2200.00,
                "date": "2024-03-05",
                "vendor": "Delta",
                "receipt_attached": True,
                "flight_duration_hours": 5.5,
                "class": "business",
            }],
        }
        result = limit_checker_tool(claim)
        assert result["total_deducted"] > 0
        assert any("business class" in v["detail"].lower() for v in result["violations"])

    def test_approver_tier(self):
        result = limit_checker_tool(CLEAN_CLAIM)
        # $1125 → Direct Manager
        assert result["approver_required"] == "Direct Manager"


class TestDuplicateChecker:
    def test_clean_claim_no_duplicate(self):
        result = duplicate_checker_tool(CLEAN_CLAIM)
        assert result["duplicate_risk"] == "NONE"
        assert not result["is_potential_duplicate"]

    def test_duplicate_detected(self):
        # CLM-005 is a near-duplicate of CLM-001 in sample data
        from tests.test_tools import CLEAN_CLAIM
        with open("data/claims.json") as f:
            claims = json.load(f)
        clm005 = next(c for c in claims if c["claim_id"] == "CLM-005")
        result = duplicate_checker_tool(clm005)
        assert result["is_potential_duplicate"]
        assert result["duplicate_risk"] in ("HIGH", "MEDIUM")


class TestApprovalChecker:
    def test_self_approve_low_amount(self):
        result = approval_checker_tool(CLEAN_CLAIM, approved_amount=300.00)
        assert result["required_approver"] == "Self"
        assert result["approval_satisfied"]

    def test_manager_required(self):
        result = approval_checker_tool(CLEAN_CLAIM, approved_amount=800.00)
        assert result["required_approver"] == "Direct Manager"
        assert result["approval_satisfied"]  # manager on record

    def test_vp_required_not_satisfied(self):
        result = approval_checker_tool(CLEAN_CLAIM, approved_amount=6000.00)
        assert result["required_approver"] == "VP or Director"
        assert not result["approval_satisfied"]


if __name__ == "__main__":
    # Quick smoke test without pytest
    print("Running smoke tests...")

    r = receipt_checker_tool(CLEAN_CLAIM)
    assert r["receipt_check_status"] == "pass", "Receipt check failed"
    print("✅ Receipt checker: PASS")

    r = limit_checker_tool(CLEAN_CLAIM)
    assert r["violations_count"] == 0, "Unexpected violations"
    print("✅ Limit checker: PASS")

    r = duplicate_checker_tool(CLEAN_CLAIM)
    print(f"✅ Duplicate checker: risk={r['duplicate_risk']}")

    r = approval_checker_tool(CLEAN_CLAIM, 1125.00)
    print(f"✅ Approval checker: {r['required_approver']}")

    print("\nAll smoke tests passed!")
