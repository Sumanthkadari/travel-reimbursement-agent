"""
Pydantic models for API request validation and response serialization.
"""
from typing import Any, Optional
from pydantic import BaseModel, Field


# ── Request ───────────────────────────────────────────────────────────────────

class LineItem(BaseModel):
    item_id: str
    category: str
    description: str
    amount: float
    date: str
    vendor: str
    receipt_attached: bool = False
    receipt_id: Optional[str] = None
    # Optional category-specific fields
    nights: Optional[int] = None
    per_night_rate: Optional[float] = None
    city: Optional[str] = None
    days: Optional[int] = None
    flight_duration_hours: Optional[float] = None
    flight_class: Optional[str] = Field(None, alias="class")
    notes: Optional[str] = None

    model_config = {"populate_by_name": True}


class ClaimRequest(BaseModel):
    claim_id: str
    employee_id: str
    employee_name: str
    department: str
    manager: Optional[str] = None
    travel_start_date: str
    travel_end_date: str
    submission_date: str
    destination: str
    business_purpose: str
    total_claimed: float
    line_items: list[LineItem]


# ── Response ──────────────────────────────────────────────────────────────────
class DeductionDetail(BaseModel):
    item_id: str | None = None
    item: str | None = None
    category: str | None = None

    claimed: float = 0
    approved: float | None = None
    deducted: float | None = None

    reason: str


class DecisionResponse(BaseModel):
    claim_id: str
    employee_name: str
    decision: str  # approve | partial_approve | reject | manual_review
    approved_amount: float
    deducted_amount: float
    rejected_amount: float
    approver_required: str
    missing_documents: list[str] = []
    policy_references: list[str] = []
    deduction_details: list[DeductionDetail] = []
    manual_review_reasons: list[str] = []
    confidence: float
    explanation: str
    audit_trail: list[dict] = []
