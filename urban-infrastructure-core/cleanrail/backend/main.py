"""
CleanRail Transit Cleaning & Scheduling Simulation API
Framework: FastAPI | Validation: Pydantic v2
"""
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("cleanrail")

app = FastAPI(
    title="CleanRail Simulator API",
    version="1.2.0",
    description="Simulates transit car wear, passenger volume, and optimal sanitization deployment schedules."
)

class TrainTelemetry(BaseModel):
    train_line: str = Field(..., description="Subway or rail line designation (e.g., Line-7, Express-A)")
    active_cars: int = Field(..., gt=0, description="Number of cars in service")
    daily_passenger_load: int = Field(..., ge=0, description="Estimated daily rider volume")
    hours_since_last_deep_clean: float = Field(..., ge=0.0)

@app.post("/api/v1/cleanrail/evaluate", status_code=status.HTTP_200_OK)
async def evaluate_cleanliness_schedule(telemetry: TrainTelemetry):
    # Urgency scoring based on wear and passenger volume
    wear_factor = (telemetry.daily_passenger_load / telemetry.active_cars) * 0.0005
    urgency_index = round(telemetry.hours_since_last_deep_clean + wear_factor, 2)
    
    requires_maintenance = urgency_index > 48.0 or telemetry.hours_since_last_deep_clean > 72.0

    logger.info(f"Evaluated CleanRail schedule for line {telemetry.train_line}")
    return {
        "train_line": telemetry.train_line,
        "urgency_index": urgency_index,
        "requires_immediate_sanitization": requires_maintenance,
        "recommended_action": "Route to depot for overnight UV-C and antimicrobial deep clean." if requires_maintenance else "Maintain standard operational schedule."
    }