# Travel Reimbursement Approval Agent

An AI-powered Travel Reimbursement Approval Agent that evaluates employee travel reimbursement claims using **LangGraph**, **Retrieval-Augmented Generation (RAG)**, **ChromaDB**, and **Google Gemini**. The system combines deterministic business rule validation with LLM reasoning to generate accurate, explainable, and structured reimbursement decisions.

---

# Assignment Objective

Build a working AI-assisted agent that:

- Accepts a travel reimbursement claim
- Retrieves relevant company travel policy
- Validates receipts and policy limits
- Detects duplicate claims
- Determines required approval level
- Uses an LLM for grounded reasoning
- Returns a structured reimbursement decision
- Routes uncertain cases to Manual Review

---

# Solution Architecture

```
                        +-----------------------+
                        |      FastAPI API      |
                        | POST /api/v1/evaluate |
                        +-----------+-----------+
                                    |
                                    v
                          +------------------+
                          |    LangGraph     |
                          | Agent Workflow   |
                          +------------------+
                                    |
     ------------------------------------------------------------------
     |            |              |              |                     |
     v            v              v              v                     v

Policy Tool   Receipt Tool   Limit Tool   Duplicate Tool   Approval Tool
 (RAG)          (JSON)        (Rules)      (Historical DB)    (Rules)

     ------------------------------------------------------------------
                                    |
                                    v
                     Google Gemini 2.5 Flash
                                    |
                                    v
                     Structured JSON Decision
                                    |
                                    v
                           FastAPI Response
```

---

# Workflow

The LangGraph workflow executes the following steps:

1. Policy Retrieval (RAG)
2. Receipt Validation
3. Expense Limit Validation
4. Duplicate Claim Detection
5. Approval Threshold Check
6. LLM Decision Generation
7. Structured JSON Response

---

# Key Design Decisions

| Decision | Choice | Reason |
|-----------|---------|--------|
| Agent Framework | LangGraph | Explicit state-based workflow with auditability |
| LLM | Google Gemini 2.5 Flash | Fast, reliable structured JSON generation |
| Embeddings | all-MiniLM-L6-v2 | Free local embedding model |
| Vector Database | ChromaDB | Lightweight persistent vector store |
| API | FastAPI | Simple REST API with Swagger UI |
| Validation | Pydantic v2 | Type-safe request and response models |
| Workflow | Sequential Tool Pipeline | Deterministic business rule validation before LLM reasoning |

---

# Tech Stack

| Component | Technology |
|------------|------------|
| Language | Python 3.12 |
| Backend | FastAPI |
| Agent Framework | LangGraph |
| LLM | Google Gemini 2.5 Flash |
| Embeddings | Sentence Transformers (all-MiniLM-L6-v2) |
| Vector Database | ChromaDB |
| RAG | LangChain |
| Validation | Pydantic v2 |
| Environment | python-dotenv |

---

# Features

- Travel claim evaluation
- Retrieval-Augmented Generation (RAG)
- Policy grounding
- Receipt validation
- Expense limit validation
- Duplicate claim detection
- Approval threshold validation
- Structured JSON responses
- Audit trail generation
- Manual review routing
- Swagger API documentation

---

# Project Structure

```
travel-reimbursement-agent/

│
├── app.py
├── run_demo.py
├── requirements.txt
├── .env.example
│
├── api/
│   └── routes.py
│
├── agent/
│   ├── graph.py
│   ├── nodes.py
│   ├── router.py
│   └── state.py
│
├── prompts/
│   └── system_prompt.py
│
├── rag/
│   ├── embeddings.py
│   ├── loader.py
│   ├── retriever.py
│   ├── splitter.py
│   └── vector_store.py
│
├── tools/
│   ├── approval_checker.py
│   ├── duplicate_checker.py
│   ├── limit_checker.py
│   ├── policy_tool.py
│   └── receipt_checker.py
│
├── data/
│   ├── claims.json
│   ├── historical_claims.json
│   ├── limits.json
│   ├── policy.md
│   ├── receipts.json
│   └── sample_outputs.json
│
├── models/
│   └── request.py
│
└── tests/
    └── test_tools.py
```

---

## screenshots of resonses in screenshots folder

- Include the following screenshots:
- Project folder structure
- Swagger API homepage
- Swagger request (Try it Out)
- Approve response
- Partial Approve response
- Manual Review response
- Audit trail in response
- gemini ai response
# Setup

## Clone Repository

```bash
git clone <repository-url>

cd travel-reimbursement-agent
```
---

## Create Virtual Environment

Windows

```bash
python -m venv venv

venv\Scripts\activate
```

Linux / Mac

```bash
python3 -m venv venv

source venv/bin/activate
```

---

## Install Dependencies

```bash
pip install -r requirements.txt
```

---

## Configure Environment Variables

Create a `.env` file.

Example

```text
GOOGLE_API_KEY=YOUR_GEMINI_API_KEY
```

---

# Running the Application

```bash
python app.py
```

or

```bash
uvicorn app:app --reload
```

Swagger UI

```
http://localhost:8000/docs
```

---

# API Endpoint

## Evaluate Claim

```
POST /api/v1/evaluate
```

Content-Type

```
application/json
```

Example Request

```json
{
  "claim_id": "CLM-001",
  "employee_name": "Alice Johnson",
  "department": "Engineering",
  "trip_destination": "San Francisco",
  "expenses": [
    {
      "category": "Hotel",
      "amount": 300
    }
  ]
}
```

---

# Example Response

```json
{
  "claim_id": "CLM-001",
  "employee_name": "Alice Johnson",
  "decision": "approve",
  "approved_amount": 1125,
  "deducted_amount": 0,
  "rejected_amount": 0,
  "approver_required": "Direct Manager",
  "missing_documents": [],
  "policy_references": [
    "Hotel Policy",
    "Travel Limits"
  ],
  "deduction_details": [],
  "manual_review_reasons": [],
  "confidence": 0.97,
  "explanation": "All submitted expenses comply with the company travel policy.",
  "audit_trail": []
}
```

---

# Sample Claims

| Claim | Expected Decision |
|----------|------------------|
| CLM-001 | Approve |
| CLM-002 | Partial Approve |
| CLM-003 | Reject |
| CLM-004 | Manual Review |
| CLM-005 | Manual Review (Duplicate Claim) |

---

# AI Tools

## Policy Lookup Tool

Retrieves relevant policy sections using ChromaDB semantic search.

---

## Receipt Checker

Verifies receipt availability and completeness.

---

## Limit Checker

Checks expense limits against company reimbursement rules.

---

## Duplicate Checker

Compares submitted claims with historical claims to identify duplicates.

---

## Approval Checker

Determines the required approval level based on approved reimbursement amount.

---

# Agent Workflow

```
Claim

↓

Policy Retrieval (RAG)

↓

Receipt Validation

↓

Limit Validation

↓

Duplicate Detection

↓

Approval Check

↓

Gemini LLM

↓

Structured Decision
```

---

# Design Choices

### Why LangGraph?

LangGraph provides deterministic workflow orchestration, making the agent easy to audit, debug, and extend.

---

### Why RAG?

Instead of embedding the entire policy in every prompt, relevant policy sections are retrieved dynamically from ChromaDB. This reduces hallucinations and keeps responses grounded.

---

### Why Deterministic Tools?

Business rules such as receipt validation, reimbursement limits, duplicate detection, and approval thresholds are deterministic. Implementing them as tools ensures consistent enforcement before involving the LLM.

---

### Why Gemini?

Google Gemini 2.5 Flash provides fast inference, reliable structured JSON generation, and an excellent free-tier for rapid prototyping.

---

# Reliability Features

- Policy-grounded responses using RAG
- Deterministic business rule validation
- Duplicate detection against historical claims
- Manual review routing for uncertain cases
- Structured JSON responses
- Audit trail for explainability
- Confidence score returned with every decision

---

# Assumptions

- Mock policy documents are stored locally.
- Historical claims are maintained in a JSON file.
- Receipt validation is metadata-based rather than OCR.
- Currency conversion is assumed to be completed beforehand.
- Single-turn LLM reasoning is sufficient for the prototype.

---

# Limitations

- No OCR for receipt extraction.
- JSON files are used instead of a production database.
- Sequential workflow instead of dynamic tool selection.
- No authentication or authorization.
- No human review dashboard.

---

# Future Improvements

- OCR-based receipt verification using Gemini Vision
- PostgreSQL integration
- Human-in-the-loop approval dashboard
- Dynamic tool selection using ReAct agents
- Multi-currency support
- Role-based authentication
- Real-time streaming responses
- Automated evaluation framework
- Cloud deployment (AWS/Azure/GCP)

---

# Assignment Requirement Mapping

| Requirement | Status |
|-------------|--------|
| Claim Intake | ✅ |
| Context Grounding (RAG) | ✅ |
| Tool Usage | ✅ |
| Agent Workflow | ✅ |
| LangGraph | ✅ |
| Google Gemini | ✅ |
| Structured JSON Output | ✅ |
| Manual Review Handling | ✅ |
| Audit Trail | ✅ |
| Sample Claims | ✅ |
| FastAPI Endpoint | ✅ |
| Swagger Documentation | ✅ |
| README | ✅ |

---

# Testing

Run unit tests

```bash
pytest
```

---

# Demo

Start the API

```bash
python app.py
```

Open Swagger

```
http://localhost:8000/docs
```

Submit one of the sample claims from `data/claims.json` to the `/api/v1/evaluate` endpoint and observe the structured reimbursement decision.

---

# Author

**AI Developer Candidate Assignment**

Travel Reimbursement Approval Agent

Built using:

- LangGraph
- Google Gemini
- ChromaDB
- FastAPI
- LangChain
- Sentence Transformers
- Python