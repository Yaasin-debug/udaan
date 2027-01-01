import math
from typing import Optional
from ..schemas import SimulationInput, SimulationOutput, HourlyComparisonPoint


# Standard baseline reference parameters for the campus / building
BASELINE_SETPOINT_C = 21.5
BASELINE_LIGHTING_PCT = 95
BASELINE_START_HOUR = 7
BASELINE_END_HOUR = 21
CO2_KG_PER_KWH = 0.42


def _occupancy_curve(hour: int, start_hour: int, end_hour: int, is_weekend: bool) -> float:
    """Normalized occupancy factor (0.05..1.0) across a 24-hour campus cycle."""
    if is_weekend:
        if 9 <= hour <= 18:
            return 0.25 * math.sin(math.pi * (hour - 8) / 11) + 0.08
        return 0.04

    if hour < start_hour - 1 or hour > end_hour + 1:
        return 0.05
    if start_hour <= hour <= end_hour:
        span = max(1, end_hour - start_hour)
        phase = (hour - start_hour) / span
        # Bimodal university peak around 11:00 and 15:00
        morning_peak = math.exp(-((phase - 0.32) ** 2) / 0.06)
        afternoon_peak = 0.88 * math.exp(-((phase - 0.68) ** 2) / 0.07)
        return min(1.0, 0.22 + 0.72 * max(morning_peak, afternoon_peak))
    return 0.14


def _outdoor_temp_c(hour: int) -> float:
    """Diurnal outdoor temperature curve (°C) peaking around 15:00."""
    return 24.0 + 6.5 * math.sin(math.pi * (hour - 9) / 12.0)


def _solar_curve(hour: int, solar_capacity_kw: float) -> float:
    """Bell-shaped PV solar generation curve between 06:00 and 18:00."""
    if hour < 6 or hour > 18:
        return 0.0
    factor = math.sin(math.pi * (hour - 6) / 12.0) ** 1.4
    return round(solar_capacity_kw * 0.78 * factor, 2)


def run_energy_simulation(
    sim_input: SimulationInput,
    base_energy_kwh: float,
    max_occupancy: int,
    solar_capacity_kw: float,
    scope_label: str = "Entire Campus (7 Buildings)",
) -> SimulationOutput:
    """
    Compute a deterministic 24-hour energy & comfort projection comparing
    a standard unoptimized Baseline against the user's simulated HVAC,
    lighting, occupancy, schedule, and solar configuration.
    """
    hourly_base_unit = base_energy_kwh / 24.0
    hourly_profile: list[HourlyComparisonPoint] = []

    baseline_total = 0.0
    projected_total = 0.0
    solar_total = 0.0
    net_grid_total = 0.0
    peak_base = 0.0
    peak_proj = 0.0

    for hour in range(24):
        outdoor_t = _outdoor_temp_c(hour)
        base_occ_ratio = _occupancy_curve(hour, BASELINE_START_HOUR, BASELINE_END_HOUR, False)
        base_occ = int(round(max_occupancy * base_occ_ratio))

        # Baseline energy split: 46% HVAC, 28% Lighting, 26% Plug/IT base load
        base_temp_delta = abs(outdoor_t - BASELINE_SETPOINT_C)
        base_hvac = hourly_base_unit * 0.46 * (0.65 + 0.055 * base_temp_delta) * (0.7 + 0.3 * base_occ_ratio)
        base_lighting = hourly_base_unit * 0.28 * (BASELINE_LIGHTING_PCT / 100.0) * (
            1.0 if BASELINE_START_HOUR <= hour <= BASELINE_END_HOUR else 0.35
        )
        base_plug = hourly_base_unit * 0.26 * (0.45 + 0.55 * base_occ_ratio)
        baseline_kwh = round(base_hvac + base_lighting + base_plug, 2)

        # Projected scenario
        sim_occ_ratio = min(
            1.25,
            _occupancy_curve(
                hour,
                sim_input.schedule_start_hour,
                sim_input.schedule_end_hour,
                sim_input.is_weekend,
            )
            * sim_input.occupancy_multiplier,
        )
        sim_occ = int(round(max_occupancy * sim_occ_ratio))
        in_schedule = sim_input.schedule_start_hour <= hour <= sim_input.schedule_end_hour

        # Setback temperature outside operating hours or on weekends
        effective_setpoint = sim_input.hvac_setpoint_c
        if not in_schedule or (sim_input.is_weekend and sim_input.weekend_setback):
            effective_setpoint = min(27.0, sim_input.hvac_setpoint_c + 3.0)

        sim_temp_delta = max(0.0, outdoor_t - effective_setpoint) * 0.85 + abs(outdoor_t - effective_setpoint) * 0.25
        eco_factor = 0.82 if sim_input.hvac_eco_mode else 1.0
        # Raising cooling setpoint from 21.5°C saves ~6% HVAC per °C within comfort range
        setpoint_bonus = max(0.68, 1.0 - (effective_setpoint - BASELINE_SETPOINT_C) * 0.055)
        schedule_hvac_mult = 1.0 if in_schedule else 0.42

        proj_hvac = (
            hourly_base_unit
            * 0.46
            * (0.60 + 0.05 * sim_temp_delta)
            * (0.58 + 0.42 * min(1.2, sim_occ_ratio))
            * eco_factor
            * setpoint_bonus
            * schedule_hvac_mult
        )

        # Smart daylight/occupancy dimming reduces lighting energy dynamically
        light_ratio = sim_input.lighting_level_pct / 100.0
        if sim_input.smart_dimming:
            daylight_discount = 0.78 if 9 <= hour <= 16 else 1.0
            occ_light_factor = 0.22 + 0.78 * min(1.0, sim_occ_ratio * 1.15)
            effective_light = light_ratio * daylight_discount * occ_light_factor
        else:
            effective_light = light_ratio * (1.0 if in_schedule else 0.35)
        proj_lighting = hourly_base_unit * 0.28 * effective_light

        proj_plug = hourly_base_unit * 0.26 * (0.38 + 0.62 * min(1.25, sim_occ_ratio))
        projected_kwh = round(proj_hvac + proj_lighting + proj_plug, 2)

        solar_kwh = _solar_curve(hour, solar_capacity_kw) if sim_input.solar_offset_enabled else 0.0
        net_grid_kwh = round(max(0.0, projected_kwh - solar_kwh), 2)

        # Simulated indoor temperature resulting from setpoint & occupancy heat gain
        indoor_temp = round(
            effective_setpoint + (0.4 * sim_occ_ratio) + (0.25 if sim_input.hvac_eco_mode else 0.0),
            1,
        )

        baseline_total += baseline_kwh
        projected_total += projected_kwh
        solar_total += solar_kwh
        net_grid_total += net_grid_kwh
        peak_base = max(peak_base, baseline_kwh)
        peak_proj = max(peak_proj, net_grid_kwh)

        hourly_profile.append(
            HourlyComparisonPoint(
                hour=hour,
                label=f"{hour:02d}:00",
                baseline_kwh=baseline_kwh,
                projected_kwh=projected_kwh,
                solar_generation_kwh=solar_kwh,
                net_grid_kwh=net_grid_kwh,
                baseline_occupancy=base_occ,
                projected_occupancy=sim_occ,
                projected_temp_c=indoor_temp,
            )
        )

    energy_saved = round(baseline_total - net_grid_total, 2)
    savings_pct = round((energy_saved / baseline_total) * 100.0, 1) if baseline_total > 0 else 0.0
    co2_avoided = round(max(0.0, energy_saved) * CO2_KG_PER_KWH, 1)

    # Thermal & visual comfort score (0..100)
    temp_penalty = max(0.0, abs(sim_input.hvac_setpoint_c - 22.8) - 1.2) * 8.5
    light_penalty = max(0.0, 45 - sim_input.lighting_level_pct) * 0.55
    crowd_penalty = max(0.0, sim_input.occupancy_multiplier - 1.1) * 20.0
    comfort_score = round(max(40.0, min(99.0, 96.0 - temp_penalty - light_penalty - crowd_penalty)), 1)

    recommendations: list[str] = []
    if sim_input.hvac_setpoint_c < 21.0:
        recommendations.append("Raising HVAC cooling setpoint toward 23.0–24.0°C can reduce chiller demand by ~10–15%.")
    if not sim_input.smart_dimming:
        recommendations.append("Enable occupancy & daylight dimming to cut daytime perimeter lighting waste.")
    if not sim_input.solar_offset_enabled:
        recommendations.append("Enable rooftop solar PV offset to shave midday peak grid demand.")
    if sim_input.schedule_end_hour - sim_input.schedule_start_hour > 13:
        recommendations.append("Consider tighter after-hours HVAC setback schedules after 19:00 for unoccupied wings.")
    if not recommendations:
        recommendations.append("Optimal balance: high energy efficiency maintained while preserving occupant comfort.")

    return SimulationOutput(
        scenario_name=sim_input.name,
        scope_label=scope_label,
        baseline_total_kwh=round(baseline_total, 2),
        projected_total_kwh=round(projected_total, 2),
        net_grid_total_kwh=round(net_grid_total, 2),
        solar_total_kwh=round(solar_total, 2),
        energy_saved_kwh=energy_saved,
        savings_pct=savings_pct,
        co2_avoided_kg=co2_avoided,
        comfort_score=comfort_score,
        peak_demand_baseline_kw=round(peak_base, 2),
        peak_demand_projected_kw=round(peak_proj, 2),
        recommendations=recommendations,
        hourly_profile=hourly_profile,
    )
