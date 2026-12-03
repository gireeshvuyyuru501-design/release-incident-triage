# Release Incident Triage

A local incident replay demo with two kinds of simulated checkout failure.
The dashboard streams checkout status, release version, and payment health.
Each replay has independent state.

## Run in VS Code

Open this folder and run these commands in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --port 8004
```

Open http://127.0.0.1:8004 and run both scenarios. The bad release produces
checkout 500s after v2 deploys while payment health stays green. The dependency
outage produces checkout 503s and a failing payment health check on the same release.

This milestone uses synthetic telemetry and deterministic recommendations.

The Isolation Forest learns from generated healthy error rates. The dashboard
shows its flag alongside a fixed 20% threshold. These two incident scenarios
exercise complete simulated failures. They do not benchmark model quality.

After the bad release replay, click **Approve demo rollback**. The API
changes the simulated checkout release back to v1, measures checkout again,
and returns before/after metrics. Repeating approval returns the same result.
The dependency replay never offers rollback. Replay state is in memory
and resets on restart. Run with one worker on localhost.

## Tech stack

Python, FastAPI, Pydantic, scikit-learn Isolation Forest, streamed NDJSON, and vanilla JavaScript.

## Demo screenshot

![Simulated rollback drops checkout errors from 100% to 0%](screenshots/incident-rollback-recovery.webp)

The recorded run illustrates a detector limitation: the Isolation Forest flags
some healthy ticks. The fixed threshold is shown alongside it for comparison.

## License

[MIT](LICENSE)

## Demo video

[Bad release, approved rollback, and recovery](demo/incident-rollback-demo.mp4)
