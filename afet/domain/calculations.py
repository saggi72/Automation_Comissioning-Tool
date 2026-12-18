"""Calculation domain models for engineering calculators.

Every calculation returns a CalcResult carrying the value, unit, formula,
engineering note, warnings and errors. Calculators are declarative (CalcDef)
so the UI can build forms generically.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass
class CalcResult:
    """Outcome of one engineering calculation."""

    name: str = ""
    value: float | None = None
    unit: str = ""
    formula: str = ""
    note: str = ""
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors and self.value is not None


def negative_input_errors(result: CalcResult, **values: float) -> bool:
    """Add an error for any negative input; return True when one was found."""
    for key, value in values.items():
        if value < 0:
            result.errors.append(f"{key.replace('_', ' ').title()} cannot be negative")
    return bool(result.errors)


@dataclass(frozen=True)
class CalcInput:
    """One input field of a calculator.

    ``choices`` renders a combo box instead of a number field; the chosen
    value is passed to the compute function as a float.
    """

    key: str
    label: str
    unit: str = ""
    default: float = 0.0
    choices: tuple[tuple[str, float], ...] = ()


@dataclass(frozen=True)
class CalcDef:
    """Declarative definition of one calculator."""

    id: str
    name: str
    description: str
    inputs: tuple[CalcInput, ...]
    compute: Callable[..., CalcResult]
