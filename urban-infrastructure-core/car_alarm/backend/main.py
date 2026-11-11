"""
Car Alarm Remote Telemetry App API
Framework: FastAPI | Validation: Pydantic v2
"""
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
import logging

logger = logging.getLogger("car_alarm")

app = FastAPI(
    title="Car Alarm Telemetry API",
    version="1.0.0",
    description="Manages remote vehicle security triggers and accelerometer shock telemetry."
)

class SecurityTelemetry(BaseModel):
    vehicle_id: str = Field(..., description="Registered vehicle VIN or asset ID")
    shock_magnitude_g: float = Field(..., ge=0.0, description="G-force impact measured by accelerometer")
    glass_break_frequency_detected: bool = Field(False)
    ignition_status: str = Field(..., description="OFF, ACC, or RUN")

@app.post("/api/v1/security/trigger", status_code=status.HTTP_200_OK)
async def process_security_event(telemetry: SecurityTelemetry):
    threat_detected = telemetry.glass_break_frequency_detected or telemetry.shock_magnitude_g > 2.5
    
    action_response = "NORMAL"
    if threat_detected and telemetry.ignition_status != "RUN":
        action_response = "ACTIVATE_SIREN_AND_PUSH_NOTIFICATION"
        logger.warning(f"Security breach detected for vehicle {telemetry.vehicle_id}!")
    elif telemetry.ignition_status == "RUN" and not threat_detected:
        action_response = "ARMED_IN_MOTION"

    return {
        "vehicle_id": telemetry.vehicle_id,
        "threat_detected": threat_detected,
        "action_executed": action_response,
        "status": "Telemetry processed successfully"
    }