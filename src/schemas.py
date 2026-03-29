from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class SourceSchema(BaseModel):
    name: str = Field(..., description="Name of the app or device source")
    device: Optional[str] = Field(None, description="Optional hardware device string")

class MetricSampleSchema(BaseModel):
    type: str = Field(..., description="e.g., steps, heart_rate, sleep, active_calories")
    value: float
    unit: str
    start_time: datetime
    end_time: datetime
    source: SourceSchema

class WorkoutSchema(BaseModel):
    type: str = Field(..., description="e.g., running, cycling, functional_strength_training")
    duration_min: float
    total_energy_burned: Optional[float] = None
    start_time: datetime
    end_time: datetime
    source: SourceSchema

class IngestionPayload(BaseModel):
    metrics: List[MetricSampleSchema] = Field(default_factory=list)
    workouts: List[WorkoutSchema] = Field(default_factory=list)
