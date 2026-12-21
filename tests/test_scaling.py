"""The scaled numbers must reproduce the 1:13 table in docs/spec.md, "Numbers"."""

import math

import pytest
from hypothesis import given
from hypothesis import strategies as st

from parking_validation.scaling import scaled_limits

MM = 1e-3


@pytest.fixture(scope="module")
def limits(car, rules):
    return scaled_limits(car, rules)


def test_bay_size(limits):
    assert limits.bay_width == pytest.approx(251.3 * MM, abs=0.5 * MM)
    assert limits.bay_depth == pytest.approx(328 * MM)


def test_speeds(limits):
    assert limits.forward_speed_max == pytest.approx(0.21, abs=0.005)
    assert limits.reverse_speed_min == pytest.approx(0.15, abs=0.005)
    assert limits.reverse_speed_max == pytest.approx(0.26, abs=0.005)


@pytest.mark.parametrize(("angle_deg", "expected_mm"), [(90, 251), (75, 260), (60, 290), (45, 355)])
def test_bay_length_along_aisle(limits, angle_deg, expected_mm):
    assert limits.bay_length_along_aisle(math.radians(angle_deg)) == pytest.approx(
        expected_mm * MM, abs=0.5 * MM
    )


@pytest.mark.parametrize("angle_deg", [0, -10, 91])
def test_bay_angle_out_of_range(limits, angle_deg):
    with pytest.raises(ValueError):
        limits.bay_length_along_aisle(math.radians(angle_deg))


@given(scale=st.floats(min_value=5, max_value=50))
def test_lengths_and_speeds_scale_together(car, rules, scale):
    # Distance covered during a fixed delay must stay in proportion to the bay at any scale.
    scaled_car = car.model_copy(update={"scale": scale})
    limits = scaled_limits(scaled_car, rules)
    margin = limits.bay_width - scaled_car.width
    assert margin * scale == pytest.approx(rules.bay_side_margin_m)
    assert limits.forward_speed_max * scale * 3.6 == pytest.approx(rules.forward_speed_max_kmh)
