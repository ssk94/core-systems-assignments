from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Dict, Any
from datetime import datetime
import hashlib
import json
import uuid
from threading import Lock

app = FastAPI(title="Core Systems Assignment Demo")

# Story 1
class Event(BaseModel):
    account_id: str
    type: str  # "credit" or "debit"
    amount: float
    timestamp: datetime
    sequence: int

EVENT_LOG: List[Event] = [
    Event(
        account_id="A1",
        type="credit",
        amount=100.0,
        timestamp=datetime(2024, 1, 1, 10, 0, 0),
        sequence=1,
    ),
    Event(
        account_id="A1",
        type="debit",
        amount=20.0,
        timestamp=datetime(2024, 1, 1, 10, 5, 0),
        sequence=2,
    ),
    Event(
        account_id="A2",
        type="credit",
        amount=50.0,
        timestamp=datetime(2024, 1, 1, 9, 30, 0),
        sequence=1,
    ),
    Event(
        account_id="A1",
        type="credit",
        amount=10.0,
        timestamp=datetime(2024, 1, 1, 10, 5, 0),
        sequence=3,
    ),
    Event(
        account_id="A2",
        type="debit",
        amount=5.0,
        timestamp=datetime(2024, 1, 1, 9, 45, 0),
        sequence=2,
    ),
]

def replay_deterministically(events: List[Event]) -> Dict[str, float]:
    ordered = sorted(
        events,
        key=lambda e: (
            e.account_id,
            e.timestamp.isoformat(),
            e.sequence,
        ),
    )

    balances: Dict[str, float] = {}
    for ev in ordered:
        if ev.account_id not in balances:
            balances[ev.account_id] = 0.0

        if ev.type == "credit":
            balances[ev.account_id] += ev.amount
        elif ev.type == "debit":
            balances[ev.account_id] -= ev.amount
        else:
            raise ValueError(f"Unknown event type: {ev.type}")

    return balances

def compute_checksum(summary: Dict[str, float]) -> str:
    payload = json.dumps(summary, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

@app.get("/replay")
def replay():
    summary = replay_deterministically(EVENT_LOG)
    checksum = compute_checksum(summary)

    return {
        "summary": summary,
        "checksum": checksum,
        "event_count": len(EVENT_LOG),
    }


# Story 2
class Submission(BaseModel):
    submission_id: str
    payload: Dict[str, Any]


_submissions: Dict[str, Dict[str, Any]] = {}
_lock = Lock()


@app.post("/submit")
def submit(submission: Submission):
    request_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()

    with _lock:
        existing = _submissions.get(submission.submission_id)

        if existing is not None:
            print(
                f"[{now}] DUPLICATE request_id={request_id} "
                f"submission_id={submission.submission_id}"
            )
            return {
                "request_id": request_id,
                "status": "duplicate",
                "stored_submission": existing,
            }

        record = {
            "submission_id": submission.submission_id,
            "payload": submission.payload,
            "first_seen_at": now,
        }
        _submissions[submission.submission_id] = record

        print(f"[{now}] ACCEPTED request_id={request_id} "
            f"submission_id={submission.submission_id}"
        )
        return {
            "request_id": request_id,
            "status": "accepted",
            "stored_submission": record,
        }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
