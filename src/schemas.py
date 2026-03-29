from pydantic import BaseModel, Field, model_validator
from typing import List, Optional, Literal
from datetime import datetime

class SourceSchema(BaseModel):
    name: str = Field(..., description="Name of the app or device source")
    device: Optional[str] = Field(None, description="Optional hardware device string")

class MetricSampleSchema(BaseModel):
    type: Literal["steps", "active_calories", "body_weight", "heart_rate", "sleep"] = Field(..., description="V1 Supported Metrics")
    value: float
    unit: str
    start_time: datetime
    end_time: datetime
    source: SourceSchema

    @model_validator(mode='after')
    def check_temporal_validity(self):
        if self.start_time > self.end_time:
            raise ValueError("start_time cannot be strictly greater than end_time")
        return self

class WorkoutSchema(BaseModel):
    type: str = Field(..., description="Specific workout activity type identifier")
    duration_min: float
    total_energy_burned: Optional[float] = None
    start_time: datetime
    end_time: datetime
    source: SourceSchema

    @model_validator(mode='after')
    def check_temporal_validity(self):
        if self.start_time > self.end_time:
            raise ValueError("start_time cannot be strictly greater than end_time")
        return self

class IngestionPayload(BaseModel):
    metrics: List[MetricSampleSchema] = Field(default_factory=list)
    workouts: List[WorkoutSchema] = Field(default_factory=list)
