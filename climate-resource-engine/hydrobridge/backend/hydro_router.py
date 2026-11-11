"""
HydroBridge Water Redistribution Router API
Framework: FastAPI | Validation: Pydantic v2
"""
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("hydrobridge")

app = FastAPI(
    title="HydroBridge API",
    version="2.1.0",
    description="Inter-basin water redistribution analytics and drought mitigation engine."
)

class BasinRegistration(BaseModel):
    basin_id: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=100)
    current_level_mcm: float = Field(..., ge=0.0)
    capacity_mcm: float = Field(..., gt=0.0)

@app.post("/api/v1/basins/register", status_code=status.HTTP_201_CREATED)
async def register_basin(basin: BasinRegistration):
    try:
        ratio = basin.current_level_mcm / basin.capacity_mcm
        water_status = "Normal"
        if ratio < 0.25:
            water_status = "Critical Deficit"
        elif ratio > 0.85:
            water_status = "Surplus / Flood Risk"

        logger.info(f"Basin registered: {basin.basin_id} ({water_status})")
        return {
            "basin_id": basin.basin_id,
            "name": basin.name,
            "storage_ratio": round(ratio, 4),
            "status": water_status
        }
    except Exception as e:
        logger.error(f"Error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error during calculation.")