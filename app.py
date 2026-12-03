import asyncio
import json
from uuid import UUID, uuid4
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from detector import flags_anomaly

app = FastAPI(title="Release Incident Triage")
completed = {}
MAX_REPLAYS = 100


class Replay(BaseModel):
    scenario: Literal["bad_release", "dependency_outage"]


class DemoCheckout:
    def __init__(self, scenario: str):
        self.release = "v1" if scenario == "bad_release" else "v2"
        self.scenario = scenario
        self.payment_available = True

    def checkout(self) -> int:
        if self.release == "v2" and self.scenario == "bad_release":
            return 500
        if not self.payment_available:
            return 503
        return 200

    def start_incident(self):
        if self.scenario == "bad_release":
            self.release = "v2"
        else:
            self.payment_available = False

    def signals(self):
        responses = [self.checkout() for _ in range(20)]
        error_rate = sum(code >= 500 for code in responses) / len(responses)
        return {
            "checkout_status": responses[-1],
            "error_rate": error_rate,
            "ml_alert": flags_anomaly(error_rate),
            "threshold_alert": error_rate >= 0.20,
            "release": self.release,
            "payment_healthy": self.payment_available,
        }

    def investigate(self):
        if not self.payment_available:
            return {
                "recommendation": "Escalate payment dependency",
                "evidence": ["Payment health check failed", "Release unchanged"],
            }
        return {
            "recommendation": "Review rollback to v1",
            "evidence": ["Payment health check passed", "Errors started after release v2"],
        }


@app.get("/")
def dashboard():
    return FileResponse(Path(__file__).with_name("index.html"))


@app.post("/replay")
async def replay(request: Replay):
    async def events():
        checkout = DemoCheckout(request.scenario)
        for tick in range(8):
            if tick == 3:
                checkout.start_incident()
            event = {"tick": tick, **checkout.signals()}
            if tick == 7:
                incident_id = uuid4()
                decision = checkout.investigate()
                if len(completed) >= MAX_REPLAYS:
                    del completed[next(iter(completed))]
                completed[incident_id] = (checkout, decision, None)
                event.update(decision, incident_id=str(incident_id), rollback_available=checkout.payment_available)
            yield json.dumps(event) + "\n"
            if tick < 7:
                await asyncio.sleep(0.35)

    return StreamingResponse(events(), media_type="application/x-ndjson")


@app.post("/incidents/{incident_id}/approve-rollback")
async def approve_rollback(incident_id: UUID):
    record = completed.get(incident_id)
    if record is None:
        raise HTTPException(404, "Replay is unavailable")
    checkout, decision, recovery = record
    if not checkout.payment_available:
        raise HTTPException(409, "Rollback is unavailable for this dependency incident")
    if recovery is None:
        before = checkout.signals()
        checkout.release = "v1"
        after = checkout.signals()
        recovery = {"before": before, "after": after, "recovered": after["checkout_status"] == 200}
        completed[incident_id] = (checkout, decision, recovery)
    return recovery
