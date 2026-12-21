"""Car config: the single source of sizes for the whole test system.

The YAML holds millimetres and degrees; properties expose metres and radians.
"""

from __future__ import annotations

import math
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, PositiveFloat

MM_PER_M = 1000.0


class CarConfig(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    scale: PositiveFloat = Field(description="Real size divided by model size, e.g. 20 for 1:20")
    wheel_base_mm: PositiveFloat
    wheel_tread_mm: PositiveFloat
    front_overhang_mm: float = Field(ge=0)
    rear_overhang_mm: float = Field(ge=0)
    left_overhang_mm: float = Field(ge=0)
    right_overhang_mm: float = Field(ge=0)
    wheel_radius_mm: PositiveFloat
    wheel_width_mm: PositiveFloat
    max_steer_angle_deg: float = Field(gt=0, lt=90)

    @classmethod
    def load(cls, path: str | Path) -> CarConfig:
        return cls.model_validate(yaml.safe_load(Path(path).read_text()))

    @property
    def wheel_base(self) -> float:
        return self.wheel_base_mm / MM_PER_M

    @property
    def length(self) -> float:
        """Overall length including bumpers, metres."""
        return (self.front_overhang_mm + self.wheel_base_mm + self.rear_overhang_mm) / MM_PER_M

    @property
    def width(self) -> float:
        """Overall width including wheels, metres."""
        return (self.left_overhang_mm + self.wheel_tread_mm + self.right_overhang_mm) / MM_PER_M

    @property
    def max_steer_angle(self) -> float:
        return math.radians(self.max_steer_angle_deg)

    @property
    def wheel_tread(self) -> float:
        return self.wheel_tread_mm / MM_PER_M

    @property
    def min_turning_radius(self) -> float:
        """Radius of the rear axle centre at full lock (bicycle model), metres."""
        return self.wheel_base / math.tan(self.max_steer_angle)

    def ackermann_wheel_angles(self, steer_angle: float) -> tuple[float, float]:
        """Inner and outer front wheel angles for a bicycle-model angle, radians.

        Both wheel normals meet on the rear axle line. The wheel track stands in for the
        kingpin spacing, which overstates the inner angle slightly: a safe side for sizing
        the knuckle travel.
        """
        if not 0 < steer_angle < math.pi / 2:
            raise ValueError(f"steer angle must be in (0, pi/2), got {steer_angle}")
        radius = self.wheel_base / math.tan(steer_angle)
        half = self.wheel_tread / 2
        if radius <= half:
            raise ValueError("turning centre falls between the wheels")
        inner = math.atan(self.wheel_base / (radius - half))
        outer = math.atan(self.wheel_base / (radius + half))
        return inner, outer
