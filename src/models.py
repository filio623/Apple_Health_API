from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from .database import Base
from datetime import datetime, timezone

class ImportBatch(Base):
    __tablename__ = "import_batches"
    
    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    status = Column(String) # 'processing', 'success', 'failed'
    record_count = Column(Integer, default=0)
    
class RawPayload(Base):
    __tablename__ = "raw_payloads"
    
    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("import_batches.id"))
    received_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    payload = Column(Text) # JSON string cache for replay/debugging

class Source(Base):
    __tablename__ = "sources"
    
    id = Column(Integer, primary_key=True, index=True)
    source_name = Column(String, unique=True, index=True)
    device_info = Column(String, nullable=True)

class MetricSample(Base):
    __tablename__ = "metric_samples"
    
    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(Integer, ForeignKey("sources.id"))
    metric_type = Column(String, index=True) # e.g., 'steps', 'heart_rate', 'active_calories', 'body_weight', 'sleep'
    value = Column(Float)
    unit = Column(String)
    start_time = Column(DateTime, index=True)
    end_time = Column(DateTime, index=True)
    sync_hash = Column(String, unique=True, index=True) # Deterministic key for idempotency
    
class Workout(Base):
    __tablename__ = "workouts"
    
    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(Integer, ForeignKey("sources.id"))
    workout_type = Column(String, index=True)
    duration_min = Column(Float)
    total_energy_burned = Column(Float, nullable=True)
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    sync_hash = Column(String, unique=True, index=True) # Deterministic key for idempotency
