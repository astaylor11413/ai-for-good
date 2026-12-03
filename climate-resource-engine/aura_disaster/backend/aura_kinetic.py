"""
Aura Disaster Kinetic Energy Harvesting & Caribbean Microgrid Engine API
Framework: FastAPI | Validation: Pydantic v2
"""
import logging
from typing import List

from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field

logger = logging.getLogger("aura_disaster")

app = FastAPI(
    title="Aura Disaster Energy Engine",
    version="3.4.0",
    description=(
        "Models hurricane wind tracking, storm-furled harvesting, storm-surge "
        "hydrokinetic generation, battery storage dynamics, multi-step storm "
        "tracks, and inter-community blackout power routing."
    ),
)


# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------

class MicrogridConfig(BaseModel):
    community_id: str = Field(default="JM-PORTLAND-01")
    critical_load_kw: float = Field(
        default=85.0, gt=0.0, description="Shelters, water pumps, clinics"
    )
    non_critical_load_kw: float = Field(
        default=65.0, ge=0.0, description="Residential/commercial"
    )
    battery_capacity_kwh: float = Field(default=300.0, gt=0.0)
    battery_soc_pct: float = Field(default=60.0, ge=0.0, le=100.0)
    min_reserve_soc_pct: float = Field(
        default=15.0, ge=0.0, le=50.0, description="Protected reserve floor (%)"
    )
    round_trip_efficiency: float = Field(default=0.90, gt=0.5, le=1.0)


class HurricaneWindSpec(BaseModel):
    active_turbines: int = Field(default=24, ge=0)
    swept_area_m2: float = Field(default=6.0, gt=0.0)
    cp: float = Field(default=0.28, gt=0.0, lt=0.60)
    rated_kw_per_turbine: float = Field(default=10.0, gt=0.0)
    cut_in_ms: float = Field(default=3.5, gt=0.0)
    storm_derate_start_ms: float = Field(
        default=25.0,
        gt=0.0,
        description="Wind speed (m/s) where blades furl/pitch to cap structural load",
    )
    survival_limit_ms: float = Field(
        default=75.0,
        gt=0.0,
        description="Extreme wind ceiling (m/s) above which protective feather lock triggers",
    )
    derated_output_factor: float = Field(
        default=0.75,
        gt=0.0,
        le=1.0,
        description="Safe continuous output fraction during storm-furled operation",
    )
    storm_tracking_active: bool = Field(default=True)
    yaw_ups_backup_active: bool = Field(default=True)


class SurgeTurbineSpec(BaseModel):
    active_turbines: int = Field(default=10, ge=0)
    swept_area_m2: float = Field(default=4.5, gt=0.0)
    cp: float = Field(default=0.35, gt=0.0, lt=0.60)
    rated_kw_per_turbine: float = Field(default=15.0, gt=0.0)


class StormTelemetry(BaseModel):
    storm_id: str = Field(..., description="Unique meteorological event identifier")
    category_label: str = Field(
        default="Category 5", description="e.g. Tropical Storm or Category 1-5"
    )
    wind_speed_ms: float = Field(..., ge=0.0, description="Wind speed in m/s")
    air_density_kg_m3: float = Field(default=1.18, gt=0.5, lt=1.5)
    wave_height_meters: float = Field(..., ge=0.0)
    surge_velocity_ms: float = Field(..., ge=0.0)
    water_density_kg_m3: float = Field(default=1025.0, gt=900.0, lt=1100.0)
    wind_turbines: HurricaneWindSpec = Field(default_factory=HurricaneWindSpec)
    surge_turbines: SurgeTurbineSpec = Field(default_factory=SurgeTurbineSpec)
    microgrid: MicrogridConfig = Field(default_factory=MicrogridConfig)


class StormTrackStep(BaseModel):
    hour_offset: int = Field(..., ge=0, description="Hours from simulation start")
    category_label: str = Field(default="Category 1")
    wind_speed_ms: float = Field(..., ge=0.0)
    wave_height_meters: float = Field(..., ge=0.0)
    surge_velocity_ms: float = Field(..., ge=0.0)


class TrackSimulationRequest(BaseModel):
    storm_id: str = Field(default="AL09-JAMAICA-CAT5")
    step_hours: float = Field(default=3.0, gt=0.0, le=24.0)
    air_density_kg_m3: float = Field(default=1.18, gt=0.5, lt=1.5)
    water_density_kg_m3: float = Field(default=1025.0, gt=900.0, lt=1100.0)
    wind_turbines: HurricaneWindSpec = Field(default_factory=HurricaneWindSpec)
    surge_turbines: SurgeTurbineSpec = Field(default_factory=SurgeTurbineSpec)
    microgrid: MicrogridConfig = Field(default_factory=MicrogridConfig)
    track: List[StormTrackStep] = Field(..., min_length=1)


class CommunityNode(BaseModel):
    community_id: str
    name: str
    lat: float
    lon: float
    priority_tier: int = Field(
        default=1, ge=1, le=5, description="1 = highest priority (shelters/hospitals/water)"
    )
    grid_outage: bool = Field(default=True)
    critical_load_kw: float = Field(default=85.0, gt=0.0)
    non_critical_load_kw: float = Field(default=65.0, ge=0.0)
    battery_capacity_kwh: float = Field(default=300.0, gt=0.0)
    battery_soc_pct: float = Field(default=60.0, ge=0.0, le=100.0)
    min_reserve_soc_pct: float = Field(default=15.0, ge=0.0, le=50.0)
    share_above_soc_pct: float = Field(default=50.0, ge=20.0, le=95.0)
    max_tie_line_kw: float = Field(default=120.0, ge=0.0)
    local_wind_kw: float = Field(default=0.0, ge=0.0)
    local_surge_kw: float = Field(default=0.0, ge=0.0)


class BlackoutDispatchRequest(BaseModel):
    storm_id: str = Field(default="AL09-JAMAICA-CAT5")
    step_hours: float = Field(default=3.0, gt=0.0, le=24.0)
    round_trip_efficiency: float = Field(default=0.90, gt=0.5, le=1.0)
    line_loss_pct: float = Field(default=6.0, ge=0.0, le=40.0)
    communities: List[CommunityNode] = Field(..., min_length=1)


# ---------------------------------------------------------------------------
# Physics & Simulation Helpers
# ---------------------------------------------------------------------------

def calc_hurricane_wind_kw(telemetry: StormTelemetry) -> tuple[float, str, float]:
    """
    Returns (total_wind_kw, operating_state, structural_load_factor).
    Models normal power generation, storm-furled derated harvesting in high winds,
    and protective feathering above survival_limit_ms or if yaw/tracking fails.
    """
    spec = telemetry.wind_turbines
    v = telemetry.wind_speed_ms

    if spec.active_turbines == 0 or v < spec.cut_in_ms:
        return 0.0, "idle_below_cut_in", 0.0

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

    tracking_bonus = 1.0 if spec.storm_tracking_active else 0.85
    harvest_kw_each = (
        spec.rated_kw_per_turbine * spec.derated_output_factor * tracking_bonus
    )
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


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------

@app.post("/api/v1/aura/harvest-estimate", status_code=status.HTTP_200_OK)
async def estimate_disaster_energy(telemetry: StormTelemetry):
    wind_kw, wind_state, load_factor = calc_hurricane_wind_kw(telemetry)
    surge_kw = calc_surge_power_kw(telemetry)
    total_gen_kw = wind_kw + surge_kw

    mg = telemetry.microgrid
    stored_kwh = mg.battery_capacity_kwh * (mg.battery_soc_pct / 100.0)
    reserve_kwh = mg.battery_capacity_kwh * (mg.min_reserve_soc_pct / 100.0)
    usable_kwh = max(0.0, stored_kwh - reserve_kwh) * mg.round_trip_efficiency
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
        autonomy_hours = round(usable_kwh / deficit_kw, 1) if deficit_kw > 0 else 0.0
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
        "usable_reserve_kwh": round(usable_kwh, 1),
        "critical_autonomy_hours": autonomy_hours,
        "grid_status": grid_status,
    }


@app.get("/api/v1/aura/compare-wind-regimes", status_code=status.HTTP_200_OK)
async def compare_wind_regimes(
    min_wind_ms: float = Query(default=10.0, ge=0.0, le=100.0),
    max_wind_ms: float = Query(default=75.0, ge=1.0, le=120.0),
    step_ms: float = Query(default=5.0, gt=0.5, le=25.0),
    standard_cut_out_ms: float = Query(default=25.0, gt=0.0),
    active_turbines: int = Query(default=24, ge=1),
    swept_area_m2: float = Query(default=6.0, gt=0.0),
    cp: float = Query(default=0.28, gt=0.0, lt=0.60),
    rated_kw_per_turbine: float = Query(default=10.0, gt=0.0),
    storm_derate_start_ms: float = Query(default=25.0, gt=0.0),
    survival_limit_ms: float = Query(default=75.0, gt=0.0),
    derated_output_factor: float = Query(default=0.75, gt=0.0, le=1.0),
    air_density_kg_m3: float = Query(default=1.18, gt=0.5, lt=1.5),
    critical_load_kw: float = Query(default=85.0, gt=0.0),
    surge_kw: float = Query(default=75.0, ge=0.0),
):
    if max_wind_ms < min_wind_ms:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="max_wind_ms must be greater than or equal to min_wind_ms",
        )

    series = []
    current_v = min_wind_ms
    while current_v <= max_wind_ms + 1e-9:
        v = round(current_v, 2)

        if v < 3.5 or v > standard_cut_out_ms:
            std_wind_kw = 0.0
            std_state = "cut_out_shutdown" if v > standard_cut_out_ms else "idle"
        else:
            raw_std = (0.5 * air_density_kg_m3 * swept_area_m2 * (v**3) * cp) / 1000.0
            std_wind_kw = min(raw_std, rated_kw_per_turbine) * active_turbines
            std_state = "generating"

        if v < 3.5:
            aura_wind_kw = 0.0
            aura_state = "idle"
        elif v > survival_limit_ms:
            aura_wind_kw = 0.0
            aura_state = "survival_feather_lock"
        elif v <= storm_derate_start_ms:
            raw_aura = (0.5 * air_density_kg_m3 * swept_area_m2 * (v**3) * cp) / 1000.0
            aura_wind_kw = min(raw_aura, rated_kw_per_turbine) * active_turbines
            aura_state = "normal_generation"
        else:
            aura_wind_kw = (
                rated_kw_per_turbine * derated_output_factor * active_turbines
            )
            aura_state = "storm_furled_harvesting"

        std_total_kw = std_wind_kw + surge_kw
        aura_total_kw = aura_wind_kw + surge_kw

        series.append(
            {
                "wind_speed_ms": v,
                "wind_speed_mph": round(v * 2.23694, 1),
                "standard_wind_kw": round(std_wind_kw, 2),
                "standard_state": std_state,
                "aura_wind_kw": round(aura_wind_kw, 2),
                "aura_state": aura_state,
                "standard_total_kw": round(std_total_kw, 2),
                "aura_total_kw": round(aura_total_kw, 2),
                "aura_covers_critical_load": aura_total_kw >= critical_load_kw,
                "standard_covers_critical_load": std_total_kw >= critical_load_kw,
            }
        )
        current_v += step_ms

    return {
        "critical_load_kw": critical_load_kw,
        "surge_kw": surge_kw,
        "points": series,
    }


@app.post("/api/v1/aura/simulate-track", status_code=status.HTTP_200_OK)
async def simulate_hurricane_track(req: TrackSimulationRequest):
    mg = req.microgrid
    stored_kwh = mg.battery_capacity_kwh * (mg.battery_soc_pct / 100.0)
    reserve_kwh = mg.battery_capacity_kwh * (mg.min_reserve_soc_pct / 100.0)
    total_unrestricted_load_kw = mg.critical_load_kw + mg.non_critical_load_kw

    results = []
    for step in req.track:
        current_soc = round((stored_kwh / mg.battery_capacity_kwh) * 100.0, 2)
        step_telemetry = StormTelemetry(
            storm_id=req.storm_id,
            category_label=step.category_label,
            wind_speed_ms=step.wind_speed_ms,
            air_density_kg_m3=req.air_density_kg_m3,
            wave_height_meters=step.wave_height_meters,
            surge_velocity_ms=step.surge_velocity_ms,
            water_density_kg_m3=req.water_density_kg_m3,
            wind_turbines=req.wind_turbines,
            surge_turbines=req.surge_turbines,
            microgrid=MicrogridConfig(
                community_id=mg.community_id,
                critical_load_kw=mg.critical_load_kw,
                non_critical_load_kw=mg.non_critical_load_kw,
                battery_capacity_kwh=mg.battery_capacity_kwh,
                battery_soc_pct=current_soc,
                min_reserve_soc_pct=mg.min_reserve_soc_pct,
                round_trip_efficiency=mg.round_trip_efficiency,
            ),
        )

        wind_kw, wind_state, load_factor = calc_hurricane_wind_kw(step_telemetry)
        surge_kw = calc_surge_power_kw(step_telemetry)
        total_gen_kw = wind_kw + surge_kw

        if total_gen_kw >= total_unrestricted_load_kw:
            served_load_kw = total_unrestricted_load_kw
            surplus_kw = total_gen_kw - served_load_kw
            headroom_kwh = max(0.0, mg.battery_capacity_kwh - stored_kwh)
            added_kwh = min(
                headroom_kwh, surplus_kw * req.step_hours * mg.round_trip_efficiency
            )
            stored_kwh += added_kwh
            critical_blackout = False
            grid_status = "Islanded Full Microgrid + Battery Charging"
        elif total_gen_kw >= mg.critical_load_kw:
            served_load_kw = mg.critical_load_kw
            surplus_kw = total_gen_kw - served_load_kw
            headroom_kwh = max(0.0, mg.battery_capacity_kwh - stored_kwh)
            added_kwh = min(
                headroom_kwh, surplus_kw * req.step_hours * mg.round_trip_efficiency
            )
            stored_kwh += added_kwh
            critical_blackout = False
            grid_status = "Islanded Critical Priority (Non-Critical Shed)"
        else:
            shortfall_kw = mg.critical_load_kw - total_gen_kw
            available_kwh = max(0.0, stored_kwh - reserve_kwh) * mg.round_trip_efficiency
            needed_kwh = shortfall_kw * req.step_hours
            drawn_kwh = min(available_kwh, needed_kwh)
            stored_kwh -= drawn_kwh / mg.round_trip_efficiency
            covered_kw = drawn_kwh / req.step_hours
            served_load_kw = total_gen_kw + covered_kw
            critical_blackout = (total_gen_kw + covered_kw) < (mg.critical_load_kw - 1e-6)
            grid_status = (
                "Islanded Battery Assist (Critical Loads Only)"
                if not critical_blackout
                else "Reserve Floor Reached — Critical Load Deficit"
            )

        soc_after_pct = round((stored_kwh / mg.battery_capacity_kwh) * 100.0, 1)
        results.append(
            {
                "hour_offset": step.hour_offset,
                "category_label": step.category_label,
                "wind_speed_ms": step.wind_speed_ms,
                "surge_velocity_ms": step.surge_velocity_ms,
                "wind_turbine_state": wind_state,
                "structural_load_factor": load_factor,
                "wind_generation_kw": round(wind_kw, 2),
                "surge_generation_kw": round(surge_kw, 2),
                "total_generation_kw": round(total_gen_kw, 2),
                "served_load_kw": round(served_load_kw, 2),
                "battery_soc_pct": soc_after_pct,
                "stored_battery_kwh": round(stored_kwh, 1),
                "critical_blackout": critical_blackout,
                "grid_status": grid_status,
            }
        )

    return {
        "storm_id": req.storm_id,
        "community_id": mg.community_id,
        "step_hours": req.step_hours,
        "final_battery_soc_pct": results[-1]["battery_soc_pct"],
        "any_critical_blackout": any(r["critical_blackout"] for r in results),
        "timeline": results,
    }


@app.post("/api/v1/aura/dispatch-blackout", status_code=status.HTTP_200_OK)
async def dispatch_blackout_energy(req: BlackoutDispatchRequest):
    loss_factor = 1.0 - (req.line_loss_pct / 100.0)
    node_states = {}
    donors = []
    recipients = []

    for c in req.communities:
        gen_kw = c.local_wind_kw + c.local_surge_kw
        stored_kwh = c.battery_capacity_kwh * (c.battery_soc_pct / 100.0)
        reserve_kwh = c.battery_capacity_kwh * (c.min_reserve_soc_pct / 100.0)
        share_floor_kwh = c.battery_capacity_kwh * (c.share_above_soc_pct / 100.0)

        if gen_kw >= c.critical_load_kw:
            critical_covered = True
            remaining_gen_kw = gen_kw - c.critical_load_kw
            non_crit_served_kw = min(remaining_gen_kw, c.non_critical_load_kw)
            surplus_gen_kw = max(0.0, remaining_gen_kw - non_crit_served_kw)
            headroom_kwh = max(0.0, c.battery_capacity_kwh - stored_kwh)
            added_kwh = min(
                headroom_kwh, surplus_gen_kw * req.step_hours * req.round_trip_efficiency
            )
            stored_kwh += added_kwh
            exportable_kw = min(
                c.max_tie_line_kw,
                surplus_gen_kw + max(0.0, (stored_kwh - share_floor_kwh) / req.step_hours),
            )
            deficit_kw = 0.0
        else:
            non_crit_served_kw = 0.0
            shortfall_kw = c.critical_load_kw - gen_kw
            available_battery_kwh = max(0.0, stored_kwh - reserve_kwh)
            max_discharge_kwh = available_battery_kwh * req.round_trip_efficiency
            needed_kwh = shortfall_kw * req.step_hours
            drawn_kwh = min(max_discharge_kwh, needed_kwh)
            stored_kwh -= drawn_kwh / req.round_trip_efficiency
            covered_shortfall_kw = drawn_kwh / req.step_hours
            critical_covered = (gen_kw + covered_shortfall_kw) >= (
                c.critical_load_kw - 1e-6
            )
            deficit_kw = max(0.0, shortfall_kw - covered_shortfall_kw)
            exportable_kw = 0.0

        node_states[c.community_id] = {
            "community_id": c.community_id,
            "name": c.name,
            "lat": c.lat,
            "lon": c.lon,
            "priority_tier": c.priority_tier,
            "grid_outage": c.grid_outage,
            "local_generation_kw": round(gen_kw, 2),
            "critical_load_kw": c.critical_load_kw,
            "non_critical_served_kw": round(non_crit_served_kw, 2),
            "imported_kw": 0.0,
            "exported_kw": 0.0,
            "deficit_kw": round(deficit_kw, 2),
            "critical_covered": critical_covered,
            "stored_kwh": stored_kwh,
            "battery_capacity_kwh": c.battery_capacity_kwh,
            "reserve_kwh": reserve_kwh,
            "exportable_kw": round(exportable_kw, 2),
        }

        if exportable_kw > 0.5:
            donors.append(c.community_id)
        if deficit_kw > 0.5 or not critical_covered:
            recipients.append(c.community_id)

    recipients.sort(
        key=lambda cid: (node_states[cid]["priority_tier"], -node_states[cid]["deficit_kw"])
    )
    donors.sort(key=lambda cid: -node_states[cid]["exportable_kw"])

    transfers = []
    for rec_id in recipients:
        rec = node_states[rec_id]
        needed_at_node_kw = rec["deficit_kw"]
        if needed_at_node_kw <= 0:
            continue

        for don_id in donors:
            don = node_states[don_id]
            available_export_kw = don["exportable_kw"] - don["exported_kw"]
            if available_export_kw <= 0 or loss_factor <= 0:
                continue

            send_kw = min(available_export_kw, needed_at_node_kw / loss_factor)
            donor_usable_kwh = max(0.0, don["stored_kwh"] - don["reserve_kwh"])
            actual_send_kwh = min(donor_usable_kwh, send_kw * req.step_hours)
            if actual_send_kwh <= 0:
                continue

            actual_send_kw = actual_send_kwh / req.step_hours
            actual_delivered_kw = actual_send_kw * loss_factor
            actual_delivered_kwh = actual_delivered_kw * req.step_hours

            don["stored_kwh"] -= actual_send_kwh
            don["exported_kw"] += actual_send_kw
            rec["stored_kwh"] = min(
                rec["battery_capacity_kwh"], rec["stored_kwh"] + actual_delivered_kwh
            )
            rec["imported_kw"] += actual_delivered_kw
            rec["deficit_kw"] = max(0.0, rec["deficit_kw"] - actual_delivered_kw)
            rec["critical_covered"] = rec["deficit_kw"] <= 1e-3
            needed_at_node_kw = rec["deficit_kw"]

            transfers.append(
                {
                    "from_community_id": don_id,
                    "from_name": don["name"],
                    "from_coords": [don["lon"], don["lat"]],
                    "to_community_id": rec_id,
                    "to_name": rec["name"],
                    "to_coords": [rec["lon"], rec["lat"]],
                    "dispatched_kw": round(actual_send_kw, 2),
                    "delivered_kw": round(actual_delivered_kw, 2),
                    "delivered_kwh": round(actual_delivered_kwh, 2),
                    "line_loss_pct": req.line_loss_pct,
                }
            )

            if needed_at_node_kw <= 1e-3:
                break

    final_nodes = []
    for cid, st_node in node_states.items():
        soc_pct = round((st_node["stored_kwh"] / st_node["battery_capacity_kwh"]) * 100.0, 1)
        final_nodes.append(
            {
                "community_id": cid,
                "name": st_node["name"],
                "lat": st_node["lat"],
                "lon": st_node["lon"],
                "priority_tier": st_node["priority_tier"],
                "grid_outage": st_node["grid_outage"],
                "local_generation_kw": st_node["local_generation_kw"],
                "imported_kw": round(st_node["imported_kw"], 2),
                "exported_kw": round(st_node["exported_kw"], 2),
                "remaining_deficit_kw": round(st_node["deficit_kw"], 2),
                "critical_covered": st_node["critical_covered"],
                "battery_soc_pct": soc_pct,
                "stored_battery_kwh": round(st_node["stored_kwh"], 1),
            }
        )

    return {
        "storm_id": req.storm_id,
        "step_hours": req.step_hours,
        "transfers": transfers,
        "communities": final_nodes,
    }
