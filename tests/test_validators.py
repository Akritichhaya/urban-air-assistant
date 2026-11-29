import pytest

from app.validators import ValidationError, validate_profile

VALID = {"city": "Pune", "aqi": "150", "commute": "bus", "commute_km": "5",
         "cooking": "induction", "heating": "none", "exercise": "none",
         "household": ["pets", "children", "pets"]}


def test_valid_profile_is_cleaned():
    profile = validate_profile(VALID)
    assert profile["aqi"] == 150 and profile["commute_km"] == 5
    assert profile["household"] == ["children", "pets"]


@pytest.mark.parametrize("patch,message", [
    ({"city": "12345"}, "city"),
    ({"aqi": -1}, "AQI"),
    ({"aqi": True}, "AQI"),
    ({"commute_km": 500}, "Commute"),
    ({"cooking": ["lpg"]}, "cooking"),
    ({"household": "children"}, "Household"),
])
def test_bad_values_raise_friendly_errors(patch, message):
    with pytest.raises(ValidationError, match=message):
        validate_profile({**VALID, **patch})


def test_non_dict_rejected():
    with pytest.raises(ValidationError):
        validate_profile(["not", "a", "dict"])
