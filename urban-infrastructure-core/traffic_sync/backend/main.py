"""
Smart Traffic Synchronization & Emergency Preemption API
Framework: FastAPI | Validation: Pydantic v2
"""
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
import logging

logger = logging.getLogger("traffic_sync")

app = FastAPI(
    title="Traffic Sync & Preemption API",
    version="2.0.0",
    description="Manages smart intersection signal timing and emergency vehicle preemption corridors."
)

class IntersectionRequest(BaseModel):
    intersection_id: str = Field(..., description="Unique city intersection grid code")
    emergency_vehicle_approaching: bool = Field(False)
    current_queue_length_vehicles: int = Field(..., ge=0)

@app.post("/api/v1/traffic/optimize", status_code=status.HTTP_200_OK)
async def optimize_signal(payload: IntersectionRequest):
    if payload.emergency_vehicle_approaching:
        signal_action = "FORCE_GREEN_CORRIDOR"
        allocated_green_seconds = 90
        logger.warning(f"Emergency preemption triggered for intersection {payload.intersection_id}")
    else:
        # Dynamic signal timing based on queue length
        allocated_green_seconds = min(max(30, payload.current_queue_length_vehicles * 3), 120)
        signal_action = "DYNAMIC_ADAPTIVE_TIMING"

    return {
        "intersection_id": payload.intersection_id,
        "signal_action": signal_action,
        "allocated_green_seconds": allocated_green_seconds,
        "status": "Signal synchronized successfully"
    }