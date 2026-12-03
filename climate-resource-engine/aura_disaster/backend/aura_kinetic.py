"""
Aura Disaster Kinetic Energy Harvesting & Caribbean Microgrid Engine API
Framework: FastAPI | Validation: Pydantic v2
"""
from fastapi import FastAPI, status
from pydantic import BaseModel, Field
import logging

logger = logging.getLogger("aura_disaster")

app = FastAPI(
    title="Aura Disaster Energy Engine",
    version="3.2.0",
    description=(
        "Models hurricane wind tracking, storm-hardened turbine harvesting, "
        "storm-surge hydrokinetic generation, and islanded microgrid support."
    ),
)


class MicrogridConfig(BaseModel):
    community_id: str = Field(default="JM-PORTLAND-01")
    critical_load_kw: float = Field(default=85.0, gt=0.0, description="Shelters, water pumps, clinics")
    non_critical_load_kw: float = Field(default=65.0, ge=0.0, description="Residential/commercial")
    battery_capacity_kwh: float = Field(default=300.0, gt=0.0)
    battery_soc_pct: float = Field(default=60.0, ge=0.0, le=100.0)


class HurricaneWindSpec(BaseModel):
    active_turbines: int = Field(default=24, ge=0)
    swept_area_m2: float = Field(default=6.0, gt=0.0)
    cp: float = Field(default=0.28, gt=0.0, lt=0.60)
    rated_kw_per_turbine: float = Field(default=10.0, gt=0.0)
    cut_in_ms: float = Field(default=3.5, gt=0.0)
    # Above storm_derate_start_ms, blades furl/pitch to cap structural load while harvesting
    storm_derate_start_ms: float = Field(default=25.0, gt=0.0)
    # Above survival_limit_ms, extreme gusts force protective feather/brake mode
    survival_limit_ms: float = Field(default=75.0, gt=0.0)
    # Safe continuous output fraction during high-wind furling/derating (e.g., 0.75 = 75%)
    derated_output_factor: float = Field(default=0.75, gt=0.0, le=1.0)
    storm_tracking_active: bool = Field(default=True)
    yaw_ups_backup_active: bool = Field(default=True)


class SurgeTurbineSpec(BaseModel):
    active_turbines: int = Field(default=10, ge=0)
    swept_area_m2: float = Field(default=4.5, gt=0.0)
    cp: float = Field(default=0.35, gt=0.0, lt=0.60)
    rated_kw_per_turbine: float = Field(default=15.0, gt=0.0)


class StormTelemetry(BaseModel):
    storm_id: str = Field(..., description="Unique meteorological event identifier")
    category_label: str = Field(default="Category 5", description="e.g. Category 1-5 or Tropical Storm")
    wind_speed_ms: float = Field(..., ge=0.0, description="Sustained/gust wind speed in m/s (~70 m/s = Cat 5)")
    air_density_kg_m3: float = Field(default=1.18, gt=0.5, lt=1.5)
    wave_height_meters: float = Field(..., ge=0.0)
    surge_velocity_ms: float = Field(..., ge=0.0)
    water_density_kg_m3: float = Field(default=1025.0, gt=900.0, lt=1100.0)
    wind_turbines: HurricaneWindSpec = Field(default_factory=HurricaneWindSpec)
    surge_turbines: SurgeTurbineSpec = Field(default_factory=SurgeTurbineSpec)
    microgrid: MicrogridConfig = Field(default_factory=MicrogridConfig)


def calc_hurricane_wind_kw(telemetry: StormTelemetry) -> tuple[float, str, float]:
    """
    Returns (total_wind_kw, operating_state, structural_load_factor).
    Models standard power curve, storm-furling/derated harvesting in high winds,
    and protective feathering above survival_limit_ms or if yaw/tracking fails.
    """
    spec = telemetry.wind_turbines
    v = telemetry.wind_speed_ms

    if spec.active_turbines == 0 or v < spec.cut_in_ms:
        return 0.0, "idle_below_cut_in", 0.0

    # If grid fails and yaw UPS is down during shifting hurricane winds, drop to safe feather mode
    if not spec.yaw_ups_backup_active and v >= spec.storm_derate_start_ms:
        return 0.0, "safe_feather_no_yaw_backup", 0.25

    if v > spec.survival_limit_ms:
        return 0.0, "extreme_gust_feather_lock", 0.35

    if v <= spec.storm_derate_start_ms:
        raw_kw_each = (
            0.5
            * telemetry.air_density_kg_m3
            * spec.swept_area_m2
            * (v**3)
            * spec.cp
        ) / 1000.0
        effective_kw_each = min(raw_kw_each, spec.rated_kw_per_turbine)
        load_factor = round(effective_kw_each / spec.rated_kw_per_turbine, 2)
        return effective_kw_each * spec.active_turbines, "normal_generation", load_factor

    # Storm-harvesting regime: blades furl/pitch to shed drag while harvesting steady power
    tracking_bonus = 1.0 if spec.storm_tracking_active else 0.85
    harvest_kw_each = spec.rated_kw_per_turbine * spec.derated_output_factor * tracking_bonus
    load_factor = round(spec.derated_output_factor, 2)
    return harvest_kw_each * spec.active_turbines, "storm_furled_harvesting", load_factor


def calc_surge_power_kw(telemetry: StormTelemetry) -> float:
    spec = telemetry.surge_turbines
    v = telemetry.surge_velocity_ms
    if spec.active_turbines == 0 or v <= 0.0:
        return 0.0

    raw_kw_each = (
        0.5
        * telemetry.water_density_kg_m3
        * spec.swept_area_m2
        * (v**3)
        * spec.cp
    ) / 1000.0
    effective_kw_each = min(raw_kw_each, spec.rated_kw_per_turbine)
    return effective_kw_each * spec.active_turbines


@app.post("/api/v1/aura/harvest-estimate", status_code=status.HTTP_200_OK)
async def estimate_disaster_energy(telemetry: StormTelemetry):
    wind_kw, wind_state, load_factor = calc_hurricane_wind_kw(telemetry)
    surge_kw = calc_surge_power_kw(telemetry)
    total_gen_kw = wind_kw + surge_kw

    mg = telemetry.microgrid
    stored_kwh = mg.battery_capacity_kwh * (mg.battery_soc_pct / 100.0)
    total_unrestricted_load_kw = mg.critical_load_kw + mg.non_critical_load_kw

    if total_gen_kw >= total_unrestricted_load_kw:
        served_load_kw = total_unrestricted_load_kw
        surplus_to_battery_kw = total_gen_kw - served_load_kw
        autonomy_hours = 999.0
        grid_status = "Islanded Full Microgrid + Battery Charging"
    elif total_gen_kw >= mg.critical_load_kw:
        served_load_kw = mg.critical_load_kw
        surplus_to_battery_kw = total_gen_kw - served_load_kw
        autonomy_hours = 999.0
        grid_status = "Islanded Critical Priority (Non-Critical Shed)"
    else:
        served_load_kw = mg.critical_load_kw
        surplus_to_battery_kw = 0.0
        deficit_kw = mg.critical_load_kw - total_gen_kw
        autonomy_hours = round(stored_kwh / deficit_kw, 1) if deficit_kw > 0 else 0.0
        grid_status = "Islanded Battery Assist (Critical Loads Only)"

    logger.info(
        f"Storm {telemetry.storm_id} ({telemetry.category_label}): "
        f"wind={wind_kw:.1f}kW [{wind_state}], surge={surge_kw:.1f}kW, status={grid_status}"
    )

    return {
        "storm_id": telemetry.storm_id,
        "category_label": telemetry.category_label,
        "community_id": mg.community_id,
        "wind_speed_ms": telemetry.wind_speed_ms,
        "wind_turbine_state": wind_state,
        "structural_load_factor": load_factor,
        "wind_generation_kw": round(wind_kw, 2),
        "surge_generation_kw": round(surge_kw, 2),
        "instantaneous_generation_kw": round(total_gen_kw, 2),
        "critical_load_kw": mg.critical_load_kw,
        "served_load_kw": round(served_load_kw, 2),
        "surplus_charging_kw": round(surplus_to_battery_kw, 2),
        "stored_battery_kwh": round(stored_kwh, 1),
        "critical_autonomy_hours": autonomy_hours,
        "grid_status": grid_status,
    }
