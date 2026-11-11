"""
Doctor & Urgent Care Real-Time Wait-Time Tracker API
Framework: FastAPI | Validation: Pydantic v2
"""
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
import logging

logger = logging.getLogger("wait_times")

app = FastAPI(
    title="Wait-Times Telemetry API",
    version="1.1.0",
    description="Aggregates and predicts urgent care and clinic queue waiting times."
)

class ClinicTelemetry(BaseModel):
    clinic_id: str = Field(..., description="Clinic branch identifier")
    patients_in_queue: int = Field(..., ge=0)
    active_physicians: int = Field(..., gt=0)
    average_consultation_minutes: float = Field(15.0, gt=0.0)

@app.post("/api/v1/wait-times/predict", status_code=status.HTTP_200_OK)
async def predict_wait_time(telemetry: ClinicTelemetry):
    # Estimated queue wait calculation
    total_workload_mins = telemetry.patients_in_queue * telemetry.average_consultation_minutes
    estimated_wait_mins = total_workload_mins / telemetry.active_physicians

    logger.info(f"Calculated wait time for clinic {telemetry.clinic_id}")
    return {
        "clinic_id": telemetry.clinic_id,
        "estimated_wait_time_minutes": round(estimated_wait_mins, 1),
        "queue_congestion_level": "High" if estimated_wait_mins > 45 else "Moderate" if estimated_wait_mins > 20 else "Low"
    }