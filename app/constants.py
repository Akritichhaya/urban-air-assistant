"""Domain constants: AQI thresholds, emission factors and action priorities."""
from enum import IntEnum

# CPCB (India) AQI bands as (upper bound, label).
AQI_BANDS: tuple[tuple[int, str], ...] = (
    (50, "Good"),
    (100, "Satisfactory"),
    (200, "Moderate"),
    (300, "Poor"),
    (400, "Very poor"),
    (500, "Severe"),
)

# Thresholds that change the advice we give.
AQI_ELEVATED = 150  # sensitive groups should limit time outdoors; ventilation matters
AQI_HIGH = 200      # masks, no hard outdoor exercise
AQI_SEVERE = 300    # skip outdoor exercise entirely

# Approximate emissions in kg CO2e per passenger-km.
CO2_PER_KM: dict[str, float] = {
    "car": 0.17, "two_wheeler": 0.07, "bus": 0.03, "metro": 0.03, "walk_cycle": 0.0, "wfh": 0.0,
}
WORKDAYS_PER_WEEK = 5
MAX_ACTIONS = 7


class Priority(IntEnum):
    """Lower number means show it earlier."""
    CRITICAL = 1
    HIGH = 2
    MEDIUM = 3
    LOW = 4


class Category:
    TRANSPORT = "Transport"
    HOME = "Home"
    HEALTH = "Health"
    INDOOR_AIR = "Indoor air"
