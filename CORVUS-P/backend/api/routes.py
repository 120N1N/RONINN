from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query, UploadFile, File, Request
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
import backend.db.models as models
import backend.db.database as database
import backend.db.schemas as schemas
from backend.core.orchestrator import Orchestrator
from backend.core.ai_verdict import count_validation_states, count_verdicts
from backend.core import auth
from backend.core.limiter import limiter
from backend.utils.security import SecurityValidator
from backend.services.scan_service import enqueue_scan
import os
import time
import shutil
import redis
from datetime import datetime, timedelta
from backend.config import settings

router = APIRouter()
orchestrator = Orchestrator()

# Redis client is lazy; every call must be guarded so Redis downtime never breaks auth/API.
try:
    redis_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True, socket_timeout=1, socket_connect_timeout=1)
except Exception:
    redis_client = None

login_attempts = {}  # Fallback in-memory
_login_lock = __import__("threading").Lock()


def _redis_get(key):
    if not redis_client:
        return None
    try:
        return redis_client.get(key)
    except Exception:
        return None


def _redis_setex(key, ttl, value):
    if not redis_client:
        return
    try:
        redis_client.setex(key, ttl, value)
    except Exception:
        pass


def _redis_incr(key):
    if not redis_client:
        return None
    try:
        return redis_client.incr(key)
    except Exception:
        return None


def _redis_expire(key, ttl):
    if not redis_client:
        return
    try:
        redis_client.expire(key, ttl)
    except Exception:
        pass


def _redis_delete(key):
    if not redis_client:
        return
    try:
        redis_client.delete(key)
    except Exception:
        pass


def _redis_ttl(key):
    if not redis_client:
        return -1
    try:
        return redis_client.ttl(key)
    except Exception:
        return -1


# --- AUTH ---
@router.post("/auth/register")
def register(user: schemas.UserCreate, db: Session = Depends(database.get_db)):
    if len(user.password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters long")
    username = (user.username or "").strip()
    email = (user.email or "").strip().lower()
    if len(username) < 3:
        raise HTTPException(status_code=400, detail="Username must be at least 3 characters long")
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Invalid email address")
    db_user = db.query(models.User).filter(models.User.username == username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username taken")
    if db.query(models.User).filter(models.User.email == email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    hashed = auth.get_password_hash(user.password)
    new_user = models.User(
        username=username,
        email=email,
        hashed_password=hashed,
        first_name=user.first_name,
        last_name=user.last_name
    )
    db.add(new_user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Username or email already registered")
    return {"status": "success"}


def _client_ip(request: Request) -> str:
    """Only trust forwarding headers when the direct peer is a private proxy (nginx/docker)."""
    peer = request.client.host if request.client else "unknown"
    trusted_proxy = False
    try:
        import ipaddress
        trusted_proxy = ipaddress.ip_address(peer).is_private or ipaddress.ip_address(peer).is_loopback
    except ValueError:
        trusted_proxy = False
    if trusted_proxy:
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        if request.headers.get("x-real-ip"):
            return request.headers.get("x-real-ip")
    return peer


@router.post("/auth/login")
def login(user: schemas.UserLogin, request: Request, db: Session = Depends(database.get_db)):
    client_ip = _client_ip(request)
    current_time = time.time()

    attempts = _redis_get(f"login_fail:{client_ip}")
    if attempts and int(attempts) >= 5:
        ttl = _redis_ttl(f"login_fail:{client_ip}")
        if ttl > 0:
            raise HTTPException(status_code=429, detail="Too many failed login attempts. Please try again later.")
    if not redis_client:
        with _login_lock:
            if client_ip in login_attempts:
                in_mem_attempts, lockout_time = login_attempts[client_ip]
                if lockout_time and current_time < lockout_time:
                    raise HTTPException(status_code=429, detail="Too many failed login attempts. Please try again later.")
                elif lockout_time and current_time >= lockout_time:
                    login_attempts[client_ip] = (0, None)

    db_user = db.query(models.User).filter(models.User.username == user.username).first()

    if not db_user or not auth.verify_password(user.password, db_user.hashed_password):
        current_attempts = _redis_incr(f"login_fail:{client_ip}")
        if current_attempts == 1:
            _redis_expire(f"login_fail:{client_ip}", 900)
        if not redis_client:
            with _login_lock:
                attempts, _ = login_attempts.get(client_ip, (0, None))
                attempts += 1
                if attempts >= 5:
                    login_attempts[client_ip] = (attempts, current_time + 900)
                else:
                    login_attempts[client_ip] = (attempts, None)
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Reset attempts on successful login
    _redis_delete(f"login_fail:{client_ip}")
    if not redis_client:
        with _login_lock:
            login_attempts.pop(client_ip, None)

    token = auth.create_access_token(data={"sub": db_user.username})

    # Cookie Security Flags
    response = JSONResponse(content={"access_token": token, "token_type": "bearer", "status": "success"})
    response.set_cookie(
        key="access_token",
        value=f"Bearer {token}",
        httponly=True,
        secure=(settings.APP_ENV == "production"),
        samesite="lax",
        path="/",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )
    return response

@router.post("/auth/logout")
def logout(token: str = Depends(auth.oauth2_scheme)):
    # Blacklist token in Redis (best-effort; never fail logout if Redis is down)
    _redis_setex(f"blacklist_{token}", settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60, "true")
    response = JSONResponse(content={"status": "success", "message": "Berhasil logout."})
    response.delete_cookie("access_token", path="/", httponly=True, secure=(settings.APP_ENV == "production"), samesite="lax")
    return response

@router.get("/auth/me", response_model=schemas.UserResponse)
def get_me(current_user: models.User = Depends(auth.get_current_user)):
    return current_user

@router.put("/auth/profile")
def update_profile(profile_data: schemas.UserProfileUpdate, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    new_username = (profile_data.username or "").strip()
    if len(new_username) < 3:
        raise HTTPException(status_code=400, detail="Username must be at least 3 characters long")
    # Check if username is being changed and is already taken
    if new_username != current_user.username:
        existing_user = db.query(models.User).filter(models.User.username == new_username).first()
        if existing_user:
            raise HTTPException(status_code=400, detail="Username is already taken")
    
    current_user.username = new_username
    if profile_data.first_name is not None:
        current_user.first_name = profile_data.first_name
    if profile_data.last_name is not None:
        current_user.last_name = profile_data.last_name
        
    if profile_data.password:
        if len(profile_data.password) < 8:
            raise HTTPException(status_code=400, detail="Password must be at least 8 characters long")
        if not profile_data.current_password or not auth.verify_password(profile_data.current_password, current_user.hashed_password):
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        current_user.hashed_password = auth.get_password_hash(profile_data.password)
        
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Username is already taken")
    
    # Issue a new token since username (subject) might have changed
    token = auth.create_access_token(data={"sub": current_user.username})
    return {"status": "success", "access_token": token, "token_type": "bearer"}

ALLOWED_IMAGE_MAGIC = {
    b"\xff\xd8\xff": ".jpg",
    b"\x89PNG\r\n\x1a\n": ".png",
    b"GIF87a": ".gif",
    b"GIF89a": ".gif",
}
MAX_AVATAR_BYTES = 2 * 1024 * 1024

@router.post("/auth/photo")
def upload_profile_photo(file: UploadFile = File(...), db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    # Validate file extension
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in [".jpg", ".jpeg", ".png", ".webp", ".gif"]:
        raise HTTPException(status_code=400, detail="Invalid image format. Allowed: JPG, PNG, WEBP, GIF.")

    content = file.file.read(MAX_AVATAR_BYTES + 1)
    if not content:
        raise HTTPException(status_code=400, detail="Empty file.")
    if len(content) > MAX_AVATAR_BYTES:
        raise HTTPException(status_code=413, detail="Image too large. Maximum size is 2 MB.")

    is_valid = any(content.startswith(magic) for magic in ALLOWED_IMAGE_MAGIC)
    if not is_valid and ext == ".webp":
        is_valid = content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    if not is_valid:
        raise HTTPException(status_code=400, detail="File content is not a valid image.")

    # Generate unique filename
    import uuid
    filename = f"{current_user.id}_{uuid.uuid4().hex[:8]}{ext}"
    os.makedirs("uploads/avatars", exist_ok=True)
    file_path = os.path.join("uploads", "avatars", filename)

    with open(file_path, "wb") as buffer:
        buffer.write(content)

    # Delete old photo if exists
    if current_user.photo_url:
        old_filename = os.path.basename(current_user.photo_url.split("?")[0])
        old_path = os.path.join("uploads", "avatars", old_filename)
        if os.path.exists(old_path) and os.path.isfile(old_path):
            try:
                os.remove(old_path)
            except Exception:
                pass

    base = settings.API_BASE_URL.removesuffix("/api").rstrip("/")
    photo_url = f"{base}/static/avatars/{filename}"
    current_user.photo_url = photo_url
    db.commit()

    return {"status": "success", "photo_url": photo_url}

# --- SCAN CORE ---
@router.post("/scan")
@limiter.limit("2/minute")
def start_scan(request: Request, payload: schemas.ScanRequest, background_tasks: BackgroundTasks, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    try:
        target = SecurityValidator.validate_target(payload.target)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid target: {exc}")

    now = datetime.utcnow()
    # Daily quota per user
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    scans_today = db.query(models.Scan).filter(
        models.Scan.user_id == current_user.id,
        models.Scan.created_at >= day_start,
    ).count()
    if scans_today >= settings.RATE_LIMIT_PER_USER_DAY:
        raise HTTPException(status_code=429, detail=f"Daily scan quota reached ({settings.RATE_LIMIT_PER_USER_DAY} scans/day).")

    # Cooldown between scans
    last_scan = db.query(models.Scan).filter(models.Scan.user_id == current_user.id).order_by(models.Scan.created_at.desc()).first()
    if last_scan and last_scan.created_at:
        elapsed = (now - last_scan.created_at).total_seconds()
        if elapsed < settings.COOLDOWN_BETWEEN_SCANS_SEC:
            wait = int(settings.COOLDOWN_BETWEEN_SCANS_SEC - elapsed) + 1
            raise HTTPException(status_code=429, detail=f"Cooldown active. Try again in {wait} seconds.")

    # Queue limit
    active_count = db.query(models.Scan).filter(models.Scan.status.in_(["RUNNING", "PENDING"])).count()
    if active_count >= settings.QUEUE_LIMIT:
        raise HTTPException(status_code=429, detail="Scan queue is full. Please try again later.")

    new_scan = models.Scan(target=target, mode=payload.mode, status="PENDING", progress=0, user_id=current_user.id)
    db.add(new_scan)
    db.commit()
    db.refresh(new_scan)
    enqueue_scan(new_scan.id, target, payload.mode)
    return new_scan

@router.get("/scans/active")
def get_active_scan(db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    scan = db.query(models.Scan).filter(
        models.Scan.user_id == current_user.id,
        models.Scan.status.in_(["RUNNING", "PENDING"])
    ).order_by(models.Scan.created_at.desc()).first()
    return scan

def _augment_summary_validation_states(summary: dict, findings: list) -> dict:
    """Represent historical summaries with corrected validation-state counters.

    The original historical summary is preserved verbatim under ``legacy_summary``;
    nothing is deleted or rewritten in place. Manual Review is never counted as
    ``validated_count`` in the corrected representation.
    """
    if not isinstance(summary, dict):
        return summary
    if "validated_confirmed" in summary and "validation_error" in summary:
        return summary
    states = count_validation_states(findings or [])
    counts = count_verdicts(findings or [], threshold=70.0)
    corrected = dict(summary)
    corrected["legacy_summary"] = {
        key: summary.get(key)
        for key in (
            "validated_count", "tp_count", "fp_count", "manual_review_count",
            "unvalidated_count", "avg_confidence", "executive_summary",
        )
        if key in summary
    }
    corrected["summary_corrected"] = True
    corrected["summary_schema_version"] = 2
    corrected["validated_confirmed"] = states["validated_confirmed"]
    corrected["validated_rejected"] = states["validated_rejected"]
    corrected["manual_review_required"] = states["manual_review_required"]
    corrected["unvalidated"] = states["unvalidated"]
    corrected["validation_error"] = states["validation_error"]
    corrected["validated_total"] = states["validated_total"]
    corrected["validation_error_count"] = states["validation_error"]
    # Corrected legacy keys: validated_count only counts final AI decisions.
    # RF predictions/composite scores never contribute to TP/FP counts.
    corrected["validated_count"] = states["validated_total"]
    corrected["tp_count"] = counts["tp"]
    corrected["fp_count"] = counts["fp"]
    corrected["manual_review_count"] = counts["manual"]
    # Legacy unvalidated_count covers every finding without a final AI verdict
    # (unvalidated + validation_error), so manual_review_count + unvalidated_count
    # equals total_findings. The granular states remain in ``unvalidated`` and
    # ``validation_error``.
    corrected["unvalidated_count"] = counts["unvalidated"]
    corrected["validation_error_count"] = states["validation_error"]
    return corrected


def ensure_ai_summary(scan: models.Scan) -> dict:
    """Memastikan ai_summary selalu ada di objek scan, termasuk untuk histori lama."""
    existing = getattr(scan, "ai_summary", None)
    if not existing and scan.tool_outputs and isinstance(scan.tool_outputs, dict):
        existing = scan.tool_outputs.get("ai_brain_summary")
    if existing:
        return _augment_summary_validation_states(existing, scan.findings or [])

    findings = scan.findings or []
    validated_findings = [f for f in findings if f.get("ai_brain_validation") or f.get("ai_validation")]
    ai_reviewed_count = len(validated_findings)
    counts = count_verdicts(findings, threshold=70.0)
    states = count_validation_states(findings)
    tp_count = counts["tp"]
    fp_count = counts["fp"]
    manual_count = counts["manual"]
    unvalidated_count = counts["unvalidated"]
    avg_conf = (
        sum((f.get("ai_brain_validation") or f.get("ai_validation") or {}).get("confidence_score", 0.85) for f in validated_findings) / ai_reviewed_count
    ) if ai_reviewed_count > 0 else 0.0

    summary = {
        "title": "AI-BRAIN SECURITY ANALYST",
        "subtitle": "Autonomous verification & False Positive elimination engine",
        "summary_schema_version": 2,
        "total_findings": len(findings),
        "validated_confirmed": states["validated_confirmed"],
        "validated_rejected": states["validated_rejected"],
        "manual_review_required": states["manual_review_required"],
        "unvalidated": states["unvalidated"],
        "validation_error": states["validation_error"],
        "validated_total": states["validated_total"],
        # Legacy keys: validated_count excludes Manual Review.
        "validated_count": states["validated_total"],
        "tp_count": tp_count,
        "fp_count": fp_count,
        "manual_review_count": manual_count,
        "unvalidated_count": unvalidated_count,
        "validation_error_count": states["validation_error"],
        "avg_confidence": round(avg_conf, 4),
        "avg_ai_confidence": round(avg_conf, 4),
        "ai_reviewed_count": ai_reviewed_count,
        "ground_truth_note": (
            "Scanner findings, AI-assisted triage, RF predictions, and Manual Review "
            "queue entries are not independently verified ground truth."
        ),
        "executive_summary": (
            f"Audit riwayat mencakup {len(findings)} temuan scanner: "
            f"{states['validated_confirmed']} validated_confirmed, {states['validated_rejected']} validated_rejected, "
            f"{states['manual_review_required']} manual_review_required, {states['unvalidated']} unvalidated, "
            f"{states['validation_error']} validation_error. Status ini bukan ground truth manual."
            if len(findings) > 0 else "Audit selesai. Tidak ada kerentanan terdeteksi pada target."
        ),
        "timestamp": scan.created_at.isoformat() if scan.created_at else None
    }
    return summary

@router.get("/scan/{scan_id}")
def get_scan(scan_id: str, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    scan = db.query(models.Scan).filter(models.Scan.id == scan_id, models.Scan.user_id == current_user.id).first()
    if not scan: raise HTTPException(status_code=404, detail="Not found")
    if not scan.ai_summary:
        scan.ai_summary = ensure_ai_summary(scan)
    return scan

@router.get("/scans/{scan_id}/logs")
def get_scan_logs(scan_id: str, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    scan = db.query(models.Scan).filter(models.Scan.id == scan_id, models.Scan.user_id == current_user.id).first()
    if not scan: raise HTTPException(status_code=404, detail="Not found")
    return {"logs": scan.logs or []}

@router.get("/scans/{scan_id}/tools/{tool_name}/log")
def get_tool_log(scan_id: str, tool_name: str, current_user: models.User = Depends(auth.get_current_user), db: Session = Depends(database.get_db)):
    scan = db.query(models.Scan).filter(models.Scan.id == scan_id, models.Scan.user_id == current_user.id).first()
    if not scan: raise HTTPException(status_code=404, detail="Scan not found")
    
    import os
    safe_scan_id = os.path.basename(str(scan_id))
    safe_tool_name = os.path.basename(str(tool_name))
    log_path = os.path.join("tools_output", safe_scan_id, f"{safe_tool_name}.txt")
    
    if not os.path.exists(log_path):
        return {"log": "No raw log available or tool did not generate output."}
        
    with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
        return {"log": f.read()}

@router.get("/reports")
def list_reports(db: Session = Depends(database.get_db), offset: int = 0, limit: Optional[int] = None, current_user: models.User = Depends(auth.get_current_user)):
    query = db.query(models.Scan).filter(models.Scan.user_id == current_user.id).order_by(models.Scan.last_scan_at.desc()).offset(offset)
    if limit is not None and limit > 0:
        query = query.limit(limit)
    scans = query.all()
    for s in scans:
        if not s.ai_summary:
            s.ai_summary = ensure_ai_summary(s)
    return scans

# --- EXPORTS ---
@router.get("/reports/{scan_id}/json")
def export_json(scan_id: str, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    scan = db.query(models.Scan).filter(models.Scan.id == scan_id, models.Scan.user_id == current_user.id).first()
    if not scan: raise HTTPException(status_code=404, detail="Not found")
    ai_sum = ensure_ai_summary(scan)
    return JSONResponse(content={
        "id": scan.id,
        "target": scan.target,
        "mode": scan.mode,
        "status": scan.status,
        "created_at": scan.created_at.isoformat() if scan.created_at else None,
        "finished_at": scan.finished_at.isoformat() if scan.finished_at else None,
        "ai_brain_summary": ai_sum,
        "findings": scan.findings,
        "recon": scan.recon
    })

@router.delete("/reports/{scan_id}")
def delete_report(scan_id: str, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    scan = db.query(models.Scan).filter(models.Scan.id == scan_id, models.Scan.user_id == current_user.id).first()
    if not scan: raise HTTPException(status_code=404, detail="Not found")
    
    # Bersihkan relasi foreign key sebelum menghapus record scan
    db.query(models.VulnerabilityFingerprint).filter(
        models.VulnerabilityFingerprint.first_seen_scan_id == scan_id
    ).update({"first_seen_scan_id": None})
    db.query(models.VulnerabilityFingerprint).filter(
        models.VulnerabilityFingerprint.last_seen_scan_id == scan_id
    ).update({"last_seen_scan_id": None})
    db.query(models.Scan).filter(
        models.Scan.parent_scan_id == scan_id
    ).update({"parent_scan_id": None})

    # Delete database record
    db.delete(scan)
    db.commit()
    
    # Optionally delete files in tools_output
    import shutil
    import os
    
    # Sanitize scan_id to prevent path traversal
    safe_scan_id = os.path.basename(str(scan_id))
    output_dir = os.path.join("tools_output", safe_scan_id)
    if os.path.exists(output_dir) and safe_scan_id:
        shutil.rmtree(output_dir)
        
    return {"status": "deleted"}

@router.get("/reports/{scan_id}/pdf")
def export_pdf(scan_id: str, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    scan = db.query(models.Scan).filter(models.Scan.id == scan_id, models.Scan.user_id == current_user.id).first()
    if not scan: raise HTTPException(status_code=404, detail="Not found")
    
    try:
        from backend.utils.pdf_generator import create_pdf_report
        pdf_path = create_pdf_report(scan)
        return FileResponse(path=pdf_path, filename=f"Corvus_Report_{scan.id}.pdf", media_type='application/pdf')
    except ImportError as e:
        return {"error": "ReportLab is not installed or PDF generation failed. Run pip install reportlab."}
    except Exception as e:
        return {"error": f"Failed to generate PDF: {str(e)}"}
