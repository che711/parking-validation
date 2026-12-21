import math

import pytest
from pydantic import ValidationError

from parking_validation.car import CarConfig


def test_overall_size_matches_working_option(car):
    # Spec, "Numbers": overall size including wheels 213 x 101 mm.
    assert car.length == pytest.approx(0.213)
    assert car.width == pytest.approx(0.101)


def test_turning_radius_to_length_ratio_matches_a_real_car(car):
    # Open question 2: the ratio must match a real car, otherwise the scaled bay is unreachable.
    # A typical 4.26 m car with a 2.7 m wheelbase and 35 deg lock gives about 0.9.
    real = 2.7 / math.tan(math.radians(35)) / 4.26
    assert car.min_turning_radius / car.length == pytest.approx(real, rel=0.05)


def test_unknown_field_is_rejected(car):
    data = car.model_dump() | {"width_mm": 101}
    with pytest.raises(ValidationError):
        CarConfig.model_validate(data)


def test_negative_size_is_rejected(car):
    data = car.model_dump() | {"wheel_base_mm": -1}
    with pytest.raises(ValidationError):
        CarConfig.model_validate(data)
