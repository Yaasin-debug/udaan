import { HourlyComparisonPoint, SimulationInput, SimulationOutput } from "../types/campus";

const BASELINE_SETPOINT_C = 21.5;
const BASELINE_LIGHTING_PCT = 95;
const BASELINE_START_HOUR = 7;
const BASELINE_END_HOUR = 21;
const CO2_KG_PER_KWH = 0.42;

function occupancyCurve(hour: number, startHour: number, endHour: number, isWeekend: boolean): number {
  if (isWeekend) {
    if (hour >= 9 && hour <= 18) {
      return 0.25 * Math.sin((Math.PI * (hour - 8)) / 11) + 0.08;
    }
    return 0.04;
  }
  if (hour < startHour - 1 || hour > endHour + 1) return 0.05;
  if (hour >= startHour && hour <= endHour) {
    const span = Math.max(1, endHour - startHour);
    const phase = (hour - startHour) / span;
    const morningPeak = Math.exp(-((phase - 0.32) ** 2) / 0.06);
    const afternoonPeak = 0.88 * Math.exp(-((phase - 0.68) ** 2) / 0.07);
    return Math.min(1.0, 0.22 + 0.72 * Math.max(morningPeak, afternoonPeak));
  }
  return 0.14;
}

function outdoorTempC(hour: number): number {
  return 24.0 + 6.5 * Math.sin((Math.PI * (hour - 9)) / 12.0);
}

function solarCurve(hour: number, solarCapacityKw: number): number {
  if (hour < 6 || hour > 18) return 0;
  const factor = Math.sin((Math.PI * (hour - 6)) / 12.0) ** 1.4;
  return Number((solarCapacityKw * 0.78 * factor).toFixed(2));
}

export function runEnergySimulationLocal(
  simInput: SimulationInput,
  baseEnergyKwh: number,
  maxOccupancy: number,
  solarCapacityKw: number,
  scopeLabel: string
): SimulationOutput {
  const hourlyBaseUnit = baseEnergyKwh / 24.0;
  const hourlyProfile: HourlyComparisonPoint[] = [];

  let baselineTotal = 0;
  let projectedTotal = 0;
  let solarTotal = 0;
  let netGridTotal = 0;
  let peakBase = 0;
  let peakProj = 0;

  for (let hour = 0; hour < 24; hour++) {
    const outdoorT = outdoorTempC(hour);
    const baseOccRatio = occupancyCurve(hour, BASELINE_START_HOUR, BASELINE_END_HOUR, false);
    const baseOcc = Math.round(maxOccupancy * baseOccRatio);

    const baseTempDelta = Math.abs(outdoorT - BASELINE_SETPOINT_C);
    const baseHvac =
      hourlyBaseUnit * 0.46 * (0.65 + 0.055 * baseTempDelta) * (0.7 + 0.3 * baseOccRatio);
    const baseLighting =
      hourlyBaseUnit *
      0.28 *
      (BASELINE_LIGHTING_PCT / 100) *
      (hour >= BASELINE_START_HOUR && hour <= BASELINE_END_HOUR ? 1.0 : 0.35);
    const basePlug = hourlyBaseUnit * 0.26 * (0.45 + 0.55 * baseOccRatio);
    const baselineKwh = Number((baseHvac + baseLighting + basePlug).toFixed(2));

    const simOccRatio = Math.min(
      1.25,
      occupancyCurve(hour, simInput.schedule_start_hour, simInput.schedule_end_hour, simInput.is_weekend) *
        simInput.occupancy_multiplier
    );
    const simOcc = Math.round(maxOccupancy * simOccRatio);
    const inSchedule = hour >= simInput.schedule_start_hour && hour <= simInput.schedule_end_hour;

    let effectiveSetpoint = simInput.hvac_setpoint_c;
    if (!inSchedule || (simInput.is_weekend && simInput.weekend_setback)) {
      effectiveSetpoint = Math.min(27.0, simInput.hvac_setpoint_c + 3.0);
    }

    const simTempDelta =
      Math.max(0, outdoorT - effectiveSetpoint) * 0.85 + Math.abs(outdoorT - effectiveSetpoint) * 0.25;
    const ecoFactor = simInput.hvac_eco_mode ? 0.82 : 1.0;
    const setpointBonus = Math.max(0.68, 1.0 - (effectiveSetpoint - BASELINE_SETPOINT_C) * 0.055);
    const scheduleHvacMult = inSchedule ? 1.0 : 0.42;

    const projHvac =
      hourlyBaseUnit *
      0.46 *
      (0.6 + 0.05 * simTempDelta) *
      (0.58 + 0.42 * Math.min(1.2, simOccRatio)) *
      ecoFactor *
      setpointBonus *
      scheduleHvacMult;

    const lightRatio = simInput.lighting_level_pct / 100;
    const effectiveLight = simInput.smart_dimming
      ? lightRatio * (hour >= 9 && hour <= 16 ? 0.78 : 1.0) * (0.22 + 0.78 * Math.min(1.0, simOccRatio * 1.15))
      : lightRatio * (inSchedule ? 1.0 : 0.35);
    const projLighting = hourlyBaseUnit * 0.28 * effectiveLight;
    const projPlug = hourlyBaseUnit * 0.26 * (0.38 + 0.62 * Math.min(1.25, simOccRatio));
    const projectedKwh = Number((projHvac + projLighting + projPlug).toFixed(2));

    const solarKwh = simInput.solar_offset_enabled ? solarCurve(hour, solarCapacityKw) : 0;
    const netGridKwh = Number(Math.max(0, projectedKwh - solarKwh).toFixed(2));
    const indoorTemp = Number(
      (effectiveSetpoint + 0.4 * simOccRatio + (simInput.hvac_eco_mode ? 0.25 : 0)).toFixed(1)
    );

    baselineTotal += baselineKwh;
    projectedTotal += projectedKwh;
    solarTotal += solarKwh;
    netGridTotal += netGridKwh;
    peakBase = Math.max(peakBase, baselineKwh);
    peakProj = Math.max(peakProj, netGridKwh);

    hourlyProfile.push({
      hour,
      label: `${String(hour).padStart(2, "0")}:00`,
      baseline_kwh: baselineKwh,
      projected_kwh: projectedKwh,
      solar_generation_kwh: solarKwh,
      net_grid_kwh: netGridKwh,
      baseline_occupancy: baseOcc,
      projected_occupancy: simOcc,
      projected_temp_c: indoorTemp,
    });
  }

  const energySaved = Number((baselineTotal - netGridTotal).toFixed(2));
  const savingsPct = baselineTotal > 0 ? Number(((energySaved / baselineTotal) * 100).toFixed(1)) : 0;
  const co2Avoided = Number((Math.max(0, energySaved) * CO2_KG_PER_KWH).toFixed(1));

  const tempPenalty = Math.max(0, Math.abs(simInput.hvac_setpoint_c - 22.8) - 1.2) * 8.5;
  const lightPenalty = Math.max(0, 45 - simInput.lighting_level_pct) * 0.55;
  const crowdPenalty = Math.max(0, simInput.occupancy_multiplier - 1.1) * 20.0;
  const comfortScore = Number(Math.max(40, Math.min(99, 96 - tempPenalty - lightPenalty - crowdPenalty)).toFixed(1));

  const recommendations: string[] = [];
  if (simInput.hvac_setpoint_c < 21.0) {
    recommendations.push("Raising HVAC cooling setpoint toward 23.0–24.0°C can reduce chiller demand by ~10–15%.");
  }
  if (!simInput.smart_dimming) {
    recommendations.push("Enable occupancy & daylight dimming to cut daytime perimeter lighting waste.");
  }
  if (!simInput.solar_offset_enabled) {
    recommendations.push("Enable rooftop solar PV offset to shave midday peak grid demand.");
  }
  if (simInput.schedule_end_hour - simInput.schedule_start_hour > 13) {
    recommendations.push("Consider tighter after-hours HVAC setback schedules after 19:00 for unoccupied wings.");
  }
  if (recommendations.length === 0) {
    recommendations.push("Optimal balance: high energy efficiency maintained while preserving occupant comfort.");
  }

  return {
    scenario_name: simInput.name,
    scope_label: scopeLabel,
    data_label: "SIMULATED DEMO READINGS",
    is_simulated_demo: true,
    baseline_total_kwh: Number(baselineTotal.toFixed(2)),
    projected_total_kwh: Number(projectedTotal.toFixed(2)),
    net_grid_total_kwh: Number(netGridTotal.toFixed(2)),
    solar_total_kwh: Number(solarTotal.toFixed(2)),
    energy_saved_kwh: energySaved,
    savings_pct: savingsPct,
    co2_avoided_kg: co2Avoided,
    comfort_score: comfortScore,
    peak_demand_baseline_kw: Number(peakBase.toFixed(2)),
    peak_demand_projected_kw: Number(peakProj.toFixed(2)),
    recommendations,
    hourly_profile: hourlyProfile,
  };
}
