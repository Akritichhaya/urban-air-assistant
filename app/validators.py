"""Strict input validation. Everything user-supplied passes through here."""
import re

from .models import Profile

CITY_RE = re.compile(r"^[A-Za-z][A-Za-z .,'-]{1,59}$")
CHOICES = {
    "commute": {"car", "two_wheeler", "bus", "metro", "walk_cycle", "wfh"},
    "cooking": {"lpg", "induction", "biomass"},
    "heating": {"none", "electric", "wood_coal"},
    "exercise": {"outdoor_morning", "outdoor_evening", "indoor", "none"},
}
HOUSEHOLD = {"children", "elderly", "asthma", "pets"}


class ValidationError(ValueError):
    pass


def _int_in_range(value, name, lo, hi):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValidationError(f"{name} must be a number.")
    try:
        number = int(float(value))
    except ValueError:
        raise ValidationError(f"{name} must be a number.") from None
    if not lo <= number <= hi:
        raise ValidationError(f"{name} must be between {lo} and {hi}.")
    return number


def validate_profile(data: object) -> Profile:
    if not isinstance(data, dict):
        raise ValidationError("Send a JSON object.")
    city = str(data.get("city", "")).strip()
    if not CITY_RE.match(city):
        raise ValidationError("Enter a city name using letters only (2 to 60 characters).")
    profile: dict = {
        "city": city,
        "aqi": _int_in_range(data.get("aqi"), "AQI", 0, 500),
        "commute_km": _int_in_range(data.get("commute_km", 0), "Commute distance", 0, 200),
    }
    for key, allowed in CHOICES.items():
        value = data.get(key)
        if value not in allowed:
            raise ValidationError(f"Choose a valid option for {key.replace('_', ' ')}.")
        profile[key] = value
    household = data.get("household", [])
    if not isinstance(household, list) or not set(household) <= HOUSEHOLD:
        raise ValidationError("Household options are not valid.")
    profile["household"] = sorted(set(household))
    return profile  # type: ignore[return-value]
