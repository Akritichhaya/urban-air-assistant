"""Rules engine: turns a validated profile into ranked, quantified actions.

All numbers here are deterministic. The LLM (see llm.py) only rewrites the
summary in friendly language, so impact figures are never invented by a model.
"""

from .models import Action, Advice, Profile

# CPCB (India) AQI bands: (upper bound, label)
AQI_BANDS = [
    (50, "Good"),
    (100, "Satisfactory"),
    (200, "Moderate"),
    (300, "Poor"),
    (400, "Very poor"),
    (500, "Severe"),
]

# Approximate emissions in kg CO2e per passenger-km.
CO2_PER_KM = {"car": 0.17, "two_wheeler": 0.07, "bus": 0.03, "metro": 0.03,
              "walk_cycle": 0.0, "wfh": 0.0}
WORKDAYS_PER_WEEK = 5


def aqi_band(aqi: int) -> str:
    for upper, label in AQI_BANDS:
        if aqi <= upper:
            return label
    return AQI_BANDS[-1][1]


def _action(priority: int, category: str, title: str, why: str, impact: str) -> Action:
    return {"priority": priority, "category": category, "title": title,
            "why": why, "impact": impact}


def _commute_actions(p: Profile) -> list[Action]:
    mode, km = p["commute"], p["commute_km"]
    if mode not in ("car", "two_wheeler") or km <= 0:
        return []
    saved = (CO2_PER_KM[mode] - CO2_PER_KM["metro"]) * km * 2 * WORKDAYS_PER_WEEK
    return [_action(
        2, "Transport", "Switch your commute to metro or bus, or share a ride",
        "Traffic exhaust is a major source of winter PM2.5 and NOx in cities.",
        f"About {saved:.1f} kg CO2e less per week over {km} km each way, "
        "plus fewer fine particles on your own route.")]


def _cooking_actions(p: Profile) -> list[Action]:
    if p["cooking"] == "biomass":
        return [_action(
            1, "Home", "Move cooking from wood or dung cakes to LPG or induction",
            "Burning biomass indoors is one of the largest sources of household PM2.5.",
            "Can cut indoor particle exposure sharply, especially for children.")]
    if p["cooking"] == "lpg":
        return [_action(
            4, "Home", "Run the chimney or exhaust fan while cooking",
            "Gas stoves release NO2 and fine particles, and winter homes are sealed shut.",
            "Lowers indoor NO2 spikes during and after meals. Induction removes them.")]
    return []


def _heating_actions(p: Profile) -> list[Action]:
    if p["heating"] == "wood_coal":
        return [_action(
            1, "Home", "Replace wood or coal heating with an electric heater or extra layers",
            "Open burning for warmth adds smoke at the exact hours smog is trapped near the ground.",
            "Removes a direct local smoke source. Layers and door-gap sealing keep rooms warm.")]
    return []


def _exercise_actions(p: Profile) -> list[Action]:
    aqi, ex = p["aqi"], p["exercise"]
    if ex.startswith("outdoor") and aqi > 200:
        if aqi > 300:
            title = "Skip outdoor exercise today and do a home or gym session"
        else:
            title = "Move workouts indoors, or keep outdoor activity light and short"
        return [_action(
            1, "Health", title,
            f"At AQI {aqi} ({aqi_band(aqi)}), heavy breathing pulls more particles deep into the lungs.",
            "Cuts how much polluted air you breathe during exertion.")]
    return []


def _indoor_actions(p: Profile) -> list[Action]:
    out: list[Action] = [_action(
        3, "Indoor air", "Wet-mop and damp-dust instead of sweeping; skip incense and candles",
        "Dry sweeping lifts settled dust back into the air, and smoke from incense adds particles.",
        "Low cost, and removes sources you control indoors.")]
    if p["aqi"] > 150:
        out.append(_action(
            2, "Indoor air", "Keep windows shut during peak smog and ventilate briefly at cleaner hours",
            "Outdoor PM2.5 is often worst in early morning and late evening in winter. Check a live AQI app.",
            "Keeps indoor levels lower while still refreshing air."))
        out.append(_action(
            3, "Indoor air", "Use a HEPA purifier in the bedroom, or a DIY box-fan filter",
            "Fine particles pass through normal windows. HEPA filters trap most of them.",
            "A small purifier in one room gives you clean air for sleeping hours."))
    return out


def _health_actions(p: Profile) -> list[Action]:
    out: list[Action] = []
    if p["aqi"] > 200:
        out.append(_action(
            2, "Health", "Wear a well-fitted N95 or FFP2 mask outdoors",
            "Cloth and surgical masks let most fine PM2.5 through.",
            "A good seal reduces particle intake substantially on essential trips."))
    if {"children", "elderly", "asthma"} & set(p["household"]) and p["aqi"] > 150:
        out.append(_action(
            1, "Health", "Limit outdoor time for children, older adults and anyone with asthma",
            "These groups are more sensitive to polluted air.",
            "Keep inhalers and prescribed medicines handy, and see a doctor if breathing worsens."))
    if "pets" in p["household"] and p["aqi"] > 200:
        out.append(_action(
            3, "Health", "Keep pet walks short and wipe paws and coat after going out",
            "Pets breathe low to the ground and bring particles indoors on fur.",
            "Less pollutant exposure for pets, and less dust inside."))
    return out


def build_advice(p: Profile) -> Advice:
    actions: list[Action] = []
    for fn in (_commute_actions, _cooking_actions, _heating_actions,
               _exercise_actions, _indoor_actions, _health_actions):
        actions.extend(fn(p))
    actions.sort(key=lambda a: a["priority"])
    band = aqi_band(p["aqi"])
    return {
        "city": p["city"],
        "aqi": p["aqi"],
        "band": band,
        "actions": actions[:7],
        "summary": (f"AQI in {p['city']} is {p['aqi']} ({band}). "
                    "Start with the first action below: it gives the biggest benefit for your situation."),
    }
