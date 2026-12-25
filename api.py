import os

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from redis import Redis

from accounts import current_user, router
from pdf_report import make_pdf
from worker import REDIS, celery_app, scan_task

app = FastAPI(title="VulnScan Lite")
limiter = Redis.from_url(REDIS)
SCANS_PER_MINUTE = 5
app.include_router(router)


class ScanRequest(BaseModel):
    website: str


@app.post("/api/scan")
def start_scan(request: ScanRequest, http: Request):
    """Put a scan in the queue and reply straight away with its ID."""
    # Rate limit: count this user's scans in Redis, reset after 60 seconds
    key = f"rate:{http.client.host}"
    count = limiter.incr(key)
    if count == 1:
        limiter.expire(key, 60)
    if count > SCANS_PER_MINUTE:
        raise HTTPException(status_code=429, detail="Too many scans. Wait a minute and try again.")

    # A second limit for everyone together, in case addresses are faked
    total = limiter.incr("rate:all")
    if total == 1:
        limiter.expire("rate:all", 60)
    if total > 30:
        raise HTTPException(status_code=429, detail="Too many scans right now. Wait a minute and try again.")

    job = scan_task.delay(request.website, current_user(http.headers.get("authorization")))
    return {"id": job.id}


@app.get("/api/scan/{scan_id}/status")
def scan_status(scan_id: str):
    """Report whether a scan is waiting, finished or failed."""
    job = celery_app.AsyncResult(scan_id)
    if job.successful():
        return {"status": "complete", "report": job.result}
    if job.failed():
        return {"status": "failed"}
    return {"status": "pending"}


@app.get("/api/scan/{scan_id}/pdf")
def scan_pdf(scan_id: str):
    """Send a finished scan as a downloadable PDF."""
    job = celery_app.AsyncResult(scan_id)
    if not job.successful():
        raise HTTPException(status_code=404, detail="Report not ready")
    return Response(
        make_pdf(job.result),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="vulnscan-report.pdf"'},
    )


# When the React page has been built (on the live server), serve it too
if os.path.isdir("frontend/dist"):
    app.mount("/", StaticFiles(directory="frontend/dist", html=True))
