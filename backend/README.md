# Backend recommendation API

Requirements:

- Python 3.8+
- Install deps: `pip install -r requirements.txt`

Run locally:

```
cd backend
uvicorn app:app --reload --port 8000
```

The API endpoint is POST `/api/recommend-machines` and accepts the Input Schema described in the project task. Responses are logged to `backend/logs/recommendations.log` as JSONL.
