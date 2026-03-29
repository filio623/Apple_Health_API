import xml.etree.ElementTree as ET
import requests
import sys
import os

API_URL = "http://127.0.0.1:8000/ingest/health"
BATCH_SIZE = 1000

# Mapping Apple Health type identifiers to our internal v1 schema
TYPE_MAP = {
    "HKQuantityTypeIdentifierStepCount": "steps",
    "HKQuantityTypeIdentifierActiveEnergyBurned": "active_calories",
    "HKQuantityTypeIdentifierBodyMass": "body_weight",
    "HKQuantityTypeIdentifierHeartRate": "heart_rate",
    "HKCategoryTypeIdentifierSleepAnalysis": "sleep"
}

SLEEP_MAP = {
    "HKCategoryValueSleepAnalysisInBed": 0.0,
    "HKCategoryValueSleepAnalysisAsleep": 1.0,
    "HKCategoryValueSleepAnalysisAwake": 2.0,
    "HKCategoryValueSleepAnalysisAsleepCore": 3.0,
    "HKCategoryValueSleepAnalysisAsleepDeep": 4.0,
    "HKCategoryValueSleepAnalysisAsleepREM": 5.0
}

def parse_and_post(xml_path: str):
    print(f"Parsing {xml_path}...")
    batch = {"metrics": [], "workouts": []}
    
    # We use iterparse to avoid loading the entire massive XML into RAM
    context = ET.iterparse(xml_path, events=("end",))
    
    for event, elem in context:
        if elem.tag == "Record":
            apple_type = elem.get("type")
            if apple_type in TYPE_MAP:
                metric_type = TYPE_MAP[apple_type]
                raw_val = elem.get("value")
                
                if metric_type == "sleep":
                    value = SLEEP_MAP.get(raw_val, 1.0)
                else:
                    try:
                        value = float(raw_val)
                    except (TypeError, ValueError):
                        elem.clear()
                        continue
                    
                metric = {
                    "type": metric_type,
                    "value": value,
                    "unit": elem.get("unit", "unknown"),
                    "start_time": elem.get("startDate"),
                    "end_time": elem.get("endDate"),
                    "source": {
                        "name": elem.get("sourceName", "Unknown"),
                        "device": elem.get("device", "Unknown")
                    }
                }
                batch["metrics"].append(metric)
                
        elif elem.tag == "Workout":
            workout_type = elem.get("workoutActivityType", "unknown")
            try:
                duration = float(elem.get("duration", 0))
            except ValueError:
                duration = 0.0
                
            workout = {
                "type": workout_type,
                "duration_min": duration,
                "total_energy_burned": None,
                "start_time": elem.get("startDate"),
                "end_time": elem.get("endDate"),
                "source": {
                    "name": elem.get("sourceName", "Unknown"),
                    "device": elem.get("device", "Unknown")
                }
            }
            batch["workouts"].append(workout)
            
        if len(batch["metrics"]) + len(batch["workouts"]) >= BATCH_SIZE:
            post_batch(batch)
            batch = {"metrics": [], "workouts": []}
            
        # Free memory during iteration
        elem.clear()
        
    # Flush remaining
    if batch["metrics"] or batch["workouts"]:
        post_batch(batch)
        
    print("Import complete.")

def post_batch(batch: dict):
    print(f"Posting batch of {len(batch['metrics']) + len(batch['workouts'])} records...")
    resp = requests.post(API_URL, json=batch, timeout=10)
    resp.raise_for_status()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python import_apple_health_xml.py <path_to_export.xml>")
        sys.exit(1)
        
    xml_file = sys.argv[1]
    if not os.path.exists(xml_file):
        print(f"File not found: {xml_file}")
        sys.exit(1)
        
    parse_and_post(xml_file)
