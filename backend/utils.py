from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
import uuid

def parse_date(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%d")

def format_date(d: datetime) -> str:
    return d.strftime("%Y-%m-%d")

def date_range(start: str, days: int) -> Tuple[datetime, datetime]:
    s = parse_date(start)
    return s, s + timedelta(days=days-1)

def availability_covers(avails: List[Dict[str, str]], start: str, end: str) -> Optional[Dict[str,str]]:
    """Return the first availability period that fully covers [start,end], else None"""
    s = parse_date(start)
    e = parse_date(end)
    for a in avails:
        a_from = parse_date(a.get('from'))
        a_to = parse_date(a.get('to'))
        if a_from <= s and a_to >= e:
            return {"from": format_date(a_from), "to": format_date(a_to)}
    return None

def is_task_compatible(machine: Dict[str, Any], task_type: str) -> bool:
    st = machine.get('suitable_tasks') or []
    impl = machine.get('implements') or []
    return task_type in st or task_type in impl

def level_value(level: str) -> int:
    mapping = {'novice': 0, 'intermediate': 1, 'expert': 2}
    return mapping.get(level, 0)

def gen_request_id() -> str:
    return str(uuid.uuid4())

def utcnow_iso() -> str:
    return datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
