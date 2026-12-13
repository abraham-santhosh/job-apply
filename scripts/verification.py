"""Require a fresh review of the exact posting before batch drafting."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import re
from urllib.parse import urlsplit

from discover import allowed_url

CLOSED = re.compile(
    r"no longer accepting applications|this job has expired|"
    r"applications (?:are|have) closed|applications have been closed|"
    r"this (?:job|position|posting) (?:is|was) (?:closed|filled|removed)|"
    r"(?:this )?job (?:is )?no longer available",
    re.I,
)


def fingerprint(job):
    keys = ("id", "url", "title", "location", "mode", "description", "status")
    record = {key: job.get(key) for key in keys}
    # shortlist may infer mode. Use the raw captured field for review identity.
    if "reported_mode" in job:
        record["mode"] = job["reported_mode"]
    return sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()


def original_posting_time(review):
    try:
        evidence = review["posted_at_evidence"]
        if not isinstance(evidence, str) or not evidence.strip():
            return None
        value = datetime.fromisoformat(review["posted_at"].replace("Z", "+00:00"))
        return value if value.utcoffset() is not None else None
    except (KeyError, ValueError, TypeError, AttributeError, OverflowError):
        return None


def hold_reason(job, review, employer_hosts, now=None, demo=False, posted_within_hours=None):
    if job.get("status") in {"closed", "expired", "removed", "not-found"} or CLOSED.search(
            job["description"]):
        return "posting-closed-or-removed"
    if not isinstance(review, dict):
        return "employer-and-eligibility-review"
    if review.get("status") in {"closed", "expired", "removed", "not-found"}:
        return "posting-closed-or-removed"
    if review.get("eligible") is False:
        return "ineligible"
    if not (review.get("eligible") is True and review.get("company") and review.get("evidence")):
        return "employer-and-eligibility-review"
    if review.get("status") != "open" or not review.get("apply_control"):
        return "live-application-unverified"
    if (review.get("url") != job["url"] or review.get("title") != job["title"]
            or review.get("location") != job["location"] or not job["location"].strip()
            or review.get("mode", "") != job["mode"]
            or review.get("fingerprint") != fingerprint(job)):
        return "posting-details-mismatch"
    if not allowed_url(review.get("application_url", ""), employer_hosts):
        return "application-destination-unverified"
    method = review.get("application_method", "form")
    if method == "email":
        # The employer's verified careers page is the manual application link.
        host = urlsplit(review["application_url"]).hostname
        if host not in employer_hosts:
            return "application-destination-unverified"
    elif method != "form":
        return "application-destination-unverified"
    now = now or datetime.now(timezone.utc)
    if demo:
        return None
    try:
        checked = datetime.fromisoformat(review["checked_at"].replace("Z", "+00:00"))
        if checked.tzinfo is None or not timedelta(0) <= now - checked <= timedelta(hours=24):
            return "live-review-stale"
    except (KeyError, ValueError, TypeError, AttributeError):
        return "live-review-stale"
    if posted_within_hours is not None:
        posted = original_posting_time(review)
        if posted is None or posted > checked or posted > now:
            return "original-posting-time-unverified"
        if now - posted >= timedelta(hours=posted_within_hours):
            return "outside-posting-age-window"
    if review.get("deadline_at"):
        try:
            deadline = datetime.fromisoformat(review["deadline_at"].replace("Z", "+00:00"))
            if deadline.tzinfo is None:
                return "application-deadline-unverified"
            if deadline <= now:
                return "posting-closed-or-removed"
        except (ValueError, TypeError, AttributeError):
            return "application-deadline-unverified"
    return None
