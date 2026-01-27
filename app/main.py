from fastapi import FastAPI, Request, HTTPException, Response
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, timezone
import hmac
import hashlib
import time
import uuid
from fastapi import Request
from app.logging_utils import json_log
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi import Query
from app.storage import list_messages
from app.storage import get_stats
from app.metrics import inc_http_request, inc_webhook_result, render_metrics
from fastapi.responses import PlainTextResponse
from app.config import WEBHOOK_SECRET
from app.models import init_db, get_connection
from app.storage import insert_message

load_dotenv()

app = FastAPI()

@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    return render_metrics()


@app.get("/messages")
def get_messages(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    from_msisdn: Optional[str] = Query(None, alias="from"),
    since: Optional[str] = None,
    q: Optional[str] = None,
):
    data, total = list_messages(
        limit=limit,
        offset=offset,
        from_msisdn=from_msisdn,
        since=since,
        q=q,
    )

    return {
        "data": data,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@app.get("/stats")
def stats():
    return get_stats()


@app.middleware("http")
async def request_logger(request: Request, call_next):
    request_id = str(uuid.uuid4())
    start_time = time.time()

    request.state.request_id = request_id

    try:
        response = await call_next(request)
        status_code = response.status_code
    except Exception:
        status_code = 500
        raise
    finally:
        latency_ms = int((time.time() - start_time) * 1000)
        inc_http_request(request.method, request.url.path, status_code)

        log_data = {
            "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "level": "INFO" if status_code < 500 else "ERROR",
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status": status_code,
            "latency_ms": latency_ms,
        }

        
        if hasattr(request.state, "webhook_log"):
            log_data.update(request.state.webhook_log)

        json_log(log_data)

    return response


class WebhookMessage(BaseModel):
    message_id: str = Field(..., min_length=1)
    from_: str = Field(..., alias="from", pattern=r"^\+\d+$")
    to: str = Field(..., pattern=r"^\+\d+$")
    ts: datetime
    text: Optional[str] = Field(None, max_length=4096)


def verify_signature(raw_body: bytes, signature: str) -> bool:
    if not WEBHOOK_SECRET:
        return False

    computed = hmac.new(
        WEBHOOK_SECRET.encode(),
        raw_body,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(computed, signature)


@app.post("/webhook")
async def webhook(request: Request):
    raw_body = await request.body()
    signature = request.headers.get("X-Signature")

    
    if not signature or not verify_signature(raw_body, signature):
        request.state.webhook_log = {
            "message_id": None,
            "dup": False,
            "result": "invalid_signature",
        }
        inc_webhook_result("invalid_signature")
        raise HTTPException(status_code=401, detail="invalid signature")

    payload_json = await request.json()
    message = WebhookMessage(**payload_json)

    result = insert_message({
        "message_id": message.message_id,
        "from": message.from_,
        "to": message.to,
        "ts": message.ts.isoformat().replace("+00:00", "Z"),
        "text": message.text,
    })

    request.state.webhook_log = {
        "message_id": message.message_id,
        "dup": result == "duplicate",
        "result": result,
    }
    inc_webhook_result(result)

    return {"status": "ok"}



@app.get("/health/live")
def health_live():
    return {"status": "alive"}


@app.get("/health/ready")
def health_ready():
    if not WEBHOOK_SECRET:
        return Response(status_code=503)

    try:
        conn = get_connection()
        conn.execute("SELECT 1 FROM messages LIMIT 1")
        conn.close()
    except Exception:
        return Response(status_code=503)

    return {"status": "ready"}

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    request.state.webhook_log = {
        "message_id": None,
        "dup": False,
        "result": "validation_error",
    }
    return JSONResponse(status_code=422, content={"detail": exc.errors()})



@app.on_event("startup")
def startup_event():
    init_db()
