import math

import pytest
from hypothesis import given
from hypothesis import strategies as st
from pydantic import ValidationError

from parking_validation.car import CarConfig


def test_overall_size_matches_working_option(car):
    # Spec, "Numbers": overall size including wheels 328 x 159 mm.
    assert car.length == pytest.approx(0.328)
    assert car.width == pytest.approx(0.159)


def test_turning_radius_to_length_ratio_matches_a_real_car(car):
    # Open question 2: the ratio must match a real car, otherwise the scaled bay is unreachable.
    # A typical 4.26 m car with a 2.7 m wheelbase and 35 deg lock gives about 0.9.
    real = 2.7 / math.tan(math.radians(35)) / 4.26
    assert car.min_turning_radius / car.length == pytest.approx(real, rel=0.05)


def test_unknown_field_is_rejected(car):
    data = car.model_dump() | {"width_mm": 159}
    with pytest.raises(ValidationError):
        CarConfig.model_validate(data)


def test_negative_size_is_rejected(car):
    data = car.model_dump() | {"wheel_base_mm": -1}
    with pytest.raises(ValidationError):
        CarConfig.model_validate(data)


def test_knuckle_travel_at_full_lock(car):
    # Spec, stage 5: the knuckle and servo must reach the inner wheel angle at full lock.
    inner, outer = car.ackermann_wheel_angles(car.max_steer_angle)
    assert math.degrees(inner) == pytest.approx(42.1, abs=0.1)
    assert math.degrees(outer) == pytest.approx(29.8, abs=0.1)


@given(steer_deg=st.floats(min_value=0.5, max_value=45))
def test_ackermann_wheels_share_one_turning_centre(car, steer_deg):
    steer = math.radians(steer_deg)
    inner, outer = car.ackermann_wheel_angles(steer)
    assert outer < steer < inner
    # Ackermann condition: cot(outer) - cot(inner) = track / wheelbase.
    lhs = 1 / math.tan(outer) - 1 / math.tan(inner)
    assert lhs == pytest.approx(car.wheel_tread / car.wheel_base)


@pytest.mark.parametrize("steer_deg", [0, -5, 90])
def test_ackermann_rejects_bad_angle(car, steer_deg):
    with pytest.raises(ValueError):
        car.ackermann_wheel_angles(math.radians(steer_deg))
