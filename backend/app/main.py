from __future__ import annotations
import os, json, sqlite3, hashlib, hmac, secrets, time, base64
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Literal
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from .engine import build_and_audit, compose_pairs

APP_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("AWFAQI_DB", "/var/data/awfaqi.sqlite3"))
if not DB_PATH.parent.exists():
    DB_PATH = APP_DIR.parent / "awfaqi.sqlite3"
MATRIX_ROOT = Path(os.getenv("AWFAQI_MATRIX_ROOT", str(APP_DIR.parents[1] / "data" / "matrices")))
JWT_SECRET = os.getenv("AWFAQI_SECRET", "")
TOKEN_TTL = int(os.getenv("AWFAQI_TOKEN_TTL", "3600"))
security = HTTPBearer(auto_error=False)
app = FastAPI(title="AWFAQI Secure Matrix Engine", version="1.0.0",
              description="R/Q/A construction, full audit, composition, experiments and access control.")
origins = [x.strip() for x in os.getenv("AWFAQI_CORS_ORIGINS", "https://falcocenter.github.io").split(",") if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET","POST","PATCH","PUT"],
                   allow_headers=["Authorization","Content-Type"])

@contextmanager
def db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA busy_timeout=5000")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, salt TEXT NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('owner','admin','user')), created_at INTEGER NOT NULL, active INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS experiments(id TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), kind TEXT NOT NULL, title TEXT NOT NULL, payload TEXT NOT NULL, audit_passed INTEGER NOT NULL, created_at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS access_requests(id TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), order_n INTEGER NOT NULL, file_kind TEXT NOT NULL, action TEXT NOT NULL, status TEXT NOT NULL, code_hash TEXT, expires_at INTEGER, created_at INTEGER NOT NULL, decided_at INTEGER);
        CREATE TABLE IF NOT EXISTS audit_log(id INTEGER PRIMARY KEY, actor_id INTEGER, action TEXT NOT NULL, target TEXT, created_at INTEGER NOT NULL, details TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS user_permissions(user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, permission TEXT NOT NULL, PRIMARY KEY(user_id,permission));
        """)
        columns = {row["name"] for row in c.execute("PRAGMA table_info(experiments)").fetchall()}
        if "approval_status" not in columns:
            c.execute("ALTER TABLE experiments ADD COLUMN approval_status TEXT NOT NULL DEFAULT 'candidate'")
        if "approved_by" not in columns:
            c.execute("ALTER TABLE experiments ADD COLUMN approved_by INTEGER")
        if "approved_at" not in columns:
            c.execute("ALTER TABLE experiments ADD COLUMN approved_at INTEGER")
init_db()

def password_hash(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 310000).hex()

def make_token(claims: dict[str, Any]) -> str:
    if not JWT_SECRET:
        raise HTTPException(503, "Server secret is not configured")
    header = base64.urlsafe_b64encode(b'{"alg":"HS256","typ":"JWT"}').rstrip(b"=").decode()
    payload = base64.urlsafe_b64encode(json.dumps(claims, separators=(",",":")).encode()).rstrip(b"=").decode()
    body = header + "." + payload
    sig = hmac.new(JWT_SECRET.encode(), body.encode(), hashlib.sha256).digest()
    return body + "." + base64.urlsafe_b64encode(sig).rstrip(b"=").decode()

def decode_token(token: str) -> dict[str, Any]:
    try:
        a,b,c = token.split(".")
        body = a + "." + b
        expected = base64.urlsafe_b64encode(hmac.new(JWT_SECRET.encode(), body.encode(), hashlib.sha256).digest()).rstrip(b"=").decode()
        if not hmac.compare_digest(c, expected):
            raise ValueError()
        claims = json.loads(base64.urlsafe_b64decode(b + "=" * (-len(b) % 4)))
        if claims.get("exp", 0) < int(time.time()):
            raise ValueError()
        return claims
    except Exception as exc:
        raise HTTPException(401, "Invalid or expired access token") from exc

def current_user(creds: HTTPAuthorizationCredentials | None = Depends(security)):
    if not creds or not JWT_SECRET:
        raise HTTPException(401, "Authentication required")
    claims = decode_token(creds.credentials)
    with db() as c:
        user = c.execute("SELECT id,username,role,active FROM users WHERE id=?", (claims.get("sub"),)).fetchone()
    if not user or not user["active"]:
        raise HTTPException(401, "User is inactive")
    return dict(user)

def require_roles(*roles):
    def check(user=Depends(current_user)):
        if user["role"] not in roles:
            raise HTTPException(403, "Insufficient permissions")
        return user
    return check

def require_permission(permission: str):
    def check(user=Depends(current_user)):
        if user["role"] == "owner":
            return user
        if user["role"] != "admin":
            raise HTTPException(403, "Insufficient permissions")
        with db() as c:
            allowed = c.execute("SELECT 1 FROM user_permissions WHERE user_id=? AND permission=?", (user["id"], permission)).fetchone()
        if not allowed:
            raise HTTPException(403, "Owner has not granted this administrator permission")
        return user
    return check

def log_action(actor, action, target=None, details=None):
    with db() as c:
        c.execute("INSERT INTO audit_log(actor_id,action,target,created_at,details) VALUES(?,?,?,?,?)",
                  (actor, action, target, int(time.time()), json.dumps(details or {}, ensure_ascii=False)))

class MatrixRequest(BaseModel):
    order: int = Field(ge=2, le=1000)
    R: list[list[int]]
    Q: list[list[int]]

class ComposeRequest(BaseModel):
    outer: MatrixRequest
    inner: MatrixRequest

class ExperimentRequest(BaseModel):
    kind: Literal["build","composition","research"] = "build"
    title: str = Field(min_length=1, max_length=160)
    payload: dict[str, Any]
    audit_passed: bool = False

class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=12, max_length=256)

class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=80, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=12, max_length=256)
    role: Literal["admin","user"] = "user"

class AccessRequest(BaseModel):
    order: int = Field(ge=2, le=1000)
    file_kind: Literal["R","Q","A"]
    action: Literal["view","download"] = "download"

class DecisionRequest(BaseModel):
    decision: Literal["approve","deny"]
    validity_hours: int = Field(default=24, ge=1, le=720)

class ExperimentDecision(BaseModel):
    decision: Literal["approve","reject"]
    note: str = Field(default="", max_length=1000)

@app.get("/health")
def health():
    return {"status":"ok","service":"AWFAQI Secure Matrix Engine","version":"1.0.0"}

@app.post("/api/build")
def build(request: MatrixRequest, user=Depends(current_user)):
    try:
        result = build_and_audit(request.order, request.R, request.Q)
        log_action(user["id"], "matrix_audit", str(request.order), {"passed":result["passed_full_audit"]})
        return result
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

@app.post("/api/compose")
def compose(request: ComposeRequest, user=Depends(current_user)):
    try:
        outer = {"order":request.outer.order,"R":request.outer.R,"Q":request.outer.Q}
        inner = {"order":request.inner.order,"R":request.inner.R,"Q":request.inner.Q}
        result = compose_pairs(outer, inner)
        log_action(user["id"], "composition_test", str(result["order"]), {"passed":result["passed_full_audit"]})
        return result
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

def audit_experiment_payload(kind: str, payload: dict[str, Any]) -> bool:
    """Recompute candidate validity on the server; never trust a browser-supplied audit flag."""
    if kind not in ("build", "composition"):
        return False
    try:
        order = payload.get("order")
        R = payload.get("R")
        Q = payload.get("Q")
        if type(order) is not int:
            return False
        result = build_and_audit(order, R, Q)
        supplied_a = payload.get("A")
        if supplied_a is not None and supplied_a != result["A"]:
            return False
        return bool(result["passed_full_audit"])
    except (TypeError, ValueError):
        return False


def repository_sources_match(order: int, R: list[list[int]], Q: list[list[int]]) -> bool:
    """Require immutable R/Q source files on the private matrix store before final approval."""
    if type(order) is not int or not 2 <= order <= 1000:
        return False
    root = MATRIX_ROOT.resolve()
    for kind, expected in (("R", R), ("Q", Q)):
        path = (root / kind / f"n{order}.json").resolve()
        if root not in path.parents or not path.is_file():
            return False
        try:
            stored = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return False
        if not isinstance(stored, dict) or stored.get("order") != order or stored.get("type") != kind or stored.get("matrix") != expected:
            return False
    return True


@app.post("/api/experiments", status_code=201)
def save_experiment(request: ExperimentRequest, user=Depends(current_user)):
    # audit_passed in the request is informational only; the server derives its own result.
    server_audit_passed = audit_experiment_payload(request.kind, request.payload)
    eid = secrets.token_urlsafe(16)
    with db() as c:
        c.execute("INSERT INTO experiments(id,user_id,kind,title,payload,audit_passed,created_at) VALUES(?,?,?,?,?,?,?)",
                  (eid,user["id"],request.kind,request.title,json.dumps(request.payload,ensure_ascii=False),int(server_audit_passed),int(time.time())))
    log_action(user["id"], "experiment_saved", eid, {"kind":request.kind,"audit_passed":server_audit_passed})
    return {"id":eid,"saved":True,"audit_passed":server_audit_passed}

@app.get("/api/experiments")
def list_experiments(user=Depends(current_user)):
    with db() as c:
        if user["role"] == "owner":
            rows = c.execute("SELECT id,user_id,kind,title,audit_passed,approval_status,approved_by,approved_at,created_at FROM experiments ORDER BY created_at DESC LIMIT 200").fetchall()
        else:
            rows = c.execute("SELECT id,user_id,kind,title,audit_passed,approval_status,approved_by,approved_at,created_at FROM experiments WHERE user_id=? ORDER BY created_at DESC LIMIT 200",(user["id"],)).fetchall()
    return {"items":[dict(r) for r in rows]}

@app.post("/admin/experiments/{experiment_id}/decision")
def decide_experiment(experiment_id: str, request: ExperimentDecision, user=Depends(require_roles("owner"))):
    with db() as c:
        row = c.execute("SELECT id,kind,payload,approval_status FROM experiments WHERE id=?", (experiment_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Experiment not found")
        payload = json.loads(row["payload"])
        server_audit_passed = audit_experiment_payload(row["kind"], payload)
        if request.decision == "approve" and not server_audit_passed:
            raise HTTPException(409, "The stored candidate does not pass a fresh server-side mathematical audit")
        if request.decision == "approve" and not repository_sources_match(payload.get("order"), payload.get("R"), payload.get("Q")):
            raise HTTPException(409, "The exact R and Q source matrices must be ingested into the private repository store before approval")
        status = "approved" if request.decision == "approve" else "rejected"
        c.execute("UPDATE experiments SET audit_passed=?,approval_status=?,approved_by=?,approved_at=? WHERE id=?",
                  (int(server_audit_passed),status,user["id"] if status=="approved" else None,int(time.time()) if status=="approved" else None,experiment_id))
    log_action(user["id"], "experiment_"+status, experiment_id, {"note":request.note,"fresh_audit_passed":server_audit_passed})
    return {"id":experiment_id,"approval_status":status,"audit_passed":server_audit_passed}

@app.get("/admin/experiments")
def admin_experiments(user=Depends(require_roles("owner"))):
    with db() as c:
        rows = c.execute("SELECT id,user_id,kind,title,audit_passed,approval_status,approved_by,approved_at,created_at FROM experiments ORDER BY created_at DESC LIMIT 300").fetchall()
    return {"items":[dict(r) for r in rows]}

@app.get("/api/experiments/{experiment_id}")
def get_experiment(experiment_id: str, user=Depends(current_user)):
    with db() as c:
        row = c.execute("SELECT * FROM experiments WHERE id=?",(experiment_id,)).fetchone()
    if not row or (row["user_id"] != user["id"] and user["role"] != "owner"):
        raise HTTPException(404,"Experiment not found")
    item = dict(row); item["payload"] = json.loads(item["payload"])
    return item

@app.post("/auth/bootstrap")
def bootstrap_owner(request: LoginRequest):
    owner_name = os.getenv("AWFAQI_OWNER_USERNAME","")
    owner_password = os.getenv("AWFAQI_OWNER_PASSWORD","")
    if not owner_name or not owner_password or request.username != owner_name or not hmac.compare_digest(request.password,owner_password):
        raise HTTPException(403,"Owner bootstrap credentials do not match configured environment")
    with db() as c:
        count = c.execute("SELECT COUNT(*) FROM users WHERE role='owner'").fetchone()[0]
        if count:
            raise HTTPException(409,"Owner account is already initialized")
        salt = secrets.token_hex(16)
        cur = c.execute("INSERT INTO users(username,salt,password_hash,role,created_at) VALUES(?,?,?,?,?)",
                        (owner_name,salt,password_hash(owner_password,salt),"owner",int(time.time())))
        uid = cur.lastrowid
    token = make_token({"sub":uid,"role":"owner","exp":int(time.time())+TOKEN_TTL})
    return {"access_token":token,"token_type":"bearer","expires_in":TOKEN_TTL}

@app.post("/auth/login")
def login(request: LoginRequest):
    with db() as c:
        row = c.execute("SELECT * FROM users WHERE username=?",(request.username,)).fetchone()
    if not row or not row["active"] or not hmac.compare_digest(password_hash(request.password,row["salt"]),row["password_hash"]):
        raise HTTPException(401,"Invalid username or password")
    token = make_token({"sub":row["id"],"role":row["role"],"exp":int(time.time())+TOKEN_TTL})
    return {"access_token":token,"token_type":"bearer","expires_in":TOKEN_TTL,"role":row["role"]}

@app.get("/auth/me")
def me(user=Depends(current_user)):
    return user

@app.post("/admin/users",status_code=201)
def create_user(request: UserCreate, user=Depends(require_roles("owner"))):
    salt = secrets.token_hex(16)
    try:
        with db() as c:
            cur = c.execute("INSERT INTO users(username,salt,password_hash,role,created_at) VALUES(?,?,?,?,?)",
                            (request.username,salt,password_hash(request.password,salt),request.role,int(time.time())))
            uid = cur.lastrowid
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409,"Username already exists") from exc
    log_action(user["id"],"user_created",str(uid),{"role":request.role})
    return {"id":uid,"username":request.username,"role":request.role}

class PermissionUpdate(BaseModel):
    permissions: list[Literal["view_users","view_access_requests","decide_access","view_audit_log"]] = Field(default_factory=list)

@app.put("/admin/users/{user_id}/permissions")
def set_admin_permissions(user_id: int, request: PermissionUpdate, user=Depends(require_roles("owner"))):
    with db() as c:
        target = c.execute("SELECT id,role FROM users WHERE id=?", (user_id,)).fetchone()
        if not target or target["role"] != "admin":
            raise HTTPException(404, "Administrator account not found")
        c.execute("DELETE FROM user_permissions WHERE user_id=?", (user_id,))
        c.executemany("INSERT INTO user_permissions(user_id,permission) VALUES(?,?)",
                      [(user_id,p) for p in sorted(set(request.permissions))])
    log_action(user["id"], "admin_permissions_updated", str(user_id), {"permissions":sorted(set(request.permissions))})
    return {"user_id":user_id,"permissions":sorted(set(request.permissions))}

@app.get("/admin/users")
def users(user=Depends(require_permission("view_users"))):
    with db() as c:
        rows = c.execute("SELECT id,username,role,active,created_at FROM users ORDER BY id").fetchall()
    return {"items":[dict(r) for r in rows]}

@app.post("/access/requests",status_code=201)
def request_access(request: AccessRequest, user=Depends(current_user)):
    rid = secrets.token_urlsafe(14)
    with db() as c:
        c.execute("INSERT INTO access_requests(id,user_id,order_n,file_kind,action,status,created_at) VALUES(?,?,?,?,?,'pending',?)",
                  (rid,user["id"],request.order,request.file_kind,request.action,int(time.time())))
    log_action(user["id"],"access_requested",rid,request.model_dump())
    return {"request_id":rid,"status":"pending"}

@app.get("/admin/access/requests")
def access_requests(user=Depends(require_permission("view_access_requests"))):
    with db() as c:
        rows = c.execute("SELECT ar.id,ar.user_id,ar.order_n,ar.file_kind,ar.action,ar.status,ar.expires_at,ar.created_at,ar.decided_at,u.username FROM access_requests ar JOIN users u ON u.id=ar.user_id ORDER BY ar.created_at DESC LIMIT 300").fetchall()
    return {"items":[dict(r) for r in rows]}

@app.post("/admin/access/requests/{request_id}/decision")
def decide_access(request_id: str, request: DecisionRequest, user=Depends(require_permission("decide_access"))):
    code = secrets.token_urlsafe(24) if request.decision == "approve" else None
    expires = int(time.time()) + request.validity_hours*3600 if code else None
    with db() as c:
        row = c.execute("SELECT id,status FROM access_requests WHERE id=?",(request_id,)).fetchone()
        if not row or row["status"] != "pending":
            raise HTTPException(404,"Pending access request not found")
        c.execute("UPDATE access_requests SET status=?,code_hash=?,expires_at=?,decided_at=? WHERE id=?",
                  (request.decision,hashlib.sha256(code.encode()).hexdigest() if code else None,expires,int(time.time()),request_id))
    log_action(user["id"],"access_decision",request_id,{"decision":request.decision})
    return {"request_id":request_id,"status":request.decision,"one_time_code":code,"expires_at":expires}

@app.post("/admin/access/requests/{request_id}/revoke")
def revoke_access(request_id: str, user=Depends(require_permission("decide_access"))):
    with db() as c:
        row = c.execute("SELECT status FROM access_requests WHERE id=?", (request_id,)).fetchone()
        if not row or row["status"] not in ("approve","redeemed"):
            raise HTTPException(404, "Active access grant not found")
        c.execute("UPDATE access_requests SET status='revoked',code_hash=NULL WHERE id=?", (request_id,))
    log_action(user["id"], "access_revoked", request_id, {})
    return {"request_id":request_id,"status":"revoked"}

@app.post("/access/redeem")
def redeem_code(payload: dict[str,str]):
    code = payload.get("code","")
    if len(code) < 20 or len(code) > 200:
        raise HTTPException(400,"Invalid code")
    digest = hashlib.sha256(code.encode()).hexdigest()
    with db() as c:
        row = c.execute("SELECT * FROM access_requests WHERE code_hash=? AND status='approve' AND expires_at>?",(digest,int(time.time()))).fetchone()
        if not row:
            raise HTTPException(403,"Code is invalid, expired, or already used")
        c.execute("UPDATE access_requests SET status='redeemed',code_hash=NULL WHERE id=?",(row["id"],))
    log_action(row["user_id"], "access_code_redeemed", row["id"], {"order":row["order_n"],"file_kind":row["file_kind"],"action":row["action"]})
    token = make_token({"sub":row["user_id"],"role":"file_access","order":row["order_n"],"file_kind":row["file_kind"],"action":row["action"],"exp":min(row["expires_at"],int(time.time())+600),"jti":secrets.token_urlsafe(12),"request_id":row["id"]})
    return {"access_token":token,"token_type":"bearer","expires_at":min(row["expires_at"],int(time.time())+600),"scope":{"order":row["order_n"],"file_kind":row["file_kind"],"action":row["action"]}}

@app.get("/files/{order}/{file_kind}")
def protected_matrix_file(order: int, file_kind: Literal["R","Q","A"], creds: HTTPAuthorizationCredentials | None = Depends(security), user=Depends(current_user)):
    # Normal account tokens are accepted only for owner/admin; scoped one-time tokens are checked separately.
    claims = decode_token(creds.credentials) if creds else {}
    if user["role"] != "owner":
        raise HTTPException(403,"Only the owner can access files directly; administrators and users must use approved scoped access")
    path = (MATRIX_ROOT / file_kind / f"n{order}.json").resolve()
    if MATRIX_ROOT.resolve() not in path.parents or not path.is_file():
        raise HTTPException(404,"Matrix file not found")
    log_action(user["id"], "owner_matrix_file_access", f"{file_kind}:{order}", {})
    return json.loads(path.read_text(encoding="utf-8"))

@app.get("/access/files/{order}/{file_kind}")
def scoped_matrix_file(order: int, file_kind: Literal["R","Q","A"], creds: HTTPAuthorizationCredentials | None = Depends(security)):
    if not creds or not JWT_SECRET:
        raise HTTPException(401,"Redeemed one-time token required")
    claims = decode_token(creds.credentials)
    if claims.get("role") != "file_access" or claims.get("order") != order or claims.get("file_kind") != file_kind:
        raise HTTPException(403,"Token scope does not match this file")
    with db() as c:
        grant = c.execute("SELECT ar.status,u.active FROM access_requests ar JOIN users u ON u.id=ar.user_id WHERE ar.id=?", (claims.get("request_id"),)).fetchone()
    if not grant or grant["status"] != "redeemed" or not grant["active"]:
        raise HTTPException(403,"This file permission has been revoked")
    if claims.get("action") not in ("view","download"):
        raise HTTPException(403,"File action not permitted")
    path = (MATRIX_ROOT / file_kind / f"n{order}.json").resolve()
    if MATRIX_ROOT.resolve() not in path.parents or not path.is_file():
        raise HTTPException(404,"Matrix file not found")
    log_action(claims["sub"], "scoped_matrix_file_access", f"{file_kind}:{order}", {"action":claims.get("action")})
    if claims.get("action") == "download":
        return FileResponse(path, media_type="application/json", filename=f"{file_kind}-n{order}.json")
    return json.loads(path.read_text(encoding="utf-8"))

@app.get("/admin/audit-log")
def audit_log(user=Depends(require_permission("view_audit_log"))):
    with db() as c:
        rows = c.execute("SELECT * FROM audit_log ORDER BY created_at DESC LIMIT 500").fetchall()
    return {"items":[dict(r) for r in rows]}
