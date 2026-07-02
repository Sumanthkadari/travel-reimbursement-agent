"""
FastAPI route definitions for the reimbursement agent.
"""
import json
import traceback

from fastapi import APIRouter, HTTPException

from models.request import ClaimRequest, DecisionResponse
from agent.graph import run_claim

router = APIRouter(prefix="/api/v1", tags=["Reimbursement Agent"])


@router.post("/evaluate", response_model=DecisionResponse)
async def evaluate_claim(claim_req: ClaimRequest):
    """
    Evaluate a travel reimbursement claim through the full LangGraph agent pipeline.
    """
    try:
        # Convert Pydantic model to dict
        claim_dict = json.loads(claim_req.model_dump_json(by_alias=True))

        # Run LangGraph workflow
        result = run_claim(claim_dict)

        # Final decision from LLM (or None if manual review)
        decision = result.get("final_decision")

        # Handle manual review path
        if decision is None:
            duplicate = result.get("duplicate_check", {})
            limit = result.get("limit_check", {})

            decision = {
                "decision": "manual_review",
                "approved_amount": limit.get("total_approved", 0),
                "deducted_amount": limit.get("total_deducted", 0),
                "rejected_amount": 0,
                "missing_documents": [],
                "policy_references": [
                    "Section 6 - Duplicate Claim Policy",
                    "Section 4 - Approval Thresholds",
                ],
                "confidence": 0.95,
                "explanation": (
                    "Automatically routed to manual review due to "
                    "high-risk duplicate detection or claim exceeding policy thresholds."
                ),
                "deduction_details": [],
                "approver_required": result.get(
                    "approval_check", {}
                ).get("required_approver", "Finance Director + CEO"),
                "manual_review_reasons": duplicate.get(
                    "exact_duplicates", []
                ) or ["Claim exceeds $10,000 threshold"],
            }

        # -------------------------------------------------------
        # Convert duplicate dictionaries into readable strings
        # -------------------------------------------------------
        manual_review_reasons = []

        for item in decision.get("manual_review_reasons", []):
            if isinstance(item, dict):
                manual_review_reasons.append(
                    f"Duplicate item {item.get('incoming_item_id')} "
                    f"matches existing claim {item.get('existing_claim_id')} "
                    f"(Vendor: {item.get('vendor')}, "
                    f"Amount: ${item.get('amount')}, "
                    f"Date: {item.get('date')})"
                )
            else:
                manual_review_reasons.append(str(item))

        return DecisionResponse(
            claim_id=claim_req.claim_id,
            employee_name=claim_req.employee_name,
            decision=decision.get("decision", "manual_review"),
            approved_amount=decision.get("approved_amount", 0),
            deducted_amount=decision.get("deducted_amount", 0),
            rejected_amount=decision.get("rejected_amount", 0),
            approver_required=decision.get("approver_required", "Unknown"),
            missing_documents=decision.get("missing_documents", []),
            policy_references=decision.get("policy_references", []),
            deduction_details=decision.get("deduction_details", []),
            manual_review_reasons=manual_review_reasons,
            confidence=decision.get("confidence", 0.5),
            explanation=decision.get("explanation", ""),
            audit_trail=result.get("audit_trail", []),
        )

    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/claims/samples", tags=["Utilities"])
async def get_sample_claims():
    """Return sample claims for testing."""
    with open("data/claims.json", "r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/health")
async def health():
    return {
        "status": "ok",
        "agent": "Travel Reimbursement Approval Agent v1.0",
    }