"""
Loads policy documents and limit files into LangChain document format.
"""
import json
from pathlib import Path
#from langchain.schema import Document
from langchain_core.documents import Document


def load_policy_markdown(path: str = "data/policy.md") -> list[Document]:
    """Load the policy markdown file as a LangChain Document."""
    text = Path(path).read_text(encoding="utf-8")
    return [Document(page_content=text, metadata={"source": path, "type": "policy"})]


def load_limits_json(path: str = "data/limits.json") -> list[Document]:
    """Convert limits JSON into a readable document for embedding."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))

    # Flatten to readable text so the LLM can reason over it
    lines = ["## Expense Limits Reference\n"]

    limits = data["expense_limits"]
    lines.append(f"Airfare domestic max: ${limits['airfare']['domestic_roundtrip']}")
    lines.append(f"Airfare international max: ${limits['airfare']['international_roundtrip']}")
    lines.append(f"Business class allowed only for flights over {limits['airfare']['business_class_min_hours']} hours")

    h = limits["hotel"]
    lines.append(f"Hotel standard city max per night: ${h['standard_city_per_night']}")
    lines.append(f"Hotel high-cost city max per night: ${h['high_cost_city_per_night']}")
    lines.append(f"High-cost cities: {', '.join(h['high_cost_cities'])}")

    m = limits["meals"]
    lines.append(f"Meal caps: breakfast ${m['breakfast_per_day']}, lunch ${m['lunch_per_day']}, dinner ${m['dinner_per_day']}, daily total ${m['daily_total_cap']}")
    lines.append("Alcohol is NOT reimbursable")

    gt = limits["ground_transport"]
    lines.append(f"Rental car max per day: ${gt['rental_car_per_day']}")
    lines.append(f"Mileage rate: ${gt['mileage_per_mile']} per mile")
    lines.append(f"Parking max per day: ${gt['parking_per_day']}")

    lines.append(f"Conference max per event: ${limits['conference']['max_per_event']}")
    lines.append(f"Receipts required for expenses above: ${data['receipt_required_above']}")
    lines.append(f"Claim must be submitted within {data['claim_submission_deadline_days']} days of travel")

    lines.append("\n## Approval Thresholds")
    for threshold in data["approval_thresholds"]:
        upper = f"${threshold['max']}" if threshold["max"] else "unlimited"
        lines.append(f"  ${threshold['min']} to {upper}: requires {threshold['approver']}")

    lines.append("\n## Non-Reimbursable Categories")
    for cat in data["non_reimbursable_categories"]:
        lines.append(f"  - {cat}")

    content = "\n".join(lines)
    return [Document(page_content=content, metadata={"source": path, "type": "limits"})]


def load_all_documents() -> list[Document]:
    """Load all policy and limit documents."""
    docs = []
    docs.extend(load_policy_markdown())
    docs.extend(load_limits_json())
    return docs
