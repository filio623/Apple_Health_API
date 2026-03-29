import json
import hashlib
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone, timedelta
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

# --- Phase 3 Agent Endpoints ---

def get_freshness_metadata(db: Session, metric_model=None, metric_filter=None):
    """Helper to return how recent the data is."""
    latest_batch = db.query(models.ImportBatch).filter(models.ImportBatch.status == 'success').order_by(models.ImportBatch.created_at.desc()).first()
    last_synced_at = latest_batch.created_at if latest_batch else None
    
    last_sample_at = None
    if metric_model is not None:
        q = db.query(func.max(metric_model.end_time))
        if metric_filter is not None:
            q = q.filter(metric_filter)
        last_sample_at = q.scalar()
    else:
        max_metric = db.query(func.max(models.MetricSample.end_time)).scalar()
        max_workout = db.query(func.max(models.Workout.end_time)).scalar()
        valid_times = [t for t in (max_metric, max_workout) if t]
        if valid_times:
            last_sample_at = max(valid_times)
            
    return {
        "last_synced_at": last_synced_at.isoformat() if last_synced_at else None,
        "last_sample_at": last_sample_at.isoformat() if hasattr(last_sample_at, 'isoformat') else (str(last_sample_at) if last_sample_at else None)
    }

@app.get("/api/v1/metrics/{metric}")
def get_metrics_history(metric: str, limit_days: int = 30, db: Session = Depends(get_db)):
    """Agent access: Returns normalized history for a given metric (e.g., steps)."""
    allowed_metrics = ["steps", "active_calories", "body_weight", "heart_rate", "sleep"]
    if metric not in allowed_metrics:
        raise HTTPException(status_code=400, detail=f"Unsupported metric: {metric}")
        
    cutoff_time = datetime.now(timezone.utc) - timedelta(days=limit_days)
    
    samples = db.query(models.MetricSample).filter(
        models.MetricSample.metric_type == metric,
        models.MetricSample.start_time >= cutoff_time
    ).order_by(models.MetricSample.start_time.desc()).all()
    
    freshness = get_freshness_metadata(db, models.MetricSample, models.MetricSample.metric_type == metric)
    
    return {
        "metric": metric,
        "freshness": freshness,
        "data": [
            {
                "start_time": s.start_time.isoformat(),
                "end_time": s.end_time.isoformat(),
                "value": s.value,
                "unit": s.unit,
                "source_id": s.source_id
            } for s in samples
        ]
    }

@app.get("/api/v1/metrics/{metric}/daily")
def get_metrics_daily_rollup(metric: str, limit_days: int = 30, db: Session = Depends(get_db)):
    """Agent access: Returns highly condensed daily aggregated averages/sums for LLM inference."""
    allowed_metrics = ["steps", "active_calories", "body_weight", "heart_rate"]
    if metric not in allowed_metrics:
        raise HTTPException(status_code=400, detail=f"Unsupported daily metric: {metric}. Note: sleep is categorical and cannot be summed cleanly in SQL.")
        
    cutoff_time = datetime.now(timezone.utc) - timedelta(days=limit_days)
    
    # SQLite string slicing mapping YYYY-MM-DD
    date_grp = func.substr(models.MetricSample.start_time, 1, 10).label('day')
    
    if metric in ['body_weight', 'heart_rate']:
        agg_val = func.round(func.avg(models.MetricSample.value), 2)
    else:
        agg_val = func.sum(models.MetricSample.value)
        
    rollup = db.query(date_grp, agg_val.label('total')).filter(
        models.MetricSample.metric_type == metric,
        models.MetricSample.start_time >= cutoff_time
    ).group_by(date_grp).order_by(date_grp.desc()).all()
    
    freshness = get_freshness_metadata(db, models.MetricSample, models.MetricSample.metric_type == metric)
    
    return {
        "metric": metric,
        "freshness": freshness,
        "data": [{"date": row.day, "value": row.total} for row in rollup]
    }

@app.get("/api/v1/workouts")
def get_recent_workouts(limit_days: int = 30, db: Session = Depends(get_db)):
    """Agent access: Returns list of recent workouts."""
    cutoff_time = datetime.now(timezone.utc) - timedelta(days=limit_days)
    
    workouts = db.query(models.Workout).filter(
        models.Workout.start_time >= cutoff_time
    ).order_by(models.Workout.start_time.desc()).all()
    
    freshness = get_freshness_metadata(db, models.Workout)
    
    return {
        "freshness": freshness,
        "data": [
            {
                "workout_type": w.workout_type,
                "duration_min": w.duration_min,
                "total_energy_burned": w.total_energy_burned,
                "start_time": w.start_time.isoformat(),
                "end_time": w.end_time.isoformat(),
                "source_id": w.source_id
            } for w in workouts
        ]
    }

@app.get("/api/v1/summary")
def get_health_summary(days: int = 90, db: Session = Depends(get_db)):
    """Agent access: Returns aggregated trend data."""
    cutoff_time = datetime.now(timezone.utc) - timedelta(days=days)
    
    freshness = get_freshness_metadata(db)
    
    data_gap_hours = None
    if freshness.get('last_sample_at'):
        try:
            # Safely handle native ISO formatting differences (+00:00 vs Z)
            dt_str = freshness['last_sample_at'].replace('Z', '+00:00')
            last_sample = datetime.fromisoformat(dt_str)
            # Ensure we operate entirely in UTC bounds
            now = datetime.now(timezone.utc)
            if last_sample.tzinfo is None:
                last_sample = last_sample.replace(tzinfo=timezone.utc)
            gap = (now - last_sample).total_seconds() / 3600.0
            data_gap_hours = round(max(0, gap), 1)
        except Exception:
            pass
    
    # Workouts summary
    workouts_logged = db.query(func.count(models.Workout.id)).filter(
        models.Workout.start_time >= cutoff_time
    ).scalar() or 0
    
    # Latest weight
    latest_weight = db.query(models.MetricSample.value).filter(
        models.MetricSample.metric_type == "body_weight",
        models.MetricSample.start_time >= cutoff_time
    ).order_by(models.MetricSample.start_time.desc()).first()
    
    # Average daily steps
    steps_total = db.query(func.sum(models.MetricSample.value)).filter(
        models.MetricSample.metric_type == "steps",
        models.MetricSample.start_time >= cutoff_time
    ).scalar() or 0
    
    average_daily_steps = round(steps_total / days, 2) if days > 0 else 0
    
    return {
        "window_days": days,
        "freshness": freshness,
        "quality": {
            "data_gap_hours": data_gap_hours,
            "is_stale": (data_gap_hours is not None and data_gap_hours > 24)
        },
        "summary": {
            "average_daily_steps": average_daily_steps,
            "latest_body_weight": latest_weight[0] if latest_weight else None,
            "workouts_logged": workouts_logged
        }
    }
