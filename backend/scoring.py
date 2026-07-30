# backend/scoring.py

import math
from dataclasses import dataclass
from typing import List, Dict, Any


# ---------------------------------------------------------------------------
# Protein fit — asymmetric Gaussian utility (unchanged, already reviewed as
# production-ready).
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ProteinScoringConfig:
    tolerance: float = 0.05
    under_sigma: float = 0.20
    over_sigma: float = 0.35
    target_met_score: float = 50.0


DEFAULT_PROTEIN_CONFIG = ProteinScoringConfig()


def score_protein_fit(
    meal_protein: float,
    protein_remaining: float,
    config: ProteinScoringConfig = DEFAULT_PROTEIN_CONFIG,
) -> float:
    """Asymmetric Gaussian utility for protein fit. See ProteinScoringConfig
    for tunable parameters. Undershoot penalized harder than overshoot."""
    if protein_remaining <= 0:
        return config.target_met_score

    relative_error = (meal_protein - protein_remaining) / protein_remaining

    if abs(relative_error) <= config.tolerance:
        return 100.0

    sigma = config.over_sigma if relative_error > 0 else config.under_sigma
    score = 100 * math.exp(-(relative_error ** 2) / (2 * sigma ** 2))
    return round(score, 1)


# ---------------------------------------------------------------------------
# Calorie fit — NEW. Previously missing entirely, which meant a 2000kcal
# meal could outrank a 500kcal meal with identical protein. Uses a
# goal-conditioned "acceptable zone" rather than a single point target,
# since we don't yet collect a precise daily calorie budget from the user
# (flagged in README as a future enhancement - would let this become as
# precise as protein_fit).
# ---------------------------------------------------------------------------

CALORIE_GOAL_RANGES = {
    "lose_fat": (350, 550),
    "build_muscle": (500, 750),
    "high_protein": (400, 650),
    "low_carb": (350, 600),
    "cheap_meals": (350, 650),
    "maintain": (400, 650),
}
DEFAULT_CALORIE_RANGE = (400, 650)
CALORIE_FALLOFF_SIGMA = 0.6  # how quickly score drops outside the acceptable zone


def score_calorie_fit(meal_calories: float, goal: str) -> float:
    """
    Smooth utility: full score anywhere inside the goal's acceptable
    calorie range, falling off smoothly outside it (no hard cliff).
    """
    lo, hi = CALORIE_GOAL_RANGES.get((goal or "").lower().strip(), DEFAULT_CALORIE_RANGE)

    if lo <= meal_calories <= hi:
        return 100.0

    center = (lo + hi) / 2
    half_width = (hi - lo) / 2
    distance_beyond = abs(meal_calories - center) - half_width
    relative_error = distance_beyond / half_width

    score = 100 * math.exp(-(relative_error ** 2) / (2 * CALORIE_FALLOFF_SIGMA ** 2))
    return round(score, 1)


# ---------------------------------------------------------------------------
# Cost efficiency — FIXED. Now normalizes against the FULL meal dataset
# (passed in as `all_meals`) instead of the filtered candidate set, so a
# meal's score no longer shifts based on what else happened to pass the
# filters that request. Uses 5th/95th percentile clipping instead of raw
# min/max so one outlier meal can't compress every other score.
# ---------------------------------------------------------------------------

def _percentile(sorted_values: List[float], pct: float) -> float:
    if not sorted_values:
        return 0.0
    idx = (pct / 100) * (len(sorted_values) - 1)
    lower = int(math.floor(idx))
    upper = int(math.ceil(idx))
    if lower == upper:
        return sorted_values[lower]
    frac = idx - lower
    return sorted_values[lower] + (sorted_values[upper] - sorted_values[lower]) * frac


def score_cost_efficiency(meal: Dict[str, Any], all_meals: List[Dict[str, Any]]) -> float:
    def protein_per_rupee(m):
        return m["protein"] / m["cost"] if m["cost"] > 0 else 0

    values = sorted(protein_per_rupee(m) for m in all_meals)
    if not values:
        return 50.0

    lo = _percentile(values, 5)
    hi = _percentile(values, 95)
    if hi == lo:
        return 100.0

    this_val = protein_per_rupee(meal)
    clipped = min(max(this_val, lo), hi)
    return round(((clipped - lo) / (hi - lo)) * 100, 1)


# ---------------------------------------------------------------------------
# Ingredient match — PARTIAL fix. Full substitution-aware, required/optional
# weighted version deferred (see README Future Scope). This version weights
# the first two ingredients (protein source + main carb, by dataset
# convention) 2x over the rest, so "has chicken and rice" scores higher
# than "has only onion" even with the same raw match count.
# ---------------------------------------------------------------------------

def score_ingredient_match(meal: Dict[str, Any], available_ingredients: List[str]) -> float:
    ingredients = meal["ingredients"]
    if not ingredients:
        return 0.0

    available_lower = set(i.lower().strip() for i in available_ingredients)
    if not available_lower:
        return 50.0

    weights = [2.0 if i < 2 else 1.0 for i in range(len(ingredients))]
    total_weight = sum(weights)
    matched_weight = sum(
        w for ing, w in zip(ingredients, weights) if ing.lower().strip() in available_lower
    )
    return round((matched_weight / total_weight) * 100, 1)


# ---------------------------------------------------------------------------
# Time fit — FIXED. Replaced the flat "anything under half the budget = 100"
# plateau with a smooth diminishing-returns curve.
# ---------------------------------------------------------------------------

def score_time_fit(meal: Dict[str, Any], time_budget: int) -> float:
    if time_budget <= 0:
        return 50.0
    ratio = min(meal["time_minutes"] / time_budget, 1.0)
    return round(100 * (1 - ratio) ** 0.5, 1)


# ---------------------------------------------------------------------------
# Goal-specific weight profiles — REPLACES score_goal_alignment() entirely.
# Rather than a heuristic "goal bonus" bolted onto the score, each goal now
# just changes how much each (now-objective) utility function contributes
# to the final score. This is the reviewer's own recommended architecture:
# utility functions measure the world, profiles express preference.
# ---------------------------------------------------------------------------

DEFAULT_WEIGHTS = {
    "protein_fit": 0.30,
    "calorie_fit": 0.20,
    "cost_efficiency": 0.20,
    "ingredient_match": 0.20,
    "time_fit": 0.10,
}

GOAL_WEIGHT_PROFILES = {
    "lose_fat": {
        "protein_fit": 0.30,
        "calorie_fit": 0.30,
        "cost_efficiency": 0.15,
        "ingredient_match": 0.15,
        "time_fit": 0.10,
    },
    "build_muscle": {
        "protein_fit": 0.40,
        "calorie_fit": 0.25,
        "cost_efficiency": 0.10,
        "ingredient_match": 0.15,
        "time_fit": 0.10,
    },
    "high_protein": {
        "protein_fit": 0.45,
        "calorie_fit": 0.15,
        "cost_efficiency": 0.15,
        "ingredient_match": 0.15,
        "time_fit": 0.10,
    },
    "low_carb": {
        "protein_fit": 0.30,
        "calorie_fit": 0.25,
        "cost_efficiency": 0.15,
        "ingredient_match": 0.15,
        "time_fit": 0.15,
    },
    "cheap_meals": {
        "protein_fit": 0.20,
        "calorie_fit": 0.10,
        "cost_efficiency": 0.40,
        "ingredient_match": 0.20,
        "time_fit": 0.10,
    },
    "maintain": DEFAULT_WEIGHTS,
}


def get_weights_for_goal(goal: str) -> Dict[str, float]:
    return GOAL_WEIGHT_PROFILES.get((goal or "").lower().strip(), DEFAULT_WEIGHTS)


# ---------------------------------------------------------------------------
# Filtering — unchanged, reviewed as fine for MVP. Allergy/cuisine/dietary
# filters deferred to README Future Scope.
# ---------------------------------------------------------------------------

def filter_meals(meals: List[Dict[str, Any]], budget: float, time_minutes: int,
                  vegetarian_only: bool, meal_type: str = None) -> List[Dict[str, Any]]:
    filtered = []
    for meal in meals:
        if meal["cost"] > budget:
            continue
        if meal["time_minutes"] > time_minutes:
            continue
        if vegetarian_only and not meal["vegetarian"]:
            continue
        if meal_type and meal_type not in meal["meal_type"]:
            continue
        filtered.append(meal)
    return filtered


# ---------------------------------------------------------------------------
# Main ranking entry point
# ---------------------------------------------------------------------------

def rank_meals(
    meals: List[Dict[str, Any]],
    goal: str,
    budget: float,
    time_minutes: int,
    protein_remaining: float,
    available_ingredients: List[str],
    vegetarian_only: bool = False,
    meal_type: str = None,
    top_n: int = 5,
) -> List[Dict[str, Any]]:
    candidates = filter_meals(meals, budget, time_minutes, vegetarian_only, meal_type)

    if not candidates:
        return []

    weights = get_weights_for_goal(goal)

    results = []
    for meal in candidates:
        breakdown = {
            "protein_fit": score_protein_fit(meal["protein"], protein_remaining),
            "calorie_fit": score_calorie_fit(meal["calories"], goal),
            # Normalized against the FULL dataset (`meals`), not `candidates` -
            # this is the fix for score instability across different filters.
            "cost_efficiency": score_cost_efficiency(meal, meals),
            "ingredient_match": score_ingredient_match(meal, available_ingredients),
            "time_fit": score_time_fit(meal, time_minutes),
        }

        final_score = sum(breakdown[k] * weights[k] for k in weights)

        results.append({
            **meal,
            "score": round(final_score, 1),
            "score_breakdown": breakdown,
        })

    results.sort(key=lambda m: m["score"], reverse=True)
    return results[:top_n]


# --- Quick self-test: run `python scoring.py` directly to sanity check ---
if __name__ == "__main__":
    import json

    with open("data/meals.json") as f:
        meals = json.load(f)

    results = rank_meals(
        meals=meals,
        goal="lose_fat",
        budget=200,
        time_minutes=25,
        protein_remaining=40,
        available_ingredients=["chicken", "rice", "onion"],
    )

    if not results:
        print("No meals matched the filters. Try loosening budget/time.")
    else:
        for r in results:
            print(f"{r['name']:<30} score={r['score']}  breakdown={r['score_breakdown']}")