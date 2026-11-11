"""
Dynamic Curbside Parking & IoT Sensor Mesh API
Framework: FastAPI | Validation: Pydantic v2
"""
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
import logging

logger = logging.getLogger("parking_mesh")

app = FastAPI(
    title="Parking Mesh IoT API",
    version="1.0.0",
    description="Processes real-time IoT curbside sensor data and dynamic pricing allocation."
)

class SensorTelemetry(BaseModel):
    block_id: str = Field(..., description="Street block zone identifier")
    total_spaces: int = Field(..., gt=0)
    occupied_spaces: int = Field(..., ge=0)
    base_hourly_rate: float = Field(..., gt=0.0)

@app.post("/api/v1/parking/mesh-update", status_code=status.HTTP_200_OK)
async def update_parking_mesh(telemetry: SensorTelemetry):
    occupancy_rate = telemetry.occupied_spaces / telemetry.total_spaces
    
    # Dynamic demand-responsive pricing adjustment
    if occupancy_rate > 0.90:
        multiplier = 1.5
        status_label = "High Congestion / Surge Pricing"
    elif occupancy_rate < 0.40:
        multiplier = 0.8
        status_label = "Available Capacity / Discount Rate"
    else:
        multiplier = 1.0
        status_label = "Equilibrium"

    adjusted_rate = round(telemetry.base_hourly_rate * multiplier, 2)

    logger.info(f"Processed parking mesh update for block {telemetry.block_id}")
    return {
        "block_id": telemetry.block_id,
        "occupancy_percentage": round(occupancy_rate * 100, 1),
        "status_label": status_label,
        "recommended_hourly_rate": adjusted_rate
    }