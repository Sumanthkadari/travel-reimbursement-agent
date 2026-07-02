"""
LangGraph node functions — each node is one step in the agent workflow.
"""
import json
import os
from datetime import datetime
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
from agent.state import AgentState
from tools.policy_tool import policy_lookup_tool
from tools.receipt_checker import receipt_checker_tool
from tools.limit_checker import limit_checker_tool
from tools.duplicate_checker import duplicate_checker_tool
from tools.approval_checker import approval_checker_tool
from prompts.system_prompt import SYSTEM_PROMPT
from dotenv import load_dotenv

load_dotenv()

def _log(state: AgentState, tool: str, result: dict) -> None:
    """Append an audit entry to the state."""
    state["audit_trail"].append({
        "timestamp": datetime.utcnow().isoformat(),
        "tool": tool,
        "result_summary": {k: v for k, v in result.items() if k != "policy_context"},
    })


# ── Node 1: Policy Retrieval ──────────────────────────────────────────────────

def node_policy_lookup(state: AgentState) -> AgentState:
    """Retrieve relevant policy sections from ChromaDB."""
    claim = state["claim"]
    result = policy_lookup_tool(claim)
    state["policy_context"] = result["policy_context"]
    _log(state, "policy_lookup", {"categories": result["categories_checked"]})
    return state


# ── Node 2: Receipt Check ─────────────────────────────────────────────────────

def node_receipt_check(state: AgentState) -> AgentState:
    """Verify receipt completeness for all line items."""
    result = receipt_checker_tool(state["claim"])
    state["receipt_check"] = result
    _log(state, "receipt_checker", result)
    return state


# ── Node 3: Limit Check ───────────────────────────────────────────────────────

def node_limit_check(state: AgentState) -> AgentState:
    """Validate each line item against policy limits."""
    result = limit_checker_tool(state["claim"])
    state["limit_check"] = result
    _log(state, "limit_checker", result)
    return state


# ── Node 4: Duplicate Check ───────────────────────────────────────────────────

def node_duplicate_check(state: AgentState) -> AgentState:
    """Detect potential duplicate claims."""
    result = duplicate_checker_tool(state["claim"])
    state["duplicate_check"] = result
    _log(state, "duplicate_checker", result)
    return state


# ── Node 5: Approval Check ────────────────────────────────────────────────────

def node_approval_check(state: AgentState) -> AgentState:
    """Determine required approval level."""
    approved_amount = state["limit_check"].get("total_approved", 0)
    result = approval_checker_tool(state["claim"], approved_amount)
    state["approval_check"] = result
    _log(state, "approval_checker", result)
    return state


def node_llm_decision(state: AgentState) -> AgentState:
    """
    Final LLM reasoning node.
    Combines claim details, retrieved policy, and all tool outputs,
    then asks Gemini for the final reimbursement decision.
    """

    api_key = os.getenv("GOOGLE_API_KEY")

    if not api_key:
        raise ValueError("GOOGLE_API_KEY not found in environment.")

    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=api_key,
        temperature=0,
        model_kwargs={
            "response_mime_type": "application/json"
        }
    )

    claim = state["claim"]

    context_block = f"""
## CLAIM DETAILS
{json.dumps(claim, indent=2)}

## POLICY CONTEXT
{state["policy_context"]}

## RECEIPT CHECK
{json.dumps(state["receipt_check"], indent=2)}

## LIMIT CHECK
{json.dumps(state["limit_check"], indent=2)}

## DUPLICATE CHECK
{json.dumps(state["duplicate_check"], indent=2)}

## APPROVAL CHECK
{json.dumps(state["approval_check"], indent=2)}
"""

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=context_block),
    ]

    try:
        response = llm.invoke(messages)

        print("\n========== GEMINI RESPONSE ==========")
        print(response.content)
        print("=====================================\n")

        raw = response.content

        if isinstance(raw, list):
            raw = "".join(
                x.get("text", "") if isinstance(x, dict) else str(x)
                for x in raw
            )

        raw = str(raw).strip()

        if raw.startswith("```"):
            raw = (
                raw.replace("```json", "")
                .replace("```", "")
                .strip()
            )

        if not raw:
            raise ValueError("Gemini returned an empty response.")

        decision = json.loads(raw)

    except Exception as e:

        print("\nLLM ERROR")
        print(type(e).__name__)
        print(e)

        decision = {
            "decision": "manual_review",
            "approved_amount": state["limit_check"].get("total_approved", 0),
            "deducted_amount": state["limit_check"].get("total_deducted", 0),
            "rejected_amount": 0,
            "missing_documents": [],
            "policy_references": [],
            "confidence": 0.20,
            "approver_required": state["approval_check"].get(
                "required_approver",
                "Unknown",
            ),
            "explanation": f"LLM Error: {str(e)}",
            "deduction_details": [],
            "manual_review_reasons": [
                "LLM failed to generate a valid decision."
            ],
        }

    state["final_decision"] = decision
    state["route"] = decision.get("decision", "manual_review")

    _log(
        state,
        "llm_decision",
        {
            "decision": state["route"],
            "confidence": decision.get("confidence"),
        },
    )

    return state