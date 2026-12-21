"""Scaled bay sizes and speed limits, based on ISO 16787.

Lengths and speeds are divided by the scale; time and angles stay the same.
"""

from __future__ import annotations

import math
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, PositiveFloat

from parking_validation.car import CarConfig

KMH_PER_MPS = 3.6


class IsoBasedRules(BaseModel):
    """Full-size rules, in real-world units."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    bay_side_margin_m: PositiveFloat
    forward_speed_max_kmh: PositiveFloat
    reverse_speed_min_kmh: PositiveFloat
    reverse_speed_max_kmh: PositiveFloat

    @classmethod
    def load(cls, path: str | Path) -> IsoBasedRules:
        return cls.model_validate(yaml.safe_load(Path(path).read_text()))


class ScaledLimits(BaseModel):
    """Bay sizes and speeds for the model car, in metres and m/s."""

    model_config = ConfigDict(frozen=True)

    bay_width: float
    bay_depth: float
    forward_speed_max: float
    reverse_speed_min: float
    reverse_speed_max: float

    def bay_length_along_aisle(self, bay_angle: float) -> float:
        """Space a diagonal bay takes along the aisle; bay_angle in radians, 90 deg = perpendicular.

        The diagonal bay is the perpendicular one turned relative to the aisle.
        """
        if not 0 < bay_angle <= math.pi / 2:
            raise ValueError(f"bay angle must be in (0, pi/2], got {bay_angle}")
        return self.bay_width / math.sin(bay_angle)


def scaled_limits(car: CarConfig, rules: IsoBasedRules) -> ScaledLimits:
    def speed(kmh: float) -> float:
        return kmh / KMH_PER_MPS / car.scale

    return ScaledLimits(
        bay_width=car.width + rules.bay_side_margin_m / car.scale,
        bay_depth=car.length,
        forward_speed_max=speed(rules.forward_speed_max_kmh),
        reverse_speed_min=speed(rules.reverse_speed_min_kmh),
        reverse_speed_max=speed(rules.reverse_speed_max_kmh),
    )
