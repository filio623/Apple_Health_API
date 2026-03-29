import json
import hashlib
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.exc import IntegrityError
from typing import Dict, Any

from . import models, schemas
from .database import engine, get_db

app = FastAPI(
    title="Apple Health API Backend",
    description="Bridge server that persists exported iPhone HealthKit data and serves it to AI agents."
)

@app.post("/ingest/health", status_code=status.HTTP_201_CREATED)
def ingest_health_data(payload: schemas.IngestionPayload, db: Session = Depends(get_db)):
    """Receives batched health data from the iOS exporter and normalizes it."""
    
    # 1. Start an import batch and store the raw payload immediately
    try:
        batch = models.ImportBatch(status='processing')
        db.add(batch)
        db.commit() # Get batch.id
        db.refresh(batch)
        
        raw = models.RawPayload(
            batch_id=batch.id, 
            payload=payload.model_dump_json()
        )
        db.add(raw)
        db.commit() # Secure the raw payload so it survives any parsing rollbacks
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to bootstrap import batch: {str(e)}")
        
    # 2. Main Processing Loop
    try: 
        # --- Source Resolution ---
        source_map = {}
        def get_source_id(s: schemas.SourceSchema) -> int:
            composite_name = f"{s.name}_{s.device}" if s.device else s.name
            if composite_name in source_map:
                return source_map[composite_name]
            
            db_source = db.query(models.Source).filter_by(source_name=composite_name).first()
            if db_source:
                source_map[composite_name] = db_source.id
                return db_source.id
                
            new_source = models.Source(source_name=composite_name, device_info=s.device)
            db.add(new_source)
            try:
                db.commit()
                db.refresh(new_source)
                source_id = new_source.id
            except IntegrityError:
                db.rollback()
                # A concurrent request snuck the source in first
                db_source = db.query(models.Source).filter_by(source_name=composite_name).first()
                source_id = db_source.id
                
            source_map[composite_name] = source_id
            return source_id

        # --- Metric Accumulation ---
        metric_records = []
        for m in payload.metrics:
            sid = get_source_id(m.source)
            hash_str = f"{m.type}|{m.start_time.isoformat()}|{m.end_time.isoformat()}|{m.value}|{m.unit}|{sid}"
            sync_hash = hashlib.sha256(hash_str.encode()).hexdigest()
            
            metric_records.append({
                "source_id": sid,
                "metric_type": m.type,
                "value": m.value,
                "unit": m.unit,
                "start_time": m.start_time,
                "end_time": m.end_time,
                "sync_hash": sync_hash
            })
            
        # --- Workout Accumulation ---
        workout_records = []
        for w in payload.workouts:
            sid = get_source_id(w.source)
            hash_str = f"{w.type}|{w.start_time.isoformat()}|{w.end_time.isoformat()}|{w.duration_min}|{w.total_energy_burned}|{sid}"
            sync_hash = hashlib.sha256(hash_str.encode()).hexdigest()
            
            workout_records.append({
                "source_id": sid,
                "workout_type": w.type,
                "duration_min": w.duration_min,
                "total_energy_burned": w.total_energy_burned,
                "start_time": w.start_time,
                "end_time": w.end_time,
                "sync_hash": sync_hash
            })

        # --- Bulk Idempotent Upserts ---
        inserted_records = 0
        if metric_records:
            stmt = insert(models.MetricSample).values(metric_records)
            stmt = stmt.on_conflict_do_nothing(index_elements=['sync_hash'])
            result = db.execute(stmt)
            inserted_records += getattr(result, 'rowcount', 0)
            
        if workout_records:
            stmt = insert(models.Workout).values(workout_records)
            stmt = stmt.on_conflict_do_nothing(index_elements=['sync_hash'])
            result = db.execute(stmt)
            inserted_records += getattr(result, 'rowcount', 0)

        # 3. Finalize batch summary
        batch.status = 'success'
        batch.record_count = inserted_records
        db.commit()
        
    except Exception as e:
        db.rollback()
        # Mark batch as failed, but we preserve the import batch record itself
        batch.status = 'failed'
        db.commit()
        raise HTTPException(status_code=500, detail=f"Parsing error: {str(e)}")
        
    return {"status": "success", "batch_id": batch.id, "records_processed": batch.record_count}

@app.get("/api/v1/metrics/{metric}")
def get_metrics_history(metric: str, db: Session = Depends(get_db)):
    """Agent access: Returns normalized history for a given metric (e.g., steps)."""
    # Placeholder for DB Query
    return {"metric": metric, "message": "Query logic not yet implemented", "data": []}

@app.get("/api/v1/workouts")
def get_recent_workouts(db: Session = Depends(get_db)):
    """Agent access: Returns list of recent workouts."""
    # Placeholder for DB Query
    return {"workouts": []}

@app.get("/api/v1/summary")
def get_health_summary(window: str = "90d", db: Session = Depends(get_db)):
    """Agent access: Returns aggregated trend data."""
    # Placeholder for Aggregation Query
    return {"window": window, "summary": "Not yet implemented"}
