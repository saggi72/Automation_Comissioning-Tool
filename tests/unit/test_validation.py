"""Unit tests for domain validation."""

from __future__ import annotations

import pytest

from afet.domain.entities import Device, IoPoint
from afet.domain.validation import (
    ValidationError,
    validate_device,
    validate_io_point,
    validate_ip_address,
    validate_required,
)


def test_validate_required_rejects_blank():
    assert validate_required("", "Name") == ["Name is required"]
    assert validate_required("   ", "Name") == ["Name is required"]
    assert validate_required(None, "Name") == ["Name is required"]


def test_validate_required_accepts_value():
    assert validate_required("PLC-1", "Name") == []


@pytest.mark.parametrize("value", ["192.168.1.10", "10.0.0.1", "::1", ""])
def test_validate_ip_address_accepts_valid(value):
    assert validate_ip_address(value) == []


@pytest.mark.parametrize("value", ["999.1.1.1", "abc", "192.168.1"])
def test_validate_ip_address_rejects_invalid(value):
    assert validate_ip_address(value) != []


def test_validate_device_ok():
    device = Device(device_id="PLC-100", name="Main PLC", station_id=1, ip_address="192.168.1.10")
    assert validate_device(device) == []


def test_validate_device_reports_all_errors():
    device = Device(device_id="", name="", station_id=None, ip_address="bad")
    errors = validate_device(device)
    assert len(errors) == 4


def test_validation_error_message():
    error = ValidationError(["a is required", "b is required"])
    assert "a is required" in str(error)
    assert error.errors == ["a is required", "b is required"]


def test_validate_io_point_ok():
    point = IoPoint(tag="DI-001", station_id=1, io_type="DI", test_status="NOT_TESTED")
    assert validate_io_point(point) == []


def test_validate_io_point_reports_errors():
    point = IoPoint(tag="", station_id=None, io_type="XX", test_status="MAYBE")
    errors = validate_io_point(point)
    assert len(errors) == 4


def test_validate_io_point_range_order():
    point = IoPoint(tag="AI-001", station_id=1, io_type="AI", range_min=10, range_max=0)
    errors = validate_io_point(point)
    assert any("Range min" in error for error in errors)
