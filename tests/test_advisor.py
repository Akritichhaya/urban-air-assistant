import pytest

from app.advisor import aqi_band, build_advice

BASE = {"city": "Delhi", "aqi": 320, "commute": "car", "commute_km": 10,
        "cooking": "lpg", "heating": "none", "exercise": "outdoor_morning",
        "household": ["children"]}


@pytest.mark.parametrize("aqi,label", [(0, "Good"), (50, "Good"), (51, "Satisfactory"),
                                       (250, "Poor"), (350, "Very poor"), (500, "Severe")])
def test_aqi_band(aqi, label):
    assert aqi_band(aqi) == label


def test_commute_saving_is_quantified():
    advice = build_advice(BASE)
    commute = next(a for a in advice["actions"] if a["category"] == "Transport")
    # (0.17 - 0.03) * 10 km * 2 * 5 days = 14.0 kg
    assert "14.0 kg" in commute["impact"]


def test_no_commute_action_for_metro_or_wfh():
    for mode in ("metro", "wfh", "walk_cycle"):
        advice = build_advice({**BASE, "commute": mode})
        assert all(a["category"] != "Transport" for a in advice["actions"])


def test_biomass_cooking_is_top_priority():
    advice = build_advice({**BASE, "cooking": "biomass"})
    assert "wood or dung" in advice["actions"][0]["title"]


def test_severe_smog_says_skip_outdoor_exercise():
    advice = build_advice(BASE)
    assert any("Skip outdoor exercise" in a["title"] for a in advice["actions"])


def test_clean_air_gives_no_mask_or_purifier_advice():
    advice = build_advice({**BASE, "aqi": 40, "household": []})
    titles = " ".join(a["title"] for a in advice["actions"])
    assert "N95" not in titles and "HEPA" not in titles


def test_actions_are_sorted_and_capped():
    advice = build_advice({**BASE, "cooking": "biomass", "heating": "wood_coal"})
    priorities = [a["priority"] for a in advice["actions"]]
    assert priorities == sorted(priorities) and len(priorities) <= 7
