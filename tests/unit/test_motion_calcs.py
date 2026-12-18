"""Unit tests for the motion engineering calculators."""

from __future__ import annotations

import math

import pytest

from afet.application.motion_calcs import (
    MOTION_CALCULATORS,
    acceleration_time,
    deceleration_time,
    electronic_gear_ratio,
    encoder_resolution,
    gear_ratio,
    linear_speed_from_rpm,
    motion_profile,
    motor_torque,
    pulse_to_distance,
    rpm_from_linear_speed,
)


def test_rpm_from_linear_speed():
    result = rpm_from_linear_speed(speed_mm_s=100.0, diameter_mm=50.0)
    assert result.value == pytest.approx(100.0 * 60.0 / (math.pi * 50.0))
    assert result.unit == "RPM"


def test_rpm_rejects_zero_diameter():
    assert rpm_from_linear_speed(speed_mm_s=100.0, diameter_mm=0.0).errors


def test_linear_speed_from_rpm():
    result = linear_speed_from_rpm(rpm=60.0, diameter_mm=50.0)
    assert result.value == pytest.approx(math.pi * 50.0)
    assert result.unit == "mm/s"


def test_gear_ratio():
    result = gear_ratio(input_teeth=10.0, output_teeth=50.0, input_rpm=1500.0)
    assert result.value == pytest.approx(5.0)
    assert "300.00 RPM" in result.note


def test_gear_ratio_rejects_zero_teeth():
    assert gear_ratio(input_teeth=0.0, output_teeth=50.0).errors


def test_motor_torque():
    result = motor_torque(power_kw=1.5, rpm=1500.0)
    assert result.value == pytest.approx(9.55)
    assert result.unit == "N·m"


def test_motor_torque_rejects_zero_rpm():
    assert motor_torque(power_kw=1.5, rpm=0.0).errors


def test_acceleration_time():
    result = acceleration_time(inertia_kgm2=0.001, delta_rpm=3000.0, torque_nm=2.0)
    expected = 0.001 * (3000.0 * 2.0 * math.pi / 60.0) / 2.0
    assert result.value == pytest.approx(expected)
    assert result.unit == "s"


def test_deceleration_time_matches_formula():
    result = deceleration_time(inertia_kgm2=0.002, delta_rpm=1500.0, torque_nm=1.0)
    expected = 0.002 * (1500.0 * 2.0 * math.pi / 60.0) / 1.0
    assert result.value == pytest.approx(expected)


def test_accel_time_rejects_zero_torque():
    assert acceleration_time(inertia_kgm2=0.001, delta_rpm=3000.0, torque_nm=0.0).errors


def test_pulse_to_distance():
    result = pulse_to_distance(pulses=10000.0, ppr=2500.0, gear_ratio=5.0, pitch_mm=10.0, quadrature=1.0)
    assert result.value == pytest.approx(2.0)  # 10000 / (2500×4×5) = 0.2 rev × 10 mm
    assert result.unit == "mm"


def test_pulse_to_distance_single_ended():
    result = pulse_to_distance(pulses=10000.0, ppr=2500.0, gear_ratio=5.0, pitch_mm=10.0, quadrature=0.0)
    assert result.value == pytest.approx(8.0)


def test_encoder_resolution_quadrature():
    result = encoder_resolution(ppr=2500.0, quadrature=1.0)
    assert result.value == pytest.approx(360.0 / 10000.0)
    assert "10000 counts" in result.note


def test_encoder_resolution_single_ended():
    result = encoder_resolution(ppr=2500.0, quadrature=0.0)
    assert result.value == pytest.approx(360.0 / 2500.0)


def test_electronic_gear_ratio():
    result = electronic_gear_ratio(
        encoder_ppr=2500.0, gear_ratio=5.0, desired_pulses_per_rev=10000.0, quadrature=1.0
    )
    assert result.value == pytest.approx(5.0)
    assert "5/1" in result.note


def test_electronic_gear_ratio_simplifies_fraction():
    result = electronic_gear_ratio(
        encoder_ppr=2500.0, gear_ratio=1.0, desired_pulses_per_rev=1000.0, quadrature=1.0
    )
    assert "10/1" in result.note


def test_electronic_gear_ratio_never_renders_zero_denominator():
    result = electronic_gear_ratio(
        encoder_ppr=2500.0, gear_ratio=1.0, desired_pulses_per_rev=0.4, quadrature=1.0
    )
    assert "/0" not in result.note


def test_motion_profile_trapezoidal():
    profile = motion_profile(distance_mm=100.0, v_max_mm_s=100.0, accel_mm_s2=500.0, decel_mm_s2=500.0)
    assert profile.triangular is False
    assert profile.t_accel == pytest.approx(0.2)
    assert profile.t_const == pytest.approx(0.8)
    assert profile.t_decel == pytest.approx(0.2)
    assert profile.total_time == pytest.approx(1.2)
    assert profile.peak_velocity == pytest.approx(100.0)


def test_motion_profile_triangular():
    profile = motion_profile(distance_mm=5.0, v_max_mm_s=100.0, accel_mm_s2=500.0, decel_mm_s2=500.0)
    assert profile.triangular is True
    assert profile.peak_velocity == pytest.approx(50.0)
    assert profile.t_accel == pytest.approx(0.1)
    assert profile.t_decel == pytest.approx(0.1)
    assert profile.total_time == pytest.approx(0.2)
    assert profile.warnings


def test_motion_profile_rejects_invalid_inputs():
    profile = motion_profile(distance_mm=0.0, v_max_mm_s=100.0, accel_mm_s2=500.0, decel_mm_s2=500.0)
    assert profile.warnings
    assert profile.total_time == 0.0


def test_all_motion_calculators_have_metadata():
    assert len(MOTION_CALCULATORS) == 9
    for calc in MOTION_CALCULATORS:
        assert calc.id and calc.name and calc.description
        assert calc.inputs
        assert callable(calc.compute)
