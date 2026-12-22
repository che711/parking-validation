"""The vehicle config must reproduce the table in docs/spec.md, "Vehicle"."""

import math

import pytest
from pydantic import ValidationError

from parking_validation.car import CarConfig


def test_overall_size(car):
    assert car.length == pytest.approx(4.89)
    assert car.width == pytest.approx(1.896)


def test_max_steer_angle(car):
    assert car.max_steer_angle == pytest.approx(0.70, abs=0.001)


def test_min_turning_radius(car):
    assert car.min_turning_radius == pytest.approx(3.31, abs=0.005)


def test_turning_radius_follows_wheelbase_and_steer_angle(car):
    expected = car.wheel_base / math.tan(car.max_steer_angle)
    assert car.min_turning_radius == pytest.approx(expected)


def test_unknown_field_is_rejected(car):
    data = car.model_dump() | {"width_mm": 1896}
    with pytest.raises(ValidationError):
        CarConfig.model_validate(data)


def test_scale_field_is_rejected(car):
    # The project has no scaling (docs/spec.md, "Decisions").
    data = car.model_dump() | {"scale": 1}
    with pytest.raises(ValidationError):
        CarConfig.model_validate(data)


def test_negative_size_is_rejected(car):
    data = car.model_dump() | {"wheel_base_mm": -1}
    with pytest.raises(ValidationError):
        CarConfig.model_validate(data)
