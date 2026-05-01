from pydantic import BaseModel, Field
from typing import Literal, Optional


class PlaceLocation(BaseModel):
    latitude: float
    longitude: float


class IndustrialPlace(BaseModel):
    name: str
    address: str
    location: PlaceLocation
    types: list[str]
    distance_meters: float
    distance_km: float
    industrial_type: str
    confidence: Literal["HIGH", "MEDIUM", "LOW"]
    reasoning: str


class NearestIndustrialResult(BaseModel):
    search_center: PlaceLocation
    total_places_found: int
    total_industrial_found: int
    nearest_industrial_place: Optional[IndustrialPlace] = None
    all_industrial_places: list[IndustrialPlace] = Field(default_factory=list)
