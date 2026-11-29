"""Strict input validation. Everything user-supplied passes through here."""
import re
from typing import Any

from .models import Profile

CITY_RE = re.compile(r"^[A-Za-z][A-Za-z .,'-]{1,59}$")
CHOICES: dict[str, set[str]] = {
    "commute": {"car", "two_wheeler", "bus", "metro", "walk_cycle", "wfh"},
    "cooking": {"lpg", "induction", "biomass"},
    "heating": {"none", "electric", "wood_coal"},
    "exercise": {"outdoor_morning", "outdoor_evening", "indoor", "none"},
}
HOUSEHOLD = {"children", "elderly", "asthma", "pets"}


class ValidationError(ValueError):
    """Raised with a user-friendly message when input is invalid."""


def _int_in_range(value: Any, name: str, lo: int, hi: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int | float | str):
        raise ValidationError(f"{name} must be a number.")
    try:
        number = int(float(value))
    except ValueError:
        raise ValidationError(f"{name} must be a number.") from None
    if not lo <= number <= hi:
        raise ValidationError(f"{name} must be between {lo} and {hi}.")
    return number


def _choice(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or value not in CHOICES[key]:
        raise ValidationError(f"Choose a valid option for {key.replace('_', ' ')}.")
    return value


def _household(data: dict[str, Any]) -> list[str]:
    value = data.get("household", [])
    if not isinstance(value, list) or not set(value) <= HOUSEHOLD:
        raise ValidationError("Household options are not valid.")
    return sorted(set(value))


def validate_profile(data: object) -> Profile:
    """Return a clean Profile or raise ValidationError."""
    if not isinstance(data, dict):
        raise ValidationError("Send a JSON object.")
    city = str(data.get("city", "")).strip()
    if not CITY_RE.match(city):
        raise ValidationError("Enter a city name using letters only (2 to 60 characters).")
    return Profile(
        city=city,
        aqi=_int_in_range(data.get("aqi"), "AQI", 0, 500),
        commute=_choice(data, "commute"),
        commute_km=_int_in_range(data.get("commute_km", 0), "Commute distance", 0, 200),
        cooking=_choice(data, "cooking"),
        heating=_choice(data, "heating"),
        exercise=_choice(data, "exercise"),
        household=_household(data),
    )
