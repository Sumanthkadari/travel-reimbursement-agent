"""
Tool 3: Expense Limit Checker
Validates each line item against policy limits and calculates
approved vs. deducted amounts per category.
"""
import json
from datetime import datetime
from pathlib import Path
import re


def load_limits(path: str = "data/limits.json") -> dict:
    return json.loads(Path(path).read_text())


def limit_checker_tool(claim: dict) -> dict:
    """
    Check every line item against policy limits.

    Returns:
        dict with per-item breakdown, total approved, total deducted, and violations.
    """
    limits = load_limits()
    el = limits["expense_limits"]
    non_reimbursable = set(limits["non_reimbursable_categories"])

    results = []
    total_claimed = 0.0
    total_approved = 0.0
    total_deducted = 0.0
    violations = []

    # Check submission deadline
    travel_end = claim.get("travel_end_date", "")
    submission = claim.get("submission_date", "")
    late_submission = False

    if travel_end and submission:
        try:
            delta = (
                datetime.strptime(submission, "%Y-%m-%d")
                - datetime.strptime(travel_end, "%Y-%m-%d")
            )

            if delta.days > limits["claim_submission_deadline_days"]:
                late_submission = True
                violations.append({
                    "type": "late_submission",
                    "detail": f"Claim submitted {delta.days} days after travel end. "
                              f"Limit is {limits['claim_submission_deadline_days']} days."
                })
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Process each expense item
    # ------------------------------------------------------------------
    for item in claim.get("line_items", []):

        category = (item.get("category") or "").lower()
        amount = float(item.get("amount") or 0)
        item_id = item.get("item_id", "?")

        total_claimed += amount

        approved = amount
        deducted = 0.0
        item_violations = []

        # ==============================================================
        # Non-reimbursable
        # ==============================================================
        if category in non_reimbursable:
            approved = 0.0
            deducted = amount
            item_violations.append(
                f"Category '{category}' is non-reimbursable per policy."
            )
            
        # Airfare
        # ==============================================================
        elif category == "airfare":

            flight_class = (item.get("class") or "economy").lower()
            duration = float(item.get("flight_duration_hours") or 0)

            destination = (claim.get("destination") or "").lower()

            if (
                flight_class == "business"
                and duration < el["airfare"]["business_class_min_hours"]
            ):
                economy_estimate = round(amount * 0.60, 2)
                deducted = round(amount - economy_estimate, 2)
                approved = economy_estimate

                item_violations.append(
                    f"Business class allowed only above "
                    f"{el['airfare']['business_class_min_hours']} hours."
                )

            international = any(
                city in destination
                for city in [
                    "london",
                    "tokyo",
                    "singapore",
                    "paris",
                    "dubai",
                    "asia",
                    "europe",
                ]
            )

            limit = (
                el["airfare"]["international_roundtrip"]
                if international
                else el["airfare"]["domestic_roundtrip"]
            )

            if approved > limit:
                deducted += approved - limit
                approved = limit

                item_violations.append(
                    f"Airfare exceeds policy limit (${limit})."
                )

        # ==============================================================
        # Hotel
        # ==============================================================
        elif category == "hotel":

            city = item.get("city") or claim.get("destination") or ""

            nights = int(item.get("nights") or 1)

            per_night = float(
                item.get("per_night_rate")
                or amount / max(nights, 1)
            )

            high_cost = any(
                hc.lower() in city.lower()
                for hc in el["hotel"]["high_cost_cities"]
            )

            limit_per_night = (
                el["hotel"]["high_cost_city_per_night"]
                if high_cost
                else el["hotel"]["standard_city_per_night"]
            )

            if per_night > limit_per_night:

                approved = round(limit_per_night * nights, 2)
                deducted = round(amount - approved, 2)

                item_violations.append(
                    f"Hotel exceeds ${limit_per_night}/night policy."
                )

        # ==============================================================
        # Meals
        # ==============================================================
        elif category == "meals":

            days = int(item.get("days") or 1)

            daily_cap = el["meals"]["daily_total_cap"]
            max_allowed = daily_cap * days

            notes = (item.get("notes") or "").lower()

            alcohol_deduction = 0.0

            if "alcohol" in notes:

                match = re.search(
                    r"\$(\d+(?:\.\d+)?)\s*alcohol",
                    notes
                )

                if match:
                    alcohol_deduction = float(match.group(1))

            net_meals = amount - alcohol_deduction

            if alcohol_deduction > 0:
                deducted += alcohol_deduction

                item_violations.append(
                    f"Alcohol charges (${alcohol_deduction}) deducted."
                )

            if net_meals > max_allowed:

                excess = net_meals - max_allowed

                deducted += excess
                net_meals = max_allowed

                item_violations.append(
                    f"Meal exceeds daily limit (${daily_cap}/day)."
                )

            approved = round(net_meals, 2)
            deducted = round(deducted, 2)

        # ==============================================================
        # Ground Transport
        # ==============================================================
        elif category == "ground_transport":

            if amount > 500:
                item_violations.append(
                    "Ground transport unusually high."
                )

        # ==============================================================
        # Conference
        # ==============================================================
        elif category == "conference":

            max_conf = el["conference"]["max_per_event"]

            if amount > max_conf:
                deducted = amount - max_conf
                approved = max_conf

                item_violations.append(
                    f"Conference fee exceeds ${max_conf}."
                )

        # ==============================================================
        # Incidentals
        # ==============================================================
        elif category == "incidentals":
            pass

        total_approved += approved
        total_deducted += deducted

        for violation in item_violations:
            violations.append({
                "item_id": item_id,
                "category": category,
                "detail": violation,
            })

        results.append({
            "item_id": item_id,
            "category": category,
            "claimed": round(amount, 2),
            "approved": round(approved, 2),
            "deducted": round(deducted, 2),
            "violations": item_violations,
        })

    # ------------------------------------------------------------------
    # Approval Threshold
    # ------------------------------------------------------------------
    approver_required = "Self"

    for tier in limits["approval_thresholds"]:

        lower = tier["min"]
        upper = tier["max"] if tier["max"] else float("inf")

        if lower <= total_approved <= upper:
            approver_required = tier["approver"]
            break

    return {
        "limit_check_results": results,
        "total_claimed": round(total_claimed, 2),
        "total_approved": round(total_approved, 2),
        "total_deducted": round(total_deducted, 2),
        "violations": violations,
        "violations_count": len(violations),
        "approver_required": approver_required,
        "late_submission": late_submission,
    }