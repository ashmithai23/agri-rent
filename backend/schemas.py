from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict

class Location(BaseModel):
    district: str
    lat: float
    lon: float

class Job(BaseModel):
    task_type: str
    crop: str
    area_hectares: float
    soil_type: str
    terrain: str
    start_date: str
    duration_days: int
    special_requirements: List[str] = []

class Renter(BaseModel):
    budget_per_day: float
    experience_level: str
    preferred_brands: List[str] = []
    accepts_operator: bool

class AvailabilityPeriod(BaseModel):
    from_: str = Field(..., alias='from')
    to: str

class InventoryItem(BaseModel):
    machine_id: str
    type: str
    make: str
    model: str
    power_hp: Optional[float] = None
    implements: List[str] = []
    min_rental_per_day: float
    availability: List[Dict[str, str]]
    terrain_suitability: List[str] = []
    suitable_tasks: List[str] = []
    operator_required: bool = False
    skill_required: str = 'novice'
    rating: float = 0.0

class Context(BaseModel):
    weather_forecast: Dict[str, Any] = {}
    distance_to_owner_km: Optional[float] = None

class InputSchema(BaseModel):
    user_id: str
    location: Location
    job: Job
    renter: Renter
    inventory: List[InventoryItem]
    context: Context
