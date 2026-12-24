from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from .engine import build_and_audit

app = FastAPI(title="AWFAQI Matrix Engine", version="0.1.0",
              description="R/Q/A construction and preliminary mathematical checks.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"],
                   allow_headers=["*"])

class BuildRequest(BaseModel):
    order: int = Field(ge=2, le=100)
    R: list[list[int]]
    Q: list[list[int]]

@app.get("/health")
def health():
    return {"status": "ok", "service": "AWFAQI Matrix Engine"}

@app.post("/api/build")
def build(request: BuildRequest):
    try:
        return build_and_audit(request.order, request.R, request.Q)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
