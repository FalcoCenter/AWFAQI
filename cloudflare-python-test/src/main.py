from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from workers import asgi
from engine import build_and_audit, compose_pairs

app = FastAPI(title="AWFAQI Python Engine Compatibility Test", version="0.1.0")

class MatrixRequest(BaseModel):
    order: int = Field(ge=2, le=1000)
    R: list[list[int]]
    Q: list[list[int]]

class ComposeRequest(BaseModel):
    outer: MatrixRequest
    inner: MatrixRequest

@app.get("/health")
def health():
    return {"status": "ok", "engine": "python", "mode": "isolated-compatibility-test"}

@app.post("/test/audit")
def test_audit(request: MatrixRequest):
    try:
        return build_and_audit(request.order, request.R, request.Q)
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@app.post("/test/compose")
def test_compose(request: ComposeRequest):
    try:
        outer = {"order": request.outer.order, "R": request.outer.R, "Q": request.outer.Q}
        inner = {"order": request.inner.order, "R": request.inner.R, "Q": request.inner.Q}
        return compose_pairs(outer, inner)
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

Default = asgi.entrypoint(app)
