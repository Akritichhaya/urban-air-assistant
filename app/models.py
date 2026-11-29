"""Shared type definitions."""
from typing import TypedDict


class Profile(TypedDict):
    """A validated user profile."""
    city: str
    aqi: int
    commute: str
    commute_km: int
    cooking: str
    heating: str
    exercise: str
    household: list[str]


class Action(TypedDict):
    """One recommended action with its reason and impact."""
    priority: int
    category: str
    title: str
    why: str
    impact: str


class Advice(TypedDict, total=False):
    """The result returned by the rules engine."""
    city: str
    aqi: int
    band: str
    actions: list[Action]
    summary: str
    source: str
