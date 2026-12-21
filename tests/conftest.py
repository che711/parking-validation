from pathlib import Path

import pytest

from parking_validation.car import CarConfig
from parking_validation.scaling import IsoBasedRules

CONFIG_DIR = Path(__file__).resolve().parents[1] / "config"


@pytest.fixture(scope="session")
def car() -> CarConfig:
    return CarConfig.load(CONFIG_DIR / "car.yaml")


@pytest.fixture(scope="session")
def rules() -> IsoBasedRules:
    return IsoBasedRules.load(CONFIG_DIR / "iso_based.yaml")
