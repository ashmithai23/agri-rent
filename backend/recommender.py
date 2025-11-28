from typing import Dict, Any, List
from utils import availability_covers, date_range, is_task_compatible, level_value, gen_request_id, utcnow_iso, parse_date, format_date

# Scoring weights (must match spec)
WEIGHTS = {
    'task': 30,
    'availability': 25,
    'budget': 15,
    'terrain': 10,
    'skill': 10,
    'rating': 10
}

def recommend(payload: Dict[str, Any]) -> Dict[str, Any]:
    request_id = gen_request_id()
    generated_at = utcnow_iso()

    job = payload['job']
    renter = payload['renter']
    inventory = payload.get('inventory', [])

    start_dt, end_dt = date_range(job['start_date'], job['duration_days'])
    start = format_date(start_dt)
    end = format_date(end_dt)

    results = []
    alternatives = []

    for m in inventory:
        constraints = []

        # Hard constraint: task compatibility
        task_ok = is_task_compatible(m, job['task_type'])
        if not task_ok:
            constraints.append('task_incompatible')
            # collect as alternative candidate
            alternatives.append((m, 'Task mismatch'))
            continue

        # Hard constraint: availability (must fully cover desired period)
        avail = availability_covers(m.get('availability', []), start, end)
        if not avail:
            constraints.append('unavailable')
            alternatives.append((m, 'Unavailable for requested dates'))
            continue

        # Hard constraint: budget
        if renter['budget_per_day'] < m['min_rental_per_day']:
            constraints.append('over_budget')
            alternatives.append((m, 'Exceeds budget'))
            continue

        # Hard constraint: skill match
        req_skill = m.get('skill_required','novice')
        renter_level = renter.get('experience_level','novice')
        if level_value(renter_level) < level_value(req_skill):
            # allow if operator is available and renter accepts operator
            if m.get('operator_required') and renter.get('accepts_operator'):
                pass
            else:
                constraints.append('insufficient_skill')
                alternatives.append((m, 'Skill level too low'))
                continue

        # If we reach here, machine is a candidate. Compute score components.
        score = 0
        feature_weights = {'task_match':0,'availability':0,'budget':0,'terrain':0,'experience':0,'rating':0}

        # Task match (binary)
        feature_weights['task_match'] = WEIGHTS['task'] if task_ok else 0

        # Availability: full score because we required full coverage
        feature_weights['availability'] = WEIGHTS['availability']

        # Budget: full if within budget; scaled if far below budget (encourage cheaper)
        feature_weights['budget'] = WEIGHTS['budget']

        # Terrain match
        terrain_ok = job.get('terrain') in (m.get('terrain_suitability') or [])
        feature_weights['terrain'] = WEIGHTS['terrain'] if terrain_ok else 0

        # Experience / skill
        if level_value(renter_level) >= level_value(req_skill):
            feature_weights['experience'] = WEIGHTS['skill']
        else:
            # renter accepts operator and operator_required true -> partial credit
            feature_weights['experience'] = WEIGHTS['skill'] if (m.get('operator_required') and renter.get('accepts_operator')) else 0

        # Rating: normalize 0-5 to 0-WEIGHTS['rating']
        rating = float(m.get('rating') or 0.0)
        feature_weights['rating'] = int((rating / 5.0) * WEIGHTS['rating'])

        # Sum up
        raw_score = sum(feature_weights.values())

        # Operator penalty
        operator_penalty = 0
        if m.get('operator_required') and renter_level == 'novice':
            operator_penalty = 10

        final_score = int(max(0, min(100, raw_score - operator_penalty)))

        result = {
            'machine_id': m['machine_id'],
            'make': m.get('make',''),
            'model': m.get('model',''),
            'type': m.get('type',''),
            'score': final_score,
            'estimated_daily_cost': m.get('min_rental_per_day'),
            'availability': avail,
            'operator_needed': bool(m.get('operator_required', False)),
            'skill_required': m.get('skill_required','novice'),
            'fit_reasons': build_fit_reasons(m, job, renter),
            'constraints': constraints,
            'alternative_suggestions': []
        }
        results.append((final_score, result))

    # Sort results by score desc
    results.sort(key=lambda x: x[0], reverse=True)
    recs = [r for (_, r) in results]

    # Build alternative suggestions for top recommendations (if any)
    for r in recs[:3]:
        # add simple alternatives: other machines of same type not matched
        alts = []
        for m in (payload.get('inventory') or []):
            if m['machine_id'] != r['machine_id'] and m.get('type') == r.get('type'):
                alts.append({'machine_id': m['machine_id'], 'note': 'Similar type, check availability or budget'})
                if len(alts) >= 2:
                    break
        r['alternative_suggestions'] = alts

    # Confidence: top score / 100
    top_score = recs[0]['score'] if recs else 0
    confidence = round(top_score / 100.0, 2)

    explainability = {
        'top_reason': recs[0]['fit_reasons'][0] if recs else '',
        'feature_weights':{
            'task_match': WEIGHTS['task'],
            'availability': WEIGHTS['availability'],
            'budget': WEIGHTS['budget'],
            'terrain': WEIGHTS['terrain'],
            'experience': WEIGHTS['skill'],
            'rating': WEIGHTS['rating']
        }
    }

    errors = None
    if not recs:
        errors = {'code':'NO_MATCH','message':'No machines matched the hard constraints (budget/availability/skill/task).'}

    response = {
        'request_id': request_id,
        'generated_at': generated_at,
        'recommendations': recs,
        'confidence': confidence,
        'explainability': explainability,
        'errors': errors
    }

    return response


def build_fit_reasons(machine: Dict[str, Any], job: Dict[str, Any], renter: Dict[str, Any]) -> List[str]:
    reasons = []
    if job['task_type'] in (machine.get('suitable_tasks') or []) or job['task_type'] in (machine.get('implements') or []):
        reasons.append('Matches requested task type')
    if job.get('terrain') in (machine.get('terrain_suitability') or []):
        reasons.append('Suitable for terrain')
    if renter['budget_per_day'] >= machine.get('min_rental_per_day',0):
        reasons.append('Within renter budget')
    if renter.get('experience_level') and level_value(renter.get('experience_level')) >= level_value(machine.get('skill_required','novice')):
        reasons.append('Renter skill level sufficient')
    if machine.get('rating'):
        reasons.append(f"Good rating: {machine.get('rating')}")
    return reasons
