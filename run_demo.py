"""
CLI runner — evaluate all sample claims and print structured results.

Usage:
    python run_demo.py                    # evaluate all 5 sample claims
    python run_demo.py --claim CLM-001    # evaluate a specific claim
    python run_demo.py --no-llm           # run only tools (no API key needed)

Requires: OPENAI_API_KEY in .env (or set as environment variable)
"""
import argparse
import json
import os
import sys
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# ── Helpers ───────────────────────────────────────────────────────────────────

DECISION_COLORS = {
    "approve": "\033[92m",          # green
    "partial_approve": "\033[93m",  # yellow
    "reject": "\033[91m",           # red
    "manual_review": "\033[94m",    # blue
}
RESET = "\033[0m"
BOLD = "\033[1m"


def color(text: str, decision: str) -> str:
    c = DECISION_COLORS.get(decision, "")
    return f"{c}{text}{RESET}"


def print_result(result: dict) -> None:
    claim = result["claim"]
    decision = result.get("final_decision") or {}
    limit = result.get("limit_check", {})
    receipt = result.get("receipt_check", {})
    duplicate = result.get("duplicate_check", {})
    approval = result.get("approval_check", {})

    d = decision.get("decision", "manual_review")
    print(f"\n{'='*60}")
    print(f"{BOLD}Claim:    {claim.get('claim_id')}{RESET}")
    print(f"Employee: {claim.get('employee_name')} ({claim.get('department')})")
    print(f"Trip:     {claim.get('destination')} | {claim.get('travel_start_date')} → {claim.get('travel_end_date')}")
    print(f"Purpose:  {claim.get('business_purpose')}")
    print(f"Claimed:  ${claim.get('total_claimed', 0):,.2f}")
    print()
    print(f"{'─'*60}")
    print(f"DECISION: {color(d.upper(), d)}")
    if decision:
        print(f"Approved: ${decision.get('approved_amount', 0):,.2f}")
        if decision.get('deducted_amount', 0) > 0:
            print(f"Deducted: ${decision.get('deducted_amount', 0):,.2f}")
        print(f"Approver: {decision.get('approver_required', '—')}")
        print(f"Confidence: {decision.get('confidence', 0):.0%}")
    print()
    print(f"Explanation:\n  {decision.get('explanation', 'No LLM decision (tool-only mode).')}")

    if decision.get("deduction_details"):
        print(f"\nDeductions:")
        for dd in decision["deduction_details"]:
            print(f"  • {dd.get('item')}: claimed ${dd.get('claimed')} → approved ${dd.get('approved')}")
            print(f"    Reason: {dd.get('reason')}")

    if decision.get("missing_documents"):
        print(f"\nMissing Documents: {', '.join(decision['missing_documents'])}")

    if decision.get("policy_references"):
        print(f"\nPolicy References: {'; '.join(decision['policy_references'])}")

    if decision.get("manual_review_reasons"):
        print(f"\nManual Review Reasons:")
        for r in decision["manual_review_reasons"]:
            print(f"  ⚠ {r}")

    print(f"\nTool Summary:")
    print(f"  Receipt check: {receipt.get('receipt_check_status', '—')}")
    print(f"  Violations:    {limit.get('violations_count', 0)}")
    print(f"  Duplicate risk:{duplicate.get('duplicate_risk', '—')}")
    print(f"{'='*60}")


def run_tools_only(claim: dict) -> dict:
    """Run only the 4 deterministic tools — no LLM."""
    from tools.policy_tool import policy_lookup_tool
    from tools.receipt_checker import receipt_checker_tool
    from tools.limit_checker import limit_checker_tool
    from tools.duplicate_checker import duplicate_checker_tool
    from tools.approval_checker import approval_checker_tool

    limit = limit_checker_tool(claim)
    return {
        "claim": claim,
        "policy_context": "(skipped in --no-llm mode)",
        "receipt_check": receipt_checker_tool(claim),
        "limit_check": limit,
        "duplicate_check": duplicate_checker_tool(claim),
        "approval_check": approval_checker_tool(claim, limit.get("total_approved", 0)),
        "final_decision": None,
        "audit_trail": [],
    }


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Travel Reimbursement Agent CLI")
    parser.add_argument("--claim", help="Specific claim ID to evaluate (e.g. CLM-001)")
    parser.add_argument("--no-llm", action="store_true", help="Run tools only, no LLM call")
    parser.add_argument("--output", help="Save results to JSON file")
    args = parser.parse_args()

    with open("data/claims.json") as f:
        all_claims = json.load(f)

    if args.claim:
        claims = [c for c in all_claims if c["claim_id"] == args.claim]
        if not claims:
            print(f"Claim {args.claim} not found.")
            sys.exit(1)
    else:
        claims = all_claims

    print(f"\n{BOLD}Travel Reimbursement Approval Agent{RESET}")
    print(f"Mode: {'Tool-only (no LLM)' if args.no_llm else 'Full agent (LLM)'}")
    print(f"Claims to evaluate: {len(claims)}")

    results = []

    for claim in claims:
        print(f"\nProcessing {claim['claim_id']}...", end=" ", flush=True)
        try:
            if args.no_llm:
                result = run_tools_only(claim)
            else:
                from agent.graph import run_claim
                result = run_claim(claim)
            print("✓")
            print_result(result)
            results.append(result)
        except Exception as e:
            print(f"✗ ERROR: {e}")
            import traceback
            traceback.print_exc()

    if args.output:
        # Serialize results (drop non-serializable policy context blob)
        serializable = []
        for r in results:
            serializable.append({
                "claim_id": r["claim"]["claim_id"],
                "employee": r["claim"]["employee_name"],
                "decision": r.get("final_decision"),
                "limit_check": r.get("limit_check"),
                "receipt_check": r.get("receipt_check"),
                "duplicate_check": r.get("duplicate_check"),
                "approval_check": r.get("approval_check"),
                "audit_trail": r.get("audit_trail", []),
            })
        with open(args.output, "w") as f:
            json.dump(serializable, f, indent=2)
        print(f"\n Results saved to {args.output}")


if __name__ == "__main__":
    main()
