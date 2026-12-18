"""Motion and mechanical calculators for servo commissioning.

Every calculation returns a CalcResult with value, unit, formula, engineering
note, warnings and errors. Nothing here sends commands to real hardware.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from afet.domain.calculations import CalcDef, CalcInput, CalcResult, negative_input_errors

QUADRATURE_CHOICES = (("Quadrature (×4)", 1.0), ("Single-ended (×1)", 0.0))


def _negative_error(result: CalcResult, **values: float) -> bool:
    """Add an error for any negative input; return True when one was found."""
    return negative_input_errors(result, **values)


def rpm_from_linear_speed(speed_mm_s: float = 0.0, diameter_mm: float = 0.0) -> CalcResult:
    """RPM = v × 60 / (π × D)."""
    result = CalcResult(name="RPM from Linear Speed", formula="RPM = v × 60 / (π × D)")
    if _negative_error(result, speed_mm_s=speed_mm_s, diameter_mm=diameter_mm):
        return result
    if diameter_mm <= 0:
        result.errors.append("Diameter must be greater than 0")
        return result
    result.value = speed_mm_s * 60.0 / (math.pi * diameter_mm)
    result.unit = "RPM"
    result.note = f"v = {speed_mm_s:g} mm/s on a Ø{diameter_mm:g} mm roller/pulley."
    return result


def linear_speed_from_rpm(rpm: float = 0.0, diameter_mm: float = 0.0) -> CalcResult:
    """v = π × D × RPM / 60."""
    result = CalcResult(name="Linear Speed from RPM", formula="v = π × D × RPM / 60")
    if _negative_error(result, rpm=rpm, diameter_mm=diameter_mm):
        return result
    if diameter_mm <= 0:
        result.errors.append("Diameter must be greater than 0")
        return result
    result.value = math.pi * diameter_mm * rpm / 60.0
    result.unit = "mm/s"
    result.note = f"{rpm:g} RPM on a Ø{diameter_mm:g} mm roller/pulley."
    return result


def gear_ratio(input_teeth: float = 0.0, output_teeth: float = 0.0, input_rpm: float = 0.0) -> CalcResult:
    """Ratio = N_out / N_in; output speed = input speed / ratio."""
    result = CalcResult(name="Gear Ratio", formula="i = N_out / N_in ; N_out_rpm = N_in_rpm / i")
    if _negative_error(result, input_teeth=input_teeth, output_teeth=output_teeth, input_rpm=input_rpm):
        return result
    if input_teeth <= 0 or output_teeth <= 0:
        result.errors.append("Tooth counts must be greater than 0")
        return result
    ratio = output_teeth / input_teeth
    result.value = ratio
    result.unit = ":1"
    if input_rpm > 0:
        result.note = f"Input {input_rpm:g} RPM → output {input_rpm / ratio:.2f} RPM."
    else:
        result.note = "Enter input RPM to see the output speed."
    return result


def motor_torque(power_kw: float = 0.0, rpm: float = 0.0) -> CalcResult:
    """T = 9550 × P(kW) / N(RPM)."""
    result = CalcResult(name="Motor Torque", formula="T = 9550 × P(kW) / N(RPM)")
    if _negative_error(result, power_kw=power_kw, rpm=rpm):
        return result
    if rpm <= 0:
        result.errors.append("RPM must be greater than 0")
        return result
    result.value = 9550.0 * power_kw / rpm
    result.unit = "N·m"
    result.note = f"{power_kw:g} kW at {rpm:g} RPM."
    return result


def _accel_decel_time(
    name: str,
    inertia_kgm2: float,
    delta_rpm: float,
    torque_nm: float,
) -> CalcResult:
    result = CalcResult(name=name, formula="t = J × Δω / T ; Δω = ΔN × 2π / 60")
    if _negative_error(result, inertia_kgm2=inertia_kgm2, delta_rpm=delta_rpm, torque_nm=torque_nm):
        return result
    if torque_nm <= 0:
        result.errors.append("Torque must be greater than 0")
        return result
    delta_omega = delta_rpm * 2.0 * math.pi / 60.0
    result.value = inertia_kgm2 * delta_omega / torque_nm
    result.unit = "s"
    result.note = (
        f"J = {inertia_kgm2:g} kg·m², ΔN = {delta_rpm:g} RPM, T = {torque_nm:g} N·m. "
        "Include load inertia reflected to the motor shaft."
    )
    return result


def acceleration_time(inertia_kgm2: float = 0.0, delta_rpm: float = 0.0, torque_nm: float = 0.0) -> CalcResult:
    """t = J × Δω / T for acceleration."""
    return _accel_decel_time("Acceleration Time", inertia_kgm2, delta_rpm, torque_nm)


def deceleration_time(inertia_kgm2: float = 0.0, delta_rpm: float = 0.0, torque_nm: float = 0.0) -> CalcResult:
    """t = J × Δω / T for deceleration (use the available braking torque)."""
    return _accel_decel_time("Deceleration Time", inertia_kgm2, delta_rpm, torque_nm)


def pulse_to_distance(
    pulses: float = 0.0,
    ppr: float = 0.0,
    gear_ratio: float = 1.0,
    pitch_mm: float = 0.0,
    quadrature: float = 1.0,
) -> CalcResult:
    """Distance = pulses / (PPR × multiplier × gear) × pitch."""
    result = CalcResult(
        name="Pulse-to-Distance",
        formula="Distance = pulses / (PPR × mult × i) × pitch",
    )
    if _negative_error(result, pulses=pulses, ppr=ppr, gear_ratio=gear_ratio, pitch_mm=pitch_mm):
        return result
    if ppr <= 0 or gear_ratio <= 0 or pitch_mm <= 0:
        result.errors.append("PPR, gear ratio and pitch must be greater than 0")
        return result
    multiplier = 4.0 if quadrature else 1.0
    revolutions = pulses / (ppr * multiplier * gear_ratio)
    result.value = revolutions * pitch_mm
    result.unit = "mm"
    result.note = (
        f"{pulses:g} pulses → {revolutions:.4f} load revolutions "
        f"(PPR {ppr:g} × {multiplier:g} × gear {gear_ratio:g})."
    )
    return result


def encoder_resolution(ppr: float = 0.0, quadrature: float = 1.0) -> CalcResult:
    """Resolution = 360° / (PPR × multiplier)."""
    result = CalcResult(name="Encoder Resolution", formula="Resolution = 360° / (PPR × mult)")
    if _negative_error(result, ppr=ppr):
        return result
    if ppr <= 0:
        result.errors.append("PPR must be greater than 0")
        return result
    multiplier = 4.0 if quadrature else 1.0
    counts = ppr * multiplier
    result.value = 360.0 / counts
    result.unit = "°/count"
    result.note = f"{counts:g} counts per revolution."
    return result


def electronic_gear_ratio(
    encoder_ppr: float = 0.0,
    gear_ratio: float = 1.0,
    desired_pulses_per_rev: float = 0.0,
    quadrature: float = 1.0,
) -> CalcResult:
    """Electronic gear ratio = encoder counts per load rev / desired pulses."""
    result = CalcResult(
        name="Electronic Gear Ratio",
        formula="Ratio = (PPR × mult × i) / desired pulses per load rev",
    )
    if _negative_error(result, encoder_ppr=encoder_ppr, gear_ratio=gear_ratio, desired_pulses_per_rev=desired_pulses_per_rev):
        return result
    if encoder_ppr <= 0 or gear_ratio <= 0 or desired_pulses_per_rev <= 0:
        result.errors.append("PPR, gear ratio and desired pulses must be greater than 0")
        return result
    multiplier = 4.0 if quadrature else 1.0
    encoder_counts = encoder_ppr * multiplier * gear_ratio
    result.value = encoder_counts / desired_pulses_per_rev
    result.unit = ":1"
    numerator = max(int(round(encoder_counts)), 1)
    denominator = max(int(round(desired_pulses_per_rev)), 1)
    divisor = math.gcd(numerator, denominator) or 1
    result.note = f"Set electronic gear ratio = {numerator // divisor}/{denominator // divisor}."
    return result


@dataclass
class MotionProfile:
    """Trapezoidal or triangular velocity profile."""

    distance_mm: float = 0.0
    v_max_mm_s: float = 0.0
    accel_mm_s2: float = 0.0
    decel_mm_s2: float = 0.0
    t_accel: float = 0.0
    t_const: float = 0.0
    t_decel: float = 0.0
    total_time: float = 0.0
    peak_velocity: float = 0.0
    triangular: bool = False
    warnings: list[str] = field(default_factory=list)


def motion_profile(
    distance_mm: float = 0.0,
    v_max_mm_s: float = 0.0,
    accel_mm_s2: float = 0.0,
    decel_mm_s2: float = 0.0,
) -> MotionProfile:
    """Compute a trapezoidal profile; falls back to triangular when short."""
    profile = MotionProfile(
        distance_mm=distance_mm,
        v_max_mm_s=v_max_mm_s,
        accel_mm_s2=accel_mm_s2,
        decel_mm_s2=decel_mm_s2,
    )
    if distance_mm <= 0 or v_max_mm_s <= 0 or accel_mm_s2 <= 0 or decel_mm_s2 <= 0:
        profile.warnings.append("Distance, max velocity, acceleration and deceleration must be greater than 0")
        return profile
    d_accel = v_max_mm_s * v_max_mm_s / (2.0 * accel_mm_s2)
    d_decel = v_max_mm_s * v_max_mm_s / (2.0 * decel_mm_s2)
    if d_accel + d_decel > distance_mm:
        profile.triangular = True
        peak = math.sqrt(2.0 * distance_mm * accel_mm_s2 * decel_mm_s2 / (accel_mm_s2 + decel_mm_s2))
        profile.peak_velocity = peak
        profile.t_accel = peak / accel_mm_s2
        profile.t_decel = peak / decel_mm_s2
        profile.t_const = 0.0
        profile.warnings.append(
            f"Distance too short to reach {v_max_mm_s:g} mm/s — triangular profile at {peak:.2f} mm/s."
        )
    else:
        profile.peak_velocity = v_max_mm_s
        profile.t_accel = v_max_mm_s / accel_mm_s2
        profile.t_decel = v_max_mm_s / decel_mm_s2
        d_const = distance_mm - d_accel - d_decel
        profile.t_const = d_const / v_max_mm_s
    profile.total_time = profile.t_accel + profile.t_const + profile.t_decel
    return profile


MOTION_CALCULATORS: tuple[CalcDef, ...] = (
    CalcDef(
        "rpm_from_speed", "RPM from Linear Speed",
        "RPM = v × 60 / (π × D).",
        (
            CalcInput("speed_mm_s", "Linear Speed", "mm/s", 100.0),
            CalcInput("diameter_mm", "Roller/Pulley Diameter", "mm", 50.0),
        ),
        rpm_from_linear_speed,
    ),
    CalcDef(
        "speed_from_rpm", "Linear Speed from RPM",
        "v = π × D × RPM / 60.",
        (
            CalcInput("rpm", "RPM", "RPM", 60.0),
            CalcInput("diameter_mm", "Roller/Pulley Diameter", "mm", 50.0),
        ),
        linear_speed_from_rpm,
    ),
    CalcDef(
        "gear_ratio", "Gear Ratio",
        "i = N_out / N_in; output speed = input speed / i.",
        (
            CalcInput("input_teeth", "Input Teeth", "", 10.0),
            CalcInput("output_teeth", "Output Teeth", "", 50.0),
            CalcInput("input_rpm", "Input RPM", "RPM", 1500.0),
        ),
        gear_ratio,
    ),
    CalcDef(
        "motor_torque", "Motor Torque",
        "T = 9550 × P(kW) / N(RPM).",
        (
            CalcInput("power_kw", "Power", "kW", 1.5),
            CalcInput("rpm", "Speed", "RPM", 1500.0),
        ),
        motor_torque,
    ),
    CalcDef(
        "accel_time", "Acceleration Time",
        "t = J × Δω / T.",
        (
            CalcInput("inertia_kgm2", "Inertia J", "kg·m²", 0.001),
            CalcInput("delta_rpm", "Speed Change ΔN", "RPM", 3000.0),
            CalcInput("torque_nm", "Torque", "N·m", 2.0),
        ),
        acceleration_time,
    ),
    CalcDef(
        "decel_time", "Deceleration Time",
        "t = J × Δω / T (use available braking torque).",
        (
            CalcInput("inertia_kgm2", "Inertia J", "kg·m²", 0.001),
            CalcInput("delta_rpm", "Speed Change ΔN", "RPM", 3000.0),
            CalcInput("torque_nm", "Braking Torque", "N·m", 2.0),
        ),
        deceleration_time,
    ),
    CalcDef(
        "pulse_distance", "Pulse-to-Distance",
        "Distance = pulses / (PPR × mult × i) × pitch.",
        (
            CalcInput("pulses", "Pulses", "", 10000.0),
            CalcInput("ppr", "Encoder PPR", "", 2500.0),
            CalcInput("gear_ratio", "Gear Ratio i", ":1", 5.0),
            CalcInput("pitch_mm", "Pitch", "mm/rev", 10.0),
            CalcInput("quadrature", "Encoder Mode", choices=QUADRATURE_CHOICES),
        ),
        pulse_to_distance,
    ),
    CalcDef(
        "encoder_resolution", "Encoder Resolution",
        "Resolution = 360° / (PPR × mult).",
        (
            CalcInput("ppr", "Encoder PPR", "", 2500.0),
            CalcInput("quadrature", "Encoder Mode", choices=QUADRATURE_CHOICES),
        ),
        encoder_resolution,
    ),
    CalcDef(
        "electronic_gear", "Electronic Gear Ratio",
        "Ratio = (PPR × mult × i) / desired pulses per load rev.",
        (
            CalcInput("encoder_ppr", "Encoder PPR", "", 2500.0),
            CalcInput("gear_ratio", "Gear Ratio i", ":1", 5.0),
            CalcInput("desired_pulses_per_rev", "Desired Pulses / Load Rev", "", 10000.0),
            CalcInput("quadrature", "Encoder Mode", choices=QUADRATURE_CHOICES),
        ),
        electronic_gear_ratio,
    ),
)
