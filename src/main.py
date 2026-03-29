import json
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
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
        # (This will be Phase 2 logic to process payload.metrics and payload.workouts
        # comparing models.MetricSample.sync_hash)

        # TODO: Implement the deduplication and upsert loops for metrics and workouts 
        # (This will be Phase 2 logic to process payload.metrics and payload.workouts
        # comparing models.MetricSample.sync_hash)

        # 3. Finalize batch summary
        batch.status = 'success'
        batch.record_count = len(payload.metrics) + len(payload.workouts)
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
