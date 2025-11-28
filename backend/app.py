from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from recommender import recommend
from schemas import InputSchema
import os, json

app = FastAPI()

LOG_PATH = os.path.join(os.path.dirname(__file__), 'logs', 'recommendations.log')


@app.post('/api/recommend-machines')
async def recommend_endpoint(request: Request):
    try:
        payload = await request.json()
    except Exception as e:
        raise HTTPException(status_code=400, detail='Invalid JSON')

    # Basic validation using Pydantic InputSchema
    try:
        InputSchema(**payload)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    response = recommend(payload)

    # Log JSONL
    try:
        with open(LOG_PATH, 'a', encoding='utf-8') as fh:
            fh.write(json.dumps(response) + '\n')
    except Exception:
        pass

    return JSONResponse(content=response)
