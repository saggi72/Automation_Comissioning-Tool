"""Unit tests for the electrical engineering calculators."""

from __future__ import annotations

import pytest

from afet.application.electrical_calcs import (
    ELECTRICAL_CALCULATORS,
    analog_scaling,
    cable_voltage_drop,
    current_4_20ma,
    fuse_reference,
    ohm_law,
    power,
    power_supply_sizing,
    rc_time_constant,
    relay_coil,
    voltage_0_10v,
    voltage_divider,
)


def test_ohms_law_computes_current():
    result = ohm_law(voltage=24.0, resistance=100.0)
    assert result.ok
    assert result.value == pytest.approx(0.24)
    assert result.unit == "A"


def test_ohms_law_computes_resistance():
    result = ohm_law(voltage=24.0, current=0.5)
    assert result.value == pytest.approx(48.0)
    assert result.unit == "Ω"


def test_ohms_law_computes_voltage():
    result = ohm_law(current=2.0, resistance=10.0)
    assert result.value == pytest.approx(20.0)
    assert result.unit == "V"


def test_ohms_law_requires_two_values():
    assert ohm_law(voltage=24.0).errors
    assert ohm_law(voltage=24.0, current=1.0, resistance=24.0).errors


def test_ohms_law_rejects_negative():
    assert ohm_law(voltage=-24.0, resistance=100.0).errors


def test_voltage_divider():
    result = voltage_divider(vin=24.0, r1=10000.0, r2=10000.0)
    assert result.value == pytest.approx(12.0)


def test_voltage_divider_rejects_zero_total():
    assert voltage_divider(vin=24.0, r1=0.0, r2=0.0).errors


def test_power_from_voltage_and_current():
    result = power(voltage=24.0, current=2.0)
    assert result.value == pytest.approx(48.0)
    assert result.unit == "W"


def test_power_from_current_and_resistance():
    result = power(current=2.0, resistance=10.0)
    assert result.value == pytest.approx(40.0)


def test_power_from_voltage_and_resistance():
    result = power(voltage=24.0, resistance=12.0)
    assert result.value == pytest.approx(48.0)


def test_cable_voltage_drop_single_phase():
    result = cable_voltage_drop(length_m=50.0, current_a=10.0, cross_section_mm2=2.5, supply_voltage=230.0)
    assert result.value == pytest.approx(7.0)
    assert result.unit == "V"
    assert not result.warnings


def test_cable_voltage_drop_three_phase():
    result = cable_voltage_drop(
        length_m=50.0, current_a=10.0, cross_section_mm2=2.5, phases=3.0, supply_voltage=400.0
    )
    assert result.value == pytest.approx(6.0622, rel=1e-3)


def test_cable_voltage_drop_warns_above_five_percent():
    result = cable_voltage_drop(length_m=50.0, current_a=10.0, cross_section_mm2=1.0, supply_voltage=230.0)
    assert result.value == pytest.approx(17.5)
    assert result.warnings


def test_cable_voltage_drop_rejects_zero_section():
    assert cable_voltage_drop(length_m=10.0, current_a=5.0, cross_section_mm2=0.0).errors


def test_power_supply_sizing():
    result = power_supply_sizing(total_load_current=6.5, margin=1.25)
    assert result.value == pytest.approx(8.125)
    assert result.unit == "A"


def test_power_supply_sizing_warns_low_margin():
    result = power_supply_sizing(total_load_current=5.0, margin=1.1)
    assert result.warnings


def test_fuse_reference_picks_standard_size():
    result = fuse_reference(load_current=10.0)
    assert result.value == 16.0  # 1.5 × 10 = 15 → next standard size 16 A
    assert result.warnings  # reference-only warning is mandatory


def test_fuse_reference_rejects_zero():
    assert fuse_reference(load_current=0.0).errors


def test_fuse_reference_large_load_beyond_table():
    result = fuse_reference(load_current=500.0)
    assert result.value == 630.0
    assert len(result.warnings) == 2
    assert "does not satisfy" in result.warnings[1]
    assert "smallest standard size" not in result.note


def test_cable_drop_three_phase_aluminum():
    from afet.application.electrical_calcs import ALUMINUM_RESISTIVITY

    result = cable_voltage_drop(
        length_m=50.0,
        current_a=10.0,
        cross_section_mm2=2.5,
        resistivity=ALUMINUM_RESISTIVITY,
        phases=3.0,
        supply_voltage=400.0,
    )
    assert result.value == pytest.approx(9.699, rel=1e-3)


def test_cable_drop_rejects_invalid_phases():
    assert cable_voltage_drop(length_m=10.0, current_a=5.0, cross_section_mm2=2.5, phases=2.0).errors


def test_relay_coil():
    result = relay_coil(voltage=24.0, coil_resistance=400.0)
    assert result.value == pytest.approx(60.0)  # mA
    assert "1.440 W" in result.note


def test_relay_coil_rejects_zero_resistance():
    assert relay_coil(voltage=24.0, coil_resistance=0.0).errors


def test_rc_time_constant():
    result = rc_time_constant(resistance_ohm=10000.0, capacitance_uf=100.0)
    assert result.value == pytest.approx(1000.0)  # ms
    assert "5τ" in result.note


def test_analog_scaling_midpoint():
    result = analog_scaling(raw=12.0, raw_min=4.0, raw_max=20.0, eng_min=0.0, eng_max=100.0)
    assert result.value == pytest.approx(50.0)


def test_analog_scaling_warns_out_of_range():
    result = analog_scaling(raw=25.0, raw_min=4.0, raw_max=20.0, eng_min=0.0, eng_max=100.0)
    assert result.warnings


def test_analog_scaling_rejects_equal_range():
    assert analog_scaling(raw=5.0, raw_min=4.0, raw_max=4.0).errors


def test_4_20ma_midpoint():
    result = current_4_20ma(current_ma=12.0, eng_min=0.0, eng_max=100.0)
    assert result.value == pytest.approx(50.0)
    assert "50.00%" in result.note


def test_4_20ma_warns_out_of_range():
    assert current_4_20ma(current_ma=3.5).warnings
    assert current_4_20ma(current_ma=21.0).warnings


def test_0_10v_midpoint():
    result = voltage_0_10v(voltage=5.0, eng_min=0.0, eng_max=100.0)
    assert result.value == pytest.approx(50.0)


def test_0_10v_warns_out_of_range():
    assert voltage_0_10v(voltage=11.0).warnings


def test_all_electrical_calculators_have_metadata():
    assert len(ELECTRICAL_CALCULATORS) == 11
    for calc in ELECTRICAL_CALCULATORS:
        assert calc.id and calc.name and calc.description
        assert calc.inputs
        assert callable(calc.compute)
