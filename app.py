"""
Travel Reimbursement Approval Agent — FastAPI Entry Point
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes import router
from dotenv import load_dotenv
load_dotenv()

app = FastAPI(
    title="Travel Reimbursement Approval Agent",
    description=(
        "An AI-powered agent that evaluates employee travel reimbursement claims "
        "against company policy using LangGraph, RAG, and structured tool calls."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
async def root():
    return {
        "message": "Travel Reimbursement Approval Agent",
        "docs": "/docs",
        "health": "/api/v1/health",
        "evaluate": "POST /api/v1/evaluate",
        "sample_claims": "GET /api/v1/claims/samples",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
