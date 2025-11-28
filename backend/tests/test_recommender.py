import json
import os
from fastapi.testclient import TestClient
import pytest

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app import app
from recommender import recommend

BASE = os.path.join(os.path.dirname(__file__), '..', 'test_data')

def load_json(name):
    with open(os.path.join(BASE, name), 'r', encoding='utf-8') as fh:
        return json.load(fh)

def test_scoring_and_budget():
    payload = load_json('req1.json')
    resp = recommend(payload)
    assert 'request_id' in resp
    assert isinstance(resp['recommendations'], list)
    if resp['recommendations']:
        r = resp['recommendations'][0]
        # ensure estimated_daily_cost present and <= budget
        assert r['estimated_daily_cost'] <= payload['renter']['budget_per_day']

def test_operator_penalty():
    payload = load_json('req3.json')
    # req3 had renter novice and machine requires intermediate and is operator_required false -> no match
    resp = recommend(payload)
    assert resp['recommendations'] == [] or isinstance(resp['errors'], dict)

def test_availability_logic():
    payload = load_json('req5.json')
    # inventory m-5 available from 2025-12-16; job starts 2025-12-15 so should be unavailable
    resp = recommend(payload)
    assert resp['recommendations'] == []

def test_api_route_schema():
    client = TestClient(app)
    payload = load_json('req2.json')
    r = client.post('/api/recommend-machines', json=payload)
    assert r.status_code == 200
    data = r.json()
    assert 'request_id' in data and 'generated_at' in data

def test_no_match_error_code():
    # Construct a request guaranteed to not match: tiny budget and no applicable machines
    payload = load_json('req4.json')
    payload['renter']['budget_per_day'] = 10
    client = TestClient(app)
    r = client.post('/api/recommend-machines', json=payload)
    data = r.json()
    assert data['recommendations'] == []
    assert data['confidence'] == 0 or data['errors'] is not None
