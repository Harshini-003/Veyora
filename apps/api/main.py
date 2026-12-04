"""VEYORA versioned API."""
from functools import lru_cache
import hashlib
import json
import logging
import os
import secrets
import threading
import time
import uuid
from collections import OrderedDict, deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Literal
from zipfile import BadZipFile

import pandas as pd
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError

from analytics import clean, csv_bytes, customer_segments, demo, explore, inventory, overview, read_upload, trend
from decisions import DecisionRecord
from business import calendar_patterns, relations, revenue
from forecast import run as forecast
from reporting import pdf
from recovery import PasswordReset, create as create_reset, send as send_reset
from workspaces import AuditEvent
from model_artifacts import artifact_path, save_model, verify_model
from storage import Base, Dataset, IngestionJob, Login, Member, ROOT, Run, Session, User, Workspace, engine

REDIS_URL = os.getenv("VEYORA_REDIS_URL")
SECURE = os.getenv("VEYORA_SECURE_COOKIES") == "1"
HASHER = PasswordHasher()
DUMMY = HASHER.hash(secrets.token_urlsafe())
POOL = ThreadPoolExecutor(max_workers=1)
SLOTS = threading.BoundedSemaphore(3)
LIMIT_LOCK = threading.Lock()
ATTEMPTS = OrderedDict()
LOG = logging.getLogger("veyora")


@asynccontextmanager
async def lifespan(_app):
    if engine.dialect.name == "sqlite":
        Base.metadata.create_all(engine)
    with Session.begin() as db:
        db.execute(delete(Login).where(Login.expires <= int(time.time())))
        if not REDIS_URL:
            for job in db.scalars(select(Run).where(Run.state.in_(["queued", "running"]))):
                job.state = "failed"
                job.result = json.dumps({"error": "Local worker restarted. Submit a new run."})
    yield


app = FastAPI(title="VEYORA API", version="1.0", lifespan=lifespan)
api = APIRouter(prefix="/api/v1")


@app.middleware("http")
async def headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Request-ID"] = uuid.uuid4().hex
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health/live")
@api.get("/health")
def live():
    return {"status": "up"}


@app.get("/health/ready")
def ready():
    with Session() as db:
        db.execute(text("SELECT 1"))
    return {"status": "ready"}


def rate(request: Request):
    host = request.client.host if request.client else "unknown"
    now = time.monotonic()
    with LIMIT_LOCK:
        if host not in ATTEMPTS and len(ATTEMPTS) >= 4096:
            ATTEMPTS.popitem(last=False)
        attempts = ATTEMPTS.setdefault(host, deque())
        ATTEMPTS.move_to_end(host)
        while attempts and attempts[0] <= now - 60:
            attempts.popleft()
        if len(attempts) >= 15:
            raise HTTPException(429, "Too many attempts. Try again shortly.")
        attempts.append(now)


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def issue(db, uid, response):
    raw = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(24)
    db.add(Login(id=digest(raw), user=uid, csrf=csrf, expires=int(time.time()) + 28800))
    response.set_cookie("veyora_session", raw, max_age=28800, httponly=True, secure=SECURE, samesite="lax")
    return csrf


def identity(request: Request):
    token = request.cookies.get("veyora_session", "")
    with Session() as db:
        login = db.get(Login, digest(token)) if token else None
        if not login or login.expires <= time.time():
            raise HTTPException(401, "Sign in to access your workspace.")
        if request.method not in ("GET", "HEAD"):
            if not secrets.compare_digest(request.headers.get("x-csrf-token", ""), login.csrf):
                raise HTTPException(403, "CSRF validation failed.")
        login.workspace_selection = request.cookies.get("veyora_workspace", "")
        return login


def workspace(login, write=False, admin=False):
    with Session() as db:
        query = select(Member).where(Member.user == login.user)
        if login.workspace_selection:
            query = query.where(Member.workspace == login.workspace_selection)
        member = db.scalar(query.order_by(Member.workspace))
        if not member or (write and member.role not in ("Administrator", "Analyst")):
            raise HTTPException(403, "Workspace permission required.")
        if admin and member.role != "Administrator":
            raise HTTPException(403, "Administrator permission required.")
        return member.workspace


class Credentials(BaseModel):
    email: str = Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$", max_length=254)
    password: str = Field(min_length=12, max_length=128)


@api.post("/auth/register", status_code=201, dependencies=[Depends(rate)])
def register(form: Credentials, response: Response):
    uid = uuid.uuid4().hex
    space = uuid.uuid4().hex
    try:
        with Session.begin() as db:
            db.add(User(id=uid, email=form.email.strip().lower(), password=HASHER.hash(form.password)))
            db.add(Workspace(id=space, name="My workspace"))
            db.flush()
            db.add(Member(user=uid, workspace=space, role="Administrator"))
            return {"csrf": issue(db, uid, response)}
    except IntegrityError as error:
        raise HTTPException(409, "Could not register this account.") from error


@api.post("/auth/login", dependencies=[Depends(rate)])
def login(form: Credentials, response: Response):
    with Session.begin() as db:
        user = db.scalar(select(User).where(User.email == form.email.strip().lower()))
        try:
            HASHER.verify(user.password if user else DUMMY, form.password)
        except VerificationError as error:
            raise HTTPException(401, "Invalid email or password.") from error
        if not user:
            raise HTTPException(401, "Invalid email or password.")
        return {"csrf": issue(db, user.id, response)}


class RecoveryRequest(BaseModel):
    email: str = Field(max_length=254)


class ResetRequest(BaseModel):
    token: str = Field(min_length=32, max_length=64)
    password: str = Field(min_length=12, max_length=128)


@api.post("/auth/recovery", status_code=202, dependencies=[Depends(rate)])
def request_recovery(form: RecoveryRequest):
    if SECURE and not (os.getenv("VEYORA_SMTP_HOST") and os.getenv("VEYORA_MAIL_FROM")):
        raise HTTPException(503, "Password recovery email is unavailable.")
    email = form.email.strip().lower()
    with Session.begin() as db:
        user = db.scalar(select(User).where(User.email == email).with_for_update())
        token = create_reset(db, user.id, digest) if user else None
    if token:
        try:
            send_reset(email, token, SECURE)
        except (OSError, KeyError):
            LOG.warning("Password recovery delivery failed.")
    return {"accepted": True}


@api.post("/auth/reset", dependencies=[Depends(rate)])
def reset_password(form: ResetRequest):
    with Session.begin() as db:
        request = db.get(PasswordReset, digest(form.token))
        if not request or request.expires <= time.time():
            raise HTTPException(422, "This recovery link is expired or invalid.")
        user = db.get(User, request.user, with_for_update=True)
        outcome = db.execute(delete(PasswordReset).where(PasswordReset.id == request.id))
        if not outcome.rowcount:
            raise HTTPException(422, "This recovery link is expired or invalid.")
        user.password = HASHER.hash(form.password)
        db.execute(delete(Login).where(Login.user == user.id))
    return {"updated": True}


@api.get("/auth/me")
def me(session=Depends(identity)):
    with Session() as db:
        user = db.get(User, session.user)
        return {"email": user.email, "csrf": session.csrf, "motion": user.motion}


@api.post("/auth/refresh")
def refresh(response: Response, session=Depends(identity)):
    with Session.begin() as db:
        outcome = db.execute(delete(Login).where(Login.id == session.id))
        if not outcome.rowcount:
            raise HTTPException(401, "Session already rotated.")
        return {"csrf": issue(db, session.user, response)}


@api.post("/auth/logout")
def logout(response: Response, session=Depends(identity)):
    with Session.begin() as db:
        db.execute(delete(Login).where(Login.id == session.id))
    response.delete_cookie("veyora_session", secure=SECURE, httponly=True, samesite="lax")
    return {"signed_out": True}


class Preferences(BaseModel):
    motion: Literal["system", "off", "full"]


@api.put("/users/preferences")
def preferences(form: Preferences, session=Depends(identity)):
    with Session.begin() as db:
        db.get(User, session.user).motion = form.motion
    return form


@api.get("/workspaces")
def list_workspaces(session=Depends(identity)):
    with Session() as db:
        query = select(Workspace, Member.role).join(Member, Member.workspace == Workspace.id).where(
            Member.user == session.user).order_by(Workspace.id)
        return [{"id": row.id, "name": row.name, "role": role} for row, role in db.execute(query)]


class WorkspaceRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)


@api.post("/workspaces", status_code=201)
def create_workspace(form: WorkspaceRequest, session=Depends(identity)):
    name = form.name.strip()
    if not name:
        raise HTTPException(422, "Enter a workspace name.")
    key = uuid.uuid4().hex
    with Session.begin() as db:
        db.add(Workspace(id=key, name=name))
        db.flush()
        db.add(Member(user=session.user, workspace=key, role="Administrator"))
    return {"id": key, "name": name, "role": "Administrator"}


@api.get("/admin")
def admin_summary(session=Depends(identity)):
    owner = workspace(session, admin=True)
    with Session() as db:
        members = db.execute(select(User.email, Member.role).join(Member, Member.user == User.id)
                             .where(Member.workspace == owner).order_by(User.email).limit(100))
        audit = db.scalars(select(AuditEvent).where(AuditEvent.workspace == owner)
                           .order_by(AuditEvent.created_at.desc()).limit(100))
        return {"members": [{"email": email, "role": role} for email, role in members],
                "audit": [{"action": item.action, "subject": item.subject, "time": item.created_at}
                          for item in audit]}


class MembershipRequest(BaseModel):
    email: str = Field(max_length=254)
    role: Literal["Administrator", "Analyst", "Business Viewer"]


@api.put("/admin/members")
def save_membership(form: MembershipRequest, session=Depends(identity)):
    owner = workspace(session, admin=True)
    with Session.begin() as db:
        db.get(Workspace, owner, with_for_update=True)
        actor = db.get(Member, (owner, session.user), with_for_update=True)
        if not actor or actor.role != "Administrator":
            raise HTTPException(403, "Administrator permission required.")
        user = db.scalar(select(User).where(User.email == form.email.strip().lower()))
        if not user:
            raise HTTPException(404, "Register the account before assigning membership.")
        if user.id == session.user:
            raise HTTPException(422, "Another administrator must change your role.")
        member = db.get(Member, (owner, user.id))
        if member:
            member.role = form.role
        else:
            db.add(Member(user=user.id, workspace=owner, role=form.role))
        db.add(AuditEvent(id=uuid.uuid4().hex, workspace=owner, actor=session.user,
                          action="membership.saved", subject=user.email))
    return {"saved": True}


def dataset_paths(key, ext):
    return ROOT / f"{key}.raw.{ext}", ROOT / f"{key}.clean.csv"


def data(key, session=None, *, owner=None):
    if key == "demo":
        frame, quality = clean(demo(), {}, False)
        return frame, {"id": "demo", "name": "Celestial Retail", "version": "synthetic-v1", "quality": quality}
    if owner is None:
        if not session:
            raise HTTPException(401, "Sign in to access private data.")
        owner = workspace(session)
    with Session() as db:
        entry = db.get(Dataset, key)
        if not entry or entry.workspace != owner:
            raise HTTPException(404, "Dataset unavailable.")
        _, path = dataset_paths(entry.id, entry.filetype)
        metadata = json.loads(entry.metadata_json)
        frame = pd.read_csv(path, dtype={"date": str, "product": str, "store": str, "customer": str,
                                       "transaction": str, "category": str, "region": str, "currency": str},
                            keep_default_na=False, na_values=[""])
        return frame, {"id": entry.id, "name": entry.name, **metadata}


async def read_body(request):
    content = bytearray()
    async for chunk in request.stream():
        if len(content) + len(chunk) > 10_000_000:
            raise HTTPException(413, "Maximum upload size is 10 MB.")
        content.extend(chunk)
    if not content:
        raise HTTPException(422, "Select a file.")
    return bytes(content)


@api.post("/datasets/preview")
async def preview(request: Request, extension: Literal["csv", "xlsx"], session=Depends(identity)):
    workspace(session, write=True)
    from starlette.concurrency import run_in_threadpool
    raw = await read_body(request)
    try:
        frame = await run_in_threadpool(read_upload, raw, extension)
    except (ValueError, UnicodeError, BadZipFile, OSError, KeyError) as error:
        raise HTTPException(422, "Unable to parse the selected file.") from error
    return {"columns": list(frame), "rows": frame.head(8).fillna("").to_dict("records"), "count": len(frame)}


def import_data(raw, owner, name, extension, mapping, deduplicate, date_format, job_key=None):
    try:
        mapped = json.loads(mapping)
        if not isinstance(mapped, dict) or not all(isinstance(v, str) for v in mapped.values()):
            raise ValueError("Column mapping must be an object of source column names.")
        frame, quality = clean(read_upload(raw, extension), mapped, deduplicate, date_format)
    except (ValueError, UnicodeError, BadZipFile, KeyError) as error:
        message = str(error) if type(error) is ValueError else "Unable to parse the selected file."
        raise HTTPException(422, message[:300]) from error
    key = job_key or uuid.uuid4().hex
    original, processed = dataset_paths(key, extension)
    meta = {"version": hashlib.sha256(raw + json.dumps([mapped, deduplicate, date_format], sort_keys=True).encode()).hexdigest(),
            "quality": quality, "mapping": mapped, "date_format": date_format}
    result = {"id": key, "name": name, **meta}
    with Session.begin() as db:
        job = db.get(IngestionJob, key, with_for_update=True) if job_key else None
        if job and job.state == "completed":
            return json.loads(job.payload)
        try:
            original.write_bytes(raw)
            frame.to_csv(processed, index=False)
            db.add(Dataset(id=key, workspace=owner, name=name, filetype=extension, metadata_json=json.dumps(meta)))
            db.flush()
            if job:
                job.state = "completed"
                job.payload = json.dumps(result)
        except Exception:
            original.unlink(missing_ok=True)
            processed.unlink(missing_ok=True)
            raise
    return result


def ingestion_stage(key):
    return ROOT / f"{key}.pending-upload"


def finish_ingestion(key, error=None):
    with Session.begin() as db:
        job = db.get(IngestionJob, key, with_for_update=True)
        if job and job.state != "completed" and error:
            job.state = "failed"
            job.payload = json.dumps({"error": error})
    ingestion_stage(key).unlink(missing_ok=True)


def process_queued_ingestion(key):
    with Session.begin() as db:
        job = db.get(IngestionJob, key, with_for_update=True)
        if not job or job.state in ("completed", "failed"):
            return
        options = json.loads(job.payload)
        attempts = options.pop("_attempts", 0)
        owner = job.workspace
        if attempts >= 3:
            job.state = "failed"
            job.payload = json.dumps({"error": "The import exceeded its worker retry limit."})
        else:
            job.state = "running"
            job.payload = json.dumps({**options, "_attempts": attempts + 1})
    if attempts >= 3:
        ingestion_stage(key).unlink(missing_ok=True)
        return
    try:
        raw = ingestion_stage(key).read_bytes()
        import_data(raw, owner, **options, job_key=key)
    except HTTPException as exc:
        finish_ingestion(key, str(exc.detail))
    else:
        finish_ingestion(key)


@api.post("/ingestions", status_code=202)
async def queue_ingestion(request: Request, extension: Literal["csv", "xlsx"], name: str = "Upload",
                          mapping: str = "{}", deduplicate: bool = True, date_format: str | None = None,
                          session=Depends(identity)):
    from starlette.concurrency import run_in_threadpool
    owner = workspace(session, write=True)
    raw = await read_body(request)
    if len(mapping) > 4096 or date_format and len(date_format) > 80:
        raise HTTPException(422, "Import configuration is too long.")
    options = {"name": name[:150], "extension": extension, "mapping": mapping,
               "deduplicate": deduplicate, "date_format": date_format}
    if not REDIS_URL:
        result = await run_in_threadpool(import_data, raw, owner, **options)
        return {"id": result["id"], "state": "completed", "result": result}

    def dispatch():
        from tasks import process_ingestion

        key = uuid.uuid4().hex
        try:
            with Session.begin() as db:
                db.get(Workspace, owner, with_for_update=True)
                outstanding = db.scalar(select(func.count()).select_from(IngestionJob).where(
                    IngestionJob.workspace == owner, IngestionJob.state.in_(["queued", "running"])))
                if outstanding >= 2:
                    raise HTTPException(429, "This workspace already has two pending imports.")
                ingestion_stage(key).write_bytes(raw)
                db.add(IngestionJob(id=key, workspace=owner, state="queued", payload=json.dumps(options)))
            process_ingestion.delay(key)
        except HTTPException:
            raise
        except Exception as exc:
            finish_ingestion(key, "The ingestion queue is unavailable.")
            raise HTTPException(503, "The ingestion queue is unavailable.") from exc
        return {"id": key, "state": "queued"}

    return await run_in_threadpool(dispatch)


@api.get("/ingestions/{key}")
def ingestion_status(key: str, session=Depends(identity)):
    owner = workspace(session)
    with Session() as db:
        entry = db.get(IngestionJob, key)
        if not entry or entry.workspace != owner:
            raise HTTPException(404, "Import job unavailable.")
        return {"id": key, "state": entry.state,
                "result": json.loads(entry.payload) if entry.state in ("completed", "failed") else None}


@api.post("/datasets", status_code=201)
async def upload(request: Request, extension: Literal["csv", "xlsx"], name: str = "Upload",
                 mapping: str = "{}", deduplicate: bool = True, date_format: str | None = None,
                 session=Depends(identity)):
    from starlette.concurrency import run_in_threadpool
    owner = workspace(session, write=True)
    raw = await read_body(request)
    return await run_in_threadpool(import_data, raw, owner, name[:150], extension, mapping, deduplicate, date_format)


@api.get("/datasets")
def datasets(session=Depends(identity)):
    owner = workspace(session)
    with Session() as db:
        return [{"id": item.id, "name": item.name} for item in db.scalars(
            select(Dataset).where(Dataset.workspace == owner).order_by(Dataset.name).limit(100))]


@api.delete("/datasets/{key}")
def remove(key: str, session=Depends(identity)):
    owner = workspace(session, write=True)
    with Session.begin() as db:
        entry = db.get(Dataset, key)
        if not entry or entry.workspace != owner:
            raise HTTPException(404, "Dataset unavailable.")
        runs = db.scalars(select(Run.id).where(Run.workspace == owner, Run.dataset == key)).all()
        paths = (*dataset_paths(key, entry.filetype), *(artifact_path(run_id) for run_id in runs))
        db.execute(delete(Run).where(Run.workspace == owner, Run.dataset == key))
        db.execute(delete(DecisionRecord).where(DecisionRecord.workspace == owner, DecisionRecord.dataset == key))
        db.delete(entry)
    for path in paths:
        path.unlink(missing_ok=True)
    return {"deleted": True}


def analyze(frame, meta, product=None, store=None, start=None, end=None):
    products = sorted(frame["product"].unique().tolist())[:200]
    stores = sorted(frame.store.dropna().unique().tolist())[:200] if "store" in frame else []
    if product:
        frame = frame[frame["product"].eq(product)]
    if store:
        if "store" not in frame:
            raise HTTPException(422, "Map store before filtering.")
        frame = frame[frame.store.eq(store)]
    if start:
        frame = frame[frame.date.ge(start)]
    if end:
        frame = frame[frame.date.le(end)]
    if frame.empty:
        raise HTTPException(422, "No observations match these filters.")
    warnings = {}
    try:
        stocks = inventory(frame)
    except ValueError as error:
        stocks = []
        warnings["inventory"] = str(error)
    return {"dataset": meta, "overview": overview(frame), "trend": trend(frame)[-366:],
            "eda": {**explore(frame), **relations(frame)}, "inventory": stocks, "warnings": warnings,
            "calendar": calendar_patterns(frame), "revenue": revenue(frame),
            "products": products, "stores": stores,
            "recommendations": [{"product": row["product"], "priority": row["risk"],
                                 "action": f"Review a replenishment order of {row['order_units']} units.",
                                 "reorder_point": row["reorder_point"]} for row in stocks if row["order_units"]]}


@api.get("/demo")
@lru_cache(maxsize=8)
def public_demo(product: str | None = None):
    return analyze(*data("demo"), product)


@api.get("/analytics/{key}")
def analytics(key: str, product: str | None = None, store: str | None = None,
              start: str | None = None, end: str | None = None, session=Depends(identity)):
    return analyze(*data(key, session), product, store, start, end)


@api.get("/customers/{key}")
def customers(key: str, session=Depends(identity)):
    frame, _ = data(key, session)
    try:
        return customer_segments(frame)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


class ForecastRequest(BaseModel):
    dataset: str
    product: str | None = Field(default=None, max_length=150)
    days: Literal[7, 14, 30, 60, 90] = 14
    advanced: bool = False


def store_state(key, state, payload):
    with Session.begin() as db:
        job = db.get(Run, key)
        if job:
            job.state = state
            job.result = json.dumps(payload)
    return job is not None


def work(key, frame, form, version, *, local=True):
    try:
        store_state(key, "running", {})
        started = time.perf_counter()
        result = forecast(frame, form.days, form.advanced, lambda body: save_model(key, body))
        result.update(dataset_version=version, product=form.product, parameters=form.model_dump(),
                      finished_at=datetime.now(UTC).isoformat(), seconds=round(time.perf_counter() - started, 4))
        if not store_state(key, "completed", result):
            artifact_path(key).unlink(missing_ok=True)
    except ValueError as error:
        store_state(key, "failed", {"error": str(error)})
    except Exception:
        artifact_path(key).unlink(missing_ok=True)
        LOG.exception("Forecast job failed (%s)", key)
        store_state(key, "failed", {"error": "Forecast execution failed."})
    finally:
        if local:
            SLOTS.release()


def process_queued_forecast(key):
    with Session.begin() as db:
        job = db.get(Run, key, with_for_update=True)
        if not job or job.state != "queued":
            return
        form = ForecastRequest.model_validate_json(job.result)
        owner = job.workspace
        job.state = "running"
    try:
        frame, meta = data(form.dataset, owner=owner)
        if form.product:
            frame = frame[frame["product"].eq(form.product)]
    except (HTTPException, OSError):
        store_state(key, "failed", {"error": "Dataset is unavailable."})
        return
    work(key, frame, form, meta["version"], local=False)


def dispatch_forecast(key, owner, form):
    from tasks import process_forecast

    with Session.begin() as db:
        db.get(Workspace, owner, with_for_update=True)
        outstanding = db.scalar(select(func.count()).select_from(Run).where(
            Run.workspace == owner, Run.state.in_(["queued", "running"])))
        if outstanding >= 3:
            raise HTTPException(429, "This workspace already has three outstanding jobs.")
        db.add(Run(id=key, workspace=owner, dataset=form.dataset, state="queued",
                   result=form.model_dump_json()))
    try:
        process_forecast.delay(key)
    except Exception as error:
        store_state(key, "failed", {"error": "The forecast broker is unavailable."})
        raise HTTPException(503, "The forecast broker is unavailable.") from error


@api.post("/forecasting", status_code=202)
def queue(form: ForecastRequest, session=Depends(identity)):
    owner = workspace(session, write=True)
    frame, meta = data(form.dataset, session)
    if form.product:
        frame = frame[frame["product"].eq(form.product)]
    if frame.empty:
        raise HTTPException(422, "No demand observations for the selected product.")
    key = uuid.uuid4().hex
    if REDIS_URL:
        dispatch_forecast(key, owner, form)
        return {"id": key, "state": "queued"}
    if not SLOTS.acquire(blocking=False):
        raise HTTPException(429, "The forecast queue is full.")
    try:
        with Session.begin() as db:
            db.add(Run(id=key, workspace=owner, dataset=form.dataset, state="queued", result="{}"))
        POOL.submit(work, key, frame, form, meta["version"])
    except Exception:
        SLOTS.release()
        raise
    return {"id": key, "state": "queued"}


@api.get("/jobs/{key}")
def job(key: str, session=Depends(identity)):
    owner = workspace(session)
    with Session() as db:
        row = db.get(Run, key)
        if not row or row.workspace != owner:
            raise HTTPException(404, "Job unavailable.")
        return {"id": row.id, "state": row.state, "result": json.loads(row.result)}


@api.get("/forecasting")
def history(session=Depends(identity)):
    owner = workspace(session)
    with Session() as db:
        return [{"id": row.id, "state": row.state, "dataset": row.dataset, "result": json.loads(row.result)}
                for row in db.scalars(select(Run).where(Run.workspace == owner).limit(25))]


@api.get("/models/artifacts/{key}/verify")
def verify_artifact(key: str, session=Depends(identity)):
    owner = workspace(session)
    with Session() as db:
        entry = db.get(Run, key)
        if not entry or entry.workspace != owner or entry.state != "completed":
            raise HTTPException(404, "Forecast run unavailable.")
        result = json.loads(entry.result)
    metadata = (result.get("xgboost_explanation") or {}).get("artifact")
    if not metadata:
        raise HTTPException(404, "This run has no saved XGBoost model.")
    try:
        return verify_model(key, metadata)
    except (OSError, ValueError, RuntimeError) as exc:
        raise HTTPException(409, "Saved artifact could not be verified.") from exc


class PromotionRequest(BaseModel):
    run: str = Field(pattern=r"^[0-9a-f]{32}$")


@api.get("/models")
def model_registry(session=Depends(identity)):
    owner = workspace(session)
    with Session() as db:
        query = select(DecisionRecord).where(DecisionRecord.workspace == owner, DecisionRecord.kind == "registry")
        return [{"id": item.id, "dataset": item.dataset, **json.loads(item.payload)}
                for item in db.scalars(query)]


@api.post("/models/promote")
def promote_model(form: PromotionRequest, session=Depends(identity)):
    owner = workspace(session, admin=True)
    with Session.begin() as db:
        db.get(Workspace, owner, with_for_update=True)
        run = db.get(Run, form.run)
        if not run or run.workspace != owner or run.state != "completed":
            raise HTTPException(404, "Completed run unavailable.")
        result = json.loads(run.result)
        key = digest(json.dumps([owner, run.dataset, "registry", result.get("product")]))
        registry = db.get(DecisionRecord, key, with_for_update=True)
        previous = json.loads(registry.payload) if registry else {"versions": []}
        version = {"run": run.id, "model": result["model"], "dataset_version": result["dataset_version"],
                   "promoted_at": datetime.now(UTC).isoformat()}
        if not registry:
            registry = DecisionRecord(id=key, workspace=owner, dataset=run.dataset, kind="registry")
            db.add(registry)
        db.add(AuditEvent(id=uuid.uuid4().hex, workspace=owner, actor=session.user,
                          action="model.promote", subject=run.id))
        versions = previous["versions"]
        if not versions or versions[0]["run"] != run.id:
            versions.insert(0, version)
        registry.payload = json.dumps({"product": result.get("product"), "versions": versions[:20]})
    return {"id": key, "current": version}


@api.post("/models/{key}/rollback")
def rollback_model(key: str, session=Depends(identity)):
    owner = workspace(session, admin=True)
    with Session.begin() as db:
        registry = db.get(DecisionRecord, key, with_for_update=True)
        if not registry or registry.workspace != owner or registry.kind != "registry":
            raise HTTPException(404, "Registry entry unavailable.")
        payload = json.loads(registry.payload)
        if len(payload["versions"]) < 2:
            raise HTTPException(409, "Promote a second run before rolling back.")
        payload["versions"].pop(0)
        registry.payload = json.dumps(payload)
        db.add(AuditEvent(id=uuid.uuid4().hex, workspace=owner, actor=session.user,
                          action="model.rollback", subject=payload["versions"][0]["run"]))
    return {"current": payload["versions"][0]}


def replenishment(frame):
    try:
        return [item for item in inventory(frame) if item["order_units"]]
    except ValueError:
        return []


def recommendation_id(owner, dataset, product):
    return digest(json.dumps([owner, dataset, product]))


@api.get("/recommendations/{key}")
def get_recommendations(key: str, session=Depends(identity)):
    owner = workspace(session)
    frame, _ = data(key, owner=owner)
    with Session() as db:
        records = db.scalars(select(DecisionRecord).where(DecisionRecord.workspace == owner,
                             DecisionRecord.dataset == key, DecisionRecord.kind == "recommendation"))
        decisions = {entry.id: json.loads(entry.payload) for entry in records}
    return [{**row, **decisions.get(recommendation_id(owner, key, row["product"]), {"status": "Open"}),
             "action": f"Review an order of {row['order_units']} units.",
             "assumption": "Trailing demand, constant lead time and a 95% service level."}
            for row in replenishment(frame)]


class RecommendationDecision(BaseModel):
    product: str = Field(max_length=150)
    status: Literal["Open", "Acknowledged", "Resolved", "Dismissed"]
    reason: str = Field(default="", max_length=500)


@api.put("/recommendations/{key}")
def update_recommendation(key: str, form: RecommendationDecision, session=Depends(identity)):
    owner = workspace(session, write=True)
    if form.status == "Dismissed" and not form.reason.strip():
        raise HTTPException(422, "Enter a reason for dismissal.")
    frame, _ = data(key, owner=owner)
    if form.product not in {item["product"] for item in replenishment(frame)}:
        raise HTTPException(404, "Recommendation unavailable.")
    identifier = recommendation_id(owner, key, form.product)
    decision = {**form.model_dump(), "updated_at": datetime.now(UTC).isoformat()}
    with Session.begin() as db:
        db.get(Workspace, owner, with_for_update=True)
        stored = db.get(DecisionRecord, identifier)
        if not stored:
            stored = DecisionRecord(id=identifier, workspace=owner, dataset=key, kind="recommendation")
            db.add(stored)
        stored.payload = json.dumps(decision)
        db.add(AuditEvent(id=uuid.uuid4().hex, workspace=owner, actor=session.user,
                          action=f"recommendation.{form.status.lower()}", subject=form.product))
    return decision


class Scenario(BaseModel):
    demand: float = Field(ge=0, le=1e8, allow_inf_nan=False)
    stock: float = Field(ge=0, le=1e8, allow_inf_nan=False)
    lead_days: float = Field(ge=0, le=365, allow_inf_nan=False)
    price: float = Field(ge=0, le=1e8, allow_inf_nan=False)
    order_units: float = Field(default=0, ge=0, le=1e8, allow_inf_nan=False)
    safety_stock: float = Field(default=0, ge=0, le=1e8, allow_inf_nan=False)
    ordering_cost: float = Field(default=0, ge=0, le=1e8, allow_inf_nan=False)
    holding_cost: float = Field(default=0, ge=0, le=1e8, allow_inf_nan=False)


class Simulation(BaseModel):
    baseline: Scenario
    modified: Scenario
    name: str | None = Field(default=None, max_length=100)
    dataset: str = "demo"


def estimate(entry):
    demand = entry.demand * entry.lead_days
    remaining = max(0, entry.stock - demand + entry.order_units)
    return {"coverage_days": round(entry.stock / entry.demand, 2) if entry.demand else None,
            "shortage_units": round(max(0, demand - entry.stock), 2),
            "excess_units_after_delivery": round(max(0, remaining - entry.safety_stock), 2),
            "revenue_before_delivery": round(min(demand, entry.stock) * entry.price, 2),
            "scenario_cost": round((entry.ordering_cost if entry.order_units else 0)
                                   + remaining * entry.holding_cost, 2)}


@api.post("/simulations")
def simulate(form: Simulation, session=Depends(identity)):
    baseline = estimate(form.baseline)
    modified = estimate(form.modified)
    result = {"label": "Simulated estimates", "baseline": baseline, "modified": modified,
              "difference": {key: round(modified[key] - value, 2) if value is not None and modified[key] is not None
                             else None for key, value in baseline.items()}}
    if form.name and form.name.strip():
        owner = workspace(session, write=True)
        data(form.dataset, owner=owner)
        key = uuid.uuid4().hex
        with Session.begin() as db:
            db.add(DecisionRecord(id=key, workspace=owner, dataset=form.dataset, kind="scenario",
                                  payload=json.dumps({**result, "name": form.name.strip(),
                                                      "inputs": form.model_dump()})))
        result["id"] = key
    return result


@api.get("/simulations")
def saved_simulations(session=Depends(identity)):
    owner = workspace(session)
    with Session() as db:
        query = select(DecisionRecord).where(DecisionRecord.workspace == owner,
                    DecisionRecord.kind == "scenario").order_by(DecisionRecord.created_at.desc()).limit(50)
        return [{"id": row.id, "dataset": row.dataset, "created_at": row.created_at,
                 **json.loads(row.payload)} for row in db.scalars(query)]


@api.get("/simulations/{key}/export")
def scenario_export(key: str, session=Depends(identity)):
    owner = workspace(session)
    with Session() as db:
        row = db.get(DecisionRecord, key)
        if not row or row.workspace != owner or row.kind != "scenario":
            raise HTTPException(404, "Scenario unavailable.")
        payload = json.loads(row.payload)
    records = [{"metric": metric, "baseline": value, "modified": payload["modified"][metric],
                "difference": payload["difference"][metric]} for metric, value in payload["baseline"].items()]
    return Response(csv_bytes(records), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="veyora-scenario.csv"'})


@api.get("/reports/{key}")
def report(key: str, kind: Literal["cleaned", "demand", "inventory"] = "demand",
           format: Literal["csv", "xlsx", "pdf"] = "csv", session=Depends(identity)):
    frame, meta = data(key, session)
    try:
        rows = (frame.fillna("").to_dict("records") if kind == "cleaned" else
                inventory(frame) if kind == "inventory" else trend(frame))
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    headers = {"Content-Disposition": f'attachment; filename="veyora-{kind}.{format}"'}
    if format == "pdf":
        return Response(pdf(rows, meta["name"], meta["version"], kind),
                        media_type="application/pdf", headers=headers)
    payload = csv_bytes(rows)
    if format == "csv":
        return Response(payload, media_type="text/csv", headers=headers)
    import csv
    import io
    from openpyxl import Workbook
    book = Workbook(write_only=True)
    sheet = book.create_sheet("VEYORA")
    for row in csv.reader(io.StringIO(payload.decode())):
        sheet.append(row)
    buffer = io.BytesIO()
    book.save(buffer)
    return Response(buffer.getvalue(), headers=headers,
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


app.include_router(api)
