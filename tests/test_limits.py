"""Bay sizes and speeds must reproduce the table in docs/spec.md, "Numbers"."""

import math

import pytest

from parking_validation.limits import compute_limits


@pytest.fixture(scope="module")
def limits(car, rules):
    return compute_limits(car, rules)


def test_bay_size(limits):
    assert limits.bay_width == pytest.approx(3.10, abs=0.005)
    assert limits.bay_depth == pytest.approx(4.89)


def test_speeds(limits):
    assert limits.forward_speed_max == pytest.approx(2.78, abs=0.005)
    assert limits.reverse_speed_min == pytest.approx(1.94, abs=0.005)
    assert limits.reverse_speed_max == pytest.approx(3.33, abs=0.005)


@pytest.mark.parametrize(
    ("angle_deg", "expected_m"), [(90, 3.10), (75, 3.21), (60, 3.57), (45, 4.38)]
)
def test_bay_length_along_aisle(limits, angle_deg, expected_m):
    assert limits.bay_length_along_aisle(math.radians(angle_deg)) == pytest.approx(
        expected_m, abs=0.005
    )


@pytest.mark.parametrize("angle_deg", [0, -10, 91])
def test_bay_angle_out_of_range(limits, angle_deg):
    with pytest.raises(ValueError):
        limits.bay_length_along_aisle(math.radians(angle_deg))
