"""Rules engine: turns a validated profile into ranked, quantified actions.

All numbers here are deterministic. The LLM (see llm.py) only rewrites the
summary in friendly language, so impact figures are never invented by a model.
Each rule is a small function; add a new rule by writing one and listing it in RULES.
"""
from collections.abc import Callable

from .constants import (
    AQI_BANDS,
    AQI_ELEVATED,
    AQI_HIGH,
    AQI_SEVERE,
    CO2_PER_KM,
    MAX_ACTIONS,
    WORKDAYS_PER_WEEK,
    Category,
    Priority,
)
from .models import Action, Advice, Profile

Rule = Callable[[Profile], list[Action]]


def aqi_band(aqi: int) -> str:
    """Return the CPCB band label for an AQI value."""
    for upper, label in AQI_BANDS:
        if aqi <= upper:
            return label
    return AQI_BANDS[-1][1]


def _action(priority: Priority, category: str, title: str, why: str, impact: str) -> Action:
    return {"priority": int(priority), "category": category, "title": title,
            "why": why, "impact": impact}


def commute_rule(p: Profile) -> list[Action]:
    """Suggest transit for car and two-wheeler commuters, with the CO2 saved."""
    mode, km = p["commute"], p["commute_km"]
    if mode not in ("car", "two_wheeler") or km <= 0:
        return []
    saved = (CO2_PER_KM[mode] - CO2_PER_KM["metro"]) * km * 2 * WORKDAYS_PER_WEEK
    return [_action(
        Priority.HIGH, Category.TRANSPORT, "Switch your commute to metro or bus, or share a ride",
        "Traffic exhaust is a major source of winter PM2.5 and NOx in cities.",
        f"About {saved:.1f} kg CO2e less per week over {km} km each way, "
        "plus fewer fine particles on your own route.")]


def cooking_rule(p: Profile) -> list[Action]:
    """Flag smoky or poorly ventilated cooking."""
    if p["cooking"] == "biomass":
        return [_action(
            Priority.CRITICAL, Category.HOME,
            "Move cooking from wood or dung cakes to LPG or induction",
            "Burning biomass indoors is one of the largest sources of household PM2.5.",
            "Can cut indoor particle exposure sharply, especially for children.")]
    if p["cooking"] == "lpg":
        return [_action(
            Priority.LOW, Category.HOME, "Run the chimney or exhaust fan while cooking",
            "Gas stoves release NO2 and fine particles, and winter homes are sealed shut.",
            "Lowers indoor NO2 spikes during and after meals. Induction removes them.")]
    return []


def heating_rule(p: Profile) -> list[Action]:
    """Discourage burning wood or coal for warmth."""
    if p["heating"] != "wood_coal":
        return []
    return [_action(
        Priority.CRITICAL, Category.HOME,
        "Replace wood or coal heating with an electric heater or extra layers",
        "Open burning for warmth adds smoke at the exact hours smog is trapped near the ground.",
        "Removes a direct local smoke source. Layers and door-gap sealing keep rooms warm.")]


def exercise_rule(p: Profile) -> list[Action]:
    """Move or skip outdoor exercise when the air is bad."""
    aqi = p["aqi"]
    if not p["exercise"].startswith("outdoor") or aqi <= AQI_HIGH:
        return []
    title = ("Skip outdoor exercise today and do a home or gym session" if aqi > AQI_SEVERE
             else "Move workouts indoors, or keep outdoor activity light and short")
    return [_action(
        Priority.CRITICAL, Category.HEALTH, title,
        f"At AQI {aqi} ({aqi_band(aqi)}), heavy breathing pulls more particles deep into the lungs.",
        "Cuts how much polluted air you breathe during exertion.")]


def indoor_air_rule(p: Profile) -> list[Action]:
    """Low-cost indoor air habits, plus ventilation and filtration when smog is high."""
    actions = [_action(
        Priority.MEDIUM, Category.INDOOR_AIR,
        "Wet-mop and damp-dust instead of sweeping; skip incense and candles",
        "Dry sweeping lifts settled dust back into the air, and smoke from incense adds particles.",
        "Low cost, and removes sources you control indoors.")]
    if p["aqi"] > AQI_ELEVATED:
        actions.append(_action(
            Priority.HIGH, Category.INDOOR_AIR,
            "Keep windows shut during peak smog and ventilate briefly at cleaner hours",
            "Outdoor PM2.5 is often worst in early morning and late evening in winter. "
            "Check a live AQI app.",
            "Keeps indoor levels lower while still refreshing air."))
        actions.append(_action(
            Priority.MEDIUM, Category.INDOOR_AIR,
            "Use a HEPA purifier in the bedroom, or a DIY box-fan filter",
            "Fine particles pass through normal windows. HEPA filters trap most of them.",
            "A small purifier in one room gives you clean air for sleeping hours."))
    return actions


def health_rule(p: Profile) -> list[Action]:
    """Masks and extra care for sensitive people and pets."""
    actions: list[Action] = []
    if p["aqi"] > AQI_HIGH:
        actions.append(_action(
            Priority.HIGH, Category.HEALTH, "Wear a well-fitted N95 or FFP2 mask outdoors",
            "Cloth and surgical masks let most fine PM2.5 through.",
            "A good seal reduces particle intake substantially on essential trips."))
    if {"children", "elderly", "asthma"} & set(p["household"]) and p["aqi"] > AQI_ELEVATED:
        actions.append(_action(
            Priority.CRITICAL, Category.HEALTH,
            "Limit outdoor time for children, older adults and anyone with asthma",
            "These groups are more sensitive to polluted air.",
            "Keep inhalers and prescribed medicines handy, and see a doctor if breathing worsens."))
    if "pets" in p["household"] and p["aqi"] > AQI_HIGH:
        actions.append(_action(
            Priority.MEDIUM, Category.HEALTH,
            "Keep pet walks short and wipe paws and coat after going out",
            "Pets breathe low to the ground and bring particles indoors on fur.",
            "Less pollutant exposure for pets, and less dust inside."))
    return actions


RULES: tuple[Rule, ...] = (
    commute_rule, cooking_rule, heating_rule, exercise_rule, indoor_air_rule, health_rule,
)


def build_advice(p: Profile) -> Advice:
    """Run every rule, rank the actions, and keep the most useful ones."""
    actions = sorted((a for rule in RULES for a in rule(p)), key=lambda a: a["priority"])
    band = aqi_band(p["aqi"])
    return {
        "city": p["city"],
        "aqi": p["aqi"],
        "band": band,
        "actions": actions[:MAX_ACTIONS],
        "summary": (f"AQI in {p['city']} is {p['aqi']} ({band}). Start with the first action "
                    "below: it gives the biggest benefit for your situation."),
    }
