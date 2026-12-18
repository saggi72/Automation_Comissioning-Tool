"""Electrical engineering calculators.

Every calculation returns a CalcResult with value, unit, formula, engineering
note, warnings and errors. These are reference calculations only — protection
and wiring decisions must be verified against datasheets and applicable
standards.
"""

from __future__ import annotations

import math

from afet.domain.calculations import CalcDef, CalcInput, CalcResult, negative_input_errors

COPPER_RESISTIVITY = 0.0175  # Ω·mm²/m at 20 °C
ALUMINUM_RESISTIVITY = 0.028

STANDARD_FUSE_SIZES = (
    0.5, 1, 2, 4, 6, 10, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630,
)

FUSE_REFERENCE_WARNING = (
    "Reference only — verify fuse selection against the device datasheet, "
    "applicable standards and the machine's protection concept."
)


def _negative_error(result: CalcResult, **values: float) -> bool:
    """Add an error for any negative input; return True when one was found."""
    return negative_input_errors(result, **values)


def ohm_law(voltage: float = 0.0, current: float = 0.0, resistance: float = 0.0) -> CalcResult:
    """V = I × R — provide exactly two values, the third is computed."""
    result = CalcResult(name="Ohm's Law", formula="V = I × R")
    if _negative_error(result, voltage=voltage, current=current, resistance=resistance):
        return result
    given = sum(1 for value in (voltage, current, resistance) if value != 0.0)
    if given < 2:
        result.errors.append("Provide exactly two values (V, I or R)")
        return result
    if given == 3:
        result.errors.append("Provide exactly two values — leave the third at 0")
        return result
    if voltage == 0.0:
        result.value = current * resistance
        result.unit = "V"
        result.note = f"V = {current:g} A × {resistance:g} Ω"
    elif current == 0.0:
        result.value = voltage / resistance
        result.unit = "A"
        result.note = f"I = {voltage:g} V / {resistance:g} Ω"
    else:
        result.value = voltage / current
        result.unit = "Ω"
        result.note = f"R = {voltage:g} V / {current:g} A"
    return result


def voltage_divider(vin: float = 0.0, r1: float = 0.0, r2: float = 0.0) -> CalcResult:
    """Vout = Vin × R2 / (R1 + R2) — unloaded output."""
    result = CalcResult(name="Voltage Divider", formula="Vout = Vin × R2 / (R1 + R2)")
    if _negative_error(result, vin=vin, r1=r1, r2=r2):
        return result
    if r1 + r2 == 0:
        result.errors.append("R1 + R2 must be greater than 0")
        return result
    result.value = vin * r2 / (r1 + r2)
    result.unit = "V"
    result.note = "Assumes no load on the output — a real load lowers Vout."
    return result


def power(voltage: float = 0.0, current: float = 0.0, resistance: float = 0.0) -> CalcResult:
    """P = V × I = I² × R = V² / R — provide exactly two values."""
    result = CalcResult(name="Power Calculator", formula="P = V × I = I² × R = V² / R")
    if _negative_error(result, voltage=voltage, current=current, resistance=resistance):
        return result
    given = sum(1 for value in (voltage, current, resistance) if value != 0.0)
    if given < 2:
        result.errors.append("Provide exactly two values (V, I or R)")
        return result
    if given == 3:
        result.errors.append("Provide exactly two values — leave the third at 0")
        return result
    if voltage == 0.0:
        result.value = current * current * resistance
        result.note = f"P = {current:g}² A × {resistance:g} Ω"
    elif current == 0.0:
        result.value = voltage * voltage / resistance
        result.note = f"P = {voltage:g}² V / {resistance:g} Ω"
    else:
        result.value = voltage * current
        result.note = f"P = {voltage:g} V × {current:g} A"
    result.unit = "W"
    return result


def cable_voltage_drop(
    length_m: float = 0.0,
    current_a: float = 0.0,
    cross_section_mm2: float = 0.0,
    resistivity: float = COPPER_RESISTIVITY,
    phases: float = 1.0,
    supply_voltage: float = 230.0,
) -> CalcResult:
    """Vd = k × L × I × ρ / A (k = 2 single-phase, √3 three-phase)."""
    result = CalcResult(
        name="Cable Voltage Drop",
        formula="Vd = k × L × I × ρ / A  (k = 2 single-phase, √3 three-phase)",
    )
    if _negative_error(
        result, length_m=length_m, current_a=current_a, cross_section_mm2=cross_section_mm2,
        supply_voltage=supply_voltage,
    ):
        return result
    if cross_section_mm2 <= 0:
        result.errors.append("Cross section must be greater than 0")
        return result
    if supply_voltage <= 0:
        result.errors.append("Supply voltage must be greater than 0")
        return result
    if phases not in (1.0, 3.0):
        result.errors.append("System must be single-phase (1) or three-phase (3)")
        return result
    factor = 2.0 if phases == 1.0 else math.sqrt(3.0)
    result.value = factor * length_m * current_a * resistivity / cross_section_mm2
    result.unit = "V"
    percent = result.value / supply_voltage * 100
    result.note = f"Drop = {percent:.2f}% of {supply_voltage:g} V supply."
    if percent > 5:
        result.warnings.append(
            f"Voltage drop {percent:.2f}% exceeds 5% — consider a larger cross section or shorter run."
        )
    return result


def power_supply_sizing(total_load_current: float = 0.0, margin: float = 1.25) -> CalcResult:
    """Recommended supply current = total load current × safety margin."""
    result = CalcResult(
        name="Power Supply Sizing",
        formula="I_supply ≥ I_load × margin",
    )
    if _negative_error(result, total_load_current=total_load_current, margin=margin):
        return result
    if margin <= 0:
        result.errors.append("Margin must be greater than 0")
        return result
    result.value = total_load_current * margin
    result.unit = "A"
    result.note = (
        f"Total load {total_load_current:g} A × margin {margin:g}. "
        "Choose a standard supply rated at or above this value."
    )
    if margin < 1.2:
        result.warnings.append("Margin below 20% — most designs use at least 25–30% headroom.")
    return result


def fuse_reference(load_current: float = 0.0) -> CalcResult:
    """Suggest a standard fuse size for a load current (reference only)."""
    result = CalcResult(
        name="Fuse Selection Reference",
        formula="I_fuse ≈ 1.5–2 × I_load, rounded up to a standard size",
    )
    if _negative_error(result, load_current=load_current):
        return result
    if load_current <= 0:
        result.errors.append("Load current must be greater than 0")
        return result
    minimum = load_current * 1.5
    table_max = STANDARD_FUSE_SIZES[-1]
    if minimum > table_max:
        result.value = table_max
        result.unit = "A"
        result.note = (
            f"Load {load_current:g} A needs ≥ {minimum:g} A — beyond the reference table "
            f"(max {table_max:g} A). Consult the datasheet/standard for this circuit."
        )
        result.warnings.append(FUSE_REFERENCE_WARNING)
        result.warnings.append(
            f"Load exceeds the reference table — the {table_max:g} A entry does not satisfy the 1.5× rule."
        )
        return result
    chosen = next(size for size in STANDARD_FUSE_SIZES if size >= minimum)
    result.value = chosen
    result.unit = "A"
    result.note = (
        f"Load {load_current:g} A → suggested range {load_current * 1.5:g}–{load_current * 2:g} A; "
        f"smallest standard size ≥ 1.5× is {chosen:g} A."
    )
    result.warnings.append(FUSE_REFERENCE_WARNING)
    return result


def relay_coil(voltage: float = 0.0, coil_resistance: float = 0.0) -> CalcResult:
    """Coil current I = V / Rcoil; coil power P = V² / Rcoil."""
    result = CalcResult(name="Relay Coil Calculator", formula="I = V / Rcoil ; P = V² / Rcoil")
    if _negative_error(result, voltage=voltage, coil_resistance=coil_resistance):
        return result
    if coil_resistance <= 0:
        result.errors.append("Coil resistance must be greater than 0")
        return result
    result.value = voltage / coil_resistance * 1000
    result.unit = "mA"
    coil_power = voltage * voltage / coil_resistance
    result.note = f"Coil power = {coil_power:.3f} W. Check the driving output can supply this current."
    return result


def rc_time_constant(resistance_ohm: float = 0.0, capacitance_uf: float = 0.0) -> CalcResult:
    """τ = R × C; charge reaches 63.2% at τ and ~98% at 5τ."""
    result = CalcResult(name="RC Time Constant", formula="τ = R × C")
    if _negative_error(result, resistance_ohm=resistance_ohm, capacitance_uf=capacitance_uf):
        return result
    if resistance_ohm <= 0 or capacitance_uf <= 0:
        result.errors.append("Resistance and capacitance must be greater than 0")
        return result
    tau_ms = resistance_ohm * capacitance_uf / 1000.0
    result.value = tau_ms
    result.unit = "ms"
    result.note = f"63.2% at τ = {tau_ms:g} ms; ~98% at 5τ = {tau_ms * 5:g} ms."
    return result


def analog_scaling(
    raw: float = 0.0,
    raw_min: float = 4.0,
    raw_max: float = 20.0,
    eng_min: float = 0.0,
    eng_max: float = 100.0,
) -> CalcResult:
    """Scale a raw signal to engineering units linearly."""
    result = CalcResult(
        name="Analog Signal Scaling",
        formula="Eng = EngMin + (Raw − RawMin) × (EngMax − EngMin) / (RawMax − RawMin)",
    )
    if raw_max == raw_min:
        result.errors.append("Raw max must differ from raw min")
        return result
    result.value = eng_min + (raw - raw_min) * (eng_max - eng_min) / (raw_max - raw_min)
    result.unit = ""
    result.note = f"Raw {raw:g} in [{raw_min:g}, {raw_max:g}] → engineering value."
    if raw < raw_min or raw > raw_max:
        result.warnings.append(f"Raw value {raw:g} is outside the configured range [{raw_min:g}, {raw_max:g}].")
    return result


def current_4_20ma(current_ma: float = 12.0, eng_min: float = 0.0, eng_max: float = 100.0) -> CalcResult:
    """Convert a 4–20 mA signal to percent and engineering units."""
    result = CalcResult(
        name="4–20 mA Converter",
        formula="Eng = EngMin + (I − 4) / 16 × (EngMax − EngMin)",
    )
    percent = (current_ma - 4.0) / 16.0 * 100.0
    result.value = eng_min + percent / 100.0 * (eng_max - eng_min)
    result.unit = ""
    result.note = f"{current_ma:g} mA = {percent:.2f}% of span ({eng_min:g}…{eng_max:g})."
    if current_ma < 4.0 or current_ma > 20.0:
        result.warnings.append(
            f"Current {current_ma:g} mA is outside 4–20 mA — possible open circuit, fault or over-range."
        )
    return result


def voltage_0_10v(voltage: float = 5.0, eng_min: float = 0.0, eng_max: float = 100.0) -> CalcResult:
    """Convert a 0–10 V signal to percent and engineering units."""
    result = CalcResult(
        name="0–10 V Converter",
        formula="Eng = EngMin + V / 10 × (EngMax − EngMin)",
    )
    percent = voltage / 10.0 * 100.0
    result.value = eng_min + percent / 100.0 * (eng_max - eng_min)
    result.unit = ""
    result.note = f"{voltage:g} V = {percent:.2f}% of span ({eng_min:g}…{eng_max:g})."
    if voltage < 0.0 or voltage > 10.0:
        result.warnings.append(f"Voltage {voltage:g} V is outside 0–10 V — check wiring and signal source.")
    return result


ELECTRICAL_CALCULATORS: tuple[CalcDef, ...] = (
    CalcDef(
        "ohms_law", "Ohm's Law",
        "V = I × R — provide exactly two values, leave the third at 0.",
        (
            CalcInput("voltage", "Voltage", "V"),
            CalcInput("current", "Current", "A"),
            CalcInput("resistance", "Resistance", "Ω"),
        ),
        ohm_law,
    ),
    CalcDef(
        "voltage_divider", "Voltage Divider",
        "Vout = Vin × R2 / (R1 + R2) — unloaded output.",
        (
            CalcInput("vin", "Input Voltage", "V", 24.0),
            CalcInput("r1", "R1", "Ω", 10000.0),
            CalcInput("r2", "R2", "Ω", 10000.0),
        ),
        voltage_divider,
    ),
    CalcDef(
        "power", "Power Calculator",
        "P = V × I = I² × R = V² / R — provide exactly two values.",
        (
            CalcInput("voltage", "Voltage", "V"),
            CalcInput("current", "Current", "A"),
            CalcInput("resistance", "Resistance", "Ω"),
        ),
        power,
    ),
    CalcDef(
        "cable_drop", "Cable Voltage Drop",
        "Vd = k × L × I × ρ / A — k = 2 single-phase, √3 three-phase.",
        (
            CalcInput("length_m", "Cable Length", "m", 50.0),
            CalcInput("current_a", "Load Current", "A", 10.0),
            CalcInput("cross_section_mm2", "Cross Section", "mm²", 2.5),
            CalcInput(
                "resistivity", "Conductor",
                choices=(("Copper", COPPER_RESISTIVITY), ("Aluminum", ALUMINUM_RESISTIVITY)),
            ),
            CalcInput("phases", "System", choices=(("Single-phase", 1.0), ("Three-phase", 3.0))),
            CalcInput("supply_voltage", "Supply Voltage", "V", 230.0),
        ),
        cable_voltage_drop,
    ),
    CalcDef(
        "power_supply", "Power Supply Sizing",
        "Recommended supply current = total load current × safety margin.",
        (
            CalcInput("total_load_current", "Total Load Current", "A", 5.0),
            CalcInput("margin", "Safety Margin", "×", 1.25),
        ),
        power_supply_sizing,
    ),
    CalcDef(
        "fuse_reference", "Fuse Selection Reference",
        "Suggest a standard fuse size for a load current — reference only.",
        (CalcInput("load_current", "Load Current", "A", 10.0),),
        fuse_reference,
    ),
    CalcDef(
        "relay_coil", "Relay Coil Calculator",
        "Coil current I = V / Rcoil; coil power P = V² / Rcoil.",
        (
            CalcInput("voltage", "Coil Voltage", "V", 24.0),
            CalcInput("coil_resistance", "Coil Resistance", "Ω", 400.0),
        ),
        relay_coil,
    ),
    CalcDef(
        "rc_time", "RC Time Constant",
        "τ = R × C — 63.2% at τ, ~98% at 5τ.",
        (
            CalcInput("resistance_ohm", "Resistance", "Ω", 10000.0),
            CalcInput("capacitance_uf", "Capacitance", "µF", 100.0),
        ),
        rc_time_constant,
    ),
    CalcDef(
        "analog_scaling", "Analog Signal Scaling",
        "Scale a raw signal to engineering units linearly.",
        (
            CalcInput("raw", "Raw Value", "", 12.0),
            CalcInput("raw_min", "Raw Min", "", 4.0),
            CalcInput("raw_max", "Raw Max", "", 20.0),
            CalcInput("eng_min", "Eng Min", "", 0.0),
            CalcInput("eng_max", "Eng Max", "", 100.0),
        ),
        analog_scaling,
    ),
    CalcDef(
        "current_4_20ma", "4–20 mA Converter",
        "Convert a 4–20 mA signal to percent and engineering units.",
        (
            CalcInput("current_ma", "Current", "mA", 12.0),
            CalcInput("eng_min", "Eng Min", "", 0.0),
            CalcInput("eng_max", "Eng Max", "", 100.0),
        ),
        current_4_20ma,
    ),
    CalcDef(
        "voltage_0_10v", "0–10 V Converter",
        "Convert a 0–10 V signal to percent and engineering units.",
        (
            CalcInput("voltage", "Voltage", "V", 5.0),
            CalcInput("eng_min", "Eng Min", "", 0.0),
            CalcInput("eng_max", "Eng Max", "", 100.0),
        ),
        voltage_0_10v,
    ),
)
