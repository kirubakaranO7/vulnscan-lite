from celery import Celery

from accounts import query
from scanner.scan import run_scan

# Redis (Memurai) holds the waiting jobs and the finished results
REDIS = "redis://127.0.0.1:6379/0"
celery_app = Celery("vulnscan", broker=REDIS, backend=REDIS)


@celery_app.task
def scan_task(website, user=None):
    """The job the worker runs in the background."""
    result = run_scan(website)
    report = result["report"]
    if user and "score" in report:  # save history for logged-in users
        query("INSERT INTO scans (user, website, score, grade) VALUES (?, ?, ?, ?)",
              (user, website.lower(), report["score"], report["grade"]))
    return result
